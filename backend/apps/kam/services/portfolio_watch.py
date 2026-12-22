"""Schedule targeted searches for accounts already in the portfolio."""
from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import Throttled, ValidationError

from apps.ai_core.access import visible_enterprises
from apps.ai_core.company_analysis.jobs import ACTIVE, PORTFOLIO_NEWS_QUESTION, enqueue_research, serialize_research
from apps.ai_core.models import CompanyResearchJob


def enqueue_portfolio_watch(user, enterprise_id=None):
    accounts = visible_enterprises(user).filter(assigned_kam__isnull=False)
    if user.role == 'KAM':
        accounts = accounts.filter(assigned_kam=user)
    if enterprise_id is not None:
        if type(enterprise_id) is not int or enterprise_id < 1:
            raise ValidationError({'detail': 'Compte invalide.'})
        account = get_object_or_404(accounts, pk=enterprise_id)
        accounts = accounts.filter(pk=account.pk)

    existing = CompanyResearchJob.objects.filter(owner=user, enterprise__in=accounts,
                                                 request_data__question=PORTFOLIO_NEWS_QUESTION)
    active = list(existing.filter(state__in=ACTIVE)[:3])
    active_ids = {job.enterprise_id for job in active}
    recent_ids = existing.filter(created_at__gte=timezone.now() - timedelta(hours=24),
                                 state='completed').values('enterprise_id')
    candidates = accounts.exclude(pk__in=active_ids).exclude(pk__in=recent_ids).order_by('pk')
    jobs = []
    invalid = 0
    for account in candidates.iterator():
        if len(active) + len(jobs) >= 3:
            break
        try:
            job = enqueue_research(user, account, operation='refresh', fields=['news', 'projects_partnerships'],
                                   question=PORTFOLIO_NEWS_QUESTION)
        except ValidationError:
            invalid += 1
            continue
        except Throttled:
            break
        jobs.append(job)
    return {'queued': len(jobs), 'invalid_accounts': invalid,
            'jobs': [{'id': item['id'], 'status_url': item['status_url']}
                     for item in map(serialize_research, [*active, *jobs])]}
