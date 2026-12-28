"""One bounded watch tick; research HTTP remains in the existing leased worker."""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from apps.ai_core.services.account_watch import deliver_notifications, schedule


class Command(BaseCommand):
    help = 'Planifie les comptes dus et délivre les notifications après commit.'

    def add_arguments(self, parser):
        parser.add_argument('--user-id', required=True, type=int)
        parser.add_argument('--limit', type=int, default=3)

    def handle(self, *args, **options):
        user = get_user_model().objects.get(pk=options['user_id'], is_active=True)
        result = schedule(user, limit=options['limit'])
        deliver_notifications()
        self.stdout.write(str(result['coverage']))
