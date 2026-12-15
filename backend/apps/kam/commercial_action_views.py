"""Read-only commercial action page data."""
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from kam.models import B2BNewsFeedItem
from kam.services.feed_detail import feed_detail


class B2BNewsCommercialActionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        user = request.user
        privileged = user.is_staff or user.is_superuser or user.role == "ADMIN"
        if not privileged and user.role != "KAM":
            raise PermissionDenied("Accès réservé aux équipes KAM.")
        items = B2BNewsFeedItem.objects.select_related("enterprise", "enterprise__seed_import")
        if not privileged:
            items = items.filter(Q(is_web_discovery=True)
                                 | Q(enterprise__assigned_kam=user)
                                 | Q(enterprise__assigned_kam__isnull=True))
        item = get_object_or_404(items, pk=pk)
        return Response(feed_detail(item))
