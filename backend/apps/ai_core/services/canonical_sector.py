"""Windowed canonical flows and separately labelled verified contract stocks."""
from collections import defaultdict
from datetime import timedelta
import re
from django.conf import settings
from django.utils import timezone
from catalog.models import ServiceCatalog
from .intelligence_sources import read_accounts
from ..dossier.validation import digest
from ..common.assertion_guard import NEGATION, plain


def supported_monthly_price(item, record):
    data = record['data']
    if data['monthly_cost'] is None or data['currency']!='USD':
        return False
    ids = set(data['evidence_ids'])
    quotes = [e['quote'] for e in item['dossier']['evidence'] if e['id'] in ids]
    amount = re.escape(format(data['monthly_cost'], 'g'))
    return any('USD/month' in quote and not NEGATION.search(plain(quote)) and
        re.search(r'(?<![\w.,])'+amount+r'(?![\w.,])',quote) for quote in quotes)


def overview(user, days=90, sector=None, service_id=None, *, include_trace=False):
    accounts = read_accounts(user)
    sectors = sorted({v['account'].sector for v in accounts.values() if v['account'].sector})
    if sector:
        accounts = {pk:v for pk,v in accounts.items() if v['account'].sector==sector}
    now = timezone.now()
    since = now-timedelta(days=days)
    minimum = max(5, int(getattr(settings, 'ONBORA_ANALYTICS_MIN_COHORT', 5)))
    events = [e for v in accounts.values() for e in v['events'] if since<=e.occurred_at<=now]
    if service_id:
        events = [e for e in events if e.data.get('service_id')==service_id]
    by_kind = defaultdict(set)
    for event in events:
        by_kind[event.event_type].add(event.enterprise_id)
    def count(kind):
        n = len(by_kind[kind])
        return n if len(accounts)>=minimum and n>=minimum else None
    proposals = {str(e.pk): e for e in events if e.event_type=='proposal'}
    resolved = {e.data.get('proposal_id'): e for e in events if e.event_type in ('won','refusal','lost')
                and e.data.get('proposal_id') in proposals}
    # A source proposal is the denominator, not all companies or KAM clicks.
    resolved_accounts = {proposals[pk].enterprise_id for pk in resolved}
    won = sum(e.event_type=='won' for e in resolved.values())
    conversion = won/len(resolved) if len(resolved_accounts)>=minimum else None
    stocks, installed_records = defaultdict(set), []
    for pk, item in accounts.items():
        for record in (item['dossier'] or {}).get('records', []):
            data = record['data']
            if (record['kind']=='installed_service' and data['provenance']=='verified' and data['provider']=='ORANGE_BUSINESS'
                    and data['service_id'] and (not service_id or data['service_id']==service_id)):
                stocks[data['contract_status']].add(pk)
                installed_records.append((pk, record))
    active = stocks['ACTIVE']
    revenue_records = [(pk,r) for pk,r in installed_records if r['data']['contract_status']=='ACTIVE'
                      and supported_monthly_price(accounts[pk],r)]
    payers = {pk for pk,_ in revenue_records}
    revenue = sum(r['data']['monthly_cost'] for _,r in revenue_records) if len(payers)>=minimum else None
    offers = []
    services = ServiceCatalog.objects.all().order_by('name')
    if service_id:
        services = services.filter(pk=service_id)
    for service in services:
        group = [e for e in events if e.data.get('service_id')==service.pk]
        counts = {kind: {e.enterprise_id for e in group if e.event_type==kind} for kind in ('proposal','refusal','won','termination')}
        offer_active = {pk for pk,r in installed_records if r['data']['service_id']==service.pk and r['data']['contract_status']=='ACTIVE'}
        def visible(n):
            return n if len(accounts)>=minimum and n>=minimum else None
        offers.append({'id': service.pk, 'name': service.name, 'proposed': visible(len(counts['proposal'])),
            'declined': visible(len(counts['refusal'])), 'won': visible(len(counts['won'])),
            'terminated': visible(len(counts['termination'])), 'active': visible(len(offer_active)), 'upsells': None})
    available = len(accounts)>=minimum and (len(active)>=minimum or revenue is not None or any(
        count(kind) is not None for kind in by_kind))
    trace = {'fingerprint': digest({'events': sorted(str(e.pk) for e in events), 'records': sorted(r['id'] for _,r in installed_records),
        'cohort': sorted(accounts), 'days': days, 'policy': 'sector.g8.v1', 'service_id': service_id}),
        'compensated_excluded': True, 'undated_excluded': True}
    if include_trace:
        # Internal reconciliation only; aggregate HTTP responses contain no account/record IDs.
        trace.update(event_ids=[str(e.pk) for e in events], record_ids=[r['id'] for _,r in installed_records])
    return {'schema_version': 'sector.g8.v1', 'data_status': 'available' if available else 'insufficient_data',
        'as_of': now.isoformat(), 'window': {'start_inclusive': since.isoformat(), 'end_inclusive': now.isoformat(), 'days': days},
        'sectors': sectors, 'company_count': len(accounts), 'minimum_cohort': minimum,
        'suppression_reason': 'small_population_or_incomplete_tracking' if not available else None,
        'cohort': {'definition': 'authorized_accounts_in_selected_sector', 'anonymized': True},
        'flows': {kind: count(kind) for kind in ('interaction','proposal','refusal','no_response','won','lost','activation','renewal','termination')},
        'stock': {'as_of': now.isoformat(), 'provider_scope': 'MSP', 'active_verified_accounts': len(active) if len(active)>=minimum else None},
        'rates': {'resolved_proposal_win_rate': conversion, 'adoption_rate': None, 'retention_rate': None},
        'denominators': {'resolved_proposals': len(resolved) if len(resolved_accounts)>=minimum else None,
            'retention': None, 'adoption': None},
        'revenue': {'verified_recurring': revenue, 'unit': 'USD/month', 'covered_accounts': len(payers) if len(payers)>=minimum else None,
                    'realized': None, 'reason': 'invoice_events_unavailable'},
        'offers': offers, 'reconciliation': trace,
        'unknown_reasons': {'adoption_rate': 'complete_eligible_population_unavailable',
            'retention_rate': 'linked_contract_baseline_unavailable', 'upsells': 'linked_contract_changes_unavailable'}}
