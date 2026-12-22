from datetime import timedelta
from urllib.parse import urlsplit

from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework.exceptions import NotFound, ValidationError

from apps.ai_core.company_analysis.adapter import supported_facts
from kam.models import B2BNewsFeedItem, InboundCampaign, InboundDiagnostic
from sales.models import Enterprise


SECTOR = 'Hôtellerie, restauration et tourisme'
CITY = 'Kinshasa'
DEFAULT_TITLE = 'Diagnostic connectivité pour les hôtels'
DEFAULT_INTRO = 'Évaluez la continuité de votre connexion, le Wi-Fi de vos clients et les outils de réservation de votre établissement.'
QUESTIONS = {
    'outages': ('Les coupures Internet perturbent-elles vos opérations ?', 'Prévoir une connexion de secours et tester la bascule.'),
    'coverage': ('Le Wi-Fi manque-t-il de couverture dans certaines zones ?', 'Mesurer la couverture Wi-Fi dans les chambres et les espaces communs.'),
    'separation': ('Le Wi-Fi clients partage-t-il le réseau de l’équipe ?', 'Séparer les accès des clients et de l’équipe.'),
    'reservations': ('Vos réservations ou encaissements s’arrêtent-ils lors d’une coupure ?', 'Identifier les outils critiques et préparer leur continuité.'),
    'monitoring': ('Les incidents sont-ils difficiles à détecter ou à suivre ?', 'Mettre en place un suivi des incidents et désigner un référent.'),
}
ANSWER_LABELS = {'yes': 'Oui', 'no': 'Non', 'unknown': 'À vérifier'}


def sector_brief(user, days):
    sector = Q(sector__icontains='hôtellerie') | Q(sector__icontains='hotellerie')
    area = Q(city__iexact=CITY) | Q(location__icontains=CITY)
    companies = Enterprise.objects.filter(sector & area).filter(
        Q(assigned_kam=user) | Q(assigned_kam__isnull=True))
    since = timezone.localdate() - timedelta(days=days)
    signals = {}
    for name, result in companies.filter(scraped_data__facts__0__isnull=False).values_list('name', 'scraped_data'):
        evidence = {item['id']: item for item in result.get('evidence', [])}
        sources = {item['id']: item for item in result.get('sources', [])}
        for fact in supported_facts(result):
            if fact['field'] not in ('news', 'projects_partnerships'):
                continue
            for evidence_id in fact['evidence_ids']:
                source = sources[evidence[evidence_id]['source_id']]
                date = source.get('published_at') or fact.get('observed_at')
                try:
                    observed = parse_date(str(date)[:10])
                    url = urlsplit(source['url'])
                except ValueError:
                    continue
                if observed and since <= observed <= timezone.localdate() and url.scheme in ('http', 'https') and url.hostname:
                    signals[(name, fact['statement'], source['url'])] = {
                        'company': name, 'title': fact['statement'], 'url': source['url'], 'date': observed,
                        'date_kind': 'Publication' if source.get('published_at') else 'Observation',
                    }
    return {
        'sector': SECTOR, 'city': CITY, 'company_count': companies.count(),
        'signals': sorted(signals.values(), key=lambda row: row['date'], reverse=True)[:10],
    }


def campaign_payload(campaign):
    stats = campaign.diagnostics.aggregate(
        diagnostics=Count('pk'), requests=Count('pk', filter=Q(requested_at__isnull=False)),
        qualified=Count('pk', filter=Q(qualified_at__isnull=False)),
        portfolio=Count('pk', filter=Q(feed_item__is_converted_to_portfolio=True)),
    )
    leads = campaign.diagnostics.filter(requested_at__isnull=False).order_by('-requested_at')[:100]
    return {
        'id': campaign.pk, 'title': campaign.title, 'intro': campaign.intro,
        'published': campaign.published, 'stats': stats,
        'leads': [{'id': row.pk, 'company': row.company, 'email': row.email,
                   'person': row.person, 'answers': row.answers,
                   'requested_at': row.requested_at, 'qualified': bool(row.qualified_at),
                   'feed_id': row.feed_item_id} for row in leads],
        'questions': {key: label for key, (label, _) in QUESTIONS.items()},
    }


def recommendations(answers):
    return [tip for key, (_, tip) in QUESTIONS.items() if answers[key] != 'no'] or [
        'Planifier un contrôle régulier de la couverture Wi-Fi et des procédures de secours.']


@transaction.atomic
def submit_visit(slug, data):
    diagnostics = InboundDiagnostic.objects.filter(
        campaign_id=slug, campaign__published=True, pk=data['diagnostic_id'])
    now = timezone.now()
    # Claim the response before making the feed card so repeated submissions
    # cannot create multiple leads, including on SQLite.
    claimed = diagnostics.filter(requested_at__isnull=True, created_at__gte=now - timedelta(days=1)).update(
        requested_at=now, **{field: data[field] for field in ('company', 'person', 'email')})
    row = diagnostics.first()
    if row is None:
        raise NotFound()
    if not claimed:
        if row.requested_at:
            return
        raise ValidationError('Ce diagnostic a expiré. Recommencez pour demander une visite.')
    campaign = row.campaign
    # Attach only an unambiguous match within this KAM's scope.
    matches = list(Enterprise.objects.filter(name__iexact=data['company'], city__iexact=CITY)[:2])
    enterprise = matches[0] if len(matches) == 1 and matches[0].assigned_kam_id in (None, campaign.owner_id) else None
    answers = ' · '.join(f'{label} {ANSWER_LABELS[row.answers[key]]}' for key, (label, _) in QUESTIONS.items())
    row.feed_item = B2BNewsFeedItem.objects.create(
        enterprise=enterprise, is_web_discovery=True, category='NEW_ACCOUNT', priority='HIGH',
        discovered_company_name=data['company'], discovered_sector=SECTOR, discovered_location=CITY,
        title='Demande de visite sur site', summary=f'{campaign.title}\n{answers}',
        source_name='Campagne inbound', signal_strength='STRONG', signal_score=0,
        commercial_angle='Demande de visite formulée par l’établissement après le diagnostic.',
        recommended_action='Consulter le contact dans Analyse sectorielle et convenir d’une visite sur site.',
    )
    row.save(update_fields=('feed_item',))
