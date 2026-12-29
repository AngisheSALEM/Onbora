import json
from django.core.management.base import BaseCommand,CommandError
from apps.ai_core.services.core_operations import runtime_checks,operational_metrics


class Command(BaseCommand):
    help='Contrôle la configuration avant démarrage, sans collecte ni modification métier.'

    def add_arguments(self,parser):
        parser.add_argument('--metrics',action='store_true')

    def handle(self,*args,**options):
        result=operational_metrics() if options['metrics'] else runtime_checks()
        self.stdout.write(json.dumps(result))
        if not options['metrics'] and not result['ready']:
            raise CommandError('Les prérequis du runtime ne sont pas satisfaits.')
