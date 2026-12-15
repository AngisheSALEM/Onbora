from django.test import TestCase

from kam.management.commands.run_lead_offer_analysis import analyze_open_leads
from kam.models import B2BNewsFeedItem
from kam.serializers import B2BNewsFeedItemSerializer


class LeadOfferAnalysisTests(TestCase):
    def test_batch_keeps_source_and_reprocesses_only_changed_open_leads(self):
        lead = B2BNewsFeedItem.objects.create(
            title="Transport routier", summary="Transport routier de marchandises", is_web_discovery=True,
            source_url="https://example.org/activites",
        )
        unknown = B2BNewsFeedItem.objects.create(title="Services", discovered_sector="Transport", is_web_discovery=True)
        converted = B2BNewsFeedItem.objects.create(
            title="Transport routier", is_web_discovery=True, is_converted_to_portfolio=True,
        )
        self.assertEqual(analyze_open_leads(), (2, 2, 1))
        self.assertEqual(analyze_open_leads(), (2, 0, 1))
        for item in (lead, unknown, converted):
            item.refresh_from_db()
        offer = lead.lead_offer_analysis["offers"][0]
        self.assertEqual(offer["service_id"], "essentiel_m2m")
        self.assertEqual(offer["evidence_url"], lead.source_url)
        self.assertIn("Transport routier", offer["evidence"])
        self.assertEqual(B2BNewsFeedItemSerializer(lead).data["lead_offer_names"], [offer["name"]])
        self.assertEqual(unknown.lead_offer_analysis["status"], "needs_qualification")
        self.assertEqual(converted.lead_offer_analysis, {})

        unknown.summary = "Une liaison dédiée avec débit garanti est demandée."
        unknown.save(update_fields=["summary"])
        self.assertEqual(analyze_open_leads(), (2, 1, 2))
        unknown.refresh_from_db()
        self.assertEqual(unknown.lead_offer_analysis["offers"][0]["service_id"], "liaison_specialisee_internet")
