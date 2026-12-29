"""Atomic commands and authorized reads for the common account dossier."""
from contextlib import contextmanager
from datetime import timedelta
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, OperationalError, transaction
from django.db.models import F
from django.utils import timezone
from rest_framework.exceptions import APIException, NotFound
from ..access import require_visible_enterprise
from .models import (DossierHead, DossierDocument, DossierPassage, DossierRecord,
                     DossierSnapshot, DossierDecision, DossierOfferVersion)
from .validation import digest, require, validate_record, validate_decision, passages_for
from .contracts import SnapshotPayload


class DossierConflict(APIException):
    status_code = 409
    default_detail = 'Le dossier a changé. Relisez sa version avant de réessayer.'


class DossierUnavailable(APIException):
    status_code = 410
    default_detail = 'Cette version a expiré ou a été retirée. Actualisez le dossier.'


@contextmanager
def mutation(enterprise_id, principal, expected_version):
    require(bool(settings.ONBORA_CORE_INSTANCE_ID), 'instance_scope_not_configured')
    require_visible_enterprise(principal, enterprise_id)
    require(getattr(principal, 'is_active', False), 'inactive_principal')
    try:
        with transaction.atomic():
            head, _ = DossierHead.objects.get_or_create(enterprise_id=enterprise_id)
            head = DossierHead.objects.select_for_update().get(pk=enterprise_id)
            if head.version != expected_version:
                raise DossierConflict()
            changed = DossierHead.objects.filter(pk=enterprise_id, version=expected_version,
                generation=head.generation).update(generation=F('generation') + 1)
            if not changed:
                raise DossierConflict()
            head.generation += 1
            # Recheck after acquiring the write lock; no provider work is done here.
            require_visible_enterprise(principal, enterprise_id)
            yield head
    except IntegrityError:
        raise DossierConflict() from None
    except OperationalError as exc:
        if 'locked' in str(exc).lower() or 'deadlock' in str(exc).lower():
            raise DossierConflict() from None
        raise


def register_document(enterprise_id, principal, *, expected_version, source_key, content,
                      origin, access_status, uri='', source_group='unestablished',
                      published_at=None, expires_at=None, captured_at=None):
    with mutation(enterprise_id, principal, expected_version):
        from .withdrawals import withdrawals
        require((enterprise_id, source_key) not in withdrawals(), 'source_erased_no_reimport')
        prior = DossierDocument.objects.filter(enterprise_id=enterprise_id, source_key=source_key).order_by('-version').first()
        require(not prior or not prior.erased, 'source_erased_no_reimport')
        signature = digest(content)
        if prior and (prior.content_hash, prior.origin, prior.access_status, prior.uri, prior.source_group) == (
                signature, origin, access_status, uri, source_group) and prior.expires_at > timezone.now() and (
                    captured_at is None or captured_at == prior.captured_at):
            return prior
        now = captured_at or timezone.now()
        # A technical maximum, not a legal retention determination.
        from .policies import MAX_SOURCE_RETENTION_DAYS
        limit=now+timedelta(days=MAX_SOURCE_RETENTION_DAYS)
        expires_at = min(expires_at or limit, limit)
        return DossierDocument.objects.create(enterprise_id=enterprise_id, source_key=source_key,
            version=prior.version + 1 if prior else 1, content=content, content_hash=signature,
            origin=origin, access_status=access_status, uri=uri, source_group=source_group,
            captured_at=now, published_at=published_at, expires_at=expires_at)


def register_passage(document_id, principal, *, expected_version, start, end, quote, page=None):
    doc = DossierDocument.objects.get(pk=document_id)
    with mutation(doc.enterprise_id, principal, expected_version):
        require(doc.expires_at > timezone.now(), 'document_expired')
        passage, _ = DossierPassage.objects.get_or_create(document=doc, start=start, end=end,
                                                         quote=quote, page=page)
        return passage


def append_record(enterprise_id, principal, *, expected_version, key, kind, data,
                  expected_revision=0, source_kind='human', legacy_ref='', valid_from=None, valid_until=None):
    with mutation(enterprise_id, principal, expected_version):
        prior = DossierRecord.objects.filter(enterprise_id=enterprise_id, key=key).order_by('-revision').first()
        if (prior.revision if prior else 0) != expected_revision:
            raise DossierConflict()
        return DossierRecord.objects.create(enterprise_id=enterprise_id, key=key,
            revision=expected_revision + 1, kind=kind, data=data, source_kind=source_kind,
            actor=principal if source_kind == 'human' else None, legacy_ref=legacy_ref,
            valid_from=valid_from or timezone.now(), valid_until=valid_until)


def _records(enterprise_id):
    latest = {}
    now = timezone.now()
    for record in DossierRecord.objects.filter(enterprise_id=enterprise_id).order_by('key', '-revision'):
        if record.valid_from <= now:
            latest.setdefault(record.key, record)
    return [r for r in latest.values() if r.valid_from <= now and (r.valid_until is None or r.valid_until > now)]


