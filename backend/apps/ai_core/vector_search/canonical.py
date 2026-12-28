"""Versioned parallel index with authorization and expiry checked on every read."""
from django.db import transaction
from rest_framework.exceptions import ValidationError
from ..access import require_visible_enterprise
from ..dossier.service import get_dossier
from ..models import RetrievalIndexRevision
from .bm25 import rank

SPLITTER = 'exact-span.v1'


def build_index(enterprise_id, principal):
    dossier = get_dossier(enterprise_id, principal=principal)
    statuses = {}
    for record in dossier['records']:
        for eid in record['data'].get('evidence_ids', []):
            statuses.setdefault(eid, set()).add(record['data'].get('status', 'declared'))
    chunks = []
    for evidence in dossier['evidence']:
        chunks.append({'id': evidence['id'], 'text': evidence['quote'],
            'document_id': evidence['document_id'], 'document_version': evidence['document_version'],
            'document_hash': evidence['document_hash'], 'start': evidence['start'], 'end': evidence['end'],
            'offset_unit': evidence['offset_unit'], 'splitter_version': SPLITTER,
            'access_status': evidence['access_status'], 'origin': evidence['origin'],
            'expires_at': evidence['expires_at'],
            'statuses': sorted(statuses.get(evidence['id'], [])), 'source_group': evidence['source_group']})
    with transaction.atomic():
        require_visible_enterprise(principal, enterprise_id)
        index, _ = RetrievalIndexRevision.objects.update_or_create(enterprise_id=enterprise_id,
            dossier_version=dossier['version'], defaults={'fingerprint': dossier['content_hash'], 'chunks': chunks})
    return index


def search_account(enterprise_id, query, principal, *, budget=8000):
    if not isinstance(query, str) or not 1 <= len(query) <= 2000 or not 256 <= budget <= 32000:
        raise ValidationError('Requête ou budget de contexte invalide.')
    dossier = get_dossier(enterprise_id, principal=principal)
    index = RetrievalIndexRevision.objects.filter(enterprise_id=enterprise_id, dossier_version=dossier['version']).first()
    if index is None:
        index = build_index(enterprise_id, principal)
    if index.fingerprint != dossier['content_hash']:
        raise ValidationError('Index à reconstruire.')
    # A withdrawn or expired passage can never survive through a cached index.
    live = {e['id']: e for e in dossier['evidence']}
    for chunk in index.chunks:
        evidence = live.get(chunk['id'])
        if not evidence or any(chunk[key] != evidence[key] for key in (
                'document_id', 'document_version', 'document_hash', 'start', 'end')):
            raise ValidationError('Référence d’index incohérente ; reconstruisez cette version.')
    eligible = [c for c in index.chunks if c['id'] in live and c['text'] == live[c['id']]['quote']]
    ranked = rank(query, eligible)
    hits = {chunk['id'] for chunk in ranked}
    relevant_records = {record['id'] for record in dossier['records']
                        if hits.intersection(record['data'].get('evidence_ids', []))}
    counter_ids = {eid for record in dossier['records'] if record['id'] in {
        rid for conflict in dossier['contradictions'] if relevant_records.intersection(conflict['record_ids'])
        for rid in conflict['record_ids']}
        for eid in record['data'].get('evidence_ids', [])}
    selected, used = [], 0
    ordered = [r for r in ranked if r['id'] in counter_ids] + [r for r in ranked if r['id'] not in counter_ids]
    # Include opposing passages even when they share no query term.
    included = {r['id'] for r in ordered}
    ordered = [{**c, 'score': 0.0} for c in eligible if c['id'] in counter_ids and c['id'] not in included] + ordered
    for chunk in ordered:
        if used + len(chunk['text']) <= budget:
            selected.append(chunk)
            used += len(chunk['text'])
    latest = get_dossier(enterprise_id, principal=principal)
    if latest['content_hash'] != dossier['content_hash']:
        raise ValidationError('Le dossier a changé ; relancez la recherche.')
    return {'algorithm': index.algorithm, 'dossier_version': dossier['version'], 'matches': selected,
            'context_characters': used, 'truncated': len(selected) < len(ordered),
            'counter_evidence_complete': counter_ids.issubset({c['id'] for c in selected})}


def search_catalog(query, *, limit=10):
    from ..dossier.models import DossierOfferVersion
    chunks = [{'id': str(offer.pk), 'service_id': offer.service_id, 'offer_version': offer.version,
               'text': str(offer.data), 'content_hash': offer.content_hash}
              for offer in DossierOfferVersion.objects.all()]
    return rank(query, chunks)[:max(1, min(50, limit))]


def search_internal(query, principal, *, limit=10):
    from ..models import AIVectorDocument
    from ..access import document_filter_for
    allowed = document_filter_for(principal)
    chunks = []
    for row in AIVectorDocument.objects.all().iterator(chunk_size=100):
        doc = row.document
        if doc.get('doc_type') not in ('visit_report', 'precall_briefing') or not allowed(doc):
            continue
        chunks.append({'id': row.doc_id, 'text': doc.get('content_to_vectorize', ''),
                       'kind': doc['doc_type'], 'metadata': doc.get('metadata', {})})
    ranked = rank(query, chunks)[:max(1, min(50, limit))]
    # Re-resolve permissions after ranking; no shared response cache.
    current = document_filter_for(principal)
    return [row for row in ranked if current({'doc_type': row['kind'], 'metadata': row['metadata']})]
