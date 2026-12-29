from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import models
from django.conf import settings
from django.utils import timezone
import uuid
from pydantic import ValidationError as PydanticValidationError

from .contracts import CompanyProfile, RecommendationResult, TurnResult


class Conversation(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    state_version = models.PositiveIntegerField(default=0)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class Message(models.Model):
    class Role(models.TextChoices):
        USER = "user", "User"
        ASSISTANT = "assistant", "Assistant"

    class Status(models.TextChoices):
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=16, choices=Role.choices)
    content = models.TextField(max_length=20_000)
    idempotency_key = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PROCESSING)
    attempt_count = models.PositiveSmallIntegerField(default=0)
    error_code = models.CharField(max_length=80, blank=True)
    result_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["conversation", "idempotency_key"], name="unique_message_idempotency_key"
            )
        ]
        ordering = ["created_at", "id"]

    def clean(self) -> None:
        if self.status == self.Status.COMPLETED and self.role == self.Role.USER:
            try:
                TurnResult.model_validate(self.result_data)
            except PydanticValidationError as exc:
                raise ValidationError({"result_data": str(exc)}) from exc

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class CompanyProfileSnapshot(models.Model):
    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="profile_snapshots"
    )
    version = models.PositiveIntegerField()
    schema_version = models.CharField(max_length=20, default="1.0")
    data = models.JSONField()
    content_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["conversation", "version"], name="unique_profile_snapshot_version"
            )
        ]
        ordering = ["version"]

    def clean(self) -> None:
        try:
            profile = CompanyProfile.model_validate(self.data)
        except PydanticValidationError as exc:
            raise ValidationError({"data": str(exc)}) from exc
        if profile.schema_version != self.schema_version:
            raise ValidationError({"schema_version": "does not match profile data"})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class RecommendationRecord(models.Model):
    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="recommendation_records"
    )
    profile_snapshot = models.ForeignKey(
        CompanyProfileSnapshot, on_delete=models.CASCADE, related_name="recommendation_records"
    )
    catalog_version = models.CharField(max_length=64)
    input_fingerprint = models.CharField(max_length=64)
    data = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["profile_snapshot", "input_fingerprint"],
                name="unique_recommendation_fingerprint",
            )
        ]

    def clean(self) -> None:
        try:
            result = RecommendationResult.model_validate(self.data)
        except PydanticValidationError as exc:
            raise ValidationError({"data": str(exc)}) from exc
        if result.catalog_version != self.catalog_version:
            raise ValidationError({"catalog_version": "does not match recommendation data"})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class AIExecution(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"

    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="ai_executions"
    )
    message = models.ForeignKey(
        Message, on_delete=models.CASCADE, related_name="ai_executions", null=True, blank=True
    )
    purpose = models.CharField(max_length=50)
    provider = models.CharField(max_length=80)
    model_name = models.CharField(max_length=160)
    prompt_version = models.CharField(max_length=64)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    latency_ms = models.PositiveIntegerField(null=True, blank=True)
    input_tokens = models.PositiveIntegerField(null=True, blank=True)
    output_tokens = models.PositiveIntegerField(null=True, blank=True)
    error_code = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["conversation", "purpose", "created_at"])]


class AISessionMemory(models.Model):
    """
    Gestionnaire de mémoire persistante PostgreSQL pour les sessions de copilote IA.
    Remplace le stockage précaire de fichiers JSON sur disque local (memory_store.py).
    Supporte la boucle Human-in-the-Loop et l'historique conversationnel multi-tours.
    """

    class DecisionStatus(models.TextChoices):
        PENDING = "pending", "En attente"
        APPROVED = "approved", "Validé"
        REJECTED = "rejected", "Rejeté"

    session_id = models.CharField(max_length=120, unique=True, db_index=True)
    # Legacy sessions stay unowned and cannot be claimed through the API.
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                              on_delete=models.CASCADE, related_name="ai_sessions")
    state_version = models.PositiveIntegerField(default=0)
    client_name = models.CharField(max_length=255, default="Compte B2B")
    summary = models.TextField(blank=True, default="")
    messages = models.JSONField(default=list, blank=True)
    reports = models.JSONField(default=list, blank=True)
    decision_status = models.CharField(
        max_length=20, choices=DecisionStatus.choices, default=DecisionStatus.PENDING
    )
    validation_comment = models.TextField(blank=True, default="")
    human_validation_required = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        verbose_name = "Session Mémoire IA"
        verbose_name_plural = "Sessions Mémoires IA"

    def __str__(self) -> str:
        return f"{self.session_id} - {self.client_name} ({self.decision_status})"


