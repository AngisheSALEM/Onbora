"""Shared admission policy for business projections; historical rows stay intact."""
from django.db.models import Q


NON_OPERATIONAL_ENVIRONMENTS = ('demo', 'test', 'development', 'fixture')


def operational_enterprises(queryset=None):
    from sales.models import Enterprise
    queryset = queryset if queryset is not None else Enterprise.objects.all()
    return queryset.exclude(
        Q(crm_id__startswith='DEMO-') | Q(existing_crm_data__has_key='demo_seed') |
        (Q(existing_crm_data__has_key='is_demo') & Q(existing_crm_data__is_demo=True)) |
        (Q(existing_crm_data__has_key='environment') &
         Q(existing_crm_data__environment__in=NON_OPERATIONAL_ENVIRONMENTS)))


def is_operational(enterprise):
    data = getattr(enterprise, 'existing_crm_data', None) or {}
    return not (str(getattr(enterprise, 'crm_id', '') or '').startswith('DEMO-') or 'demo_seed' in data or
                data.get('is_demo') is True or data.get('environment') in NON_OPERATIONAL_ENVIRONMENTS)


def admitted_offers(enterprise):
    if not is_operational(enterprise):
        return []
    return [offer for offer in enterprise.installed_offers.all() if not offer.is_demo]
