"""Single tick or bounded cadence on the same persistent volume as the HTTP service."""
import time
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand,CommandError
from django.db import close_old_connections
from apps.ai_core.services.core_rollout import effect_cohort,RolloutUnavailable
from apps.ai_core.services.account_watch import schedule,deliver_notifications
from apps.ai_core.services.field_exchange import process_exchange
from apps.ai_core.company_analysis.worker import process_next_research


class Command(BaseCommand):
    help='Exécute uniquement les opérations autorisées par le déploiement courant.'

    def add_arguments(self,parser):
        parser.add_argument('--user-id',type=int,required=True)
        parser.add_argument('--loop',action='store_true')

    def handle(self,*args,**options):
        user=get_user_model().objects.get(pk=options['user_id'],is_active=True)
        if user.role!='ADMIN' and not user.is_superuser:
            raise CommandError('Administrateur d’exploitation requis.')
        try:
            while True:
                close_old_connections()
                user.refresh_from_db()
                if not user.is_active or (user.role!='ADMIN' and not user.is_superuser):
                    raise CommandError('Accès d’exploitation révoqué.')
                try:
                    if effect_cohort('acquisition')!=[]:
                        schedule(user,limit=3); process_next_research(); deliver_notifications()
                    if effect_cohort('exchange')!=[]:
                        process_exchange()
                except RolloutUnavailable:
                    pass  # A concurrent off transition pauses work without restarting HTTP.
                if not options['loop']: return
                time.sleep(30)
        except KeyboardInterrupt:
            return
