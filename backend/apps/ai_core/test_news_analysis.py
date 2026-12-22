from unittest.mock import Mock, patch
from django.test import TestCase
from kam.models import B2BNewsFeedItem
from sales.models import Enterprise
from .services.news_analysis import enrich_news_item
from .company_analysis.ingestion import _publish_news


class NewsCoreAITests(TestCase):
    def setUp(self):
        self.enterprise = Enterprise.objects.create(name="Kamoa", city="Kolwezi")
        self.item = B2BNewsFeedItem.objects.create(enterprise=self.enterprise,
            title="Kamoa inaugure une centrale solaire", summary="Centrale de 60 MW inaugurée.",
            source_url="https://example.com/news", signal_score=0)
        self.engine = Mock(last_signal_method="ai", last_inference_status={"status": "generated", "model": "test-model"})
        self.engine.score_news.return_value = dict(signal_score=81, signal_strength="STRONG",
            signal_rationale="Investissement industriel à qualifier.", commercial_angle="Connectivité à vérifier.",
            recommended_action="Qualifier les usages du site.", recommended_offer="Solution à qualifier.")

    def test_analysis_is_persisted_without_changing_sourced_content(self):
        original = (self.item.title, self.item.summary, self.item.source_url)
        self.assertEqual(enrich_news_item(self.item, engine=self.engine), "generated")
        self.item.refresh_from_db()
        self.assertEqual((self.item.title, self.item.summary, self.item.source_url), original)
        self.assertEqual(self.item.signal_score, 81)
        self.assertEqual(self.item.recommended_action, "Qualifier les usages du site.")
        self.assertEqual(self.item.lead_offer_analysis["core_ai_news"]["status"], "generated")
        self.assertTrue(self.engine.score_news.call_args.kwargs["use_ai"])
        self.assertEqual(enrich_news_item(self.item, engine=self.engine), "unchanged")
        self.engine.score_news.assert_called_once()

    def test_unavailable_llm_is_recorded_as_rules_fallback(self):
        self.engine.last_signal_method = "rules"
        self.engine.last_inference_status = {"status": "failed", "code": 429}
        self.assertEqual(enrich_news_item(self.item, engine=self.engine), "rules_fallback")
        self.assertEqual(self.item.lead_offer_analysis["core_ai_news"]["error_code"], 429)

    def test_lead_profiles_are_not_rewritten(self):
        self.item.category = "NEW_ACCOUNT"
        self.assertEqual(enrich_news_item(self.item, engine=self.engine), "profile_skipped")
        self.engine.score_news.assert_not_called()

    @patch("apps.ai_core.services.news_analysis.enrich_news_item")
    def test_new_supported_news_goes_through_core_ai_once(self, enrich):
        result = {"evidence": [{"id": "e", "source_id": "s"}],
                  "sources": [{"id": "s", "url": "https://example.com/event", "publisher": "Source"}]}
        facts = [{"field": "news", "statement": "Ouverture d’une usine à Kolwezi.", "evidence_ids": ["e"]}]
        self.assertEqual(_publish_news(self.enterprise, result, facts), 1)
        self.assertEqual(_publish_news(self.enterprise, result, facts), 0)
        enrich.assert_called_once()
