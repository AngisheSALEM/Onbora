"""Prospective attestations are retained separately from source text and never served."""
import uuid
from datetime import timedelta
from django.conf import settings
from django.db import models
from django.utils import timezone
from ..dossier.models import AppendOnly
from ..dossier.validation import digest,require
from .longitudinal_contracts import CollectionSpec,AnchorPayload,OutcomePayload


class ForecastCollectionPolicy(AppendOnly):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    scope_id=models.CharField(max_length=128)
    data=models.JSONField()
    content_hash=models.CharField(max_length=64)
    approved_by=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,on_delete=models.SET_NULL)
    approval_reference=models.CharField(max_length=200)
    approved_at=models.DateTimeField(default=timezone.now)
    collect_until=models.DateTimeField()

    def clean(self):
        CollectionSpec.model_validate(self.data)
        require(self.content_hash==digest(self.data),'forecast_policy_hash_mismatch')
        require(self.scope_id==settings.ONBORA_CORE_INSTANCE_ID,'forecast_policy_scope_mismatch')
        require(bool(self.approval_reference.strip()) and self.approved_by_id is not None,'forecast_policy_approval_required')
        require(self.approved_at<self.collect_until<=self.approved_at+timedelta(days=540),'forecast_policy_window_invalid')


class ForecastAnchor(AppendOnly):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    enterprise=models.ForeignKey('sales.Enterprise',on_delete=models.CASCADE)
    scope_id=models.CharField(max_length=128)
    proposal=models.OneToOneField('ai_core.CommercialEvent',on_delete=models.CASCADE)
    policy=models.ForeignKey(ForecastCollectionPolicy,on_delete=models.PROTECT)
    recorded_at=models.DateTimeField(default=timezone.now,db_index=True)
    expires_at=models.DateTimeField(db_index=True)
    data=models.JSONField()
    content_hash=models.CharField(max_length=64)

    def fingerprint(self):
        return digest([self.scope_id,self.enterprise_id,str(self.proposal_id),str(self.policy_id),
            self.recorded_at.isoformat(),self.expires_at.isoformat(),self.data])

    def clean(self):
        AnchorPayload.model_validate(self.data)
        require(self.content_hash==self.fingerprint(),'forecast_anchor_hash_mismatch')
        require(self.scope_id==self.policy.scope_id==settings.ONBORA_CORE_INSTANCE_ID,'forecast_anchor_scope_mismatch')
        require(self.proposal.enterprise_id==self.enterprise_id and self.proposal.event_type=='proposal','forecast_proposal_mismatch')
        require(self.policy.approved_at<=self.recorded_at<self.policy.collect_until,'forecast_anchor_outside_policy')
        require(self.expires_at==self.recorded_at+timedelta(days=self.policy.data['retention_days']),'forecast_anchor_retention_invalid')


class ForecastOutcome(AppendOnly):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    anchor=models.ForeignKey(ForecastAnchor,on_delete=models.CASCADE,related_name='outcomes')
    event=models.OneToOneField('ai_core.CommercialEvent',on_delete=models.CASCADE)
    recorded_at=models.DateTimeField(default=timezone.now)
    occurred_at=models.DateTimeField()
    data=models.JSONField()
    content_hash=models.CharField(max_length=64)

    def fingerprint(self):
        return digest([str(self.anchor_id),str(self.event_id),self.recorded_at.isoformat(),self.occurred_at.isoformat(),self.data])

    def clean(self):
        OutcomePayload.model_validate(self.data)
        require(self.content_hash==self.fingerprint(),'forecast_outcome_hash_mismatch')
        require(self.event.enterprise_id==self.anchor.enterprise_id,'forecast_outcome_account_mismatch')
        require(self.event.event_type==('won' if self.data['label'] else 'lost'),'forecast_outcome_kind_mismatch')
        require(self.event.data.get('proposal_id')==str(self.anchor.proposal_id),'forecast_outcome_proposal_mismatch')
        require(self.occurred_at<=self.recorded_at<self.anchor.expires_at,'forecast_outcome_time_invalid')
