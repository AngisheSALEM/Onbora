import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class CoreAISalesClient:
    """
    Client d'interaction entre le module Sales (Outbound) et le microservice Core AI.
    Prend en charge :
    1. La génération d'hypothèses commerciales pré-visite à partir des données scrapées.
    2. L'analyse en direct du copilote de visite (Whisper stream -> Proposition dynamique JSON).
    3. La génération du rapport de visite complet post-RDV.
    4. La boucle d'amélioration continue (Feedback / Dataset d'évaluation pour affiner l'IA).
    """

    def __init__(self, timeout: int = 10):
        self.timeout = timeout

    def is_online(self) -> bool:
        return True

    def generate_sales_hypotheses(
        self,
        company_name: str,
        sector: str = "Services B2B",
        website: Optional[str] = None,
        scraped_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Appelle le moteur Core AI unifié (Gemini / In-process) pour analyser le profil scrapé et générer :
        - Hypothèses de besoins télécoms/cloud
        - Pitch commercial sur-mesure
        - Questions d'accroche stratégiques
        - Objections prévisibles et contre-arguments
        """
        from apps.ai_core.unified_engine import get_unified_core_ai
        engine = get_unified_core_ai()
        return engine.generate_sales_hypotheses(
            company_name=company_name,
            sector=sector,
            website=website,
            scraped_data=scraped_data
        )

    def analyze_live_copilot_turn(
        self,
        transcript_text: str,
        enterprise_name: str,
        sector: str = "Services",
        accumulated_needs: Optional[List[str]] = None,
        accumulated_objections: Optional[List[str]] = None,
        existing_packages: Optional[List[Dict[str, Any]]] = None,
        enterprise_id: Optional[int] = None, user: Any = None,
    ) -> Dict[str, Any]:
        from apps.ai_core.services.live_account import live_account_turn
        return live_account_turn(enterprise_id,user)

    def generate_post_visit_report(
        self,
        full_transcript: str,
        enterprise_name: str,
        prep_objective: str = "",
        salesperson_name: str = "Commercial"
    ) -> Dict[str, Any]:
        """
        Génère le compte-rendu exécutif de visite via Core AI (Gemini / In-process),
        les besoins confirmés, les objections, les prochaines étapes et le projet d'e-mail de suivi.
        """
        from apps.ai_core.unified_engine import get_unified_core_ai
        engine = get_unified_core_ai()
        ai_res = engine.generate_post_visit_report(
            full_transcript=full_transcript,
            enterprise_name=enterprise_name,
            prep_objective=prep_objective,
            salesperson_name=salesperson_name
        )

        exec_summary = ai_res.get("executive_summary", "")
        confirmed_needs = ai_res.get("confirmed_needs", [])
        objections = ai_res.get("objections_raised", [])
        actions = ai_res.get("actions_todo", [])
        email_draft = ai_res.get("follow_up_email", "")

        return {
            "executive_summary": exec_summary,
            "confirmed_needs": confirmed_needs,
            "objections_raised": objections,
            "actions_todo": actions,
            "follow_up_email_draft": email_draft,
            "raw_ai_payload": {
                "generated_at": datetime.utcnow().isoformat(),
                "model_version": engine.model_name,
                "summary": exec_summary
            }
        }

    def submit_learning_feedback(
        self,
        report_id: int,
        original_ai_output: Dict[str, Any],
        human_corrected_output: Dict[str, Any],
        rating: int,
        comments: str = ""
    ) -> Dict[str, Any]:
        """
        Le compte rendu porte déjà la note et les corrections : aucun service externe n'est contacté.
        """
        return {
            "status": "LOCAL_SAVED",
            "message": "Feedback d'amélioration IA mémorisé localement.",
            "rating": rating
        }
