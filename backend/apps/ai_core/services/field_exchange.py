"""Leased, bounded delivery of explicitly authorized data exchanges; never provisioning."""
import uuid
from datetime import timedelta
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from ..models import FieldExchange
from ..access import require_visible_enterprise
from ..dossier.service import get_dossier
from .field_review import load_review
from .core_rollout import effect_cohort, require_effect, RolloutUnavailable


def process_exchange(client=None):
    now=timezone.now(); token=uuid.uuid4()
    cohort=effect_cohort('exchange')
    with transaction.atomic():
        candidates=FieldExchange.objects.select_for_update().filter(
            Q(state='pending',next_attempt_at__lte=now)|Q(state='processing',lease_until__lte=now))
        if cohort is not None:
            candidates=candidates.filter(review__enterprise_id__in=cohort)
        row=candidates.order_by('next_attempt_at').first()
        if not row: return False
        row.state='processing'; row.attempts+=1; row.lease_token=token; row.lease_until=now+timedelta(seconds=120)
        row.save(update_fields=['state','attempts','lease_token','lease_until'])
    state,error,delay='succeeded','',min(300,2**row.attempts)
    try:
        if row.actor is None: raise PermissionError()
        from .exchange_target import target_fingerprint
        if row.target_fingerprint!=target_fingerprint(): raise PermissionError()
        review=load_review(row.review_id,row.actor)
        require_visible_enterprise(row.actor,review.enterprise_id)
        if not row.actor.is_active or review.state!='validated': raise PermissionError()
        # Source withdrawal or a dossier change cancels the previously reviewed payload.
        dossier=get_dossier(review.enterprise_id,principal=row.actor)
        if dossier['version']!=review.result['dossier_version']: raise PermissionError()
        require_effect(review.enterprise_id,'exchange')
        if client is None:
            from accounts.dynamics_service import DynamicsConnectionService
            client=DynamicsConnectionService.client()
        client.sync_review_activity(str(row.pk),row.payload)
    except RolloutUnavailable:
        state,error,delay='pending','rollout_paused',60
        row.attempts=max(0,row.attempts-1)
    except Exception as exc:
        code=getattr(exc,'status_code',getattr(exc,'code',None))
        permanent=isinstance(exc,PermissionError) or code in (400,401,403,404,410,422)
        state='cancelled' if permanent else 'failed' if row.attempts>=5 else 'pending'
        error='authorization_or_source_invalid' if permanent else 'exchange_unavailable'
        delay=max(delay,min(300,max(1,getattr(exc,'retry_after',1))))
    with transaction.atomic():
        changed=FieldExchange.objects.filter(pk=row.pk,lease_token=token,state='processing').update(
            state=state,last_error=error,attempts=row.attempts,lease_until=None,lease_token=None,
            next_attempt_at=timezone.now()+timedelta(seconds=delay),
            completed_at=timezone.now() if state=='succeeded' else None)
        if changed and state=='succeeded':
            from ..models import CommercialEvent
            CommercialEvent.objects.get_or_create(event_key='exchange-delivered:'+str(row.pk),defaults={
                'event_type':'exchange_delivered','enterprise_id':review.enterprise_id,'actor':row.actor,
                'source_ref':'review:'+str(review.pk),'source_system':'crm.receipt','external_id':str(row.pk)})
            from kam.models import KamVisitReport
            KamVisitReport.objects.filter(crm_payload__field_review_id=str(row.review_id)).update(
                crm_sync_status='SYNCED_DYNAMICS',synced_at=timezone.now())
        elif changed and state in ('failed','cancelled'):
            from kam.models import KamVisitReport
            KamVisitReport.objects.filter(crm_payload__field_review_id=str(row.review_id)).update(crm_sync_status='FAILED')
    return True
