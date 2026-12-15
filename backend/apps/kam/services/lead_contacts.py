"""Professional contacts supported by company research or recorded on the account."""
import re
from urllib.parse import urlsplit

from apps.ai_core.company_analysis.adapter import supported_facts


def contact_kind(value):
    if re.fullmatch(r'[^\s@<>?&#]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', value):
        return 'email'
    if re.fullmatch(r'\+?[0-9 .()/-]+', value) and 7 <= len(re.sub(r'\D', '', value)) <= 15:
        return 'phone'
    return ''


def source_link(evidence_ids, captures, sources):
    for evidence_id in evidence_ids:
        url = sources.get(captures.get(evidence_id), '')
        try:
            parsed = urlsplit(url)
            if parsed.scheme in ('https', 'http') and parsed.hostname and not parsed.username and not parsed.password:
                return url
        except ValueError:
            continue
    return ''


def lead_contacts(enterprise):
    if not enterprise:
        return []
    research = enterprise.scraped_data if isinstance(enterprise.scraped_data, dict) else {}
    facts = [fact for fact in supported_facts(research) if fact['field'] == 'business_contacts']
    captures = {row['id']: row['source_id'] for row in research.get('evidence', [])} if facts else {}
    sources = {row['id']: row.get('url') or '' for row in research.get('sources', [])} if facts else {}
    contacts = {}
    for fact in facts:
        value = str(fact.get('value') or '').strip()
        kind = contact_kind(value)
        if kind and kind not in contacts:
            contacts[kind] = {
                'kind': kind, 'value': value,
                'source_url': source_link(fact['evidence_ids'], captures, sources),
            }

    for value in (enterprise.contact_phone, enterprise.contact_email):
        value = (value or '').strip()
        kind = contact_kind(value)
        if kind and kind not in contacts:
            contacts[kind] = {'kind': kind, 'value': value, 'source_url': ''}
    return list(contacts.values())
