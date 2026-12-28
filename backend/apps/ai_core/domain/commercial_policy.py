"""Pure, versioned rules. Unknowns never count as positive observations."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import datetime

POLICY = 'commercial.g5.v1'
NEED_TRANSITIONS = {
    'unknown': {'hypothesis', 'declared', 'confirmed', 'contradicted', 'obsolete'},
    'hypothesis': {'declared', 'confirmed', 'contradicted', 'obsolete'},
    'declared': {'confirmed', 'contradicted', 'obsolete'},
    'confirmed': {'contradicted', 'obsolete'},
    'contradicted': {'hypothesis', 'confirmed', 'obsolete'}, 'obsolete': {'hypothesis', 'confirmed'}}


def decimal(value):
    try:
        if isinstance(value, bool):
            raise ValueError('boolean_quantity')
        result = Decimal(str(value))
        if not result.is_finite():
            raise ValueError('non_finite_quantity')
        return result
    except (InvalidOperation, TypeError):
        raise ValueError('invalid_quantity') from None


def coverage(weights, values, *, veto=False):
    weights = {key: decimal(value) for key, value in weights.items()}
    if not weights or sum(weights.values()) != 1 or any(w <= 0 for w in weights.values()) or set(values) != set(weights):
        raise ValueError('invalid_weights_or_dimensions')
    c, lower = Decimal(0), Decimal(0)
    for key, weight in weights.items():
        if values[key] is None:
            continue
        value = decimal(values[key])
        if not 0 <= value <= 1:
            raise ValueError('value_outside_unit_interval')
        c += weight
        lower += 100 * weight * value
    def rounded(value):
        return float(value.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)) if value is not None else None
    return {'policy_version': POLICY, 'coverage': rounded(c), 'lower': rounded(lower),
            'upper': rounded(lower+100*(1-c)), 'observed': rounded(lower/c if c else None),
            'missing': sorted(key for key, value in values.items() if value is None), 'suspended': bool(veto)}


def recurring_finance(unit_price=None, quantity=None, unit_cost=None, *, currency=None, period=None):
    if currency not in ('USD', 'EUR', 'CDF') or period != 'month' or unit_price is None or quantity is None:
        return {'mrr': None, 'gross_margin': None, 'currency': currency, 'reason': 'incomplete_or_incompatible_inputs'}
    price, count = decimal(unit_price), decimal(quantity)
    if price < 0 or count <= 0 or count != count.to_integral_value():
        raise ValueError('invalid_price_or_quantity')
    cost = decimal(unit_cost) if unit_cost is not None else None
    if cost is not None and cost < 0:
        raise ValueError('invalid_cost')
    money = lambda value: str(value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
    return {'mrr': money(price*count), 'gross_margin': money((price-cost)*count) if cost is not None else None,
            'currency': currency, 'reason': None if cost is not None else 'cost_unknown'}


def offer_fit(need, rules, facts, installed, *, critical_conflict=False):
    """Rules and facts already have attributable versions at the application boundary."""
    reasons, missing = [], []
    def same(actual, expected):
        if isinstance(actual,bool) or isinstance(expected,bool):
            return type(actual) is type(expected) and actual==expected
        return actual==expected
    taxonomy = need.get('taxonomy')
    if taxonomy not in rules['taxonomies']:
        return {'eligibility': 'ineligible', 'reason_codes': ['taxonomy_mismatch'], 'score': None, 'branch': 'discovery'}
    availability = rules['availability']
    if availability == 'unavailable': reasons.append('offer_unavailable')
    if availability == 'unknown': missing.append('availability')
    if not rules.get('source_ref') or not rules.get('valid_until'): missing.append('catalog_provenance')
    zone = facts.get('city')
    if rules['zones'] is None:
        missing.append('zone_coverage')
    elif rules['zones']:
        if zone is None: missing.append('city')
        elif zone not in rules['zones']: reasons.append('outside_service_zone')
    for field, expected in rules['prerequisites'].items():
        if field not in facts: missing.append(field)
        elif not same(facts[field],expected): reasons.append('prerequisite_failed:' + field)
    for field, excluded in rules['exclusions'].items():
        if field not in facts: missing.append(field)
        elif same(facts[field],excluded): reasons.append('incompatibility:' + field)
    same = [item for item in installed if item.get('service_id') == rules['service_id']]
    branch = 'acquisition'
    if same:
        if any(item.get('contract_status') not in ('ACTIVE', 'EXPIRED', 'TERMINATED') for item in same):
            missing.append('installed_contract_status')
        if any(item.get('provenance') != 'verified' for item in same): missing.append('installed_service_proof')
        if facts.get('incident_open') is True: branch = 'retention'
        elif facts.get('renewal_due') is True: branch = 'renewal'
        elif facts.get('extension_requested') is True: branch = 'extension'
        else: reasons.append('already_installed_without_change_need')
    if need.get('status') != 'confirmed': missing.append('confirmed_need')
    if critical_conflict: reasons.append('critical_contradiction')
    eligibility = 'ineligible' if reasons else 'unknown' if missing else 'eligible'
    score = coverage({'need': '.4', 'availability': '.2', 'zone': '.2', 'prerequisites': '.2'},
        {'need': 1 if need.get('status') == 'confirmed' else None,
         'availability': 1 if availability == 'available' else 0 if availability == 'unavailable' else None,
         'zone': 0 if 'outside_service_zone' in reasons else None if 'city' in missing else 1,
         'prerequisites': None if any(k in missing for k in rules['prerequisites']) else
             0 if any(r.startswith(('prerequisite_failed:', 'incompatibility:')) for r in reasons) else 1},
        veto=bool(reasons))
    return {'eligibility': eligibility, 'reason_codes': reasons, 'missing_information': sorted(set(missing)),
            'score': score, 'branch': branch, 'requires_human_validation': True}
