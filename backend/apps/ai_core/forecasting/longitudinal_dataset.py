"""Read retained numeric attestations without reopening expired source text."""
from collections import Counter
from datetime import timedelta
from django.conf import settings
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from ..access import visible_enterprises
from ..models import CommercialEvent
from ..dossier.validation import digest
from ..dossier.withdrawals import withdrawal_details
from .longitudinal_contracts import CollectionSpec,AnchorPayload,OutcomePayload
from .persistence import ForecastCollectionPolicy,ForecastAnchor
from .protocol import instant


def policy_fingerprint(policy):
    return digest([policy.scope_id,str(policy.pk),policy.content_hash,
        policy.approved_at.isoformat(),policy.collect_until.isoformat()])


def planned_protocol(policy):
    start=policy.approved_at; days=policy.data['partition_days']
    dates=[(start+timedelta(days=i*days)).isoformat() for i in range(5)]
    return {'schema_version':'forecast.longitudinal.protocol.g10.v1','data_source':'prospective_attestations',
        'target':'documented_win_within_horizon_of_reviewed_proposal','horizon_days':90,'retention_days':540,
        'collection_policy_hash':policy_fingerprint(policy),
        **dict(zip(('train_start','train_end','validation_end','calibration_end','test_end'),dates)),
        'audit_cutoff':dates[-1]}


def build_longitudinal_dataset(user,protocol):
    if not user.is_active or (user.role!='ADMIN' and not user.is_superuser):
        raise PermissionDenied('Évaluation réservée à l’administration.')
    cutoff=instant(protocol.audit_cutoff); now=timezone.now(); rejected=Counter(); rows=[]
    if cutoff>now: raise ValueError('future_audit_cutoff')
    accounts=visible_enterprises(user)
    policies=list(ForecastCollectionPolicy.objects.filter(scope_id=settings.ONBORA_CORE_INSTANCE_ID))
    policy=next((p for p in policies if policy_fingerprint(p)==protocol.collection_policy_hash),None)
    if policy is None: rejected['collection_policy_missing']+=1
    elif policy.content_hash!=digest(policy.data): rejected['collection_policy_corrupted']+=1
    else: CollectionSpec.model_validate(policy.data)
    blocked={pk for (pk,_),reason in withdrawal_details().items() if reason=='withdrawal'}
    anchors=[]; population_ids=set()
    if policy is not None and not rejected:
        if planned_protocol(policy)!=protocol.model_dump(include=set(planned_protocol(policy))):
            rejected['pre_registered_calendar_mismatch']+=1
        else:
            anchors=list(ForecastAnchor.objects.filter(policy=policy,scope_id=policy.scope_id,
                enterprise__in=accounts.exclude(pk__in=blocked),recorded_at__lte=cutoff,expires_at__gt=now).select_related('proposal','policy').prefetch_related('outcomes'))
            population_ids=set(CommercialEvent.objects.filter(enterprise__in=accounts.exclude(pk__in=blocked),event_type='proposal',source_ref__startswith='review:',
                ingested_at__gte=policy.approved_at,ingested_at__lte=cutoff,ingested_at__lt=policy.collect_until).values_list('pk',flat=True))
    refs={a.proposal_id for a in anchors}|{o.event_id for a in anchors for o in a.outcomes.all()}|population_ids
    compensated=set(CommercialEvent.objects.filter(compensates_id__in=refs,ingested_at__lte=cutoff).values_list('compensates_id',flat=True))
    population=len(population_ids-compensated)
    for anchor in anchors:
        if anchor.enterprise_id in blocked or anchor.proposal_id in compensated: continue
        try:
            AnchorPayload.model_validate(anchor.data)
            if (anchor.fingerprint()!=anchor.content_hash or anchor.recorded_at<policy.approved_at
                    or anchor.expires_at!=anchor.recorded_at+timedelta(days=policy.data['retention_days'])):
                raise ValueError('anchor_integrity')
        except ValueError:
            rejected['anchor_integrity_invalid']+=1; continue
        horizon=anchor.recorded_at+timedelta(days=protocol.horizon_days)
        row={'anchor_id':str(anchor.pk),'proposal_id':str(anchor.proposal_id),
            'account_group':digest([policy.scope_id,anchor.enterprise_id]),'prediction_at':anchor.recorded_at.isoformat(),
            'horizon_at':horizon.isoformat(),'features':anchor.data['features'],'snapshot_hash':anchor.data['snapshot_hash'],
            'label':None,'label_known_at':None,'outcome_event_id':None,'state':'censored_open'}
        outcomes=[]; invalid=False
        for outcome in anchor.outcomes.all():
            if outcome.event_id in compensated or outcome.recorded_at>cutoff: continue
            try:
                OutcomePayload.model_validate(outcome.data)
                if outcome.content_hash!=outcome.fingerprint() or outcome.occurred_at>outcome.recorded_at:
                    raise ValueError('outcome_integrity')
            except ValueError:
                invalid=True; continue
            outcomes.append(outcome)
        if invalid: row['state']='censored_unverified_outcome'
        elif any(o.occurred_at<=anchor.recorded_at for o in outcomes): row['state']='censored_preexisting_outcome'
        elif len({o.data['label'] for o in outcomes})>1: row['state']='censored_conflicting_outcomes'
        elif horizon>cutoff: row['state']='censored_immature'
        else:
            eligible=[o for o in outcomes if anchor.recorded_at<o.occurred_at<=horizon]
            if eligible:
                outcome=min(eligible,key=lambda o:(o.occurred_at,str(o.pk)))
                row.update(label=outcome.data['label'],label_known_at=outcome.recorded_at.isoformat(),
                    outcome_event_id=str(outcome.event_id),state='observed_terminal')
            elif outcomes: row['state']='censored_outcome_outside_horizon'
        rows.append(row)
    blocked={pk for (pk,_),reason in withdrawal_details().items() if reason=='withdrawal'}
    allowed={digest([settings.ONBORA_CORE_INSTANCE_ID,pk]) for pk in visible_enterprises(user).values_list('pk',flat=True) if pk not in blocked}
    rows=[row for row in rows if row['account_group'] in allowed]
    collected=sum(a.proposal_id not in compensated for a in anchors)
    if population>collected: rejected['proposals_without_prospective_anchor']=population-collected
    summary={'rows':len(rows),'positive':sum(r['label']==1 for r in rows),'negative':sum(r['label']==0 for r in rows),
        'censored':sum(r['label'] is None for r in rows),'states':dict(Counter(r['state'] for r in rows)),
        'rejected':dict(rejected),'proposal_population':population}
    return {'schema_version':'forecast.longitudinal.dataset.g10.v1','scope_id':settings.ONBORA_CORE_INSTANCE_ID,
        'collection_policy_hash':protocol.collection_policy_hash,'protocol_hash':digest(protocol.model_dump()),
        'data_hash':digest(rows),'summary':summary,'rows':rows}
