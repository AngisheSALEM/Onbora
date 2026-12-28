import json
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from apps.ai_core.models import CompanyResearchJob
from apps.ai_core.company_analysis.replay import replay


class Command(BaseCommand):
    help = 'Inspect or enqueue bounded retained-result replay, without a new external collection.'

    def add_arguments(self, parser):
        parser.add_argument('--actor-id', type=int, required=True)
        parser.add_argument('--job-id')
        parser.add_argument('--limit', type=int, default=20)
        parser.add_argument('--apply', action='store_true')

    def handle(self, *args, **options):
        actor = get_user_model().objects.filter(pk=options['actor_id'], is_active=True).first()
        if not actor or not (actor.is_superuser or actor.role == 'ADMIN') or not 1 <= options['limit'] <= 50:
            raise CommandError('Active administrator and limit between 1 and 50 required.')
        query = CompanyResearchJob.objects.exclude(state__in=('queued', 'running')).select_related('owner', 'replay_of')
        if options['job_id']:
            query = query.filter(pk=options['job_id'])
        reports = [replay(job, actor, apply=options['apply']) for job in query.order_by('pk')[:options['limit']]]
        self.stdout.write(json.dumps({'replays': reports, 'new_external_collections': 0}))
