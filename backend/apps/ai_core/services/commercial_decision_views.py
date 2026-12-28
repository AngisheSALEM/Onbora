from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .commercial_decision import evaluate_account, read_decision, approve_proposal


class AccountQualificationView(APIView):
    permission_classes=[IsAuthenticated]

    def post(self,request,enterprise_id):
        return Response(evaluate_account(enterprise_id,request.user))


class QualificationDecisionView(APIView):
    permission_classes=[IsAuthenticated]

    def get(self,request,decision_id):
        return Response(read_decision(decision_id,request.user))


class ProposalApprovalView(APIView):
    permission_classes=[IsAuthenticated]

    def post(self,request,decision_id):
        return Response(approve_proposal(decision_id,request.user))
