"""Durable per-account fairness, budgets and terminal research reconciliation."""
from datetime import timedelta
from django.db import transaction
from django.db.models import Count
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, Throttled, ValidationError

from ..access import visible_enterprises
from ..company_analysis.jobs import ACTIVE, PORTFOLIO_NEWS_QUESTION, enqueue_research, serialize_research
from ..models import AccountWatch, CompanyResearchJob, WatchNotification


def synchronize(user):
    accounts = visible_enterprises(user).filter(assigned_kam__isnull=False)
    if user.role == 'KAM':
        accounts = accounts.filter(assigned_kam=user)
    AccountWatch.objects.bulk_create([AccountWatch(enterprise_id=pk, owner_id=owner)
        for pk, owner in accounts.values_list('pk', 'assigned_kam_id').iterator()], ignore_conflicts=True)
    # Assignment changes cannot leave a worker authorized as the previous KAM.
    rows = list(AccountWatch.objects.filter(enterprise__in=accounts).select_related('enterprise'))
    changed = []
    for row in rows:
        if row.owner_id != row.enterprise.assigned_kam_id:
            row.owner_id = row.enterprise.assigned_kam_id
            row.state, row.job_id, row.delay_reason = 'due', None, ''
            changed.append(row)
    AccountWatch.objects.bulk_update(changed, ['owner', 'state', 'job', 'delay_reason'])
    return accounts


def schedule(user, enterprise_id=None, limit=3):
    from .core_rollout import permitted_cohort,cohort_scope
    token=cohort_scope.set(permitted_cohort(effect='acquisition'))
    try:
        accounts = synchronize(user)
    finally:
        cohort_scope.reset(token)
    if enterprise_id is not None:
        if type(enterprise_id) is not int or not accounts.filter(pk=enterprise_id).exists():
            raise NotFound('Compte de veille introuvable.')
        accounts = accounts.filter(pk=enterprise_id)
    now = timezone.now()
    # Recover a crash between a terminal worker write and its finally block.
    for job in CompanyResearchJob.objects.filter(accountwatch__enterprise__in=accounts,
            accountwatch__state='running', state__in=['completed','failed','cancelled']).iterator():
        settle(job)
    jobs, invalid = [], 0
    blocked = set(CompanyResearchJob.objects.filter(state__in=ACTIVE).values('owner_id').annotate(
        total=Count('pk')).filter(total__gte=3).values_list('owner_id',flat=True))
    # No total-account cap: this bound applies only to work started by one tick.
    due = AccountWatch.objects.filter(enterprise__in=accounts, next_due__lte=now,
        state__in=['due', 'waiting', 'circuit_open']).order_by('next_due', 'enterprise_id')
    due.filter(owner_id__in=blocked).update(delay_reason='concurrency_budget')
    for pk, owner_id in due.exclude(owner_id__in=blocked).values_list('pk','owner_id').iterator():
        if len(jobs)>=max(1, min(limit, 20)):
            break
        if owner_id in blocked:
            continue
        with transaction.atomic():
            row = AccountWatch.objects.select_for_update().select_related('owner', 'enterprise').get(pk=pk)
            if row.state not in ('due', 'waiting', 'circuit_open') or row.next_due>now:
                continue
            if not row.owner.is_active:
                row.state, row.delay_reason = 'dead_letter', 'owner_inactive'
                row.save(update_fields=['state','delay_reason'])
                continue
            if row.budget_started_at+timedelta(days=1)<=now:
                row.attempts_in_budget, row.budget_started_at = 0, now
            if row.attempts_in_budget>=row.budget_attempts:
                row.next_due = row.budget_started_at+timedelta(days=1)
                row.delay_reason, row.state = 'budget_exhausted', 'waiting'
                row.save()
                continue
            try:
                job = enqueue_research(row.owner, row.enterprise, operation='refresh',
                    fields=['news', 'projects_partnerships'], question=PORTFOLIO_NEWS_QUESTION)
            except Throttled:
                blocked.add(row.owner_id)
                row.delay_reason = 'concurrency_budget'
                row.save(update_fields=['delay_reason'])
                # Other owners may have free slots; their accounts must remain eligible.
                continue
            except (ValidationError,NotFound) as error:
                row.state, row.delay_reason = 'dead_letter', 'owner_access_revoked' if isinstance(error,NotFound) else 'invalid_identity'
                row.save(update_fields=['state', 'delay_reason'])
                invalid += 1
                continue
            row.job, row.state, row.delay_reason = job, 'running', ''
            row.attempts_in_budget += 1
            row.save()
            jobs.append(job)
    active = list(CompanyResearchJob.objects.filter(owner=user, enterprise__in=accounts,
        state__in=ACTIVE, request_data__question=PORTFOLIO_NEWS_QUESTION))
    jobs = {job.pk: job for job in [*active, *jobs]}
    return {'queued': sum(job.created_at>=now for job in jobs.values()), 'invalid_accounts': invalid,
        'jobs': [{'id': item['id'], 'status_url': item['status_url']} for item in map(serialize_research, jobs.values())],
        'coverage': metrics(user)}


