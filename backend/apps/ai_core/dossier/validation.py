import hashlib
import json
from django.core.exceptions import ValidationError
from django.utils import timezone
from .contracts import RECORD_CONTRACTS, reference_ids


def digest(value):
    text = value if isinstance(value, str) else json.dumps(value, sort_keys=True, ensure_ascii=False,
                                                        separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def require(condition, code):
    if not condition:
        raise ValidationError(code)


def passages_for(enterprise_id, ids, evidence_map=None):
    from .models import DossierPassage
    try:
        reference_ids(ids)
    except (ValueError, TypeError, AttributeError):
        raise ValidationError('invalid_evidence_reference') from None
    passages = (list(DossierPassage.objects.filter(pk__in=ids).select_related('document')) if evidence_map is None
                else [evidence_map[eid] for eid in ids if eid in evidence_map])
    require(len(passages) == len(ids), 'missing_evidence')
    now = timezone.now()
    for passage in passages:
        require(passage.document.enterprise_id == enterprise_id, 'cross_account_evidence')
        require(not passage.document.erased and passage.document.expires_at > now, 'evidence_unavailable')
        passage.clean()
    return passages


def validate_record(record, evidence_map=None, offer_map=None):
    try:
        contract = RECORD_CONTRACTS[record.kind].model_validate(record.data)
    except (ValueError, KeyError, TypeError):
        raise ValidationError('invalid_dossier_record') from None
    evidence = passages_for(record.enterprise_id, contract.evidence_ids, evidence_map)
    if record.source_kind == 'human':
        require(record.actor_id is not None, 'human_actor_required')
    if record.kind == 'observation':
        require((contract.status == 'unknown') == (contract.value is None), 'unknown_value_mismatch')
        if contract.status == 'unknown':
            require(bool(contract.unknown_reason), 'unknown_reason_required')
        units = {'employee_count': 'count', 'site_count': 'count', 'annual_revenue': 'USD/year',
                 'telecom_budget_monthly': 'USD/month', 'bandwidth_mbps': 'Mbps'}
        if contract.field in units and contract.value is not None:
            require(type(contract.value) in (int, float) and contract.value >= 0 and
                    contract.unit == units[contract.field], 'invalid_quantity_unit')
            if units[contract.field] == 'count':
                require(type(contract.value) is int, 'integer_count_required')
        if contract.status == 'supported':
            research = record.source_kind == 'research' and contract.legacy_review.get('policy_version') == 'research.admission.g3.v1'
            require(bool(evidence) and (record.source_kind == 'human' or research), 'reviewed_support_required')
            require(all(p.document.access_status != 'legacy_excerpt' for p in evidence), 'legacy_excerpt_not_document')
            if research:
                value = ' '.join(str(contract.value).casefold().split())
                require(all(p.document.origin == 'public' for p in evidence) and value and any(
                    value in ' '.join(p.quote.casefold().split()) for p in evidence), 'public_value_not_in_evidence')
    elif record.kind == 'need' and contract.status == 'confirmed':
        require(record.source_kind == 'human' and bool(evidence) and
                contract.confirmation_basis == 'customer_declaration', 'need_confirmation_required')
        require(all(p.document.origin == 'client' and p.document.access_status in ('read', 'declared')
                    for p in evidence), 'customer_evidence_required')
        require(any(contract.statement in p.quote for p in evidence), 'need_statement_not_in_evidence')
    elif record.kind == 'installed_service':
        require((contract.service_id is None) == (contract.offer_version_id is None), 'versioned_service_required')
        if contract.offer_version_id:
            from .models import DossierOfferVersion
            matching = (DossierOfferVersion.objects.filter(pk=contract.offer_version_id,
                service_id=contract.service_id).exists() if offer_map is None else
                offer_map.get(contract.offer_version_id) == contract.service_id)
            require(matching, 'offer_service_mismatch')
        if contract.provenance == 'verified':
            require(record.source_kind == 'human' and bool(evidence), 'installation_proof_required')
            require(all(p.document.origin in ('client', 'crm') and
                        p.document.access_status != 'legacy_excerpt' for p in evidence), 'installation_source_invalid')
        require((contract.monthly_cost is None) == (contract.currency is None), 'money_currency_required')
        require(contract.monthly_cost is None or contract.monthly_cost >= 0, 'invalid_money')
    return contract


def validate_decision(decision):
    require(decision.snapshot.enterprise_id == decision.enterprise_id and
            decision.need.enterprise_id == decision.enterprise_id, 'cross_account_decision')
    require(decision.need.kind == 'need', 'decision_need_required')
    require(not decision.snapshot.redacted, 'snapshot_redacted')
    records = decision.snapshot.data.get('records', [])
    require(str(decision.need_id) in {r['id'] for r in records}, 'need_not_in_snapshot')
    require(set(decision.data) == {'action', 'counter_evidence_ids', 'conversion_probability'}, 'invalid_decision_contract')
    require(decision.data['action'] in ('review_required', 'abstain') and
            decision.data['conversion_probability'] is None, 'proposal_not_authorized')
    snapshot_evidence = {eid for record in records for eid in record['data'].get('evidence_ids', [])}
    require(set(decision.data['counter_evidence_ids']).issubset(snapshot_evidence), 'counter_evidence_not_in_snapshot')
    passages_for(decision.enterprise_id, decision.data['counter_evidence_ids'])
    validate_record(decision.need)
