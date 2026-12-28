import json
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from apps.ai_core.access import visible_enterprises
from apps.ai_core.dossier.backfill import backfill_account


class Command(BaseCommand):
    help = 'Adapt account data to the common dossier. Dry-run by default; bounded restartable batches.'

    def add_arguments(self, parser):
        parser.add_argument('--actor-id', type=int, required=True)
        parser.add_argument('--after-id', type=int, default=0)
        parser.add_argument('--batch-size', type=int, default=100)
        parser.add_argument('--apply', action='store_true')

    def handle(self, *args, **options):
        actor = get_user_model().objects.filter(pk=options['actor_id'], is_active=True).first()
        if not actor or not (actor.is_superuser or actor.role == 'ADMIN'):
            raise CommandError('An active instance administrator is required.')
        if not 1 <= options['batch_size'] <= 500:
            raise CommandError('batch-size must be between 1 and 500.')
        accounts = visible_enterprises(actor).filter(pk__gt=options['after_id']).order_by('pk')[:options['batch_size']]
        report = [backfill_account(account, actor, dry_run=not options['apply']) for account in accounts]
        self.stdout.write(json.dumps({'results': report, 'next_after_id': report[-1]['account'] if report else None}))
