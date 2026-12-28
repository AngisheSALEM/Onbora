import json
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from apps.ai_core.access import visible_enterprises
from apps.ai_core.models import RetrievalIndexRevision
from apps.ai_core.vector_search.canonical import build_index


class Command(BaseCommand):
    help = 'Build a parallel BM25 index from published account dossiers, dry-run by default.'

    def add_arguments(self, parser):
        parser.add_argument('--actor-id', type=int, required=True)
        parser.add_argument('--after-id', type=int, default=0)
        parser.add_argument('--limit', type=int, default=100)
        parser.add_argument('--apply', action='store_true')

    def handle(self, *args, **options):
        actor=get_user_model().objects.filter(pk=options['actor_id'],is_active=True).first()
        if not actor or not (actor.is_superuser or actor.role=='ADMIN') or not 1<=options['limit']<=500:
            raise CommandError('Active administrator and limit 1–500 required.')
        accounts=visible_enterprises(actor).filter(pk__gt=options['after_id'],dossierhead__version__gt=0).order_by('pk')[:options['limit']]
        ids=list(accounts.values_list('pk',flat=True))
        if options['apply']:
            for identifier in ids: build_index(identifier,actor)
        self.stdout.write(json.dumps({'accounts':len(ids),'dry_run':not options['apply'],
            'next_after_id':ids[-1] if ids else None,'index_revisions':RetrievalIndexRevision.objects.count()}))
