from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError
from .account_render import render_account
from .rollout_views import ControlledCoreView


class AccountRenderView(ControlledCoreView):
    permission_classes=[IsAuthenticated]

    def get(self,request,enterprise_id):
        return Response(render_account(enterprise_id,request.user),headers={'Cache-Control':'private, no-store'})

    def post(self,request,enterprise_id):
        if not isinstance(request.data,dict): raise ValidationError('Un objet JSON est requis.')
        return Response(render_account(enterprise_id,request.user,purpose=request.data.get('purpose','brief'),
            use_model=request.data.get('use_model') is True),headers={'Cache-Control':'private, no-store'})


class AccountRenderPdfView(ControlledCoreView):
    permission_classes=[IsAuthenticated]

    def get(self,request,enterprise_id):
        from .account_render_pdf import account_pdf
        return account_pdf(enterprise_id,request.user)
