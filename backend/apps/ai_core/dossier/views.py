from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .service import get_dossier, get_decision, compare_legacy_dossier


class DossierDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, enterprise_id, version=None):
        return Response(get_dossier(enterprise_id, version, request.user))


class DossierDecisionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, decision_id):
        return Response(get_decision(decision_id, request.user))


class DossierComparisonView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, enterprise_id):
        return Response(compare_legacy_dossier(enterprise_id, request.user))
