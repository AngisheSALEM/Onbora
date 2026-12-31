from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from .rollout_views import ControlledCoreView
from .core_workspace import FOCUS,portfolio,account_workspace


class CorePortfolioView(ControlledCoreView):
    permission_classes=[IsAuthenticated]

    def get(self,request):
        try: offset=int(request.query_params.get('offset',0))
        except ValueError: raise ValidationError('Pagination invalide.') from None
        if offset<0: raise ValidationError('Pagination invalide.')
        focus=request.query_params.get('focus','')
        if focus and focus not in FOCUS: raise ValidationError('Filtre invalide.')
        return Response(portfolio(request.user,query=request.query_params.get('q','')[:200],offset=offset,focus=focus))


class CoreAccountWorkspaceView(ControlledCoreView):
    permission_classes=[IsAuthenticated]

    def get(self,request,enterprise_id):
        return Response(account_workspace(enterprise_id,request.user))
