"""Bitemporal, source-checked proposals. Silence and late/open outcomes are censored."""
from collections import Counter,defaultdict
from datetime import timedelta
from uuid import UUID
from django.conf import settings
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from ..access import visible_enterprises
from ..models import CommercialEvent,FieldReview,QualificationDecision
from ..dossier.models import DossierSnapshot,DossierRecord
from ..dossier.validation import digest
from ..dossier.withdrawals import withdrawals
from ..dossier.policies import MAX_SOURCE_RETENTION_DAYS
from ..contracts.commercial_g5 import CommercialDecisionPayload
from ..services.intelligence_sources import validate_snapshots
from .features import extract_features
from .protocol import instant


def build_dataset(user,protocol):
    if not user.is_active or (user.role!='ADMIN' and not user.is_superuser):
        raise PermissionDenied('Évaluation réservée à l’administration.')
    cutoff=instant(protocol.audit_cutoff)
    accounts=visible_enterprises(user)
    events=list(CommercialEvent.objects.filter(enterprise__in=accounts).order_by('ingested_at','pk'))
    known=[e for e in events if e.ingested_at is not None and e.ingested_at<=cutoff]
    compensated={e.compensates_id for e in known if e.compensates_id}
    reviews={str(r.pk):r for r in FieldReview.objects.filter(enterprise__in=accounts).select_related('document')}
    refs={(r.enterprise_id,r.result.get('dossier_version')) for r in reviews.values() if r.state=='validated'}
    snapshots=list(DossierSnapshot.objects.filter(enterprise__in=accounts,version__in={v for _,v in refs if type(v) is int}))
    snapshots=[s for s in snapshots if (s.enterprise_id,s.version) in refs]
    dossiers=validate_snapshots(snapshots)
    snapshot_map={(s.enterprise_id,s.version):s for s in snapshots}
    times={str(pk):when for pk,when in DossierRecord.objects.filter(enterprise__in=accounts).values_list('pk','created_at')}
    decisions={str(d.pk):d for d in QualificationDecision.objects.filter(snapshot__enterprise__in=accounts)}
    withdrawn=withdrawals()
    rejected=Counter(); outcomes=defaultdict(list); proposals=[]
    for event in known:
        if event.compensates_id or event.pk in compensated: continue
        if event.event_type=='proposal': proposals.append(event)
        if event.event_type in ('won','lost'):
            ref=event.data.get('proposal_id')
            try: UUID(str(ref))
            except (ValueError,TypeError):
                rejected['outcome_without_explicit_proposal_link']+=1; continue
            outcomes[str(ref)].append(event)

    def context(event):
        if not event.occurred_at or event.occurred_at>event.ingested_at:
            return None,'unknown_or_inconsistent_event_date'
        if not event.source_ref.startswith('review:'):
            return None,'unverified_event_origin'
        review=reviews.get(event.source_ref.split(':')[1])
        if (not review or review.enterprise_id!=event.enterprise_id or review.state!='validated' or not review.reviewed_at or
                str(event.pk) not in review.result.get('event_ids',[]) or not review.result.get('source_occurrence_known')):
            return None,'unvalidated_event'
        if (review.document.erased or review.source_hash!=digest({'account':event.enterprise_id,'text':review.document.content}) or
                review.document.content_hash!=digest(review.document.content) or review.document.expires_at<=timezone.now() or
                (event.enterprise_id,review.document.source_key) in withdrawn):
            return None,'source_unavailable_or_withdrawn'
        if (review.document.expires_at-review.document.captured_at).total_seconds()>MAX_SOURCE_RETENTION_DAYS*86400:
            return None,'source_retention_policy_mismatch'
        if event.data.get('speaker') not in (('customer','seller') if event.event_type=='proposal' else ('customer',)):
            return None,'unconfirmed_event_speaker'
        key=(event.enterprise_id,review.result.get('dossier_version'))
        dossier=dossiers.get(key); snapshot=snapshot_map.get(key)
        if not dossier or not snapshot:
            return None,'source_unavailable_or_withdrawn'
        decision=decisions.get(str(review.result.get('decision_id')))
        if not decision or decision.snapshot_id!=snapshot.pk or digest(decision.data)!=decision.content_hash:
            return None,'decision_reference_unresolved'
        try: CommercialDecisionPayload.model_validate(decision.data)
        except ValueError: return None,'invalid_decision_contract'
        available=max(event.ingested_at,review.reviewed_at,review.document.captured_at,snapshot.created_at,decision.created_at)
        if available>cutoff: return None,'validation_after_cutoff'
        return {'review':review,'dossier':dossier,'snapshot':snapshot,'decision':decision,'available_at':available},None

    rows=[]
    for proposal in proposals:
        source,reason=context(proposal)
        if reason: rejected[reason]+=1; continue
        prediction_at=source['available_at']
        if source['decision'].data['stage'] in ('WON','LOST'):
            rejected['already_terminal_at_prediction']+=1; continue
        features,evidence=extract_features(source['dossier'],prediction_at,times)
        horizon=prediction_at+timedelta(days=protocol.horizon_days)
        row={'proposal_id':str(proposal.pk),'account_group':digest([settings.ONBORA_CORE_INSTANCE_ID,proposal.enterprise_id]),
            'prediction_at':prediction_at.isoformat(),'horizon_at':horizon.isoformat(),'features':features,
            'feature_evidence_ids':evidence,'snapshot_id':str(source['snapshot'].pk),'label':None,
            'label_known_at':None,'outcome_event_id':None,'state':'censored_open'}
        linked=[]; invalid_link=False
        for outcome in outcomes[str(proposal.pk)]:
            proof,error=context(outcome)
            if (error or outcome.enterprise_id!=proposal.enterprise_id or
                    (outcome.data.get('service_id') is not None and proposal.data.get('service_id') is not None
                     and outcome.data['service_id']!=proposal.data['service_id'])):
                invalid_link=True; continue
            if proof['decision'].data['stage']!=outcome.event_type.upper():
                invalid_link=True; continue
            linked.append((outcome,proof))
        if invalid_link:
            row['state']='censored_unverified_outcome'
        elif any(event.occurred_at<=prediction_at for event,_ in linked):
            row['state']='censored_preexisting_outcome'
        elif len({event.event_type for event,_ in linked})>1:
            row['state']='censored_conflicting_outcomes'
        elif horizon>cutoff:
            row['state']='censored_immature'
        else:
            eligible=[(event,proof) for event,proof in linked if prediction_at<event.occurred_at<=horizon]
            if eligible:
                event,proof=min(eligible,key=lambda pair:(pair[0].occurred_at,str(pair[0].pk)))
                row.update(label=int(event.event_type=='won'),label_known_at=proof['available_at'].isoformat(),
                    outcome_event_id=str(event.pk),state='observed_terminal')
            elif linked:
                row['state']='censored_outcome_outside_horizon'
        rows.append(row)
    # Recheck access after loading the source graph; no account names enter the export.
    allowed={digest([settings.ONBORA_CORE_INSTANCE_ID,pk]) for pk in visible_enterprises(user).values_list('pk',flat=True)}
    rows=[r for r in rows if r['account_group'] in allowed]
    summary={'events_in_scope':len(events),'raw_proposal_events':sum(e.event_type=='proposal' for e in events),
        'known_proposals':len(proposals),'rows':len(rows),
        'compensated_proposals':sum(e.event_type=='proposal' and e.pk in compensated for e in known),
        'positive':sum(r['label']==1 for r in rows),'negative':sum(r['label']==0 for r in rows),
        'censored':sum(r['label'] is None for r in rows),'states':dict(Counter(r['state'] for r in rows)),
        'rejected':dict(rejected),'undated_events':sum(e.occurred_at is None or e.ingested_at is None for e in events)}
    return {'schema_version':'forecast.dataset.g10.v1','scope_id':settings.ONBORA_CORE_INSTANCE_ID,
        'protocol_hash':digest(protocol.model_dump()),'data_hash':digest(rows),'summary':summary,'rows':rows}
