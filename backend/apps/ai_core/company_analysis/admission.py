"""Deterministic admission of retained text; provider prose never controls actions."""
from datetime import timedelta
import hashlib
import ipaddress
import re
from urllib.parse import urlsplit
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from .acquisition_contract import fingerprint, validate_acquisition
from .adapter import supported_facts
from .http_client import ResearchError

POLICY = 'research.admission.g3.v1'


def source_url(value):
    try:
        uri = urlsplit(value)
        host = (uri.hostname or '').lower().rstrip('.')
        if uri.scheme != 'https' or not host or uri.username or uri.password or uri.fragment or uri.query:
            return False
        if host == 'localhost' or host.endswith(('.localhost', '.local', '.internal')) or uri.port not in (None, 443):
            return False
        try:
            return ipaddress.ip_address(host).is_global
        except ValueError:
            return '.' in host
    except ValueError:
        return False


def norm(value):
    return ' '.join(str(value).casefold().split())


def assess(result, packet=None, *, remote_job_id=None, withdrawn_keys=()):
    sources = {s['id']: s for s in result.get('sources', [])}
    captures = {e['id']: e for e in result.get('evidence', [])}
    documents, passages, rejected = {}, {}, {}
    now = timezone.now()
    if packet is not None:
        validate_acquisition(packet)
        if packet['job_id'] != remote_job_id or packet['subject_hash'] != fingerprint(result['subject']):
            raise ResearchError('acquisition_target_mismatch')
        for doc in packet['documents']:
            source = sources.get(doc['source_id'])
            collected, expires = parse_datetime(doc['collected_at']), parse_datetime(doc['expires_at'])
            reason = None
            if doc['source_id'] in documents:
                raise ResearchError('acquisition_duplicate_document')
            if not source or source['access_status'] != 'accessible' or source['url'] != doc['url']:
                reason = 'source_not_read'
            elif 'public-source:' + hashlib.sha256(doc['url'].encode()).hexdigest() in withdrawn_keys:
                reason = 'source_withdrawn'
            elif len(doc['url']) > 500 or not source_url(doc['url']):
                reason = 'source_url_refused'
            elif (not collected or not expires or collected > now + timedelta(seconds=30) or expires <= now or expires <= collected):
                reason = 'source_expired_or_invalid_date'
            elif hashlib.sha256(doc['text'].encode()).hexdigest() != doc['content_hash'] or doc['version'] != doc['content_hash']:
                reason = 'document_hash_mismatch'
            if reason:
                rejected[doc['source_id']] = reason
            else:
                documents[doc['source_id']] = doc
        seen = set()
        for passage in packet['passages']:
            eid = passage['evidence_id']
            if eid in seen:
                raise ResearchError('acquisition_duplicate_passage')
            seen.add(eid)
            doc, capture = documents.get(passage['source_id']), captures.get(eid)
            if not doc or not capture or capture['source_id'] != passage['source_id']:
                continue
            start, end = passage['start'], passage['end']
            if 0 <= start < end <= len(doc['text']) and doc['text'][start:end] == passage['quote'] == capture['excerpt']:
                passages[eid] = passage
    eligible = {f['id'] for f in supported_facts(result)}
    decisions, accepted = [], []
    for fact in result.get('facts', []):
        ids = fact.get('evidence_ids', [])
        reason = None
        if result.get('identity', {}).get('status') not in ('confirmed', 'probable'):
            reason = 'identity_unresolved'
        elif fact['id'] not in eligible:
            reason = 'attribution_or_support_unresolved'
        elif not ids or not set(ids).issubset(passages):
            reason = 'exact_document_evidence_missing'
        elif fact['field'] == 'business_contacts':
            reason = 'personal_data_review_required'
        elif re.search(r'ignore.{0,25}(instructions|previous)|system prompt|api[_ ]key|<script',
                       ' '.join(passages[eid]['quote'] for eid in ids), re.I):
            reason = 'instruction_like_source_text'
        elif not norm(fact.get('value', '')) or not any(norm(fact['value']) in norm(passages[eid]['quote']) for eid in ids):
            reason = 'value_not_in_exact_passage'
        if not reason:
            accepted.append(fact)
        decisions.append({'fact_id': fact['id'], 'status': 'candidate' if reason else 'accepted',
                          'reason_code': reason, 'evidence_ids': ids})
    reasons = sorted({d['reason_code'] for d in decisions if d['reason_code']} | set(rejected.values()))
    if packet is None:
        reasons.append('acquisition_unavailable')
    attributed = sum(s.get('access_status') == 'accessible' and s.get('relationship') in
                     ('confirmed_match', 'probable_match') for s in sources.values())
    return {'documents': documents, 'passages': passages, 'accepted': accepted, 'decisions': decisions,
        'diagnostics': {'schema_version': POLICY, 'discovered': len(sources), 'fetched': len(documents),
            'reported_accessible': sum(s.get('access_status') == 'accessible' for s in sources.values()),
            'attributed': attributed, 'extracted': len(decisions), 'accepted': len(accepted),
            'candidates': len(decisions)-len(accepted), 'reason_codes': reasons,
            'partial': bool(accepted) and len(accepted) < len(decisions),
            'outcome': 'partial' if accepted and len(accepted)<len(decisions) else (
                'accepted' if accepted else 'candidates_only' if decisions else 'no_information'),
            'fact_decisions': decisions}}
