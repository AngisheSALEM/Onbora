from unittest.mock import Mock, patch
from datetime import timedelta
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from sales.models import Enterprise, EnterpriseInstalledOffer
from sales.services.data_policy import operational_enterprises
from kam.models import B2BNewsFeedItem
from kam.commercial_intelligence_service import CommercialIntelligenceService
from .access import document_filter_for, visible_enterprises
from .company_analysis.account_context import build_account_context
from .company_analysis.diagnostics import result_diagnostics
from .common.base_engine import BaseAIEngine
from .lead_scoring.models import LeadScoringInput, LeadScoringOutput
from .lead_scoring.service import B2BLeadScoringEngine
from .models import AIRun, CommercialEvent
from .services.commercial_signal_scorer import CommercialSignalScorerEngine
from .services.session_service import AISessionService
from .tools.crm_tools import get_enterprise_profile_tool, get_recent_tickets_and_notes_tool
from .unified_engine import get_unified_core_ai


class P0TrustTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.kam = get_user_model().objects.create_user(username='p0-kam', role='KAM')
        cls.other = get_user_model().objects.create_user(username='p0-other', role='KAM')

    def account(self, **kwargs):
        return Enterprise.objects.create(name='Compte', assigned_kam=self.kam, **kwargs)

    def test_policy_keeps_unmarked_rows_and_excludes_explicit_non_operational_sources(self):
        real = self.account()
        self.account(crm_id='DEMO-KAM-1')
        self.account(existing_crm_data={'demo_seed': 'portfolio'})
        self.account(existing_crm_data={'is_demo': True})
        self.account(existing_crm_data={'environment': 'test'})
        self.assertEqual(list(operational_enterprises().values_list('pk', flat=True)), [real.pk])
        self.assertEqual(list(visible_enterprises(self.kam).values_list('pk', flat=True)), [real.pk])

    def test_new_account_does_not_fabricate_economic_or_infrastructure_values(self):
        account = self.account()
        for field in ('annual_revenue', 'employee_count', 'site_count', 'telecom_budget_monthly'):
            self.assertIsNone(getattr(account, field))
        self.assertEqual(account.pain_level, '')
        self.assertEqual(account.current_connectivity, '')

    def test_context_excludes_marked_installed_services_and_marked_accounts(self):
        account = self.account()
        EnterpriseInstalledOffer.objects.create(enterprise=account, installed_offer_name='Do not publish', is_demo=True)
        self.assertNotIn('Do not publish', build_account_context(account)['text'])
        account.existing_crm_data = {'is_demo': True}
        self.assertEqual(build_account_context(account)['facts'], [])

    def test_financial_unknown_stays_null_even_with_recorded_turnover(self):
        account = self.account(annual_revenue=1000000)
        result = get_unified_core_ai().evaluate_lead_scoring(account)
        self.assertIsNone(result['estimated_mrr_usd'])
        self.assertIsNone(result['conversion_probability'])
        self.assertIsNone(result['lead_score'])
        self.assertEqual(result['score_drivers'], [])

    def test_no_model_call_can_assign_priority_or_probability(self):
        engine = B2BLeadScoringEngine()
        with patch.object(engine, 'call_gemini_json', side_effect=AssertionError('model must not set scores')):
            result = engine.evaluate(LeadScoringInput(company_name='Compte'))
        self.assertIsNone(result.conversion_probability)
        self.assertIsNone(result.lead_score)

    def test_legacy_probability_is_always_neutralized(self):
        result = B2BLeadScoringEngine()._build_fallback(LeadScoringInput(company_name='Compte')).model_dump()
        for value in ('HIGH', 'MEDIUM', 'LOW', 0.95, None):
            self.assertIsNone(LeadScoringOutput.model_validate({**result, 'conversion_probability': value}).conversion_probability)

    def test_old_cached_revenue_and_probability_are_not_served(self):
        self.account(ai_lead_scoring_data={'lead_score': 99, 'conversion_probability': 'HIGH', 'estimated_mrr_usd': 2500})
        data = CommercialIntelligenceService.calculate_lead_scoring(self.kam)
        self.assertEqual(len(data), 1)
        self.assertIsNone(data[0]['estimated_mrr_usd'])
        self.assertIsNone(data[0]['conversion_probability'])
        self.assertIsNone(data[0]['lead_score'])

    def test_registered_category_finance_and_sector_cannot_create_strong_signal(self):
        engine = CommercialSignalScorerEngine()
        for category in ('UNKNOWN', 'EXPANSION', 'FINANCE'):
            result = engine.score_news('Rapport annuel', 'Financement annoncé de 10 millions USD',
                                       category=category, sector='Banque', is_web_discovery=True)
            self.assertEqual(result['signal_score'], 0)
            self.assertEqual(result['signal_strength'], 'WEAK')

    def test_new_feed_item_defaults_are_neutral(self):
        item = B2BNewsFeedItem.objects.create(title='Actualité', enterprise=self.account())
        self.assertEqual(item.category, 'UNKNOWN')
        self.assertEqual(item.signal_score, 0)
        self.assertEqual(item.signal_strength, 'WEAK')

    def test_global_tools_require_principal_and_do_not_cross_portfolios(self):
        Enterprise.objects.create(name='Other', assigned_kam=self.other, contact_name='Private')
        self.assertEqual(get_enterprise_profile_tool('Other')['status'], 'not_found')
        self.assertEqual(get_enterprise_profile_tool('Other', user=self.kam)['status'], 'not_found')
        self.assertEqual(get_recent_tickets_and_notes_tool('Other', user=self.kam)['notes'], [])

    def test_name_resolution_abstains_on_authorized_homonyms(self):
        self.account()
        self.account()
        self.assertEqual(get_enterprise_profile_tool('Compte', user=self.kam)['status'], 'not_found')

    def test_document_access_tracks_assignment_and_provenance(self):
        account = self.account()
        doc = {'doc_type': 'enterprise_profile', 'metadata': {'enterprise_id': account.pk}}
        self.assertTrue(document_filter_for(self.kam)(doc))
        account.assigned_kam = self.other
        account.save()
        self.assertFalse(document_filter_for(self.kam)(doc))

    def test_transcription_and_tool_inventory_reject_anonymous_access(self):
        client = APIClient()
        for path in ('/api/ai/transcribe/', '/api/kam/transcribe/', '/api/v1/ai/transcribe/'):
            self.assertIn(client.post(path, {}).status_code, (401, 403))
        self.assertIn(client.get('/api/ai/tools/').status_code, (401, 403))

    def test_kam_transcription_rejects_client_role(self):
        client = APIClient()
        user = get_user_model().objects.create_user(username='p0-client', role='CLIENT_B2B')
        client.force_authenticate(user)
        self.assertEqual(client.post('/api/kam/transcribe/', {}).status_code, 403)

    def test_sector_api_has_no_historical_curve_when_no_evidence_exists(self):
        self.account(sector='Services')
        client = APIClient()
        client.force_authenticate(self.kam)
        response = client.get('/api/kam/sector-analytics/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['data_status'], 'insufficient_data')
        self.assertNotIn('monthly_history', response.data)

    def test_provider_unavailable_is_a_degraded_audited_run_without_prompt(self):
        engine = BaseAIEngine()
        engine._client = None
        self.assertIsNone(engine.call_gemini_json('private customer text'))
        run = AIRun.objects.latest('created_at')
        self.assertEqual(run.status, 'degraded')
        self.assertEqual(run.error_code, 'provider_unavailable')
        self.assertTrue(run.correlation_id)
        self.assertNotIn('private customer text', str(run.__dict__))

    def test_rejected_json_is_not_recorded_as_a_success(self):
        engine = BaseAIEngine()
        engine._client = Mock()
        with patch('apps.ai_core.common.base_engine.generate_with_budget', return_value=Mock(text='not json')):
            self.assertIsNone(engine.call_gemini_json('private input'))
        self.assertEqual(AIRun.objects.latest('created_at').status, 'degraded')

    def test_human_decision_event_is_atomic_and_idempotent(self):
        AISessionService.get_or_create_session('p0-session', user=self.kam)
        for _ in range(2):
            AISessionService.validate_action('p0-session', 'approved', user=self.kam)
        self.assertEqual(CommercialEvent.objects.filter(event_type='human_action_approved').count(), 1)
        self.assertEqual(CommercialEvent.objects.get().actor_id, self.kam.pk)

    def test_rejection_diagnostics_do_not_turn_missing_identity_into_success(self):
        data = result_diagnostics({'identity': {'status': 'ambiguous'}, 'sources': [], 'facts': []})
        self.assertEqual(data['accepted'], 0)
        self.assertIn('identity_ambiguous', data['reason_codes'])

    def test_unknown_health_does_not_become_a_healthy_score_or_snapshot(self):
        from kam.services.churn_radar_service import ChurnRadarService
        account = self.account()
        result = ChurnRadarService.calculate_deterministic_health_score(account)
        self.assertIsNone(result['health_score'])
        self.assertIsNone(result['days_without_action'])
        ChurnRadarService.refresh_account_assessment(account, use_ai=False)
        self.assertFalse(account.churn_snapshots.exists())
        summary = ChurnRadarService.get_portfolio_summary(self.kam)['summary_cards']['high_risk']
        self.assertEqual(summary['healthy_count'], 0)
        self.assertEqual(summary['unknown_count'], 1)

    def test_comparison_endpoint_does_not_expose_another_kam_account(self):
        own = self.account(sector='Services')
        other = Enterprise.objects.create(name='Private', sector='Services', assigned_kam=self.other)
        client = APIClient()
        client.force_authenticate(self.kam)
        response = client.get(f'/api/kam/comparisons/?enterprise_a={own.pk}&enterprise_b={other.pk}')
        self.assertEqual(response.status_code, 404)
        response = client.get(f'/api/kam/comparisons/?enterprise_a={own.pk}')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(other.pk, [peer['id'] for peer in response.data['sector_peers']])

    def test_request_correlation_is_server_generated(self):
        import uuid
        response = APIClient().get('/api/ai/health/', HTTP_X_REQUEST_ID='untrusted-text')
        self.assertNotEqual(response['X-Request-ID'], 'untrusted-text')
        self.assertEqual(str(uuid.UUID(response['X-Request-ID'])), response['X-Request-ID'])

    def test_declared_incident_does_not_create_an_upsell_or_revenue(self):
        from .churn_radar.models import ChurnRadarInput
        from .churn_radar.service import ChurnRadarEngine
        result = ChurnRadarEngine().analyze(ChurnRadarInput(company_name='Compte',
            recent_interactions_notes='Incident à résoudre', unresolved_incidents_count=1))
        self.assertEqual(result.upsell_opportunities, [])

    def test_post_call_forecasts_are_null_even_when_legacy_provider_values_exist(self):
        from .post_call.models import CRMPayload
        result = CRMPayload(probability=70, estimated_mrr_usd=2500, next_step='Découverte', next_followup_date='2026-12-29')
        self.assertIsNone(result.probability)
        self.assertIsNone(result.estimated_mrr_usd)

    def test_strategic_brief_has_no_unrecorded_contract_or_stakeholder(self):
        from kam.services.briefing_service import serialize_enterprise_to_kam_visit
        result = serialize_enterprise_to_kam_visit(self.account())['briefing']
        self.assertEqual(result['orange_relationship']['active_contracts'], [])
        self.assertIsNone(result['orange_relationship']['mrr_current'])
        self.assertEqual(result['stakeholders_mapping'], [])
        self.assertEqual(result['technical_environment']['installed_cloud_telecom_stack'], [])

    def test_research_cannot_apply_after_portfolio_access_is_revoked(self):
        import uuid
        from .models import CompanyResearchJob
        from .company_analysis.ingestion import apply_completed_research
        account = self.account()
        job = CompanyResearchJob.objects.create(owner=self.kam, enterprise=account,
            idempotency_key='revoked', state='running', lease_token=uuid.uuid4(),
            lease_expires_at=timezone.now() + timedelta(seconds=60))
        account.assigned_kam = self.other
        account.save(update_fields=['assigned_kam'])
        apply_completed_research(job, {})
        job.refresh_from_db()
        self.assertEqual(job.state, 'failed')
        self.assertEqual(job.error_code, 'research_access_revoked')
        self.assertIsNone(job.lease_token)
        self.assertIsNone(job.applied_at)
        self.assertFalse(account.pre_call_briefings.exists())

    def test_old_signal_neutralization_is_reversible_and_preserves_reviewed_results(self):
        import importlib
        from django.apps import apps
        migration = importlib.import_module('kam.migrations.0030_neutralize_unversioned_signal_defaults')
        item = B2BNewsFeedItem.objects.create(title='Source conservée', category='EXPANSION',
            signal_score=90, signal_strength='STRONG', priority='HIGH')
        reviewed = B2BNewsFeedItem.objects.create(title='Revue', signal_score=40,
            lead_offer_analysis={'core_ai_news': {'policy_version': 'signal.p0.v1'}})
        migration.neutralize(apps, None)
        migration.neutralize(apps, None)
        item.refresh_from_db()
        self.assertEqual((item.category, item.signal_score), ('UNKNOWN', 0))
        self.assertEqual(item.title, 'Source conservée')
        reviewed.refresh_from_db()
        self.assertEqual(reviewed.signal_score, 40)
        migration.restore_untouched(apps, None)
        item.refresh_from_db()
        self.assertEqual((item.category, item.signal_score, item.signal_strength, item.priority),
            ('EXPANSION', 90, 'STRONG', 'HIGH'))
        self.assertNotIn('_legacy_signal_p0', item.lead_offer_analysis)
