import logging
from typing import Any, Dict, List, Optional
from django.utils import timezone
from django.contrib.auth import get_user_model
from sales.models import Enterprise
from .models import PreCallBriefing, KamVisitReport

from apps.ai_core.unified_engine import get_unified_core_ai

logger = logging.getLogger(__name__)
User = get_user_model()


class CommercialIntelligenceService:
    """
    Service centralisant les 4 piliers d'intelligence & d'exécution commerciale B2B :
    1. Pre-Call Intelligence (briefing prospect en 2 min)
    2. Post-Call Execution (e-mail de suivi prêt à l'envoi + payload CRM Dynamics)
    3. Lead Scoring B2B (priorisation du pipeline sur signaux faibles)
    4. Radar Churn & Upsell (surveillance proactive des risques et opportunités)
    """

    @staticmethod
    def generate_pre_call_briefing(enterprise: Enterprise, kam_user, *, persist=True, use_ai=None) -> dict:
        """
        Génère un dossier d'attaque complet pre-call pour un rendez-vous complexe.
        Appelle le microservice Core AI (Brain) sur /api/core-ai/pre-call avec repli sur le fallback local.
        """
        engine = get_unified_core_ai()
        ai_data = engine.generate_pre_call_briefing(enterprise, kam_user, use_ai=persist if use_ai is None else use_ai)

        golden_rules = ai_data.get("golden_rules") or [
            f"Ne jamais dénigrer directement {enterprise.current_operator or 'le concurrent'} : valoriser nos engagements SLA 99.99% et notre GTR 4h signée.",
            "Faire verbaliser la douleur financière avant d'aborder tout chiffre ou prix.",
            "Identifier dès les 10 premières minutes si le DAF doit être intégré à la réunion de restitution."
        ]
        if not persist:
            return {
                **ai_data, 'id': None, 'enterprise_id': enterprise.pk,
                'enterprise_name': enterprise.name, 'golden_rules': golden_rules,
                'real_needs': ai_data.get('real_needs', []),
                'predicted_needs': ai_data.get('predicted_needs', []),
            }
        briefing, _ = PreCallBriefing.objects.update_or_create(
            enterprise=enterprise,
            kam=kam_user,
            defaults={
                "company_overview": ai_data.get("company_overview", {}),
                "key_decision_makers": ai_data.get("key_decision_makers", []),
                "detected_business_challenges": ai_data.get("detected_business_challenges", []),
                "custom_pitch_angles": ai_data.get("custom_pitch_angles", []),
                "critical_discovery_questions": ai_data.get("critical_discovery_questions", []),
                "golden_rules": golden_rules,
                "analysis_data": ai_data,
            }
        )
        return {
            "id": briefing.id,
            "enterprise_id": enterprise.id,
            "enterprise_name": enterprise.name,
            **ai_data,
            "real_needs": ai_data.get("real_needs", []),
            "predicted_needs": ai_data.get("predicted_needs", []),
            "company_overview": briefing.company_overview,
            "key_decision_makers": briefing.key_decision_makers,
            "detected_business_challenges": briefing.detected_business_challenges,
            "custom_pitch_angles": briefing.custom_pitch_angles,
            "critical_discovery_questions": briefing.critical_discovery_questions,
            "golden_rules": briefing.golden_rules,
            "created_at": briefing.created_at.strftime("%d/%m/%Y %H:%M"),
            "updated_at": briefing.updated_at.strftime("%d/%m/%Y %H:%M"),
            "ai_engine": "Onbora Analysis (Port 8001 / AI Core)"
        }

    @staticmethod
    def get_or_generate_technical_sheet(enterprise: Enterprise, kam_user: Any, force_refresh: bool = False, solutions: list = None) -> dict:
        return get_unified_core_ai().generate_technical_sheet(enterprise=enterprise,kam_user=kam_user)

    @staticmethod
    def sync_briefing_after_visit(enterprise: Enterprise, report: Any) -> dict:
        """
        Synchronise automatiquement la fiche et la synthèse de l'entreprise après la
        clôture d'une visite pour intégrer les besoins réels confirmés et les opportunités Core AI.
        """
        import logging
        from django.utils import timezone
        logger = logging.getLogger(__name__)

        # 1. Mise à jour des hypothèses et notes de l'entreprise
        if report and getattr(report, 'confirmed_needs', None):
            existing_hypo = enterprise.ai_hypotheses or []
            new_hypo = [
                {"hypothesis": need, "evidence": f"Confirmé en visite le {timezone.now().strftime('%d/%m/%Y')}"}
                for need in report.confirmed_needs
            ]
            existing_titles = {h.get("hypothesis") if isinstance(h, dict) else str(h) for h in existing_hypo}
            for nh in new_hypo:
                if nh["hypothesis"] not in existing_titles:
                    existing_hypo.append(nh)
            enterprise.ai_hypotheses = existing_hypo

        if report and getattr(report, 'executive_summary', None):
            date_str = timezone.now().strftime('%d/%m/%Y')
            summary_snippet = report.executive_summary.strip()
            if not enterprise.conversion_notes:
                enterprise.conversion_notes = f"Dernière visite ({date_str}) : {summary_snippet}"
            else:
                enterprise.conversion_notes = f"{enterprise.conversion_notes}\n\nVisite {date_str} : {summary_snippet}"

        enterprise.save()

        # 2. Régénération immédiate du dossier d'attaque PreCallBriefing
        engine = get_unified_core_ai()
        kam_user = getattr(report, 'kam', None) or enterprise.assigned_kam
        ai_data = engine.generate_pre_call_briefing(enterprise, kam_user)

        golden_rules = ai_data.get("golden_rules") or [
            f"Ne jamais dénigrer directement {enterprise.current_operator or 'le concurrent'} : valoriser nos engagements SLA 99.99% et notre GTR 4h signée.",
            "Faire verbaliser la douleur financière avant d'aborder tout chiffre ou prix.",
            "Identifier dès les 10 premières minutes si le DAF doit être intégré à la réunion de restitution."
        ]

        user_to_assign = kam_user if kam_user and getattr(kam_user, 'is_authenticated', False) else enterprise.assigned_kam

        briefing, _ = PreCallBriefing.objects.update_or_create(
            enterprise=enterprise,
            defaults={
                "kam": user_to_assign,
                "company_overview": ai_data.get("company_overview", {}),
                "key_decision_makers": ai_data.get("key_decision_makers", []),
                "detected_business_challenges": ai_data.get("detected_business_challenges", []),
                "custom_pitch_angles": ai_data.get("custom_pitch_angles", []),
                "critical_discovery_questions": ai_data.get("critical_discovery_questions", []),
                "golden_rules": golden_rules,
                "analysis_data": ai_data,
            }
        )
        logger.info(f"[CommercialIntelligenceService] Fiche et synthèse synchronisées pour {enterprise.name} suite au rapport #{getattr(report, 'id', 'N/A')}.")
        return {
            "id": briefing.id,
            "enterprise_id": enterprise.id,
            "enterprise_name": enterprise.name,
            **ai_data,
            "real_needs": ai_data.get("real_needs", []),
            "predicted_needs": ai_data.get("predicted_needs", []),
            "company_overview": briefing.company_overview,
        }

    @staticmethod
    def update_and_resynthesize_briefing(enterprise: Enterprise, request_data: dict, kam_user=None) -> dict:
        """
        Met à jour le dossier de pré-visite et ré-exécute Core AI pour maintenir
        la synthèse exécutive et les solutions recommandées synchronisées avec les faits édités.
        """
        briefing = PreCallBriefing.objects.filter(enterprise=enterprise,kam=kam_user).first()
        if not briefing:
            # Création à la volée si inexistant
            briefing = PreCallBriefing.objects.create(
                enterprise=enterprise,
                kam=kam_user,
                analysis_data={}
            )

        analysis_data = briefing.analysis_data or {}
        ai_summary_input = request_data.get("ai_summary", {})
        resynthesize = request_data.get("resynthesize", True)

        existing_ai = analysis_data.get("ai_summary", {})
        key_facts_raw = ai_summary_input.get("key_facts") if "key_facts" in ai_summary_input else existing_ai.get("key_facts", [])
        contradictions_raw = ai_summary_input.get("contradictions") if "contradictions" in ai_summary_input else existing_ai.get("contradictions", [])
        gaps_raw = ai_summary_input.get("gaps") if "gaps" in ai_summary_input else existing_ai.get("gaps", [])

        key_facts = [f.get("text", f) if isinstance(f, dict) else str(f) for f in key_facts_raw]
        contradictions = [c.get("text", c) if isinstance(c, dict) else str(c) for c in contradictions_raw]
        gaps = [str(g) for g in gaps_raw]

        custom_overview = ""
        if isinstance(ai_summary_input.get("overview"), dict):
            custom_overview = ai_summary_input.get("overview", {}).get("text", "")
        elif isinstance(ai_summary_input.get("overview"), str):
            custom_overview = ai_summary_input.get("overview")

        custom_solutions = request_data.get("recommended_solutions", analysis_data.get("recommended_solutions", []))

        if resynthesize:
            # Synthesis and offers come from the reference dossier, never from generated text.
            from apps.ai_core.services.core_workspace import scoped_account
            bundle = scoped_account(enterprise.pk, kam_user)
            final_overview = bundle["overview"]
            final_solutions = bundle["recommendations"]
        else:
            final_overview = custom_overview or existing_ai.get("overview", {}).get("text", "")
            final_solutions = custom_solutions

        updated_ai_summary = {
            **existing_ai,
            **ai_summary_input,
            "status": "ai_resynthesized" if resynthesize else "kam_edited",
            "overview": {
                "text": final_overview,
                "sources": existing_ai.get("overview", {}).get("sources", [])
            },
            "key_facts": [{"text": kf} if isinstance(kf, str) else kf for kf in key_facts],
            "contradictions": [{"text": ct} if isinstance(ct, str) else ct for ct in contradictions],
            "gaps": gaps,
        }

        analysis_data["ai_summary"] = updated_ai_summary
        analysis_data["recommended_solutions"] = final_solutions
        if "custom_pitch_angles" in request_data:
            briefing.custom_pitch_angles = request_data["custom_pitch_angles"]

        briefing.analysis_data = analysis_data
        briefing.save(update_fields=['analysis_data', 'custom_pitch_angles', 'updated_at'])

        return {
            "id": briefing.id,
            "enterprise_id": enterprise.id,
            "enterprise_name": enterprise.name,
            **briefing.analysis_data,
            "company_overview": briefing.company_overview,
            "key_decision_makers": briefing.key_decision_makers,
            "detected_business_challenges": briefing.detected_business_challenges,
            "custom_pitch_angles": briefing.custom_pitch_angles,
            "critical_discovery_questions": briefing.critical_discovery_questions,
            "golden_rules": briefing.golden_rules,
            "created_at": briefing.created_at.strftime("%d/%m/%Y %H:%M"),
            "updated_at": briefing.updated_at.strftime("%d/%m/%Y %H:%M"),
            "ai_engine": "Unified Core AI (Resynthesized)"
        }

    @staticmethod
    def generate_post_call_execution(report: KamVisitReport) -> dict:
        """
        Génère l'exécution post-visite complète :
        - E-mail commercial de suivi prêt à envoyer
        - Payload d'injection CRM Dynamics 365 / Salesforce
        - Tâches d'action immédiates avec rappel 48h
        Exécution directe in-process via le Core AI unifié.
        """
        ent = report.enterprise
        kam = report.kam
        transcript = report.raw_transcript or report.executive_summary or f"Discussion avec {ent.contact_name} de {ent.name}."

        engine = get_unified_core_ai()
        ai_data = engine.generate_post_call_execution(ent, kam, transcript)

        email_obj = ai_data.get("client_followup_email", {})
        email_subject = email_obj.get("subject", f"Suite à notre échange — Accompagnement {ent.name}")
        email_body = email_obj.get("body", "")
        crm_payload = ai_data.get("crm_payload", {})
        action_tasks = ai_data.get("action_tasks", [])

        report.follow_up_email_draft = email_body
        report.crm_payload = crm_payload
        report.actions_todo = action_tasks
        report.save(update_fields=['follow_up_email_draft', 'crm_payload', 'actions_todo'])

        return {
            "report_id": report.id,
            "enterprise_name": ent.name,
            "email_subject": email_subject,
            "email_body": email_body,
            "crm_payload": crm_payload,
            "tasks": action_tasks,
            "crm_sync_status": report.crm_sync_status,
            "ai_engine": "Unified Core AI (In-Process)"
        }

    @staticmethod
    def calculate_lead_scoring(user, force_refresh: bool = False) -> list:
        from apps.ai_core.services.core_workspace import lead_rows
        return lead_rows(user)

    @staticmethod
    def get_churn_and_upsell_radar(user, force_refresh: bool = False) -> dict:
        from apps.ai_core.services.core_workspace import risk_rows
        return risk_rows(user)