def settle(job):
    if job.state not in ('completed', 'failed', 'cancelled'):
        return
    with transaction.atomic():
        row = AccountWatch.objects.select_for_update().filter(job=job, state='running').first()
        if not row:
            return
        now = timezone.now()
        row.request_units += job.attempt_count
        if job.state == 'completed':
            row.last_success, row.failures = now, 0
            row.next_due, row.state, row.delay_reason = now+timedelta(days=1), 'waiting', ''
            accepted = int(job.application_diagnostics.get('accepted', 0))
            row.accepted_facts += accepted
            if accepted:
                WatchNotification.objects.get_or_create(job=job, defaults={'recipient_id': row.owner_id,
                    'enterprise_id': row.enterprise_id, 'dossier_version': job.application_diagnostics.get('dossier_version', 0),
                    'accepted_facts': accepted})
                transaction.on_commit(deliver_notifications, robust=True)
        else:
            row.failures += 1
            row.state = 'dead_letter' if row.failures>=5 else 'circuit_open' if row.failures>=3 else 'waiting'
            row.delay_reason = 'research_failed'
            row.next_due = now+timedelta(seconds=min(86400, 300*2**row.failures))
        row.save()


def retry(user, enterprise_id):
    if user.role!='ADMIN' and not user.is_superuser:
        raise PermissionDenied('La reprise exige un administrateur.')
    with transaction.atomic():
        row = AccountWatch.objects.select_for_update().get(enterprise_id__in=visible_enterprises(user),
            enterprise_id=enterprise_id)
        if row.state=='running':
            raise ValidationError('Une recherche est déjà en cours.')
        row.state, row.next_due, row.delay_reason, row.failures = 'due', timezone.now(), '', 0
        # A retry does not waive the daily budget.
        row.save(update_fields=['state', 'next_due', 'delay_reason', 'failures'])


def deliver_notifications(limit=20):
    pending = WatchNotification.objects.filter(state='pending', available_at__lte=timezone.now())
    for pk in pending.order_by('available_at', 'pk').values_list('pk', flat=True)[:limit]:
        with transaction.atomic():
            row = WatchNotification.objects.select_for_update().select_related('recipient').get(pk=pk)
            if row.state!='pending':
                continue
            from .intelligence_sources import read_versions
            live = (row.enterprise_id,row.dossier_version) in read_versions(
                row.recipient, [(row.enterprise_id,row.dossier_version)])
            row.state = 'delivered' if live else 'cancelled'
            row.delivered_at = timezone.now() if live else None
            row.save(update_fields=['state', 'delivered_at'])


def metrics(user):
    eligible = visible_enterprises(user).filter(assigned_kam__isnull=False)
    rows = list(AccountWatch.objects.filter(enterprise__in=eligible))
    total = eligible.count()
    missing = max(0, total-len(rows))
    now = timezone.now()
    due = [r for r in rows if r.next_due<=now]
    recent = sum(bool(r.last_success and r.last_success>=now-timedelta(days=1)) for r in rows)
    due_cohort = [r for r in rows if r.next_due<=now or
        (r.last_attempt and r.last_attempt>=now-timedelta(days=1)) or
        (r.last_success and r.last_success>=now-timedelta(days=1))]
    due_denominator = len(due_cohort)+missing
    facts, units = sum(r.accepted_facts for r in rows), sum(r.request_units for r in rows)
    return {'eligible': total, 'tracked': len(rows), 'untracked': missing, 'due': len(due)+missing,
        'overdue': sum(r.next_due<now-timedelta(days=1) for r in rows),
        'backlog': sum(r.state!='running' for r in due)+missing, 'dead_letter': sum(r.state=='dead_letter' for r in rows),
        'circuit_open': sum(r.state=='circuit_open' for r in rows), 'failed_attempts': sum(r.failures for r in rows),
        'success_last_24h': recent, 'coverage_last_24h': recent/total if total else None,
        'due_cohort_last_24h': due_denominator, 'due_coverage_last_24h': recent/due_denominator if due_denominator else None,
        'accepted_facts': facts, 'request_units': units,
        'request_units_per_accepted_fact': units/facts if facts else None,
        'cost_per_accepted_fact': None, 'cost_status': 'billing_unavailable'}
