"""Legacy Research captures remain captures, never reconstructed full documents."""
from .service import register_document, register_passage


def adapt_research(enterprise, principal, version, add, existing):
    result = enterprise.scraped_data or {}
    if not isinstance(result, dict) or not isinstance(result.get('identity'), dict):
        return
    sources = {s.get('id'): s for s in result.get('sources', []) if isinstance(s, dict)}
    evidence = {}
    for capture in result.get('evidence', []):
        if not isinstance(capture, dict) or not capture.get('excerpt'):
            continue
        source = sources.get(capture.get('source_id'))
        if not source:
            continue
        key = 'research-evidence:' + str(capture['id'])
        from .models import DossierDocument
        if DossierDocument.objects.filter(enterprise=enterprise, source_key=key, erased=True).exists():
            continue
        doc = register_document(enterprise.pk, principal, expected_version=version, source_key=key,
            content=capture['excerpt'], origin='legacy', access_status='legacy_excerpt')
        span = register_passage(doc.pk, principal, expected_version=version, start=0,
            end=len(doc.content), quote=doc.content)
        evidence[capture['id']] = str(span.pk)
    for fact in result.get('facts', []):
        if not isinstance(fact, dict) or not fact.get('id') or not fact.get('statement'):
            continue
        key = 'research-fact:' + str(fact['id'])
        if key in existing:
            continue
        add(key, 'observation', {'field': 'research_statement', 'value': fact['statement'],
            'unit': 'text', 'status': 'candidate',
            'evidence_ids': [evidence[eid] for eid in fact.get('evidence_ids', []) if eid in evidence],
            'legacy_review': {'field': fact.get('field'), 'support_status': fact.get('support_status'),
                             'identity_status': result['identity'].get('status'),
                             'contradictions': result.get('contradictions', [])}})