def _conflicts(records):
    fields, conflicts = {}, []
    for record in records:
        if record.kind != 'observation' or record.data['status'] == 'unknown':
            continue
        key = (record.data['field'], record.data.get('unit'))
        for other in fields.get(key, []):
            # Disjoint effective periods are history, not a contradiction.
            overlaps = (record.valid_until is None or other.valid_from < record.valid_until) and (
                other.valid_until is None or record.valid_from < other.valid_until)
            if overlaps and record.data['value'] != other.data['value']:
                conflicts.append({'field': key[0], 'record_ids': [str(other.pk), str(record.pk)]})
        fields.setdefault(key, []).append(record)
    return conflicts


def _evidence_map(records):
    ids = {eid for r in records for eid in r.data.get('evidence_ids', [])}
    return {str(p.pk): p for p in DossierPassage.objects.filter(pk__in=ids).select_related('document')}


def _offer_map(records):
    ids = {r.data['offer_version_id'] for r in records if r.kind == 'installed_service' and r.data.get('offer_version_id')}
    return {str(pk): service for pk, service in DossierOfferVersion.objects.filter(pk__in=ids).values_list('pk', 'service_id')}


def publish_dossier(enterprise_id, principal, *, expected_version):
    from sales.models import Enterprise
    with mutation(enterprise_id, principal, expected_version) as head:
        enterprise = Enterprise.objects.get(pk=enterprise_id)
        records = _records(enterprise_id)
        evidence_map = _evidence_map(records)
        offer_map = _offer_map(records)
        available, gaps = [], []
        for record in records:
            linked = [evidence_map.get(eid) for eid in record.data.get('evidence_ids', [])]
            if any(p and (p.document.erased or p.document.expires_at <= timezone.now()) for p in linked):
                gaps.append({'record_id': str(record.pk), 'reason': 'source_unavailable'})
                continue
            validate_record(record, evidence_map, offer_map)
            available.append(record)
        records = available
        data = {'schema_version': 'dossier.v2.1', 'scope_id': settings.ONBORA_CORE_INSTANCE_ID, 'identity': {
            'id': str(head.canonical_id), 'enterprise_id': enterprise_id,
            'name': enterprise.name, 'crm_id': enterprise.crm_id or None,
            'resolution_status': 'local_identifier'},
            'records': [{'id': str(r.pk), 'key': r.key, 'revision': r.revision, 'kind': r.kind,
                         'data': r.data, 'source_kind': r.source_kind, 'legacy_ref': r.legacy_ref,
                         'valid_from': r.valid_from.isoformat(),
                         'valid_until': r.valid_until.isoformat() if r.valid_until else None} for r in records],
            'contradictions': _conflicts(records), 'gaps': gaps, 'conversion_probability': None}
        signature = digest(data)
        SnapshotPayload.model_validate(data)
        previous = DossierSnapshot.objects.filter(enterprise_id=enterprise_id, version=head.version).first()
        if previous and not previous.redacted and previous.content_hash == signature:
            return previous
        snapshot = DossierSnapshot.objects.create(enterprise_id=enterprise_id, version=head.version + 1,
            generation=head.generation, data=data, content_hash=signature)
        DossierHead.objects.filter(pk=enterprise_id).update(version=snapshot.version)
        return snapshot


def _read_snapshot(snapshot, *, record_map=None, evidence_map=None, offer_map=None, withdrawn=None, review_map=None):
    if snapshot.redacted:
        raise DossierUnavailable()
    require(digest(snapshot.data) == snapshot.content_hash, 'snapshot_hash_mismatch')
    require(snapshot.data.get('scope_id') == settings.ONBORA_CORE_INSTANCE_ID, 'snapshot_scope_mismatch')
    SnapshotPayload.model_validate(snapshot.data)
    require(snapshot.data['identity']['enterprise_id'] == snapshot.enterprise_id, 'cross_account_identity')
    ids = [r['id'] for r in snapshot.data['records']]
    records = ({str(r.pk): r for r in DossierRecord.objects.filter(pk__in=ids)} if record_map is None
               else {rid: record_map[rid] for rid in ids if rid in record_map})
    if len(records) != len(snapshot.data['records']):
        raise DossierUnavailable()
    evidence_map = _evidence_map(records.values()) if evidence_map is None else evidence_map
    required_evidence = {eid for r in records.values() for eid in r.data.get('evidence_ids', [])}
    evidence_map = {eid: p for eid, p in evidence_map.items() if eid in required_evidence}
    from .withdrawals import withdrawals
    withdrawn = withdrawals() if withdrawn is None else withdrawn
    if any((snapshot.enterprise_id, p.document.source_key) in withdrawn for p in evidence_map.values()):
        raise DossierUnavailable()
    review_ids={r.legacy_ref.split(':')[1] for r in records.values()
                if r.legacy_ref.startswith('review:') and r.data.get('evidence_ids')}
    if review_ids:
        from ..models import FieldReview
        reviews=(list(FieldReview.objects.filter(pk__in=review_ids,enterprise_id=snapshot.enterprise_id).select_related('document'))
                 if review_map is None else [review_map[rid] for rid in review_ids
                     if rid in review_map and review_map[rid].enterprise_id == snapshot.enterprise_id])
        if len(reviews)!=len(review_ids) or any(r.document.erased or r.document.expires_at<=timezone.now()
                or (snapshot.enterprise_id,r.document.source_key) in withdrawn for r in reviews):
            raise DossierUnavailable()
    offer_map = _offer_map(records.values()) if offer_map is None else offer_map
    for entry in snapshot.data['records']:
        record = records[entry['id']]
        require(record.enterprise_id == snapshot.enterprise_id and record.data == entry['data'], 'snapshot_record_mismatch')
        if record.valid_until and record.valid_until <= timezone.now():
            raise DossierUnavailable()
        try:
            validate_record(record, evidence_map, offer_map)
        except ValidationError:
            raise DossierUnavailable() from None
    evidence_ids = {eid for r in records.values() for eid in r.data.get('evidence_ids', [])}
    passages = passages_for(snapshot.enterprise_id, list(evidence_ids), evidence_map)
    return {'id': str(snapshot.pk), 'version': snapshot.version, 'content_hash': snapshot.content_hash,
            'published_at': snapshot.created_at.isoformat(), **snapshot.data,
            'evidence': [{'id': str(p.pk), 'document_id': str(p.document_id),
                'document_version': p.document.version, 'document_hash': p.document.content_hash,
                'quote': p.quote, 'start': p.start, 'end': p.end, 'offset_unit': 'unicode_codepoints',
                'page': p.page, 'source_group': p.document.source_group,
                'access_status': p.document.access_status, 'origin': p.document.origin,
                'uri': p.document.uri, 'captured_at': p.document.captured_at.isoformat(),
                'expires_at': p.document.expires_at.isoformat()} for p in sorted(passages, key=lambda p: str(p.pk))]}


