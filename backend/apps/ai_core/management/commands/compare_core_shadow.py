import json
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from apps.ai_core.services.shadow_comparison import compare_shadow


class Command(BaseCommand):
    help='Compare les sources V1/V2 sans collecte, modèle ni décision utilisateur.'

    def add_arguments(self,parser):
        parser.add_argument('--user-id',type=int,required=True)
        parser.add_argument('--enterprise-id',type=int,nargs='*')

    def handle(self,*args,**options):
        user=get_user_model().objects.get(pk=options['user_id'],is_active=True)
        self.stdout.write(json.dumps(compare_shadow(user,options['enterprise_id'])))
