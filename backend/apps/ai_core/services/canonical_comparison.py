"""Coverage-aware Gower evaluation on supported, contemporaneous dossier attributes."""
from datetime import timedelta
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.exceptions import NotFound
from kam.services.comparison_identity import same_enterprise

from .intelligence_sources import read_accounts

PARAMETERS = {'version': 'gower.g8.v1', 'weights': {'employee_count': 1, 'site_count': 1, 'sector': 1, 'city': 1},
    'min_coverage': 0.5, 'max_distance': 0.4, 'max_age_days': 365, 'max_date_gap_days': 90}
NUMERIC = {'employee_count', 'site_count'}


def features(item, now):
    result = {}
    evidence = {e['id']: e for e in (item['dossier'] or {}).get('evidence', [])}
    for field, record in item['observations'].items():
        if field not in PARAMETERS['weights']:
            continue
        dates = [parse_datetime(evidence[e]['captured_at']) for e in record['data']['evidence_ids'] if e in evidence]
        effective = parse_datetime(record['valid_from'])
        when = min([effective,*dates]) if effective and dates else None
        value = record['data']['value']
        numeric = type(value) in (int, float) and value>=0
        if (not when or not now-timedelta(days=PARAMETERS['max_age_days'])<=when<=now
                or (field in NUMERIC and not numeric) or (field not in NUMERIC and not isinstance(value, str))):
            continue
        result[field] = {'value': value, 'as_of': when, 'record_id': record['id']}
    return result


def gower(left, right, ranges):
    distances, used, omitted = [], [], []
    for field, weight in PARAMETERS['weights'].items():
        a, b = left.get(field), right.get(field)
        reason = None
        if not a or not b:
            reason = 'missing_verified_attribute'
        elif abs((a['as_of']-b['as_of']).total_seconds())>PARAMETERS['max_date_gap_days']*86400:
            reason = 'incomparable_periods'
        elif field in NUMERIC and ranges.get(field, 0)<=0:
            reason = 'zero_numeric_range'
        if reason:
            omitted.append({'field': field, 'reason': reason})
            continue
        distance = min(1, abs(a['value']-b['value'])/ranges[field]) if field in NUMERIC else float(a['value'].casefold()!=b['value'].casefold())
        distances.append((distance, weight))
        used.append({'field': field, 'record_ids': [a['record_id'], b['record_id']], 'distance': distance})
    coverage = sum(w for _, w in distances)/sum(PARAMETERS['weights'].values())
    distance = sum(d*w for d,w in distances)/sum(w for _,w in distances) if distances else None
    eligible = coverage>=PARAMETERS['min_coverage'] and distance is not None and distance<=PARAMETERS['max_distance']
    return {'distance': distance, 'similarity': 1-distance if distance is not None else None,
        'coverage': coverage, 'eligible': eligible, 'attributes': used, 'omitted': omitted}


def compare(user, enterprise_id, peer_id=None):
    accounts = read_accounts(user)
    if enterprise_id not in accounts or (peer_id is not None and peer_id not in accounts):
        raise NotFound('Compte introuvable.')
    source = accounts[enterprise_id]
    now = timezone.now()
    cohort = {pk: item for pk, item in accounts.items() if item['account'].sector==source['account'].sector}
    values = {pk: features(item, now) for pk, item in cohort.items()}
    ranges = {}
    for field in NUMERIC:
        nums = [v[field]['value'] for v in values.values() if field in v]
        ranges[field] = max(nums)-min(nums) if nums else 0
    peers = []
    for pk, item in cohort.items():
        if (pk==enterprise_id or same_enterprise(source['account'], item['account'])
                or (peer_id is not None and pk!=peer_id)):
            continue
        score = gower(values[enterprise_id], values[pk], ranges)
        peers.append({'id': pk, 'name': item['account'].name, **score})
    peers.sort(key=lambda p: (not p['eligible'], -(p['coverage']), p['distance'] if p['distance'] is not None else 2, p['id']))
    selected = next((p for p in peers if p['eligible']), None)
    return {'schema_version': 'comparison.g8.v1', 'parameters': PARAMETERS, 'numeric_ranges': ranges,
        'as_of': now.isoformat(), 'enterprise_id': enterprise_id,
        'data_status': 'available' if selected else 'insufficient_data', 'selected_peer': selected,
        'reason': None if selected else 'no_relevant_authorized_peer', 'peers': peers,
        'commercial_recommendations': [], 'conversion_probability': None,
        'interpretation': 'Similarité des attributs vérifiés ; aucune performance commerciale transférée.'}
