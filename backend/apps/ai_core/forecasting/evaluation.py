"""Purged, account-disjoint evaluation; held-out data never selects a model."""
from collections import Counter
from .protocol import FEATURES,instant
from .models import prior,fit_logistic,predict,fit_calibrator,calibrate
from .statistics import metrics,paired_bootstrap
from .monitoring import drift
from .readiness import protocol_readiness


def temporal_split(rows,protocol):
    partitions={key:[] for key,_,_ in protocol.windows()}; excluded=Counter(); ownership={}; seen=set()
    for row in sorted(rows,key=lambda r:(instant(r['prediction_at']),r['proposal_id'])):
        at=instant(row['prediction_at'])
        window=next(((key,end) for key,start,end in protocol.windows() if start<=at<end),None)
        if window is None:
            excluded['outside_protocol_windows']+=1; continue
        key,end=window; owner=ownership.setdefault(row['account_group'],key)
        if owner!=key:
            excluded['account_overlap_purged']+=1; continue
        if row['account_group'] in seen:
            excluded['repeat_account_proposal_purged']+=1; continue
        seen.add(row['account_group'])
        if instant(row['horizon_at'])>end:
            excluded['horizon_crosses_boundary']+=1; continue
        if row['label'] is None:
            excluded['censored_not_negative']+=1; continue
        if not row['label_known_at'] or instant(row['label_known_at'])>end:
            excluded['label_not_known_at_partition_end']+=1; continue
        partitions[key].append(row)
    return partitions,dict(excluded)


def evaluate(dataset,protocol,*,fit=False):
    from ..dossier.validation import digest
    if dataset['protocol_hash']!=digest(protocol.model_dump()) or dataset['data_hash']!=digest(dataset['rows']):
        raise ValueError('dataset_or_protocol_fingerprint_mismatch')
    if getattr(protocol,'data_source',None)=='prospective_attestations':
        if (dataset.get('schema_version')!='forecast.longitudinal.dataset.g10.v1'
                or dataset.get('collection_policy_hash')!=protocol.collection_policy_hash):
            raise ValueError('longitudinal_dataset_required')
    partitions,purged=temporal_split(dataset['rows'],protocol)
    summary={key:{'rows':len(rows),'positive':sum(r['label']==1 for r in rows),
        'negative':sum(r['label']==0 for r in rows),'groups':len({r['account_group'] for r in rows})}
        for key,rows in partitions.items()}
    report={'schema_version':'forecast.evaluation.g10.v1','protocol_hash':dataset['protocol_hash'],
        'data_hash':dataset['data_hash'],'dataset':dataset['summary'],'partitions':summary,'purged':purged,
        'status':'insufficient_data','reasons':[],'statistical_candidate_passed':False,
        'production_gate_passed':False,'conversion_probability':None,'serving_allowed':False,
        'requires_distinct_business_statistical_validation':True,'metrics':None,'candidate_hash':None,
        'protocol_readiness':protocol_readiness(protocol)}
    report['reasons'].extend(report['protocol_readiness']['reasons'])
    if dataset['summary'].get('rejected'): report['reasons'].append('source_selection_requires_separate_review')
    for key,rows in partitions.items():
        if {r['label'] for r in rows}!={0,1}: report['reasons'].append(key+'_both_classes_missing')
    if not fit: report['reasons'].append('audit_only_fit_not_requested')
    if report['reasons']: return report,None
    train,validation,calibration,test=(partitions[key] for key in ('train','validation','calibration','test'))
    if all(len({row['features'][field] for row in train})<=1 for field in FEATURES):
        report['reasons'].append('no_feature_variation'); return report,None
    models=[]
    for strength in (.01,.1,1.0):
        model=fit_logistic(train,strength)
        score=metrics([r['label'] for r in validation],predict(model,validation))['brier']
        models.append((score,strength,model))
    _,_,winner=min(models,key=lambda row:(row[0],row[1]))
    adjustment=fit_calibrator(predict(winner,calibration),[r['label'] for r in calibration])
    frequency=[prior(train)]*len(test); uncalibrated=predict(winner,test); probabilities=calibrate(adjustment,uncalibrated)
    labels=[r['label'] for r in test]
    baseline=metrics(labels,frequency); raw=metrics(labels,uncalibrated); candidate=metrics(labels,probabilities)
    uncertainty=paired_bootstrap(test,frequency,probabilities,repetitions=protocol.bootstrap_repetitions,seed=protocol.seed)
    reasons=[]
    distribution_shift=drift(train,test)
    if any(value is None or value>protocol.max_feature_drift for value in distribution_shift.values()):
        reasons.append('feature_drift_exceeded')
    if uncertainty['valid_fraction']<protocol.minimum_bootstrap_class_coverage: reasons.append('unstable_class_support')
    if not uncertainty['brier_delta_interval_95'] or uncertainty['brier_delta_interval_95'][1]>=0:
        reasons.append('brier_gain_not_established')
    if not uncertainty['log_loss_delta_interval_95'] or uncertainty['log_loss_delta_interval_95'][1]>0:
        reasons.append('log_loss_gain_not_established')
    if not uncertainty['pr_auc_delta_interval_95'] or uncertainty['pr_auc_delta_interval_95'][0]<=0:
        reasons.append('pr_auc_gain_not_established')
    if candidate['ece']>protocol.max_ece: reasons.append('calibration_error_exceeded')
    if any(row['observed_interval_95'][1]-row['observed_interval_95'][0]>protocol.max_calibration_interval_width for row in candidate['calibration']):
        reasons.append('calibration_uncertainty_too_wide')
    segments={}
    for segment in ('low_coverage','high_coverage'):
        indexes=[i for i,r in enumerate(test) if ('high_coverage' if sum(v is not None for v in r['features'].values())/len(FEATURES)>=.5 else 'low_coverage')==segment]
        if not indexes: continue
        check=metrics([labels[i] for i in indexes],[probabilities[i] for i in indexes]); segments[segment]=check
        if not check['positive'] or not check['negative'] or check['ece']>protocol.max_ece:
            reasons.append('segment_stability_unestablished')
    if dataset['summary']['censored']: reasons.append('censoring_requires_separate_review')
    if dataset['summary'].get('rejected'): reasons.append('source_selection_requires_separate_review')
    bundle={'schema_version':'forecast.candidate.g10.v1','scope_id':dataset['scope_id'],'protocol_hash':dataset['protocol_hash'],
        'data_hash':dataset['data_hash'],'feature_names':list(FEATURES),'model':winner,'calibration':adjustment,'serving_allowed':False}
    report.update(status='candidate_evaluated',reasons=sorted(set(reasons)),statistical_candidate_passed=not reasons,
        metrics={'frequency_baseline':baseline,'logistic_uncalibrated':raw,'logistic_calibrated':candidate,
            'paired_account_bootstrap':uncertainty,'segments':segments,'feature_drift':distribution_shift},candidate_hash=digest(bundle))
    return report,bundle
