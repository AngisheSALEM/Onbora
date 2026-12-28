"""Bounded replay of retained results; never creates another remote collection."""
from django.conf import settings
from django.db import transaction
from rest_framework.exceptions import PermissionDenied
from ..access import require_visible_enterprise, visible_enterprises
from ..dossier.models import DossierHead
from ..models import CompanyResearchJob
from .ingestion import validate_target
from .jobs import ACTIVE


def replay(job, actor, *, apply=False):
    if not actor.is_active or not (actor.is_superuser or actor.role == 'ADMIN'):
        raise PermissionDenied('Administration requise.')
    require_visible_enterprise(actor, job.enterprise_id)
    root = job.replay_of or job
    reason = None
    if not job.owner.is_active or not visible_enterprises(job.owner).filter(pk=job.enterprise_id).exists():
        reason = 'owner_access_revoked'
    elif job.state in ACTIVE or root.replays.filter(state__in=ACTIVE).exists():
        reason = 'already_active'
    elif root.replays.count() >= 3:
        reason = 'replay_budget_exhausted'
    elif not job.remote_job_id:
        reason = 'remote_job_missing_no_new_collection'
    saved = bool(job.response_data.get('state') == 'completed' and job.response_data.get('result'))
    if saved:
        validate_target(job, job.response_data)
    action = ('refetch_retained_evidence' if settings.ONBORA_RESEARCH_ACQUISITION_ENABLED else 'apply_saved_metadata') if saved else 'read_existing_job'
    report = {'job_id': str(job.pk), 'eligible': reason is None, 'reason_code': reason,
              'action': action, 'dry_run': not apply}
    if apply and not reason:
        with transaction.atomic():
            # Serialize replay admission with ordinary per-owner enqueue admission.
            from django.contrib.auth import get_user_model
            get_user_model().objects.select_for_update().get(pk=job.owner_id)
            if root.replays.filter(state__in=ACTIVE).exists() or root.replays.count() >= 3:
                return {**report, 'eligible': False, 'reason_code': 'replay_conflict'}
            if CompanyResearchJob.objects.filter(owner=job.owner, state__in=ACTIVE).count() >= 3:
                return {**report, 'eligible': False, 'reason_code': 'owner_queue_full'}
            phase = ('documents' if settings.ONBORA_RESEARCH_ACQUISITION_ENABLED else 'local') if saved else 'remote'
            child = CompanyResearchJob.objects.create(owner=job.owner, enterprise_id=job.enterprise_id,
                idempotency_key='replay:' + str(root.pk) + ':' + str(root.replays.count()+1),
                request_data=job.request_data, remote_job_id=job.remote_job_id,
                response_data=job.response_data if saved else {}, replay_of=root, ingestion_phase=phase,
                remote_request_key=job.remote_request_key or str(root.pk),
                dossier_version=DossierHead.objects.filter(pk=job.enterprise_id).values_list('version', flat=True).first() or 0)
            report['replay_id'] = str(child.pk)
    return report
