"""Refresh public images for KAM leads on a rolling 24-hour interval."""
import os
import re
import unicodedata
from datetime import timedelta
from urllib.parse import urlsplit

import requests
from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone

from kam.models import B2BNewsFeedItem, LeadImageSearchBudget


INTERVAL = timedelta(hours=24)
QUOTA_SETTINGS = (
    'ONBORA_SERVICE_CALLS_PER_DAY', 'ONBORA_WORKSPACE_CALLS_PER_DAY', 'ONBORA_CLIENT_CALLS_PER_DAY',
)
COMMON_WORDS = {'ets', 'etablissement', 'etablissements', 'sarl', 'sas', 'congo', 'rdc'}


class ImageProviderError(Exception):
    def __init__(self, message, pause=60):
        super().__init__(message)
        self.pause = pause


def words(value):
    text = unicodedata.normalize('NFKD', value.casefold()).encode('ascii', 'ignore').decode('ascii')
    return set(re.findall(r'[a-z0-9]{3,}', text))


def https_host(url):
    if not isinstance(url, str) or not url or len(url) > 2048:
        return ''
    try:
        parts = urlsplit(url)
        host = parts.hostname or ''
        if (parts.scheme == 'https' and not parts.username and not parts.password
                and parts.port in (None, 443) and re.fullmatch(r'[a-z0-9.-]+\.[a-z]{2,}', host)):
            return host.removeprefix('www.')
    except ValueError:
        pass
    return ''


def public_thumbnail(url):
    domain = https_host(url)
    if re.fullmatch(r'encrypted-tbn[0-9]+\.gstatic\.com', domain):
        return url
    if domain == 'serpapi.com':
        parsed = urlsplit(url)
        if re.fullmatch(r'/searches/[a-f0-9]+/images/[a-f0-9]+\.(jpeg|jpg|png|webp)', parsed.path):
            return f'https://serpapi.com{parsed.path}'
    return ''


def select_photo(lead, rows):
    name = words(lead.discovered_company_name)
    distinct_name = name - COMMON_WORDS
    locality = words(lead.discovered_location) - COMMON_WORDS
    website = lead.discovered_website.strip()
    domain = https_host(website if '://' in website else f'https://{website}')
    for row in rows[:20]:
        if not isinstance(row, dict):
            continue
        source = row.get('link', '')
        source_domain = https_host(source)
        thumbnail = public_thumbnail(row.get('thumbnail', ''))
        if not source_domain or not thumbnail:
            continue
        title = words(str(row.get('title', '')))
        official_match = domain and source_domain == domain and distinct_name and distinct_name <= title
        directory_match = distinct_name and len(name) >= 2 and name <= title and locality & title
        if official_match or directory_match:
            return thumbnail, source
    return None


def search_photo(lead, key):
    query = f'"{lead.discovered_company_name}" {lead.discovered_location} RDC'
    try:
        response = requests.get('https://serpapi.com/search.json', params={
            'engine': 'google_images', 'q': query, 'hl': 'fr', 'api_key': key,
        }, timeout=(5, 25), allow_redirects=False)
        if response.status_code != 200:
            pause = 3600 if response.status_code in (401, 403, 429) else 60
            raise ImageProviderError(f'Fournisseur HTTP {response.status_code}.', pause=pause)
        payload = response.json()
    except (requests.RequestException, ValueError):
        raise ImageProviderError('Réponse indisponible du fournisseur.') from None
    if not isinstance(payload, dict) or payload.get('error'):
        raise ImageProviderError('Le fournisseur a refusé la recherche.')
    rows = payload.get('images_results', payload.get('image_results', []))
    if not isinstance(rows, list):
        raise ImageProviderError('Format de résultats inattendu.')
    return select_photo(lead, rows)


def due_leads(now, lead_id=None):
    leads = B2BNewsFeedItem.objects.filter(is_web_discovery=True, is_converted_to_portfolio=False).exclude(
        discovered_company_name='').filter(Q(photo_checked_at=None) | Q(photo_checked_at__lte=now - INTERVAL))
    return leads.filter(pk=lead_id) if lead_id else leads


@transaction.atomic
def claim_lead(lead_id, now, quota):
    LeadImageSearchBudget.objects.select_for_update().get_or_create(pk=1)
    used = B2BNewsFeedItem.objects.filter(photo_checked_at__gt=now - INTERVAL).count()
    return used < quota and due_leads(now, lead_id).update(photo_checked_at=now) == 1


def refresh_lead_photos(key, *, limit, lead_id=None):
    quota = min(int(os.getenv(name, '1000')) for name in QUOTA_SETTINGS)
    remaining = max(0, quota - B2BNewsFeedItem.objects.filter(photo_checked_at__gt=timezone.now() - INTERVAL).count())
    leads = list(due_leads(timezone.now(), lead_id).order_by(
        F('photo_checked_at').asc(nulls_first=True), '-published_at')[:min(limit, remaining)])
    checked = changed = 0
    for lead in leads:
        claimed_at = timezone.now()
        if not claim_lead(lead.pk, claimed_at, quota):
            continue
        checked += 1
        result = search_photo(lead, key)
        if result and result != (lead.company_photo_url, lead.company_photo_source_url):
            updated = B2BNewsFeedItem.objects.filter(
                pk=lead.pk, photo_checked_at=claimed_at, discovered_company_name=lead.discovered_company_name
            ).update(company_photo_url=result[0], company_photo_source_url=result[1], photo_changed_at=timezone.now())
            changed += updated
    return checked, changed
