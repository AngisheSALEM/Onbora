"""Analyze all new leads and refresh results as their source facts change."""
from time import sleep

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from apps.ai_core.services.lead_offer_analysis import analyze_lead_offers, evidence_signature, lead_evidence
from kam.models import B2BNewsFeedItem


def analyze_open_leads():
    leads = B2BNewsFeedItem.objects.filter(is_web_discovery=True, is_converted_to_portfolio=False).select_related(
        'enterprise__seed_import',
    ).order_by('pk')
    reviewed = updated = matched = 0
    for lead in leads.iterator(chunk_size=150):
        reviewed += 1
        evidence = lead_evidence(lead)
        signature = evidence_signature(evidence)
        if lead.lead_offer_analysis.get('signature') != signature:
            analysis = analyze_lead_offers(evidence, signature)
            updated += B2BNewsFeedItem.objects.filter(pk=lead.pk, is_web_discovery=True,
                                                      is_converted_to_portfolio=False).update(
                                                          lead_offer_analysis=analysis)
        else:
            analysis = lead.lead_offer_analysis
        matched += int(analysis['status'] == 'ready')
    return reviewed, updated, matched


class Command(BaseCommand):
    help = 'Analyse et enregistre les offres pertinentes pour les nouveaux leads.'

    def add_arguments(self, parser):
        parser.add_argument('--loop', action='store_true')

    def handle(self, *args, loop, **options):
        while True:
            close_old_connections()
            reviewed, updated, matched = analyze_open_leads()
            if not loop or updated:
                self.stdout.write(f'{reviewed} leads analysés, {updated} actualisés, {matched} avec des offres.')
            if not loop:
                return
            sleep(60)
