"""Rank locally available catalog offers against attributable lead activity."""


def analyze_account_offers(enterprise_id, principal):
    from .commercial_decision import evaluate_account
    return evaluate_account(enterprise_id, principal)

import hashlib
import json
from functools import lru_cache

from apps.ai_core.catalog import load_catalog
from apps.ai_core.company_analysis.adapter import supported_facts
from .commercial_offer_fit import OFFER_FIT, matched_activity_offers, normalized_context, published_offers
from .sector_rules_compiler import DEFAULT_CATALOG_PATH


PUBLIC_ACTIVITY_FIELDS = {'activities', 'description', 'projects_partnerships', 'products_services', 'news'}
SPECIFIC_TERMS = {'vpn', 'mpls', 'm2m', 'iot', 'pentest', 'microsoc', 'télémétrie', 'datacenter', 'sd-wan'}


def lead_evidence(item):
    enterprise = item.enterprise
    research = getattr(enterprise, 'scraped_data', None) or {}
    research = research if isinstance(research, dict) else {}
    facts = [fact for fact in supported_facts(research) if fact['field'] in PUBLIC_ACTIVITY_FIELDS]
    captures = {row['id']: row['source_id'] for row in research.get('evidence', [])} if facts else {}
    sources = {row['id']: row.get('url', '') for row in research.get('sources', [])} if facts else {}
    entries = {}
    for fact in facts:
        source = next((sources[captures[eid]] for eid in fact['evidence_ids'] if captures.get(eid) in sources), '')
        statement = fact.get('statement', '').strip()
        if statement:
            entries[statement] = source

    imported = getattr(enterprise, 'seed_import', None)
    activity = (imported.payload.get('activity') or '').strip() if imported else ''
    # The headline/summary may come from an observation, an import, or a recorded signal.
    signals = item.discovered_signals if isinstance(item.discovered_signals, list) else []
    for signal in signals[:8]:
        if isinstance(signal, dict) and signal.get('category') in PUBLIC_ACTIVITY_FIELDS and signal.get('source_ids'):
            statement = signal.get('statement')
            if isinstance(statement, str) and statement.strip():
                entries.setdefault(statement.strip(), item.source_url)
    headline = item.title if 'opportunité d’acquisition b2b' not in item.title.casefold().replace("'", "’") else ''
    for text in (activity, headline, item.summary, *signals[:8]):
        if isinstance(text, str) and text.strip():
            entries.setdefault(text.strip(), item.source_url)
    return [(text[:1200], url or '') for text, url in entries.items()]


@lru_cache(maxsize=1)
def analysis_version():
    catalog = load_catalog(DEFAULT_CATALOG_PATH)
    raw = json.dumps(['3', catalog.catalog_version, OFFER_FIT], ensure_ascii=False).encode()
    return hashlib.sha256(raw).hexdigest()


def evidence_signature(evidence):
    return hashlib.sha256(json.dumps([analysis_version(), evidence], ensure_ascii=False).encode()).hexdigest()


@lru_cache(maxsize=1)
def catalog_terms():
    return {
        offer_id: tuple(
            (term, normalized_context(term))
            for term in offer.match.need_keywords
            if len(term.split()) >= 2 or term.casefold() in SPECIFIC_TERMS
        )
        for offer_id, offer in published_offers().items()
    }


def analyze_lead_offers(evidence, signature=None):
    ranked = {}
    offerings = published_offers()
    for text, source in evidence:
        normalized = f' {normalized_context(text)} '
        for service_id, (reason, question) in matched_activity_offers(text).items():
            if service_id in offerings and service_id not in ranked:
                ranked[service_id] = (1, reason, question, text, source)
        for service_id, terms in catalog_terms().items():
            term = next((label for label, key in terms if f' {key} ' in normalized), None)
            if term and (service_id not in ranked or ranked[service_id][0] < 2):
                ranked[service_id] = (
                    2,
                    f'Le signal mentionne « {term} ». {offerings[service_id].allowed_benefits[0].rstrip(".")}.',
                    f'Quel usage ou besoin autour de « {term} » souhaitez-vous traiter en priorité ?',
                    text, source,
                )

    best = sorted(ranked, key=lambda service_id: -ranked[service_id][0])[:3]
    opportunities = []
    for service_id in best:
        offer = offerings[service_id]
        level, reason, question, evidence_text, evidence_url = ranked[service_id]
        opportunities.append({
            'service_id': service_id, 'name': offer.name, 'source_url': offer.source_url,
            'reason': reason, 'question': question, 'evidence': evidence_text, 'evidence_url': evidence_url,
            'match_basis': 'explicit_term' if level == 2 else 'activity',
        })
    return {'signature': signature or evidence_signature(evidence),
            'status': 'ready' if opportunities else 'needs_qualification', 'offers': opportunities}
