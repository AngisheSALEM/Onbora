"""Offline drift and artifact revocation checks. No path enables serving."""
from .protocol import FEATURES
from ..dossier.validation import digest
from .readiness import protocol_readiness


def drift(reference,current):
    """Total variation on frozen bins, including missingness; no adaptive bins."""
    results={}
    for field in FEATURES:
        def distribution(rows):
            counts=[0]*6
            for row in rows:
                value=row['features'][field]
                slot=5 if value is None else min(4,int(value*5))
                counts[slot]+=1
            return [n/len(rows) for n in counts] if rows else None
        left,right=distribution(reference),distribution(current)
        results[field]=None if left is None or right is None else sum(abs(a-b) for a,b in zip(left,right))/2
    return results


def check_artifact(bundle,report,current_dataset,protocol):
    """Caller must rebuild authorized sources; a stored export is not that check."""
    reasons=[]
    if report.get('candidate_hash')!=digest(bundle): reasons.append('candidate_integrity_mismatch')
    if bundle.get('data_hash')!=current_dataset['data_hash']: reasons.append('source_population_changed')
    if current_dataset['data_hash']!=digest(current_dataset['rows']): reasons.append('dataset_integrity_mismatch')
    if bundle.get('scope_id')!=current_dataset['scope_id']: reasons.append('scope_mismatch')
    if bundle.get('protocol_hash')!=digest(protocol.model_dump()): reasons.append('protocol_changed')
    if not report.get('statistical_candidate_passed'): reasons.append('statistical_gate_not_passed')
    reasons.extend(protocol_readiness(protocol)['reasons'])
    return {'artifact_current':not reasons,'reasons':reasons,'serving_allowed':False,'conversion_probability':None}
