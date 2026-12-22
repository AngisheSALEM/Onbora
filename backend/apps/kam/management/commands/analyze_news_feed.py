from collections import Counter
from django.core.management.base import BaseCommand
from kam.models import B2BNewsFeedItem
from apps.ai_core.services.news_analysis import enrich_news_item
from apps.ai_core.services.commercial_signal_scorer import CommercialSignalScorerEngine


class Command(BaseCommand):
    help = "Analyze persisted news through Core AI, preserving sourced text and lead profiles."

    def add_arguments(self, parser):
        parser.add_argument("--retry", action="store_true")

    def handle(self, *args, **options):
        engine = CommercialSignalScorerEngine()
        counts = Counter()
        items = B2BNewsFeedItem.objects.exclude(category="NEW_ACCOUNT").select_related("enterprise")
        for item in items.iterator():
            status = enrich_news_item(item, force=options["retry"], engine=engine)
            counts[status] += 1
            self.stdout.write(f"{item.pk}: {status} score={item.signal_score}")
            # A quota error applies to the provider, not to just this card.
            if engine.last_inference_status.get("code") == 429:
                engine._client = None
        self.stdout.write(str(dict(counts)))
