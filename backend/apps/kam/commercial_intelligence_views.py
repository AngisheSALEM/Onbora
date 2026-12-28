from rest_framework.views import APIView
from apps.ai_core.access import visible_enterprises
from sales.services.data_policy import operational_enterprises
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
from django.contrib.auth import get_user_model
from sales.models import Enterprise
from accounts.permissions import IsKAMOrAdmin
from .models import PreCallBriefing, KamVisitReport
from .commercial_intelligence_service import CommercialIntelligenceService

User = get_user_model()


class PreCallBriefingDetailView(APIView):
    """
    GET: Récupère ou génère le Pre-Call Briefing en 2 minutes pour un compte client donné.
    POST: Force la régénération du dossier d'attaque avant rendez-vous.
    """
    permission_classes = [IsKAMOrAdmin]

    def get(self, request, account_id):
        from apps.ai_core.company_analysis.briefing import briefing_account, read_briefing
        enterprise = briefing_account(request.user, account_id)
        return Response(read_briefing(enterprise, request.user))

    def post(self, request, account_id):
        from apps.ai_core.company_analysis.briefing import briefing_account, refresh_briefing
        enterprise = briefing_account(request.user, account_id)
        data = refresh_briefing(enterprise, request.user, request.headers.get("Idempotency-Key"))
        return Response(data, status=status.HTTP_202_ACCEPTED)

    def patch(self, request, account_id):
        from apps.ai_core.company_analysis.briefing import briefing_account,read_briefing
        from rest_framework.exceptions import ValidationError
        if not isinstance(request.data,dict): raise ValidationError('Un objet JSON est requis.')
        enterprise = briefing_account(request.user, account_id)

        CommercialIntelligenceService.update_and_resynthesize_briefing(
            enterprise=enterprise,
            request_data={**request.data,'resynthesize':False},
            kam_user=request.user
        )
        return Response(read_briefing(enterprise,request.user), status=status.HTTP_200_OK)

    def put(self, request, account_id):
        return self.patch(request, account_id)


class TechnicalSpecsDetailView(APIView):
    """
    GET: Récupère la Fiche Technique d'Installation / Spécifications Réseau générée par Core AI pour le compte.
    POST: Force la régénération de la fiche technique avec les dernières données terrain et solutions.
    """
    permission_classes = [IsKAMOrAdmin]

    def get(self, request, account_id):
        clean_id = str(account_id).replace('account-', '')
        try:
            enterprise = visible_enterprises(request.user).get(id=clean_id)
        except (Enterprise.DoesNotExist, ValueError):
            return Response({"detail": "Compte client introuvable."}, status=status.HTTP_404_NOT_FOUND)

        specs = CommercialIntelligenceService.get_or_generate_technical_sheet(
            enterprise=enterprise,
            kam_user=request.user,
            force_refresh=False
        )
        return Response(specs, status=status.HTTP_200_OK)

    def post(self, request, account_id):
        clean_id = str(account_id).replace('account-', '')
        try:
            enterprise = visible_enterprises(request.user).get(id=clean_id)
        except (Enterprise.DoesNotExist, ValueError):
            return Response({"detail": "Compte client introuvable."}, status=status.HTTP_404_NOT_FOUND)

        solutions = request.data.get("solutions") if isinstance(request.data, dict) else None
        specs = CommercialIntelligenceService.get_or_generate_technical_sheet(
            enterprise=enterprise,
            kam_user=request.user,
            force_refresh=True,
            solutions=solutions
        )
        return Response(specs, status=status.HTTP_200_OK)


class TechnicalSpecsPdfView(APIView):
    """
    GET: Génère et télécharge le flux binaire PDF ReportLab officiel de la Fiche Technique d'Installation.
    """
    permission_classes = [IsKAMOrAdmin]

    def get(self, request, account_id):
        from apps.ai_core.services.account_render_pdf import account_pdf
        clean_id = str(account_id).replace('account-', '')
        try:
            enterprise = visible_enterprises(request.user).get(id=clean_id)
        except (Enterprise.DoesNotExist, ValueError):
            return Response({"detail": "Compte client introuvable."}, status=status.HTTP_404_NOT_FOUND)

        return account_pdf(enterprise.pk,request.user)