class AIDiscoveryJob(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                              related_name="ai_discovery_jobs")
    query = models.CharField(max_length=500)
    status = models.CharField(max_length=16, default="pending", db_index=True,
                              choices=[(s, s) for s in ("pending", "running", "succeeded", "failed")])
    attempts = models.PositiveSmallIntegerField(default=0)
    lease_token = models.UUIDField(null=True, blank=True)
    lease_expires_at = models.DateTimeField(null=True, blank=True)
    result = models.JSONField(default=dict, blank=True)
    error_code = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class AIVectorDocument(models.Model):
    """Database overlay shared by web and ingestion processes; vectors are derived locally."""
    doc_id = models.CharField(primary_key=True, max_length=160)
    document = models.JSONField()
    updated_at = models.DateTimeField(auto_now=True)


class AIMarketSignalReceipt(models.Model):
    """Idempotency key committed in the same transaction as the resulting feed item."""
    fingerprint = models.CharField(primary_key=True, max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)


class CompanyResearchJob(models.Model):
    """Durable association between an authorized Onbora request and a remote v2 job."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                              related_name="company_research_jobs")
    enterprise = models.ForeignKey("sales.Enterprise", on_delete=models.CASCADE,
                                   related_name="research_jobs")
    idempotency_key = models.CharField(max_length=128)
    request_data = models.JSONField(default=dict)
    remote_job_id = models.CharField(max_length=80, blank=True)
    state = models.CharField(max_length=16, default="queued", db_index=True,
        choices=[(s, s) for s in ("queued", "running", "completed", "failed", "cancelled")])
    response_data = models.JSONField(default=dict, blank=True)
    error_code = models.CharField(max_length=80, blank=True)
    error_count = models.PositiveSmallIntegerField(default=0)
    next_poll_at = models.DateTimeField(default=timezone.now)
    lease_token = models.UUIDField(null=True, blank=True)
    lease_expires_at = models.DateTimeField(null=True, blank=True)
    applied_at = models.DateTimeField(null=True, blank=True)
    application_status = models.CharField(max_length=40, blank=True)
    application_diagnostics = models.JSONField(default=dict, blank=True)
    dossier_version = models.PositiveIntegerField(null=True, blank=True)
    ingestion_phase = models.CharField(max_length=16, default='remote')
    attempt_count = models.PositiveIntegerField(default=0)
    replay_of = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='replays')
    remote_request_key = models.CharField(max_length=36, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["owner", "idempotency_key"],
                                               name="unique_company_research_request")]


class AIRun(models.Model):
    """Minimal execution ledger. Never persist prompts, audio or provider bodies."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    purpose = models.CharField(max_length=100)
    correlation_id = models.CharField(max_length=40, blank=True, db_index=True)
    model_name = models.CharField(max_length=160, blank=True)
    policy_version = models.CharField(max_length=40, default='p0.v1')
    status = models.CharField(max_length=24, default='started', db_index=True)
    error_code = models.CharField(max_length=80, blank=True)
    latency_ms = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True)
    prompt_version = models.CharField(max_length=64, blank=True)
    schema_version = models.CharField(max_length=64, blank=True)
    catalog_version = models.CharField(max_length=64, blank=True)
    dossier_version = models.PositiveIntegerField(null=True, blank=True)
    input_reference_ids = models.JSONField(default=list, blank=True)
    output_reference_ids = models.JSONField(default=list, blank=True)
    input_tokens = models.PositiveIntegerField(null=True, blank=True)
    output_tokens = models.PositiveIntegerField(null=True, blank=True)
    cost = models.DecimalField(max_digits=14, decimal_places=6, null=True, blank=True)
    cost_currency = models.CharField(max_length=3, blank=True)
    fallback_mode = models.CharField(max_length=40, blank=True)


class ResearchIngestionAttempt(models.Model):
    job = models.ForeignKey(CompanyResearchJob, on_delete=models.CASCADE, related_name='ingestion_attempts')
    sequence = models.PositiveIntegerField()
    phase = models.CharField(max_length=16)
    status = models.CharField(max_length=20, default='started')
    error_code = models.CharField(max_length=80, blank=True)
    diagnostics = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['job', 'sequence'], name='unique_research_ingestion_attempt')]


