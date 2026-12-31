"""Enrich sourced news through the existing Core AI commercial signal engine."""
import hashlib
import json
from django.utils import timezone
from .commercial_signal_scorer import CommercialSignalScorerEngine
from .commercial_action import build_commercial_action
from .signal_approach import commercial_signals


PENDING_RATIONALE = "Information sourcée ; impact commercial à qualifier."


def enrich_news_item(item, *, force=False, engine=None):
    if item.category == "NEW_ACCOUNT":
        return "profile_skipped"
    enterprise = item.enterprise
    context = dict(title=item.title, summary=item.summary, category=item.category,
                   company_name=enterprise.name if enterprise else item.discovered_company_name,
                   sector=enterprise.sector if enterprise else item.discovered_sector,
                   location=enterprise.city if enterprise else item.discovered_location,
                   is_web_discovery=item.is_web_discovery)
    signature = hashlib.sha256(json.dumps(["news-p0.v2", context, item.source_url],
                                         sort_keys=True).encode()).hexdigest()
    metadata = dict(item.lead_offer_analysis or {})
    previous = metadata.get("core_ai_news", {})
    if not force and previous.get("signature") == signature:
        return "unchanged"
    engine = engine or CommercialSignalScorerEngine()
    result = engine.score_news(**context, use_ai=True)
    # Same reading as the account page: a hypothesis, offers to explore and a question for the client.
    text = item.title if item.summary in ("", item.title) else f"{item.title}. {item.summary}"
    signal = next(iter(commercial_signals([{"id": str(item.pk), "text": text}])), None)
    if signal and not result.get("commercial_angle"):
        result = {**result, "signal_rationale": f"{signal['label']} : piste à vérifier avec le client.",
                  "commercial_angle": signal["hypothesis"], "recommended_action": f"À demander : {signal['question']}",
                  "recommended_offer": ", ".join(offer["name"] for offer in signal["offers"])}
    generated = getattr(engine, "last_signal_method", "rules") == "ai"
    inference = engine.last_inference_status
    metadata["core_ai_news"] = dict(signature=signature, policy_version="signal.p0.v1", status="generated" if generated else "rules_fallback",
        model=inference.get("model"), inference_status=inference.get("status"),
        error_code=inference.get("code"), analyzed_at=timezone.now().isoformat())
    action = build_commercial_action(company_name=context["company_name"],
        commercial_angle=result.get("commercial_angle", ""), signal_rationale=result.get("signal_rationale", ""),
        recommended_action=result.get("recommended_action", ""), recommended_offer=result.get("recommended_offer", ""))
    item.signal_score = result["signal_score"]
    item.signal_strength = result["signal_strength"]
    item.signal_rationale = result["signal_rationale"][:255]
    item.commercial_angle = action["interest_reason"]
    item.recommended_action = action["next_action"][:255]
    item.recommended_offer = action["recommended_solution"][:150]
    item.priority = "HIGH" if item.signal_strength == "STRONG" else "MEDIUM"
    item.lead_offer_analysis = metadata
    item.save(update_fields=["signal_score", "signal_strength", "signal_rationale", "commercial_angle",
                            "recommended_action", "recommended_offer", "priority", "lead_offer_analysis", "updated_at"])
    return metadata["core_ai_news"]["status"]
