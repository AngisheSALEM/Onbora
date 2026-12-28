"""Count dashboard opportunities without building detailed comparisons or pitches."""
from collections import defaultdict

from django.db.models import Count, Prefetch, Q
from django.db.models.functions import Lower

from sales.models import Enterprise, EnterpriseInstalledOffer
from sales.services.data_policy import operational_enterprises
from kam.models import B2BNewsFeedItem
from .comparison_identity import distinct_peers
from .enterprise_comparison_service import EnterpriseComparisonService as Comparison


def count_portfolio_upsells(enterprises):
    if not enterprises:
        return 0
    sectors = {ent.sector for ent in enterprises if ent.sector}
    canonical = {Comparison.get_canonical_sector_key(sector) for sector in sectors}
    available = operational_enterprises().exclude(sector="").order_by().values_list('sector', flat=True).distinct()
    matching = [sector for sector in available
                if sector and Comparison.get_canonical_sector_key(sector) in canonical]
    candidates = list(operational_enterprises().filter(sector__in=matching, pk__in=[ent.pk for ent in enterprises]).only(
        'name', 'sector', 'current_connectivity', 'employee_count', 'site_count',
        'incident_count', 'existing_crm_data', 'siren', 'crm_id', 'crm_record_id', 'rccm', 'nif', 'id_nat',
    ).prefetch_related(Prefetch('installed_offers', queryset=EnterpriseInstalledOffer.objects.filter(
        contract_status='ACTIVE', is_demo=False).only('enterprise_id', 'contract_status', 'sector_pillar_id',
                                      'installed_offer_name', 'category', 'bandwidth_mbps',
                                      'active_licenses_count', 'provider', 'monthly_cost_mrr', 'is_demo'))))
    groups = defaultdict(list)
    for candidate in candidates:
        groups[candidate.sector].append(candidate)
    news = list(B2BNewsFeedItem.objects.annotate(company_key=Lower('discovered_company_name')).filter(
        Q(enterprise_id__in=[ent.pk for ent in enterprises])
        | Q(company_key__in=[ent.name.lower() for ent in enterprises])
    ).exclude(category='NEW_ACCOUNT', signal_score=0).order_by().values(
        'enterprise_id', 'company_key').annotate(total=Count('pk')))
    scores = {}
    measurements = {}
    candidates_by_id = {candidate.pk: candidate for candidate in candidates}

    def score(ent):
        if ent.pk not in scores:
            scores[ent.pk] = Comparison._compute_enterprise_scores(ent)['overall_score']
        return scores[ent.pk]

    def measured(ent, sector):
        key = (ent.pk, sector)
        if key not in measurements:
            pillars = Comparison.get_sector_policy(sector).get('pillars', [])
            measurements[key] = (Comparison._measured_pillars(ent, pillars).keys()
                                 if Comparison._has_known_infrastructure(ent) else set())
        return measurements[key]

    total = 0
    for ent in enterprises:
        peers = distinct_peers(ent, groups.get(ent.sector, [])) if ent.sector else []
        if ent.sector and len(peers) < 3:
            key = Comparison.get_canonical_sector_key(ent.sector)
            peers = distinct_peers(ent, [candidate for sector, group in groups.items()
                                       if Comparison.get_canonical_sector_key(sector) == key
                                       for candidate in group])
        account = candidates_by_id.get(ent.pk, ent)
        account_metrics = measured(account, ent.sector)
        comparison_count = int(any(
            account_metrics & measured(peer, ent.sector) and score(peer) > score(account)
            for peer in peers
        ))
        signal_count = min(2, sum(row['total'] for row in news
                                 if row['enterprise_id'] == ent.pk or row['company_key'] == ent.name.lower()))
        if comparison_count or signal_count:
            total += comparison_count + signal_count
        else:
            assessment = getattr(ent, 'churn_assessment', None)
            total += len(assessment.upsell_opportunities or []) if assessment else 0
    return total
