from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsKAMOrAdmin
from catalog.models import ServiceCatalog
from kam.models import SectorOfferEvent
from kam.services.sector_analytics import record_contract, sector_accounts, sector_overview


class Filters(serializers.Serializer):
    sector = serializers.CharField(max_length=100, required=False, allow_blank=True)
    city = serializers.CharField(max_length=100, required=False, allow_blank=True)
    days = serializers.ChoiceField(choices=(30, 90, 180), default=90)
    offer = serializers.IntegerField(min_value=1, required=False)
    account_search = serializers.CharField(max_length=100, required=False, allow_blank=True)


class EventInput(serializers.Serializer):
    account = serializers.IntegerField(min_value=1)
    offer = serializers.IntegerField(min_value=1)
    kind = serializers.ChoiceField(choices=('PROPOSED', 'DECLINED', 'UPSELL', 'ACTIVATE', 'TERMINATE'))


class SectorAnalyticsView(APIView):
    permission_classes = [IsKAMOrAdmin]

    def get(self, request):
        filters = Filters(data=request.query_params)
        filters.is_valid(raise_exception=True)
        values = filters.validated_data
        return Response(sector_overview(request.user, values.get('sector'), values.get('city'),
                                        int(values['days']), values.get('offer'), values.get('account_search', '')))

    def post(self, request):
        event = EventInput(data=request.data)
        event.is_valid(raise_exception=True)
        values = event.validated_data
        enterprise = get_object_or_404(sector_accounts(request.user), pk=values['account'])
        service = get_object_or_404(ServiceCatalog, pk=values['offer'])
        if values['kind'] in ('ACTIVATE', 'TERMINATE'):
            raise serializers.ValidationError('L’activation exige une notification fournisseur ; la résiliation exige une déclaration client validée dans le dossier.')
        from django.db import transaction
        from apps.ai_core.services.sector_event_projection import project_sector_event
        with transaction.atomic():
            item,_=SectorOfferEvent.objects.get_or_create(
            enterprise=enterprise, service=service, kind=values['kind'], day=timezone.localdate(),
            defaults={'recorded_by': request.user})
            project_sector_event(item)
        return Response(status=204)
