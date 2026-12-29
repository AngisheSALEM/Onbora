"""Only supported, available-at-prediction facts can enter the fixed numeric vector."""
from ..common.assertion_guard import inspect_dossier
from .protocol import FEATURES,instant


def extract_features(dossier,prediction_at,record_times):
    evidence={e['id']:e for e in dossier['evidence']}
    invalid={row['record_id'] for row in inspect_dossier(dossier)['invalid']}
    conflicts={row['field'] for row in dossier['contradictions']}
    values={field:None for field in FEATURES}
    refs=[]
    needs=[]
    for row in dossier['records']:
        data=row['data']
        ids=data.get('evidence_ids',[])
        when=record_times.get(row['id'])
        available=(row['id'] not in invalid and when is not None and when<=prediction_at
            and instant(row['valid_from'])<=prediction_at and ids
            and (not row.get('valid_until') or prediction_at<instant(row['valid_until']))
            and all(eid in evidence and instant(evidence[eid]['captured_at'])<=prediction_at for eid in ids))
        if not available: continue
        if row['kind']=='need' and data['status']=='confirmed':
            needs.append(row)
        if (row['kind']=='observation' and data['field'] in FEATURES[:-1] and data['field'] not in conflicts
                and data['status']=='supported' and type(data['value']) is bool):
            values[data['field']]=float(data['value']); refs.extend(ids)
    if needs:
        values['confirmed_need_coverage']=min(5,len(needs))/5
        refs.extend(eid for row in needs for eid in row['data']['evidence_ids'])
    return values,sorted(set(refs))


def vector(values):
    if set(values)!=set(FEATURES):
        raise ValueError('unexpected_feature_fields')
    result=[]
    for field in FEATURES:
        value=values[field]
        if value is not None and (type(value) not in (int,float) or not 0<=value<=1):
            raise ValueError('invalid_feature_value')
        result.extend((float(value) if value is not None else 0.0,float(value is None)))
    return result
