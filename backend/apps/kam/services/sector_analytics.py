from collections import Counter, defaultdict
from datetime import timedelta

from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from catalog.models import ServiceCatalog
from kam.models import ChurnRadarAssessment, KamVisitReport, SectorOfferEvent
from sales.models import Enterprise, EnterpriseInstalledOffer


def sector_accounts(user):
    from apps.ai_core.access import visible_enterprises
    return visible_enterprises(user).exclude(Q(sector='') | Q(sector__isnull=True))


@transaction.atomic
def record_contract(enterprise, service, kind):
    account = Enterprise.objects.select_for_update().get(pk=enterprise.pk)
    contracts = EnterpriseInstalledOffer.objects.filter(
        enterprise=account, is_demo=False, provider='ORANGE_BUSINESS',
    ).filter(Q(service=service) | Q(service__isnull=True, installed_offer_name__iexact=service.name))
    active = list(contracts.filter(contract_status='ACTIVE')[:2])
    if kind == 'ACTIVATE':
        if not active:
            contracts.create(enterprise=account, service=service, provider='ORANGE_BUSINESS',
                             installed_offer_name=service.name, category=service.category,
                             contract_status='ACTIVE', installation_date=timezone.localdate())
    elif len(active) == 1:
        contract = active[0]
        contract.contract_status = 'TERMINATED'
        contract.contract_end_date = timezone.localdate()
        contract.service = service
        contract.save(update_fields=('contract_status', 'contract_end_date', 'service', 'updated_at'))
    elif active or not contracts.filter(contract_status='TERMINATED', contract_end_date=timezone.localdate()).exists():
        raise ValidationError({'detail': 'La résiliation nécessite un contrat actif identifiable. Vérifiez le parc du compte.'})


@transaction.atomic
def record_catalog_view(user, service_id):
    if getattr(user, 'role', None) != 'CLIENT_B2B' or not user.company_name or not user.email:
        return
    matches = list(Enterprise.objects.filter(name__iexact=user.company_name,
                                             contact_email__iexact=user.email).values_list('pk', flat=True)[:2])
    if len(matches) == 1:
        event,_=SectorOfferEvent.objects.get_or_create(
            enterprise_id=matches[0], service_id=service_id, kind=SectorOfferEvent.Kind.VIEWED,
            day=timezone.localdate(),defaults={'recorded_by':user})
        from apps.ai_core.services.sector_event_projection import project_sector_event
        project_sector_event(event)


