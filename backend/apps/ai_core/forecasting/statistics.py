"""Proper scoring rules and tie-aware average precision; no external dependency."""
from math import ceil,floor,isfinite,log,sqrt
from random import Random


def wilson(successes,total):
    if not total: return None
    z=1.95996398454; p=successes/total; den=1+z*z/total
    center=(p+z*z/(2*total))/den
    margin=z*sqrt(p*(1-p)/total+z*z/(4*total*total))/den
    return [max(0,center-margin),min(1,center+margin)]


def metrics(labels,probabilities):
    if len(labels)!=len(probabilities): raise ValueError('prediction_length_mismatch')
    if any(type(y) is not int or y not in (0,1) for y in labels): raise ValueError('invalid_binary_label')
    if any(type(p) not in (float,int) or not isfinite(p) or not 0<=p<=1 for p in probabilities):
        raise ValueError('invalid_probability')
    n=len(labels)
    if not n:
        return {'n':0,'positive':0,'negative':0,'brier':None,'log_loss':None,
            'pr_auc_average_precision':None,'ece':None,'calibration':[]}
    brier=sum((p-y)**2 for y,p in zip(labels,probabilities))/n
    clipped=[min(1-1e-12,max(1e-12,p)) for p in probabilities]
    loss=-sum(y*log(p)+(1-y)*log(1-p) for y,p in zip(labels,clipped))/n
    ordered=sorted(zip(probabilities,labels),reverse=True)
    positives=sum(labels); true_positive=0; selected=0; ap=0.0; index=0
    while index<n:
        score=ordered[index][0]; hits=0; size=0
        while index<n and ordered[index][0]==score:
            hits+=ordered[index][1]; size+=1; index+=1
        true_positive+=hits; selected+=size
        if positives: ap+=(hits/positives)*(true_positive/selected)
    bins=[]; ece=0.0
    for slot in range(10):
        rows=[(y,p) for y,p in zip(labels,probabilities) if min(9,int(p*10))==slot]
        if not rows: continue
        observed=sum(y for y,_ in rows)/len(rows); predicted=sum(p for _,p in rows)/len(rows)
        ece+=len(rows)/n*abs(observed-predicted)
        bins.append({'bin':slot,'n':len(rows),'predicted_mean':predicted,'observed_rate':observed,
            'observed_interval_95':wilson(sum(y for y,_ in rows),len(rows))})
    return {'n':n,'positive':positives,'negative':n-positives,'brier':brier,'log_loss':loss,
        'pr_auc_average_precision':ap if positives and positives<n else None,'ece':ece,'calibration':bins}


def quantile(values,q):
    if not values: return None
    ordered=sorted(values); position=(len(ordered)-1)*q
    low,high=floor(position),ceil(position)
    return ordered[low]+(ordered[high]-ordered[low])*(position-low)


def paired_bootstrap(rows,baseline,candidate,*,repetitions=1000,seed=1729):
    if len(rows)!=len(baseline) or len(rows)!=len(candidate): raise ValueError('bootstrap_length_mismatch')
    groups={}
    for index,row in enumerate(rows): groups.setdefault(row['account_group'],[]).append(index)
    if len(groups)<2:
        return {'groups':len(groups),'valid_fraction':0.0,'brier_delta_interval_95':None,
            'log_loss_delta_interval_95':None,'pr_auc_delta_interval_95':None}
    random=Random(seed); keys=sorted(groups); deltas={key:[] for key in ('brier','log_loss','pr_auc_average_precision')}
    valid=0
    for _ in range(repetitions):
        indexes=[index for _ in keys for index in groups[random.choice(keys)]]
        labels=[rows[index]['label'] for index in indexes]
        if set(labels)!={0,1}: continue
        left=metrics(labels,[baseline[index] for index in indexes]); right=metrics(labels,[candidate[index] for index in indexes])
        valid+=1
        for key in deltas: deltas[key].append(right[key]-left[key])
    def interval(key): return [quantile(deltas[key],.025),quantile(deltas[key],.975)] if deltas[key] else None
    return {'groups':len(groups),'valid_fraction':valid/repetitions,'brier_delta_interval_95':interval('brier'),
        'log_loss_delta_interval_95':interval('log_loss'),'pr_auc_delta_interval_95':interval('pr_auc_average_precision')}
