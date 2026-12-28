"""
Views pour l'interface de comparaison sectorielle KAM ("Versus" style).
Respect strict de la règle des Vues Minces (< 90 lignes) et Clean Architecture.
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from kam.services.enterprise_comparison_service import EnterpriseComparisonService, comparison_scope
from apps.ai_core.access import require_visible_enterprise
from kam.services.display_priority import display_priorities, prioritize_rows, prioritize_sectors


class KamSectorOverviewView(APIView):
    """
    Retourne la liste des secteurs d'activité avec leurs entreprises éligibles
    pour initialiser les sélecteurs du comparateur KAM.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        with comparison_scope(request.user):
            sectors = EnterpriseComparisonService.get_sectors_overview()
        sectors = prioritize_sectors(sectors, request.user)
        return Response({"sectors": sectors}, status=status.HTTP_200_OK)


class KamEnterpriseComparisonView(APIView):
    """
    Effectue et retourne la comparaison détaillée entre deux entreprises
    du même secteur ou entre une entreprise et le benchmark sectoriel.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        ent_a_id = request.query_params.get("enterprise_a")
        ent_b_id = request.query_params.get("enterprise_b")

        if not ent_a_id:
            return Response(
                {"error": "Le paramètre 'enterprise_a' est obligatoire."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            a_id = int(ent_a_id)
        except ValueError:
            return Response(
                {"error": "L'identifiant enterprise_a doit être un entier valide."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        b_id = None
        if ent_b_id and ent_b_id.strip():
            raw_b = ent_b_id.strip().lower()
            if raw_b in ("benchmark", "0", "moyenne"):
                b_id = "benchmark"
            else:
                try:
                    b_id = int(raw_b)
                except ValueError:
                    return Response(
                        {"error": "L'identifiant enterprise_b doit être un entier valide ou 'benchmark'."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

        require_visible_enterprise(request.user, a_id)
        if isinstance(b_id, int) and b_id:
            require_visible_enterprise(request.user, b_id)
        try:
            with comparison_scope(request.user):
                comparison_data = EnterpriseComparisonService.compare(
                    enterprise_a_id=a_id, enterprise_b_id=b_id
                )
            comparison_data['sector_peers'] = prioritize_rows(
                comparison_data['sector_peers'], display_priorities(request.user))
            return Response(comparison_data, status=status.HTTP_200_OK)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(
                {"error": f"Erreur lors de la comparaison: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
