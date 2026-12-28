"""Materialize admitted public observations, preserving human revisions."""
from django.utils.dateparse import parse_datetime
from ..dossier.models import DossierHead, DossierRecord
from ..dossier.service import register_document, register_passage, append_record, publish_dossier, DossierConflict
from ..dossier.withdrawals import withdrawals
from ..dossier.validation import digest
from .admission import POLICY


def project(job, assessment):
    head = DossierHead.objects.filter(pk=job.enterprise_id).first()
    version = head.version if head else 0
    if job.dossier_version is not None and version != job.dossier_version:
        raise DossierConflict()
    records = {}
    for record in DossierRecord.objects.filter(enterprise_id=job.enterprise_id).order_by('key', '-revision'):
        records.setdefault(record.key, record)
    withdrawn = withdrawals()
    spans = {}
    for eid, passage in assessment['passages'].items():
        doc = assessment['documents'][passage['source_id']]
        key = 'public-source:' + digest(doc['url'])
        if (job.enterprise_id, key) in withdrawn:
            continue
        stored = register_document(job.enterprise_id, job.owner, expected_version=version, source_key=key,
            content=doc['text'], uri=doc['url'], origin='public', access_status='read',
            expires_at=parse_datetime(doc['expires_at']), captured_at=parse_datetime(doc['collected_at']))
        span = register_passage(stored.pk, job.owner, expected_version=version,
            start=passage['start'], end=passage['end'], quote=passage['quote'])
        spans[eid] = str(span.pk)
    accepted_ids = {f['id'] for f in assessment['accepted']}
    facts = {f['id']: f for f in job.response_data.get('result', {}).get('facts', [])}
    for decision in assessment['decisions']:
        fact = facts[decision['fact_id']]
        key = 'public-fact:' + digest({'field': fact['field'], 'value': fact['value']})
        previous = records.get(key)
        if previous and previous.source_kind == 'human':
            continue
        ids = [spans[eid] for eid in decision['evidence_ids'] if eid in spans]
        accepted = fact['id'] in accepted_ids and len(ids) == len(decision['evidence_ids'])
        data = {'field': fact['field'], 'value': fact['value'], 'unit': 'text',
                'status': 'supported' if accepted else 'candidate', 'evidence_ids': ids,
                'legacy_review': {'policy_version': POLICY, 'identity_status': job.response_data['result']['identity']['status'],
                                 'remote_fact_id': fact['id'], 'reason_code': decision['reason_code']}}
        if previous and previous.data == data:
            continue
        append_record(job.enterprise_id, job.owner, expected_version=version, key=key, kind='observation',
            data=data, source_kind='research', expected_revision=previous.revision if previous else 0,
            legacy_ref='research:' + str(job.pk))
    return publish_dossier(job.enterprise_id, job.owner, expected_version=version)
