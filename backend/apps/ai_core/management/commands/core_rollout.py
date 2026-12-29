"""Explicit operator transition. Off is immediate and never removes business data."""
import json
from pathlib import Path
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from apps.ai_core.services.core_rollout import transition, current


class Command(BaseCommand):
    help='Inspecte ou change le mode du pilote Core, sous preuve et contrôle de génération.'

    def add_arguments(self,parser):
        parser.add_argument('--mode',choices=['off','shadow','pilot','general'])
        parser.add_argument('--user-id',type=int)
        parser.add_argument('--generation',type=int)
        parser.add_argument('--release-id',default='')
        parser.add_argument('--cohort',nargs='*',type=int,default=[])
        parser.add_argument('--evidence',type=Path)
        parser.add_argument('--acquisition',action='store_true')
        parser.add_argument('--exchange',action='store_true')

    def handle(self,*args,**options):
        if options['mode']:
            if not options['user_id'] or options['generation'] is None:
                raise CommandError('Utilisateur administrateur et génération attendue requis.')
            user=get_user_model().objects.get(pk=options['user_id'],is_active=True)
            evidence=json.loads(options['evidence'].read_text(encoding='utf-8')) if options['evidence'] else None
            try:
                row=transition(user,mode=options['mode'],expected_generation=options['generation'],
                    release_id=options['release_id'],cohort=options['cohort'],evidence=evidence,
                    acquisition=options['acquisition'],exchange=options['exchange'])
            except Exception as error:
                from rest_framework.exceptions import APIException
                if isinstance(error,APIException): raise CommandError(str(error.detail)) from None
                raise
        else:
            row=current()
        self.stdout.write(json.dumps({'mode':row.mode if row else 'off','generation':row.generation if row else 0,
            'cohort_size':len(row.cohort) if row else 0,'acquisition':row.allow_acquisition if row else False,
            'exchange':row.allow_exchange if row else False}))
