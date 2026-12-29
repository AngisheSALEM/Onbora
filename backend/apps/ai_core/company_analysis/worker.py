"""One bounded HTTP operation per tick, with persistent scheduling and fenced leases."""
import uuid
from datetime import timedelta

from django.db.models import Q, F
from django.conf import settings
from django.utils import timezone

from ..models import CompanyResearchJob, ResearchIngestionAttempt
from ..dossier.service import DossierConflict
from .http_client import ResearchError, ResearchHTTPClient
from .jobs import ACTIVE
from ..services.core_rollout import effect_cohort, require_effect, RolloutUnavailable


def claim_research():
    now = timezone.now()
    eligible = Q(state__in=ACTIVE, next_poll_at__lte=now) & (
        Q(lease_expires_at__isnull=True) | Q(lease_expires_at__lt=now))
    cohort=effect_cohort('acquisition')
    if cohort is not None:
        eligible &= Q(enterprise_id__in=cohort)
    for pk in CompanyResearchJob.objects.filter(eligible).order_by("next_poll_at").values_list("pk", flat=True)[:20]:
        token = uuid.uuid4()
        if CompanyResearchJob.objects.filter(eligible, pk=pk).update(
                lease_token=token, lease_expires_at=now + timedelta(seconds=60), attempt_count=F('attempt_count')+1):
            return CompanyResearchJob.objects.select_related("enterprise", "owner").get(pk=pk, lease_token=token)
    return None


def process_next_research(client=None):
    job = claim_research()
    if job is None:
        return False
    from ..common.execution_audit import correlation_id
    trace_token = correlation_id.set(str(job.pk))
    owned = CompanyResearchJob.objects.filter(pk=job.pk, lease_token=job.lease_token, state__in=ACTIVE)
    ResearchIngestionAttempt.objects.filter(job=job, status='started').update(status='abandoned',
        error_code='lease_expired', finished_at=timezone.now())
    attempt = ResearchIngestionAttempt.objects.create(job=job, sequence=job.attempt_count, phase=job.ingestion_phase)
    from ..models import AccountWatch
    AccountWatch.objects.filter(job=job, state='running').update(last_attempt=timezone.now())
    try:
        if timezone.now() - job.created_at > timedelta(minutes=5):
            raise ResearchError("research_deadline_exceeded")
        if job.attempt_count > 120:
            raise ResearchError('research_poll_budget_exhausted')
        from ..access import visible_enterprises
        if not job.owner.is_active or not visible_enterprises(job.owner).filter(pk=job.enterprise_id).exists():
            raise ResearchError("research_access_revoked")
        require_effect(job.enterprise_id,'acquisition')
        client = client or ResearchHTTPClient()
        if job.ingestion_phase == 'local':
            from .ingestion import apply_completed_research
            apply_completed_research(job, job.response_data)
            return True
        if job.ingestion_phase == 'documents':
            packet, _ = client.acquisition(job.remote_job_id)
            from .ingestion import apply_completed_research
            apply_completed_research(job, job.response_data, packet)
            return True
        # The stable local UUID survives an unknown POST response and worker restarts.
        data, delay = (client.get(job.remote_job_id) if job.remote_job_id else
                       client.create(job.request_data, job.remote_request_key or str(job.pk)))
        if job.remote_job_id and data["job_id"] != job.remote_job_id:
            raise ResearchError("research_job_mismatch")
        from .ingestion import validate_target
        validate_target(job, data)
        if data["state"] == "completed":
            if settings.ONBORA_RESEARCH_ACQUISITION_ENABLED:
                owned.update(state='running', remote_job_id=data['job_id'], response_data=data,
                    ingestion_phase='documents', next_poll_at=timezone.now(), lease_token=None, lease_expires_at=None,
                    error_count=0, error_code='')
            else:
                from .ingestion import apply_completed_research
                apply_completed_research(job, data)
        else:
            owned.update(state=data["state"], remote_job_id=data["job_id"], response_data=data,
                next_poll_at=timezone.now() + timedelta(seconds=delay), error_count=0,
                error_code=(data.get("error") or {}).get("code", ""),
                lease_token=None, lease_expires_at=None, updated_at=timezone.now())
    except RolloutUnavailable:
        owned.update(state='queued',error_code='rollout_paused',next_poll_at=timezone.now()+timedelta(seconds=30),
            lease_token=None,lease_expires_at=None)
    except ResearchError as exc:
        retries = job.error_count + 1
        owned.update(state=job.state if exc.retryable and retries < 3 else "failed",
            error_count=retries, error_code=exc.code,
            next_poll_at=timezone.now() + timedelta(seconds=exc.retry_after),
            lease_token=None, lease_expires_at=None, updated_at=timezone.now())
        owned.update(application_diagnostics={'schema_version': 'research.admission.g3.v1',
            'outcome': 'technical_failure', 'reason_codes': [exc.code]})
    except DossierConflict:
        owned.update(state='failed', error_code='dossier_version_conflict', lease_token=None, lease_expires_at=None,
            application_diagnostics={'outcome': 'version_conflict', 'reason_codes': ['dossier_version_conflict']})
    except Exception:
        # Do not log provider bodies, credentials, or application records.
        owned.update(state="failed", error_code="research_processing_failed",
            lease_token=None, lease_expires_at=None, updated_at=timezone.now(),
            application_diagnostics={'outcome': 'technical_failure', 'reason_codes': ['research_processing_failed']})
    finally:
        current = CompanyResearchJob.objects.get(pk=job.pk)
        from ..services.account_watch import settle
        settle(current)
        ResearchIngestionAttempt.objects.filter(pk=attempt.pk).update(
            status=('lease_lost' if current.attempt_count != job.attempt_count else
                current.state if current.state in ('completed', 'failed', 'cancelled') else 'scheduled'),
            error_code=current.error_code, diagnostics=current.application_diagnostics, finished_at=timezone.now())
        correlation_id.reset(trace_token)
    return True
