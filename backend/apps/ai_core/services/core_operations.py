"""Metadata-only runtime checks and pilot signals; never inspect secret values in output."""
from datetime import timedelta
from pathlib import Path
import os
from math import ceil
from django.conf import settings
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone
from ..models import CoreSurfaceMetric, PilotFeedback, AccountWatch
from .core_rollout import current


def runtime_checks():
    reasons=[]
    pending=MigrationExecutor(connection).migration_plan(MigrationExecutor(connection).loader.graph.leaf_nodes())
    if pending:
        reasons.append('migrations_pending')
    if settings.ONBORA_CORE_ENVIRONMENT!='local':
        if settings.DEBUG or settings.SECRET_KEY.startswith('django-insecure') or len(settings.SECRET_KEY)<32:
            reasons.append('production_security_not_configured')
        if not settings.ALLOWED_HOSTS or '*' in settings.ALLOWED_HOSTS or settings.CORS_ALLOW_ALL_ORIGINS:
            reasons.append('production_origins_not_restricted')
        if connection.vendor!='postgresql':
            reasons.append('durable_postgresql_required')
        if not settings.ONBORA_CORE_INSTANCE_ID or not settings.ONBORA_CORE_RELEASE_ID:
            reasons.append('release_or_instance_missing')
        if not settings.ONBORA_RESEARCH_ACQUISITION_ENABLED:
            reasons.append('strict_transport_required')
        ledger=Path(settings.ONBORA_DOSSIER_WITHDRAWAL_LEDGER).resolve()
        mount=Path(settings.ONBORA_CORE_PERSISTENT_ROOT).resolve() if settings.ONBORA_CORE_PERSISTENT_ROOT else None
        if not mount or not ledger.is_relative_to(mount) or not os.path.ismount(mount):
            reasons.append('durable_withdrawal_ledger_mount_unverified')
        if not mount or not Path(settings.MEDIA_ROOT).resolve().is_relative_to(mount):
            reasons.append('durable_media_storage_unverified')
        if not settings.ONBORA_DOSSIER_REQUIRE_LEDGER or not ledger.is_file():
            reasons.append('withdrawal_ledger_missing')
        else:
            try:
                from ..dossier.withdrawals import withdrawals
                withdrawals()
            except Exception:
                # Validation errors are intentionally returned without their content.
                reasons.append('withdrawal_ledger_invalid')
    return {'schema_version':'runtime.g9.v1','ready':not reasons,'reasons':reasons,
        'pending_migrations':len(pending),'environment':settings.ONBORA_CORE_ENVIRONMENT}


def operational_metrics(hours=24):
    since=timezone.now()-timedelta(hours=hours)
    row=current()
    metrics=CoreSurfaceMetric.objects.filter(scope_id=settings.ONBORA_CORE_INSTANCE_ID,
        release_id=settings.ONBORA_CORE_RELEASE_ID,created_at__gte=since)
    grouped={}
    for surface, latency, status in metrics.values_list('surface','latency_ms','status_code').iterator():
        group=grouped.setdefault(surface,{'latencies':[],'errors':0})
        group['latencies'].append(latency); group['errors']+=int(status>=500)
    for group in grouped.values():
        values=sorted(group.pop('latencies')); n=len(values)
        group.update(samples=n,p95_ms=values[max(0,ceil(.95*n)-1)] if n else None)
        group['error_rate']=group['errors']/n if n else None
    feedback=PilotFeedback.objects.filter(scope_id=settings.ONBORA_CORE_INSTANCE_ID,
        release_id=settings.ONBORA_CORE_RELEASE_ID,created_at__gte=since)
    if row:
        feedback=feedback.filter(generation=row.generation)
    reviews=list(feedback.values('usefulness','preparation_seconds','disposition','reason_code'))
    times=[r['preparation_seconds'] for r in reviews if r['preparation_seconds'] is not None]
    watch=AccountWatch.objects.all()
    alerts=[]
    if any(g['errors'] for g in grouped.values()): alerts.append('surface_errors_detected')
    if watch.filter(state='dead_letter').exists(): alerts.append('watch_dead_letter')
    if watch.filter(next_due__lt=since).exclude(state='running').exists(): alerts.append('watch_overdue')
    return {'schema_version':'monitoring.g9.v1','window_hours':hours,'generation':row.generation if row else 0,
        'surfaces':grouped,'feedback':{'count':len(reviews),'usefulness_mean':sum(r['usefulness'] for r in reviews)/len(reviews) if reviews else None,
            'preparation_seconds_mean':sum(times)/len(times) if times else None,
            'corrections':sum(r['disposition']=='corrected' for r in reviews),
            'rejections':sum(r['disposition']=='rejected' for r in reviews)},'alerts':alerts}