class RetrievalIndexRevision(models.Model):
    enterprise = models.ForeignKey('sales.Enterprise', on_delete=models.CASCADE)
    dossier_version = models.PositiveIntegerField()
    fingerprint = models.CharField(max_length=64)
    algorithm = models.CharField(max_length=40, default='bm25.unicode.v1')
    chunks = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['enterprise', 'dossier_version'], name='unique_retrieval_dossier_version')]


class QualificationDecision(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    snapshot = models.ForeignKey('ai_core.DossierSnapshot', on_delete=models.CASCADE)
    policy_version = models.CharField(max_length=64)
    catalog_hash = models.CharField(max_length=64)
    content_hash = models.CharField(max_length=64)
    data = models.JSONField()
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['snapshot', 'policy_version', 'catalog_hash'], name='unique_qualification_decision')]


class DecisionApproval(models.Model):
    decision = models.OneToOneField(QualificationDecision, on_delete=models.CASCADE)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)


class CommercialEvent(models.Model):
    """Idempotent minimal business journal, extended by the later CRM lot."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event_key = models.CharField(max_length=180, unique=True)
    event_type = models.CharField(max_length=60, db_index=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    enterprise = models.ForeignKey('sales.Enterprise', on_delete=models.SET_NULL, null=True)
    source_ref = models.CharField(max_length=160)
    occurred_at = models.DateTimeField(default=timezone.now,null=True,blank=True)
    ingested_at = models.DateTimeField(null=True,blank=True)
    source_system = models.CharField(max_length=40, blank=True)
    external_id = models.CharField(max_length=180, blank=True)
    data = models.JSONField(default=dict, blank=True)
    compensates = models.ForeignKey('self',null=True,blank=True,on_delete=models.PROTECT)

    class Meta:
        constraints=[models.UniqueConstraint(fields=['source_system','external_id'],
            condition=~models.Q(external_id=''),name='unique_commercial_source_event'),
            models.UniqueConstraint(fields=['compensates'],condition=models.Q(compensates__isnull=False),name='unique_event_compensation')]

    def save(self,*args,**kwargs):
        if not self._state.adding: raise ValidationError('append_only_commercial_event')
        if self.ingested_at is None: self.ingested_at=timezone.now()
        return super().save(*args,**kwargs)


class FieldReview(models.Model):
    id = models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    enterprise = models.ForeignKey('sales.Enterprise',on_delete=models.CASCADE)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL,null=True,on_delete=models.SET_NULL)
    document = models.ForeignKey('ai_core.DossierDocument',on_delete=models.CASCADE)
    source_system = models.CharField(max_length=40)
    external_id = models.CharField(max_length=160)
    source_hash = models.CharField(max_length=64)
    base_version = models.PositiveIntegerField()
    revision = models.PositiveIntegerField(default=1)
    proposed = models.JSONField(default=list)
    occurred_at = models.DateTimeField()
    state = models.CharField(max_length=20,default='pending')
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL,null=True,on_delete=models.SET_NULL,related_name='+')
    reviewed_at = models.DateTimeField(null=True)
    acceptance_hash = models.CharField(max_length=64,blank=True)
    result = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints=[models.UniqueConstraint(fields=['source_system','external_id'],name='unique_field_review_source')]


class FieldExchange(models.Model):
    id = models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    review = models.OneToOneField(FieldReview,on_delete=models.CASCADE)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL,null=True,on_delete=models.SET_NULL)
    payload = models.JSONField(default=dict)
    target_fingerprint = models.CharField(max_length=64,blank=True)
    state = models.CharField(max_length=20,default='pending',db_index=True)
    attempts = models.PositiveIntegerField(default=0)
    next_attempt_at = models.DateTimeField(default=timezone.now)
    lease_until = models.DateTimeField(null=True)
    lease_token = models.UUIDField(null=True)
    last_error = models.CharField(max_length=60,blank=True)
    completed_at = models.DateTimeField(null=True)


class RadarProjection(models.Model):
    enterprise = models.ForeignKey('sales.Enterprise', on_delete=models.CASCADE)
    fingerprint = models.CharField(max_length=64)
    dossier_version = models.PositiveIntegerField(default=0)
    policy_version = models.CharField(max_length=40, default='radar.g8.v1')
    # Only references and numeric results; source text is read again on every request.
    data = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['enterprise', 'fingerprint'], name='unique_radar_projection')]


class AccountWatch(models.Model):
    enterprise = models.OneToOneField('sales.Enterprise', on_delete=models.CASCADE)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    job = models.OneToOneField(CompanyResearchJob, null=True, on_delete=models.SET_NULL)
    last_attempt = models.DateTimeField(null=True)
    last_success = models.DateTimeField(null=True)
    next_due = models.DateTimeField(default=timezone.now, db_index=True)
    delay_reason = models.CharField(max_length=60, blank=True)
    failures = models.PositiveIntegerField(default=0)
    state = models.CharField(max_length=20, default='due', db_index=True)
    budget_attempts = models.PositiveIntegerField(default=3)
    budget_started_at = models.DateTimeField(default=timezone.now)
    attempts_in_budget = models.PositiveIntegerField(default=0)
    accepted_facts = models.PositiveIntegerField(default=0)
    request_units = models.PositiveIntegerField(default=0)
    # Monetary cost stays unknown until a provider supplies an attributable bill.


class WatchNotification(models.Model):
    job = models.OneToOneField(CompanyResearchJob, on_delete=models.CASCADE)
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    enterprise = models.ForeignKey('sales.Enterprise', on_delete=models.CASCADE)
    state = models.CharField(max_length=20, default='pending', db_index=True)
    available_at = models.DateTimeField(default=timezone.now)
    delivered_at = models.DateTimeField(null=True)
    dossier_version = models.PositiveIntegerField()
    accepted_facts = models.PositiveIntegerField(default=0)


class CoreRollout(models.Model):
    scope_id = models.CharField(max_length=128, primary_key=True)
    mode = models.CharField(max_length=16, default='off')
    generation = models.PositiveIntegerField(default=0)
    release_id = models.CharField(max_length=64, blank=True)
    cohort = models.JSONField(default=list)
    evidence = models.JSONField(default=dict)
    allow_acquisition = models.BooleanField(default=False)
    allow_exchange = models.BooleanField(default=False)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    changed_at = models.DateTimeField(auto_now=True)


class RolloutTransition(models.Model):
    scope_id = models.CharField(max_length=128)
    generation = models.PositiveIntegerField()
    release_id = models.CharField(max_length=64, blank=True)
    previous_mode = models.CharField(max_length=16)
    mode = models.CharField(max_length=16)
    cohort_hash = models.CharField(max_length=64)
    evidence_hash = models.CharField(max_length=64)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['scope_id','generation'], name='unique_core_rollout_generation')]

    def save(self,*args,**kwargs):
        if not self._state.adding:
            from django.core.exceptions import ValidationError
            raise ValidationError('immutable_rollout_transition')
        return super().save(*args,**kwargs)


class CoreSurfaceMetric(models.Model):
    scope_id = models.CharField(max_length=128)
    release_id = models.CharField(max_length=64,blank=True)
    surface = models.CharField(max_length=40)
    generation = models.PositiveIntegerField(default=0)
    latency_ms = models.PositiveIntegerField()
    status_code = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)


class PilotFeedback(models.Model):
    scope_id = models.CharField(max_length=128)
    release_id = models.CharField(max_length=64,blank=True)
    enterprise = models.ForeignKey('sales.Enterprise', on_delete=models.CASCADE)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    generation = models.PositiveIntegerField()
    usefulness = models.PositiveSmallIntegerField()
    preparation_seconds = models.PositiveIntegerField(null=True)
    disposition = models.CharField(max_length=16)
    reason_code = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class ShadowComparison(models.Model):
    enterprise = models.ForeignKey('sales.Enterprise',on_delete=models.CASCADE)
    release_id = models.CharField(max_length=64)
    fingerprint = models.CharField(max_length=64)
    dossier_version = models.PositiveIntegerField(default=0)
    categories = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints=[models.UniqueConstraint(fields=['enterprise','release_id','fingerprint'],name='unique_shadow_comparison')]


# Account-level persistence is distinct from legacy conversation snapshots.
from .dossier.models import (DossierHead, DossierDocument, DossierPassage, DossierRecord,
    DossierSnapshot, DossierOfferVersion, DossierOfferAlias, DossierDecision)  # noqa: E402, F401
from .forecasting.persistence import ForecastCollectionPolicy,ForecastAnchor,ForecastOutcome  # noqa: E402, F401