def sector_overview(user, sector, city, days, offer, account_search=''):
    accounts = sector_accounts(user)
    sectors = list(accounts.order_by('sector').values_list('sector', flat=True).distinct())
    if sector:
        accounts = accounts.filter(sector=sector)
    cities = list(accounts.exclude(city='').order_by('city').values_list('city', flat=True).distinct())
    if city:
        accounts = accounts.filter(city=city)

    since = timezone.localdate() - timedelta(days=days - 1)
    catalog = list(ServiceCatalog.objects.order_by('name').values('id', 'name'))
    names = Counter(row['name'].strip().casefold() for row in catalog)
    ids_by_name = {row['name'].strip().casefold(): row['id'] for row in catalog
                   if names[row['name'].strip().casefold()] == 1}
    installed = EnterpriseInstalledOffer.objects.filter(
        enterprise__in=accounts, is_demo=False, provider='ORANGE_BUSINESS',
        contract_status__in=('ACTIVE', 'TERMINATED'))
    active, ended = defaultdict(set), defaultdict(set)
    active_by_offer, ended_by_offer = defaultdict(set), defaultdict(set)
    previously_installed = set()
    for account, area, service, name, status in installed.values_list(
            'enterprise_id', 'enterprise__sector', 'service_id', 'installed_offer_name', 'contract_status'):
        service = service or ids_by_name.get(name.strip().casefold())
        if service:
            previously_installed.add((account, service))
        if offer and service != offer:
            continue
        groups = active if status == 'ACTIVE' else ended
        groups[area].add(account)
        if service:
            by_offer = active_by_offer if status == 'ACTIVE' else ended_by_offer
            by_offer[service].add(account)

    counts = defaultdict(lambda: defaultdict(set))
    upgrades = defaultdict(set)
    for account, area, service, kind in SectorOfferEvent.objects.filter(
            enterprise__in=accounts, day__gte=since).values_list(
                'enterprise_id', 'enterprise__sector', 'service_id', 'kind'):
        counts[service][kind].add(account)
        if kind == SectorOfferEvent.Kind.UPSELL and (not offer or offer == service):
            upgrades[area].add(account)

    offers = []
    for row in catalog:
        service = row['id']
        if offer and offer != service:
            continue
        events = counts[service]
        proposed = events[SectorOfferEvent.Kind.PROPOSED] | events[SectorOfferEvent.Kind.DECLINED]
        not_adopted = {account for account in proposed if (account, service) not in previously_installed}
        not_adopted -= events[SectorOfferEvent.Kind.UPSELL]
        offers.append({**row, 'views': len(events[SectorOfferEvent.Kind.VIEWED]),
                       'proposed': len(proposed), 'not_adopted': len(not_adopted),
                       'declined': len(not_adopted & events[SectorOfferEvent.Kind.DECLINED]),
                       'active': len(active_by_offer[service]), 'terminated': len(ended_by_offer[service]),
                       'upsells': len(events[SectorOfferEvent.Kind.UPSELL])})

    needs = defaultdict(set)
    need_labels = {}
    reports = KamVisitReport.objects.filter(enterprise__in=accounts, created_at__date__gte=since,
                                           crm_payload__reviewed_by__isnull=False)
    for account, area, segment, items in reports.values_list(
            'enterprise_id', 'enterprise__sector', 'enterprise__segment', 'confirmed_needs'):
        for item in items if isinstance(items, list) else []:
            if isinstance(item, str) and item.strip():
                label = ' '.join(item.split())
                key = (area, segment, label.casefold())
                need_labels.setdefault(key, label)
                needs[key].add(account)

    account_counts = {row['sector']: row['count'] for row in
                      accounts.order_by().values('sector').annotate(count=Count('pk'))}
    competitor_counts = {
        row['enterprise__sector']: row['count']
        for row in EnterpriseInstalledOffer.objects.filter(
            enterprise__in=accounts, provider='CONCURRENT', contract_status='ACTIVE', is_demo=False,
        ).order_by().values('enterprise__sector').annotate(count=Count('enterprise_id', distinct=True))
    }
    radar_counts = {
        row['enterprise__sector']: row['count']
        for row in ChurnRadarAssessment.objects.filter(
            enterprise__in=accounts, upsell_opportunities__0__isnull=False,
        ).order_by().values('enterprise__sector').annotate(count=Count('enterprise_id'))
    }
    chart = [{'sector': label, 'accounts': count, 'recorded': len(active[label] | ended[label]),
              'active': len(active[label]), 'terminated': len(ended[label]), 'upsells': len(upgrades[label])}
             for label, count in sorted(account_counts.items())]
    return {
        'data_status': 'available' if installed.exists() or any(counts.values()) else 'insufficient_data',
        'as_of': timezone.now().isoformat(), 'period_days': days,
        'sectors': sectors, 'cities': cities, 'catalog': catalog, 'company_count': sum(account_counts.values()),
        'accounts': list(accounts.filter(name__icontains=account_search).order_by('name', 'pk').values('id', 'name')[:100]),
        'chart': chart, 'offers': sorted(offers, key=lambda row: (-row['views'], -row['not_adopted'], row['name'])),
        'coverage': [{'sector': label, 'accounts': count, 'competitors': competitor_counts.get(label, 0),
                      'radar': radar_counts.get(label, 0)} for label, count in sorted(account_counts.items())],
        'needs': [{'sector': key[0], 'segment': dict(Enterprise.SEGMENT_CHOICES).get(key[1], 'Non renseigné'),
                   'need': need_labels[key], 'companies': len(companies)}
                  for key, companies in sorted(needs.items(), key=lambda item: (-len(item[1]), item[0]))[:50]],
    }
