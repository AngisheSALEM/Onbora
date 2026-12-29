"""Explicit G8 read surfaces; V1 remains available until the stage 9 rollout."""
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.ai_core.services.rollout_views import ControlledCoreView
from accounts.permissions import IsKAMOrAdmin
from apps.ai_core.access import visible_enterprises
from apps.ai_core.models import AccountWatch, WatchNotification
from apps.ai_core.services.account_watch import metrics, retry, schedule
from apps.ai_core.services.canonical_comparison import compare
from apps.ai_core.services.canonical_radar import evaluate, radar_for
from apps.ai_core.services.canonical_sector import overview
from apps.ai_core.services.intelligence_sources import read_accounts, read_versions


class FilterInput(serializers.Serializer):
    days = serializers.ChoiceField(choices=[30,90,180], default=90)
    sector = serializers.CharField(max_length=100, required=False, allow_blank=True)
    service_id = serializers.IntegerField(min_value=1, required=False)
    enterprise_id = serializers.IntegerField(min_value=1, required=False)
    peer_id = serializers.IntegerField(min_value=1, required=False)
    offset = serializers.IntegerField(min_value=0, default=0)


def filters(request):
    value = FilterInput(data=request.query_params)
    value.is_valid(raise_exception=True)
    return value.validated_data


class IntelligenceSectorView(ControlledCoreView):
    permission_classes = [IsKAMOrAdmin]

    def get(self, request):
        data = filters(request)
        return Response(overview(request.user, int(data['days']), data.get('sector'), data.get('service_id')))


class IntelligenceComparisonView(ControlledCoreView):
    permission_classes = [IsKAMOrAdmin]

    def get(self, request):
        data = filters(request)
        if not data.get('enterprise_id'):
            raise serializers.ValidationError('Compte source requis.')
        return Response(compare(request.user, data['enterprise_id'], data.get('peer_id')))


class IntelligenceRadarView(ControlledCoreView):
    permission_classes = [IsKAMOrAdmin]

    def get(self, request, enterprise_id):
        return Response(radar_for(request.user, enterprise_id))

    def post(self, request, enterprise_id):
        return Response(radar_for(request.user, enterprise_id, persist=True))


class IntelligencePortfolioView(ControlledCoreView):
    permission_classes = [IsKAMOrAdmin]

    def get(self, request):
        data = filters(request)
        accounts = visible_enterprises(request.user).order_by('pk')
        offset = data['offset']
        ids = list(accounts.values_list('pk', flat=True)[offset:offset+50])
        rows = read_accounts(request.user, ids)
        return Response({'count': accounts.count(), 'next_offset': offset+50 if accounts.count()>offset+50 else None,
            'accounts': [{'id': pk, 'name': item['account'].name, 'radar': evaluate(item)} for pk,item in rows.items()]})


class IntelligenceWatchView(ControlledCoreView):
    permission_classes = [IsKAMOrAdmin]

    def get(self, request):
        offset = filters(request)['offset']
        visible = visible_enterprises(request.user)
        rows = AccountWatch.objects.filter(enterprise__in=visible.filter(assigned_kam__isnull=False)).order_by('next_due', 'enterprise_id')
        items = list(rows.values('enterprise_id','state','last_attempt','last_success','next_due','delay_reason',
            'failures','attempts_in_budget','budget_attempts','accepted_facts')[offset:offset+50])
        notices = list(WatchNotification.objects.filter(recipient=request.user, enterprise__in=visible,
            state='delivered').order_by('-delivered_at')[:50])
        current = read_versions(request.user, [(n.enterprise_id,n.dossier_version) for n in notices])
        return Response({'coverage': metrics(request.user), 'items': items,
            'next_offset': offset+50 if rows.count()>offset+50 else None,
            'notifications': [{'id': n.pk, 'enterprise_id': n.enterprise_id, 'dossier_version': n.dossier_version,
                'delivered_at': n.delivered_at} for n in notices if (n.enterprise_id,n.dossier_version) in current]})

    def post(self, request):
        data = FilterInput(data=request.data)
        data.is_valid(raise_exception=True)
        return Response(schedule(request.user, data.validated_data.get('enterprise_id')), status=202)


class IntelligenceWatchRetryView(ControlledCoreView):
    permission_classes = [IsKAMOrAdmin]

    def post(self, request, enterprise_id):
        get_object_or_404(AccountWatch, enterprise_id__in=visible_enterprises(request.user), enterprise_id=enterprise_id)
        retry(request.user, enterprise_id)
        return Response(status=204)
