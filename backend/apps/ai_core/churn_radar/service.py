from __future__ import annotations

import logging
from typing import List
from ..common.base_engine import BaseAIEngine
from ..common.catalog_guard import build_catalog_context_prompt
from .models import (
    ChurnRadarInput,
    ChurnRadarOutput,
    ChurnRiskLevel,
    RetentionActionPlan,
    UpsellOpportunity,
)
from .prompts import CHURN_RADAR_SYSTEM_PROMPT, build_churn_radar_user_prompt

logger = logging.getLogger(__name__)


class ChurnRadarEngine(BaseAIEngine):
    """
    Moteur 4 : Radar Churn & Upsell Engine.
    Detecte les risques d'attrition et formule des plans de retention et d'upsell.
    """

    def analyze_account(self, enterprise_id, user):
        from ..services.canonical_radar import radar_for
        self.last_inference_status = {'status': 'not_requested', 'policy_version': 'radar.g8.v1'}
        return radar_for(user, enterprise_id)

    def analyze(self, input_data: ChurnRadarInput) -> ChurnRadarOutput:
        self.last_inference_status = {'status': 'not_requested', 'policy_version': 'risk.p0.v1'}
        return self._build_fallback(input_data)

    def _build_fallback(self, input_data: ChurnRadarInput) -> ChurnRadarOutput:
        incidents = input_data.unresolved_incidents_count
        if incidents is None:
            level, score = ChurnRiskLevel.UNKNOWN, None
        elif incidents >= 2:
            level, score = ChurnRiskLevel.HIGH, 75
        elif incidents == 1:
            level, score = ChurnRiskLevel.MEDIUM, 45
        else:
            level, score = ChurnRiskLevel.LOW, 0
        return ChurnRadarOutput(churn_risk_level=level, churn_score=score,
            churn_reasons=[f'{incidents} incident(s) déclaré(s).'] if incidents is not None else
                          ['Incidents et situation contractuelle à renseigner.'],
            retention_plan=RetentionActionPlan(urgency='IMMEDIATE_48H' if incidents else 'PLANNED_7D',
                action='Vérifier les incidents, le contrat et les attentes du client.', email_draft=''),
            upsell_opportunities=[])
