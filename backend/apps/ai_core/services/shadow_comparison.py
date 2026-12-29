"""Read-only source comparison: no acquisition, writer, decision, or commercial effect."""
from collections import Counter
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied,ValidationError
from kam.services.churn_radar_service import ChurnRadarService
from ..models import ShadowComparison
from ..dossier.validation import digest
from .core_rollout import current
from .intelligence_sources import read_accounts
from .canonical_radar import evaluate


def compare_shadow(user,enterprise_ids=None):
    if not user.is_active or (user.role!='ADMIN' and not user.is_superuser):
        raise PermissionDenied('Revue du déploiement réservée à l’administration.')
    rollout=current()
    if not rollout or rollout.mode!='shadow' or rollout.release_id!=settings.ONBORA_CORE_RELEASE_ID:
        raise ValidationError('Une version explicite en mode shadow est requise.')
    accounts=ChurnRadarService.get_user_enterprises(user)
    if rollout.cohort:
        accounts=accounts.filter(pk__in=rollout.cohort)
    if enterprise_ids is not None:
        accounts=accounts.filter(pk__in=enterprise_ids)
    accounts=list(accounts.order_by('pk'))
    sources=read_accounts(user,[a.pk for a in accounts])
    counts=Counter()
    for account in accounts:
        if account.pk not in sources:
            continue
        old=ChurnRadarService.calculate_deterministic_health_score(account)
        new=evaluate(sources[account.pk])
        categories=[]
        if old['health_score'] is not None and new['risk_level']=='UNKNOWN':
            categories.append('legacy_positive_without_canonical_coverage')
        if old['risk_level']!=new['risk_level']:
            categories.append('risk_policy_divergence')
        if new['risk_level']=='CRITICAL':
            categories.append('resolution_priority')
        if not categories: categories.append('no_classification_divergence')
        fingerprint=digest({'canonical':new['signals'],'events':new['event_ids'],'version':new['dossier_version'],
            'legacy_health':old['health_score'],'day':timezone.localdate().isoformat(),'policy':'shadow.g9.v1'})
        with transaction.atomic():
            ShadowComparison.objects.get_or_create(enterprise=account,release_id=rollout.release_id,
                fingerprint=fingerprint,defaults={'dossier_version':new['dossier_version'],'categories':categories})
        counts.update(categories)
    return {'schema_version':'shadow.g9.v1','accounts':len(sources),'categories':dict(counts),
        'business_effects':0,'provider_calls':0,'requires_business_review':bool(counts.get('risk_policy_divergence'))}
