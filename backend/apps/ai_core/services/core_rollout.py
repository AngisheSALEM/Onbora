"""Instance-wide kill switch and atomic, evidence-bound cohort transitions."""
from contextlib import contextmanager
from contextvars import ContextVar
from django.conf import settings
from django.db import transaction
from rest_framework.exceptions import PermissionDenied, ValidationError, APIException
from ..dossier.validation import digest
from ..models import CoreRollout, RolloutTransition
from .release_gates import evaluate_evidence

cohort_scope = ContextVar('core_pilot_cohort',default=None)


class RolloutUnavailable(APIException):
    status_code=503
    default_detail='Le suivi du portefeuille est momentanément indisponible.'


def current():
    return CoreRollout.objects.filter(pk=settings.ONBORA_CORE_INSTANCE_ID).first()


def permitted_cohort(*, effect=None):
    row=current()
    if not settings.ONBORA_CORE_V2_ENABLED:
        raise RolloutUnavailable()
    if row is None and settings.ONBORA_CORE_ENVIRONMENT=='local':
        return None
    if not row or row.mode not in ('pilot','general'):
        raise RolloutUnavailable()
    if not settings.ONBORA_CORE_RELEASE_ID or row.release_id!=settings.ONBORA_CORE_RELEASE_ID:
        raise RolloutUnavailable()
    if not settings.ONBORA_RESEARCH_ACQUISITION_ENABLED:
        raise RolloutUnavailable()
    gate=evaluate_evidence(row.evidence,release_id=row.release_id,scope_id=row.scope_id,
        environment=settings.ONBORA_CORE_ENVIRONMENT,cohort_hash=digest(row.cohort))
    if not gate['passed'] or (effect and not getattr(row,'allow_'+effect,False)):
        raise RolloutUnavailable()
    return row.cohort if row.mode=='pilot' else None


def require_effect(enterprise_id,effect):
    cohort=permitted_cohort(effect=effect)
    if cohort is not None and enterprise_id not in cohort:
        raise RolloutUnavailable()


def effect_cohort(effect):
    try:
        return permitted_cohort(effect=effect)
    except RolloutUnavailable:
        return []


@contextmanager
def pilot_scope():
    token=cohort_scope.set(permitted_cohort())
    try:
        yield
    finally:
        cohort_scope.reset(token)


def transition(user, *, mode, expected_generation, release_id='', cohort=None, evidence=None,
               acquisition=False, exchange=False):
    if not user.is_active or (user.role!='ADMIN' and not user.is_superuser):
        raise PermissionDenied('Administration du déploiement requise.')
    if mode not in ('off','shadow','pilot','general'):
        raise ValidationError('Mode de déploiement invalide.')
    cohort=sorted(set(cohort or []))
    if any(type(pk) is not int or pk<1 for pk in cohort):
        raise ValidationError('Cohorte invalide.')
    if mode=='pilot' and not cohort:
        raise ValidationError('Le pilote exige un portefeuille explicite.')
    if mode in ('off','shadow') and (acquisition or exchange):
        raise ValidationError('Ce mode interdit les effets externes.')
    if mode=='shadow' and (not release_id or release_id!=settings.ONBORA_CORE_RELEASE_ID):
        raise ValidationError('La comparaison exige une version de déploiement explicite.')
    if mode in ('pilot','general'):
        from ..access import visible_enterprises
        if visible_enterprises(user).filter(pk__in=cohort).count()!=len(cohort):
            raise ValidationError('Un compte de la cohorte est indisponible.')
        gate=evaluate_evidence(evidence,release_id=release_id,scope_id=settings.ONBORA_CORE_INSTANCE_ID,
            environment=settings.ONBORA_CORE_ENVIRONMENT,cohort_hash=digest(cohort))
        if not gate['passed'] or release_id!=settings.ONBORA_CORE_RELEASE_ID:
            raise ValidationError({'gate':gate,'detail':'Les preuves ne permettent pas la bascule.'})
        if not settings.ONBORA_RESEARCH_ACQUISITION_ENABLED:
            raise ValidationError('Transport documentaire strict requis.')
    with transaction.atomic():
        # Lock the operator and instance; the scope primary key fences concurrent creation.
        from django.contrib.auth import get_user_model
        get_user_model().objects.select_for_update().get(pk=user.pk)
        row,_=CoreRollout.objects.select_for_update().get_or_create(scope_id=settings.ONBORA_CORE_INSTANCE_ID)
        if row.generation!=expected_generation:
            raise ValidationError('Le déploiement a changé ; relisez sa génération.')
        previous=row.mode
        if mode=='general':
            from ..models import PilotFeedback
            from django.utils import timezone
            elapsed=(timezone.now()-row.changed_at).total_seconds()
            if (previous!='pilot' or row.release_id!=release_id or elapsed<24*3600 or not
                    PilotFeedback.objects.filter(scope_id=row.scope_id,release_id=row.release_id,
                        generation=row.generation,actor__is_active=True,actor__role__in=['KAM','KAM_MANAGER']).exclude(actor=user).exists()):
                raise ValidationError('Un pilote observé au moins 24 h et une revue KAM sont requis.')
        row.mode=mode; row.generation+=1; row.release_id=release_id
        row.cohort=cohort; row.evidence=evidence or {}; row.changed_by=user
        row.allow_acquisition=acquisition; row.allow_exchange=exchange
        row.save()
        RolloutTransition.objects.create(scope_id=row.scope_id,generation=row.generation,release_id=release_id,
            previous_mode=previous,mode=mode,cohort_hash=digest(cohort),evidence_hash=digest(evidence or {}),actor=user)
        return row
