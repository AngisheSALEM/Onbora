import json
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from apps.ai_core.dossier.retention import expire_documents


class Command(BaseCommand):
    help = 'Expire derived dossier source copies; dry-run by default.'

    def add_arguments(self, parser):
        parser.add_argument('--actor-id', required=True, type=int)
        parser.add_argument('--limit', type=int, default=100)
        parser.add_argument('--apply', action='store_true')

    def handle(self, *args, **options):
        actor = get_user_model().objects.filter(pk=options['actor_id'], is_active=True).first()
        if not actor or not (actor.is_superuser or actor.role == 'ADMIN') or not 1 <= options['limit'] <= 500:
            raise CommandError('Active administrator and limit between 1 and 500 required.')
        self.stdout.write(json.dumps(expire_documents(actor, limit=options['limit'], dry_run=not options['apply'])))
