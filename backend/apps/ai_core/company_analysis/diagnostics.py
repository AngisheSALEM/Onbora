"""Stage counts and observable rejection reasons, not guessed root causes."""
from .adapter import supported_facts


def result_diagnostics(result):
    facts = result.get('facts', [])
    sources = result.get('sources', [])
    accepted = supported_facts(result)
    reasons = []
    identity = result.get('identity', {}).get('status')
    if identity == 'ambiguous':
        reasons.append('identity_ambiguous')
    elif identity not in ('confirmed', 'probable'):
        reasons.append('identity_unresolved')
    if sources and not any(source.get('access_status') == 'accessible' for source in sources):
        reasons.append('source_unreadable')
    if result.get('contradictions'):
        reasons.append('contradiction')
    if facts and not accepted:
        reasons.append('evidence_missing_or_invalid')
    if not facts and not reasons:
        reasons.append('no_relevant_signal')
    return {'schema_version': 'research-admission.p0.v1', 'identity_status': identity or 'unknown',
            'discovered': len(sources), 'fetched': sum(s.get('access_status') == 'accessible' for s in sources),
            'extracted': len(facts), 'accepted': len(accepted), 'reason_codes': reasons,
            'partial': bool(accepted) and len(accepted) < len(facts)}