def get_dossier(enterprise_id, version=None, principal=None):
    require_visible_enterprise(principal, enterprise_id)
    query = DossierSnapshot.objects.filter(enterprise_id=enterprise_id)
    if version is not None:
        query = query.filter(version=version)
    snapshot = query.order_by('-version').first()
    if not snapshot:
        raise NotFound('Dossier introuvable.')
    data = _read_snapshot(snapshot)
    require_visible_enterprise(principal, enterprise_id)
    return data


def create_decision(enterprise_id, principal, *, expected_version, need_id, offer_version_id,
                    policy_version, action='review_required', counter_evidence_ids=None):
    with mutation(enterprise_id, principal, expected_version):
        snapshot = DossierSnapshot.objects.get(enterprise_id=enterprise_id, version=expected_version)
        _read_snapshot(snapshot)
        return DossierDecision.objects.create(enterprise_id=enterprise_id, snapshot=snapshot,
            need_id=need_id, offer_version_id=offer_version_id, policy_version=policy_version,
            data={'action': action, 'counter_evidence_ids': counter_evidence_ids or [], 'conversion_probability': None})


def get_decision(decision_id, principal):
    decision = DossierDecision.objects.select_related('snapshot', 'need').filter(pk=decision_id).first()
    if not decision:
        raise NotFound('Décision introuvable.')
    require_visible_enterprise(principal, decision.enterprise_id)
    _read_snapshot(decision.snapshot)
    validate_decision(decision)
    require_visible_enterprise(principal, decision.enterprise_id)
    return {'id': str(decision.pk), 'enterprise_id': decision.enterprise_id,
            'dossier_version': decision.snapshot.version, 'need_id': str(decision.need_id),
            'offer_version_id': str(decision.offer_version_id), 'service_id': decision.offer_version.service_id,
            'policy_version': decision.policy_version, 'external_action_authorized': False,
            'is_current': DossierHead.objects.get(pk=decision.enterprise_id).version == decision.snapshot.version,
            **decision.data}


def compare_legacy_dossier(enterprise_id, principal):
    from sales.models import Enterprise
    dossier = get_dossier(enterprise_id, principal=principal)
    enterprise = Enterprise.objects.get(pk=enterprise_id)
    fields = {'crm:' + field: getattr(enterprise, field) for field in
              ('sector', 'city', 'employee_count', 'site_count', 'annual_revenue', 'telecom_budget_monthly')}
    rows = []
    for record in dossier['records']:
        if record['key'] in fields and record['kind'] == 'observation':
            old = fields[record['key']]
            old = float(old) if record['key'] in ('crm:annual_revenue', 'crm:telecom_budget_monthly') and old is not None else old
            rows.append({'key': record['key'], 'legacy_value': old, 'dossier_value': record['data']['value'],
                         'different': old != record['data']['value'], 'source_kind': record['source_kind']})
    return {'enterprise_id': enterprise_id, 'dossier_version': dossier['version'], 'comparison': rows,
            'legacy_modified': False, 'user_switch_enabled': False}


def register_offer(service, version, data):
    """Trusted catalogue administration only; never infer aliases from names."""
    with transaction.atomic():
        offer, created = DossierOfferVersion.objects.get_or_create(service=service, version=version,
            defaults={'data': data, 'content_hash': digest(data)})
        require(created or offer.content_hash == digest(data), 'immutable_offer_version')
        return offer
