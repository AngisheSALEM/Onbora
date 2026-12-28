"""Persist only bounded execution metadata; database outages have a log fallback."""
import logging
import time
import uuid
from contextvars import ContextVar
from django.db import DatabaseError, transaction
from django.utils import timezone

logger = logging.getLogger(__name__)
correlation_id = ContextVar('ai_correlation_id', default='')


def begin_run(purpose, model):
    from ..models import AIRun
    run_id = uuid.uuid4()
    try:
        with transaction.atomic():
            AIRun.objects.create(id=run_id, purpose=purpose[:100], model_name=model[:160],
                                 correlation_id=correlation_id.get() or str(run_id))
    except DatabaseError:
        logger.warning('AI audit unavailable; run=%s', run_id)
    return run_id, time.monotonic()


def finish_run(token, status, model, error_code=''):
    from ..models import AIRun
    run_id, started = token
    try:
        with transaction.atomic():
            AIRun.objects.filter(pk=run_id).update(status=status, model_name=str(model)[:160],
                error_code=str(error_code or '')[:80], latency_ms=max(0, int((time.monotonic()-started)*1000)),
                completed_at=timezone.now())
    except DatabaseError:
        logger.warning('AI audit unavailable; run=%s status=%s', run_id, status)
