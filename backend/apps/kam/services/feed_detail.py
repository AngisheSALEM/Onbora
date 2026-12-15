"""Compose distinct details for portfolio signals and new leads."""

import re

from apps.ai_core.services.commercial_action import build_commercial_action, recorded_commercial_angle
from apps.ai_core.services.lead_offer_analysis import analyze_lead_offers, evidence_signature, lead_evidence
from kam.serializers import B2BNewsFeedItemSerializer
from kam.services.lead_contacts import lead_contacts


def feed_detail(item):
    enterprise = item.enterprise
    company_name = item.discovered_company_name if item.is_web_discovery else getattr(enterprise, "name", "")
    angle = recorded_commercial_angle(item.commercial_angle)
    action = build_commercial_action(
        company_name=company_name or getattr(enterprise, "name", ""),
        commercial_angle=angle,
        signal_rationale=item.signal_rationale,
        recommended_offer=item.recommended_offer,
        recommended_action=item.recommended_action,
    )
    sector = item.discovered_sector or getattr(enterprise, "sector", "") or ""
    if not item.is_web_discovery:
        return portfolio_news_detail(item, action, angle, sector)

    evidence = lead_evidence(item)
    signature = evidence_signature(evidence)
    analysis = item.lead_offer_analysis
    if analysis.get("signature") != signature:
        analysis = analyze_lead_offers(evidence, signature)
    action.update(
        interest_reason=angle or item.signal_rationale.strip(),
        profile={
            "location": item.discovered_location or getattr(enterprise, "location", "") or "",
            "address": getattr(enterprise, "address", ""),
            "website": item.discovered_website or getattr(enterprise, "website", "") or "",
            "sector": sector,
            "photo_url": item.company_photo_url,
            "contacts": lead_contacts(enterprise),
            "activity_label": B2BNewsFeedItemSerializer().get_lead_basis(item),
            "title": item.title,
            "summary": item.summary,
            "source_url": item.source_url,
        },
        recorded_offer=item.recommended_offer.strip(),
        offer_opportunities=analysis["offers"],
        can_add_to_portfolio=item.is_web_discovery and not item.is_converted_to_portfolio,
        is_in_portfolio=not item.is_web_discovery or item.is_converted_to_portfolio,
    )
    return action


def portfolio_news_detail(item, action, angle, sector):
    title = re.sub(r"^\[.*?\]\s*", "", item.title).strip()
    summary = item.summary.strip()
    title_field = item._meta.get_field("title")
    if len(item.title) == title_field.max_length and summary.startswith(title):
        # The source excerpt is complete enough to read; the stored headline ends mid-sentence.
        title = f"Actualité du compte · {action['company_name']}"
    rationale = item.signal_rationale.strip()
    if rationale == "Information sourcée ; impact commercial à qualifier.":
        rationale = ""

    action.update(
        recorded_offer=item.recommended_offer.strip(),
        can_add_to_portfolio=False,
        is_in_portfolio=True,
        signal={
            "account_id": item.enterprise_id,
            "sector": sector,
            "location": getattr(item.enterprise, "location", "") or item.discovered_location,
            "category": item.get_category_display(),
            "intensity": item.get_signal_strength_display(),
            "score": item.signal_score,
            "title": title or action["company_name"],
            "summary": "" if summary == title else summary,
            "published_at": item.published_at,
            "source_name": item.source_name.strip(),
            "source_url": item.source_url,
            "impact": angle or rationale,
            "next_action": item.recommended_action.strip(),
        },
    )
    return action
