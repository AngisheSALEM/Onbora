"""Audit and remove defective news cards while retaining enterprise and lead records."""
from pathlib import Path

from django.core import serializers
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from kam.models import B2BNewsFeedItem
from apps.ai_core.company_analysis.news_content import (
    news_quality_reason, news_headline, normalized_news_text,
)


class Command(BaseCommand):
    help = "Audit news quality; use --apply --backup PATH to remove defective cards."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--backup")

    @transaction.atomic
    def handle(self, *args, **options):
        if options["apply"] and not options["backup"]:
            raise CommandError("--backup is required with --apply")
        rejected, headlines, seen = [], [], set()
        # NEW_ACCOUNT entries describe leads, not news articles.
        news = B2BNewsFeedItem.objects.exclude(category="NEW_ACCOUNT").order_by("created_at", "pk")
        if options["apply"]:
            news = news.select_for_update()
        for item in news:
            text = item.summary or item.title
            reason = news_quality_reason(text)
            key = (item.enterprise_id, item.discovered_company_name, normalized_news_text(text))
            if not reason and key in seen:
                reason = "duplicate_text"
            if reason:
                rejected.append(item)
                self.stdout.write(f"{reason}: {item.pk} {item.title}")
            else:
                seen.add(key)
                if item.title == text[:255] and len(text) > 255:
                    headlines.append(item)
        if options["apply"]:
            backup = Path(options["backup"])
            backup.parent.mkdir(parents=True, exist_ok=True)
            # Do not overwrite an earlier recovery archive.
            with backup.open("x", encoding="utf-8") as stream:
                serializers.serialize("json", rejected + headlines, stream=stream)
            B2BNewsFeedItem.objects.filter(pk__in=[x.pk for x in rejected]).delete()
            for item in headlines:
                item.title = news_headline(item.summary)
            if headlines:
                B2BNewsFeedItem.objects.bulk_update(headlines, ["title"])
        self.stdout.write(f"{'Applied' if options['apply'] else 'Preview'}: {len(rejected)} rejected; {len(headlines)} headlines to repair.")
