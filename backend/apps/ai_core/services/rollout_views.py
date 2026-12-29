"""Request-scoped pilot boundary and metadata-only observability."""
import logging
from time import monotonic
from django.db import DatabaseError, transaction
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import serializers
from accounts.permissions import IsKAMOrAdmin
from ..access import require_visible_enterprise
from ..models import CoreSurfaceMetric, PilotFeedback
from .core_rollout import cohort_scope, current, permitted_cohort, RolloutUnavailable

logger=logging.getLogger(__name__)


class ControlledCoreView(APIView):
    def initial(self, request, *args, **kwargs):
        super().initial(request,*args,**kwargs)
        row=current()
        self._generation=row.generation if row else 0
        self._pilot_token=cohort_scope.set(permitted_cohort())

    def dispatch(self, request, *args, **kwargs):
        started=monotonic()
        response=None
        try:
            response=super().dispatch(request,*args,**kwargs)
            response['Cache-Control']='private, no-store'
            return response
        finally:
            token=getattr(self,'_pilot_token',None)
            if token is not None:
                cohort_scope.reset(token)
            try:
                with transaction.atomic():
                    CoreSurfaceMetric.objects.create(scope_id=settings.ONBORA_CORE_INSTANCE_ID,
                        release_id=settings.ONBORA_CORE_RELEASE_ID,surface=self.__class__.__name__[:40],
                        generation=getattr(self,'_generation',0),latency_ms=max(0,int((monotonic()-started)*1000)),
                        status_code=response.status_code if response else 500)
            except DatabaseError:
                logger.warning('Core surface telemetry unavailable')


class RolloutAvailabilityView(APIView):
    permission_classes=[IsKAMOrAdmin]

    def get(self,request):
        try:
            cohort=permitted_cohort()
            from ..access import visible_enterprises
            enabled=cohort is None or visible_enterprises(request.user).filter(pk__in=cohort).exists()
        except RolloutUnavailable:
            enabled=False
        try:
            permitted_cohort(effect='acquisition')
            schedule=enabled
        except RolloutUnavailable:
            schedule=False
        return Response({'enabled':enabled,'can_schedule':schedule},
            headers={'Cache-Control':'private, no-store'})


class FeedbackInput(serializers.Serializer):
    enterprise_id=serializers.IntegerField(min_value=1)
    usefulness=serializers.IntegerField(min_value=1,max_value=5)
    preparation_seconds=serializers.IntegerField(min_value=0,max_value=86400,required=False,allow_null=True)
    disposition=serializers.ChoiceField(choices=['accepted','corrected','rejected'])
    reason_code=serializers.ChoiceField(choices=['missing_evidence','wrong_attribution','obsolete','irrelevant','other'],required=False)


class PilotFeedbackView(ControlledCoreView):
    permission_classes=[IsKAMOrAdmin]

    def post(self,request):
        form=FeedbackInput(data=request.data); form.is_valid(raise_exception=True)
        data=form.validated_data
        require_visible_enterprise(request.user,data['enterprise_id'])
        if data['disposition']!='accepted' and not data.get('reason_code'):
            raise serializers.ValidationError('Un motif est requis pour une correction ou un rejet.')
        with transaction.atomic():
            feedback=PilotFeedback.objects.create(scope_id=settings.ONBORA_CORE_INSTANCE_ID,
                release_id=settings.ONBORA_CORE_RELEASE_ID,enterprise_id=data['enterprise_id'],actor=request.user,
                generation=getattr(self,'_generation',0),usefulness=data['usefulness'],
                preparation_seconds=data.get('preparation_seconds'),disposition=data['disposition'],reason_code=data.get('reason_code',''))
        return Response({'id':feedback.pk},status=201)
