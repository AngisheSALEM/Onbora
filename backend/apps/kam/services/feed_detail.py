"""Compose the KAM detail with the lead profile and its commercial context."""

from apps.ai_core.services.commercial_action import build_commercial_action, recorded_commercial_angle
from apps.ai_core.services.commercial_offer_fit import suggest_commercial_offers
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
    if item.is_web_discovery:
        evidence = lead_evidence(item)
        signature = evidence_signature(evidence)
        analysis = item.lead_offer_analysis
        if analysis.get("signature") != signature:
            analysis = analyze_lead_offers(evidence, signature)
        opportunities = analysis["offers"]
    else:
        opportunities = suggest_commercial_offers(sector, item.title, item.summary, angle, item.signal_rationale)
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
        offer_opportunities=opportunities,
        can_add_to_portfolio=item.is_web_discovery and not item.is_converted_to_portfolio,
        is_in_portfolio=not item.is_web_discovery or item.is_converted_to_portfolio,
    )
    return action
