from django.core.management.base import BaseCommand
from apps.ai_core.services.field_exchange import process_exchange


class Command(BaseCommand):
    help='Traite un lot borné d’échanges CRM explicitement autorisés.'

    def add_arguments(self,parser):
        parser.add_argument('--limit',type=int,default=10)

    def handle(self,*args,**options):
        limit=options['limit']
        if not 1<=limit<=100: raise ValueError('Limite entre 1 et 100 requise.')
        count=0
        for _ in range(limit):
            if not process_exchange(): break
            count+=1
        self.stdout.write(f'{count} échange(s) traité(s).')