class PreCallBriefingListView(APIView):
    """
    GET: Liste tous les briefings pre-call préparés pour le KAM connecté.
    """
    permission_classes = [IsKAMOrAdmin]

    def get(self, request):
        user = request.user
        if user.role == User.KAM:
            briefings = PreCallBriefing.objects.filter(kam=user).select_related('enterprise')
        else:
            briefings = PreCallBriefing.objects.all().select_related('enterprise')

        results = []
        for b in briefings:
            results.append({
                "id": b.id,
                "enterprise_id": b.enterprise.id,
                "enterprise_name": b.enterprise.name,
                "sector": b.enterprise.sector,
                "city": b.enterprise.city,
                "key_concerns_count": len(b.detected_business_challenges),
                "pitch_angles_count": len(b.custom_pitch_angles),
                "created_at": b.created_at.strftime("%d/%m/%Y %H:%M"),
                "updated_at": b.updated_at.strftime("%d/%m/%Y %H:%M")
            })
        return Response(results, status=status.HTTP_200_OK)


class PostCallExecutionDetailView(APIView):
    """
    GET: Récupère l'exécution post-visite pour un rapport donné (e-mail prêt à l'envoi, payload CRM, to-do list).
    """
    permission_classes = [IsKAMOrAdmin]

    def get(self, request, report_id):
        try:
            report = KamVisitReport.objects.select_related('enterprise', 'kam').get(id=report_id)
        except KamVisitReport.DoesNotExist:
            return Response({"detail": "Rapport de visite introuvable."}, status=status.HTTP_404_NOT_FOUND)

        user = request.user
        if user.role == User.KAM and report.kam_id != user.id:
            return Response({"detail": "Accès refusé."}, status=status.HTTP_403_FORBIDDEN)

        from apps.ai_core.services.post_call_review import post_call_review
        data = post_call_review(report,request.user)
        return Response(data, status=status.HTTP_200_OK)


class PostCallSyncCrmView(APIView):
    """
    POST: Enclenche la synchronisation transactionnelle du compte-rendu vers Microsoft Dynamics 365.
    Insère une opération dans l'Outbox PostgreSQL (Epic 4) et exécute la livraison sécurisée.
    """
    permission_classes = [IsKAMOrAdmin]

    def post(self, request, report_id):
        try:
            report = KamVisitReport.objects.select_related('enterprise', 'kam').get(id=report_id)
        except KamVisitReport.DoesNotExist:
            return Response({"detail": "Rapport de visite introuvable."}, status=status.HTTP_404_NOT_FOUND)

        user = request.user
        if user.role == User.KAM and report.kam_id != user.id:
            return Response({"detail": "Accès refusé."}, status=status.HTTP_403_FORBIDDEN)

        from apps.ai_core.services.field_validation import authorize_report_exchange
        return Response(authorize_report_exchange(report,user),status=status.HTTP_202_ACCEPTED)


class LeadScoringListView(APIView):
    """
    GET: Récupère la liste priorisée des opportunités et comptes selon l'algorithme de Lead Scoring B2B du Core AI.
    POST: Force le recalcul en direct par le Core AI.
    """
    permission_classes = [IsKAMOrAdmin]

    def get(self, request):
        force_refresh = request.query_params.get('refresh', 'false').lower() in ['true', '1']
        leads = CommercialIntelligenceService.calculate_lead_scoring(request.user, force_refresh=force_refresh)
        return Response(leads, status=status.HTTP_200_OK)

    def post(self, request):
        leads = CommercialIntelligenceService.calculate_lead_scoring(request.user, force_refresh=True)
        return Response(leads, status=status.HTTP_200_OK)


class ChurnRadarView(APIView):
    """
    GET: Récupère le radar de détection proactive du Churn et les opportunités d'Upsell sur le portefeuille.
    POST: Force le recalcul en direct par le Core AI.
    """
    permission_classes = [IsKAMOrAdmin]

    def get(self, request):
        force_refresh = request.query_params.get('refresh', 'false').lower() in ['true', '1']
        radar_data = CommercialIntelligenceService.get_churn_and_upsell_radar(request.user, force_refresh=force_refresh)
        return Response(radar_data, status=status.HTTP_200_OK)

    def post(self, request):
        radar_data = CommercialIntelligenceService.get_churn_and_upsell_radar(request.user, force_refresh=True)
        return Response(radar_data, status=status.HTTP_200_OK)
