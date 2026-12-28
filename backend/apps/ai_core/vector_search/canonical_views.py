from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError
from .canonical import search_account


class CanonicalSearchView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, enterprise_id):
        if not isinstance(request.data, dict):
            raise ValidationError('Un objet JSON est requis.')
        return Response(search_account(enterprise_id, request.data.get('query', ''), request.user))
