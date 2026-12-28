from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from apps.ai_core.dossier.withdrawals import replay_withdrawals


class Command(BaseCommand):
    help = 'Replay the current independent source-withdrawal ledger before reopening a restored service.'

    def add_arguments(self, parser):
        parser.add_argument('--actor-id', required=True, type=int)

    def handle(self, *args, **options):
        actor = get_user_model().objects.filter(pk=options['actor_id'], is_active=True).first()
        if not actor or not (actor.is_superuser or actor.role == 'ADMIN'):
            raise CommandError('An active administrator is required.')
        self.stdout.write(str(replay_withdrawals(actor)))
