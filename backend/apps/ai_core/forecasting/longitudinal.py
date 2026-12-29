"""Capture only in the validating transaction, under explicit collection approval."""
from datetime import timedelta
from django.conf import settings
from django.db import connection
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from ..access import require_visible_enterprise
from ..models import CommercialEvent,QualificationDecision
from ..dossier.models import DossierRecord
from ..dossier.service import get_dossier
from ..dossier.validation import digest
from ..dossier.withdrawals import withdrawal_details
from ..contracts.commercial_g5 import CommercialDecisionPayload
from .features import extract_features
from .longitudinal_contracts import CollectionSpec
from .persistence import ForecastCollectionPolicy,ForecastAnchor,ForecastOutcome


def approve_collection(user,spec,reference):
    if not user.is_active or (user.role!='ADMIN' and not user.is_superuser):
        raise PermissionDenied('Administration de la collecte requise.')
    data=CollectionSpec.model_validate(spec).model_dump()
    now=timezone.now()
    return ForecastCollectionPolicy.objects.create(scope_id=settings.ONBORA_CORE_INSTANCE_ID,data=data,
        content_hash=digest(data),approved_by=user,approval_reference=reference,approved_at=now,
        collect_until=now+timedelta(days=data['retention_days']))


def erase_withdrawn(details=None):
    # Restore exercises may call this with the new migration not yet installed.
    if ForecastAnchor._meta.db_table not in connection.introspection.table_names(): return 0
    details=withdrawal_details() if details is None else details
    accounts={pk for (pk,_),reason in details.items() if reason=='withdrawal'}
    removed,_=ForecastAnchor.objects.filter(scope_id=settings.ONBORA_CORE_INSTANCE_ID,enterprise_id__in=accounts).delete()
    return removed


def purge_expired():
    removed,_=ForecastAnchor.objects.filter(scope_id=settings.ONBORA_CORE_INSTANCE_ID,expires_at__lte=timezone.now()).delete()
    return removed


def capture_validated_review(review,user):
    if not settings.ONBORA_FORECAST_COLLECTION_ENABLED: return
    if not connection.in_atomic_block: raise ValueError('forecast_capture_requires_validation_transaction')
    now=timezone.now()
    if review.state!='validated' or not review.reviewed_at or abs((now-review.reviewed_at).total_seconds())>10:
        return
    require_visible_enterprise(user,review.enterprise_id)
    if any(pk==review.enterprise_id and reason=='withdrawal' for (pk,_),reason in withdrawal_details().items()): return
    policy=ForecastCollectionPolicy.objects.filter(scope_id=settings.ONBORA_CORE_INSTANCE_ID,
        approved_at__lte=review.created_at,collect_until__gt=now,approved_by__is_active=True).order_by('-approved_at','pk').first()
    if not policy or policy.content_hash!=digest(policy.data): return
    CollectionSpec.model_validate(policy.data)
    if not review.result.get('source_occurrence_known') or review.occurred_at>now: return
    if review.document.erased or review.document.expires_at<=now: return
    if (review.source_hash!=digest({'account':review.enterprise_id,'text':review.document.content})
            or review.document.content_hash!=digest(review.document.content)): return
    dossier=get_dossier(review.enterprise_id,version=review.result['dossier_version'],principal=user)
    decision=QualificationDecision.objects.get(pk=review.result['decision_id'])
    if str(decision.snapshot_id)!=dossier['id'] or decision.content_hash!=digest(decision.data): return
    CommercialDecisionPayload.model_validate(decision.data)
    events=list(CommercialEvent.objects.filter(pk__in=review.result['event_ids'],enterprise_id=review.enterprise_id,
        source_ref='review:'+str(review.pk),commercialevent__isnull=True,compensates__isnull=True))
    events=[e for e in events if e.occurred_at and e.ingested_at and e.occurred_at<=e.ingested_at<=now
        and (now-e.ingested_at).total_seconds()<=10]
    existing_anchors=set(ForecastAnchor.objects.filter(proposal_id__in=[e.pk for e in events]).values_list('proposal_id',flat=True))
    if decision.data['stage'] not in ('WON','LOST'):
        times={str(pk):when for pk,when in DossierRecord.objects.filter(enterprise_id=review.enterprise_id).values_list('pk','created_at')}
        features,_=extract_features(dossier,now,times)
        for event in events:
            if event.event_type!='proposal' or event.data.get('speaker') not in ('customer','seller'): continue
            data={'schema_version':'forecast.anchor.g10.v1','features':features,'review_id':str(review.pk),
                'snapshot_hash':dossier['content_hash'],'decision_hash':decision.content_hash,'document_hash':review.document.content_hash}
            if event.pk in existing_anchors: continue
            anchor=ForecastAnchor(proposal=event,enterprise_id=review.enterprise_id,scope_id=policy.scope_id,
                policy=policy,recorded_at=now,expires_at=now+timedelta(days=policy.data['retention_days']),data=data)
            anchor.content_hash=anchor.fingerprint(); anchor.save()
    anchors={str(a.proposal_id):a for a in ForecastAnchor.objects.filter(enterprise_id=review.enterprise_id,
        scope_id=policy.scope_id,expires_at__gt=now).select_related('proposal')}
    existing_outcomes=set(ForecastOutcome.objects.filter(event_id__in=[e.pk for e in events]).values_list('event_id',flat=True))
    for event in events:
        if event.event_type not in ('won','lost') or event.data.get('speaker')!='customer': continue
        anchor=anchors.get(event.data.get('proposal_id'))
        if not anchor or decision.data['stage']!=event.event_type.upper(): continue
        if (event.data.get('service_id') and anchor.proposal.data.get('service_id')
                and event.data['service_id']!=anchor.proposal.data['service_id']): continue
        data={'schema_version':'forecast.outcome.g10.v1','label':int(event.event_type=='won'),
            'review_id':str(review.pk),'decision_hash':decision.content_hash,'document_hash':review.document.content_hash}
        if event.pk in existing_outcomes: continue
        result=ForecastOutcome(anchor=anchor,event=event,recorded_at=now,occurred_at=event.occurred_at,data=data)
        result.content_hash=result.fingerprint(); result.save()
