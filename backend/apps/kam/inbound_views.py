from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from accounts.permissions import IsKAMOrAdmin
from kam.models import InboundCampaign, InboundDiagnostic
from kam.services.inbound_campaigns import (
    ANSWER_LABELS, DEFAULT_INTRO, DEFAULT_TITLE, QUESTIONS,
    campaign_payload, recommendations, sector_brief, submit_visit,
)


class CampaignEdit(serializers.Serializer):
    title = serializers.CharField(max_length=120)
    intro = serializers.CharField(max_length=600)
    published = serializers.BooleanField()


class DiagnosticInput(serializers.Serializer):
    answers = serializers.DictField(child=serializers.ChoiceField(choices=list(ANSWER_LABELS)))

    def validate_answers(self, value):
        if value.keys() != QUESTIONS.keys():
            raise serializers.ValidationError('Répondez aux cinq questions.')
        return value


class VisitInput(serializers.Serializer):
    diagnostic_id = serializers.UUIDField()
    company = serializers.CharField(max_length=100)
    person = serializers.CharField(max_length=120)
    email = serializers.EmailField(max_length=254)
    consent = serializers.BooleanField()

    def validate_consent(self, value):
        if not value:
            raise serializers.ValidationError('Le consentement est requis pour être recontacté.')
        return value


class KamInboundCampaignView(APIView):
    permission_classes = [IsKAMOrAdmin]

    def get(self, request):
        days = request.query_params.get('days', '90')
        if days not in ('30', '90', '180'):
            days = '90'
        campaign = InboundCampaign.objects.filter(owner=request.user).first()
        return Response({'brief': sector_brief(request.user, int(days)),
                         'draft': {'title': DEFAULT_TITLE, 'intro': DEFAULT_INTRO},
                         'campaign': campaign_payload(campaign) if campaign else None})

    def put(self, request):
        data = CampaignEdit(data=request.data)
        data.is_valid(raise_exception=True)
        campaign, _ = InboundCampaign.objects.update_or_create(owner=request.user, defaults=data.validated_data)
        return Response(campaign_payload(campaign))


class KamInboundQualificationView(APIView):
    permission_classes = [IsKAMOrAdmin]

    def patch(self, request, diagnostic_id):
        row = get_object_or_404(InboundDiagnostic, pk=diagnostic_id, campaign__owner=request.user,
                                requested_at__isnull=False)
        if row.qualified_at is None:
            InboundDiagnostic.objects.filter(pk=row.pk, qualified_at__isnull=True).update(qualified_at=timezone.now())
        return Response(status=204)


class PublicDiagnosticThrottle(AnonRateThrottle):
    rate = '30/hour'


class PublicInboundCampaignView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [PublicDiagnosticThrottle]

    def get(self, request, slug):
        campaign = get_object_or_404(InboundCampaign, pk=slug, published=True)
        return Response({'title': campaign.title, 'intro': campaign.intro,
                         'questions': [{'key': key, 'label': label} for key, (label, _) in QUESTIONS.items()],
                         'options': ANSWER_LABELS}, headers={'Cache-Control': 'no-store'})

    def post(self, request, slug):
        campaign = get_object_or_404(InboundCampaign, pk=slug, published=True)
        data = DiagnosticInput(data=request.data)
        data.is_valid(raise_exception=True)
        answers = data.validated_data['answers']
        row = InboundDiagnostic.objects.create(campaign=campaign, answers=answers)
        return Response({'diagnostic_id': row.pk, 'recommendations': recommendations(answers)}, status=201)


class PublicInboundVisitView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [PublicDiagnosticThrottle]

    def post(self, request, slug):
        data = VisitInput(data=request.data)
        data.is_valid(raise_exception=True)
        submit_visit(slug, data.validated_data)
        return Response(status=204)
