import json
from unittest.mock import patch

from django.test import TestCase

from accounts.models import User
from catalog.models import ServiceCatalog
from kam.models import ProspectDossier
from sales.application.use_cases import GenerateVisitReportWithAIUseCase, ToggleLivePackageUseCase
from sales.infrastructure.core_ai_sales_client import CoreAISalesClient
from sales.models import Enterprise, LiveVisitSession, VisitPreparation, VisitReport
from sales.serializers import VisitReportSerializer
from shared.domain.ai_qualification import UNSOURCED_PRICE_FIELDS, TieredPackage
from shared.infrastructure.ai_providers import MockAIQualificationAdapter, UnifiedAIQualificationAdapter
from twin.models import BusinessTwin
from twin.services.roi_calculator_service import ROICalculatorService

TRANSCRIPT = "Le gérant signale des coupures internet répétées et demande une connexion fibre avec secours."
COMPANY = {'name': 'Clinique Test', 'sector': 'Santé', 'approximate_size': '40', 'contact_name': 'Awa'}
GEMINI = 'apps.ai_core.unified_engine.UnifiedCoreAIEngine._call_gemini_json'


class UnsourcedPricesTests(TestCase):
    def prepare(self, enterprise):
        salesperson = User.objects.create_user(username='commercial', password='x', role=User.SALESPERSON)
        return VisitPreparation.objects.create(enterprise=enterprise, salesperson=salesperson)

    def assert_no_price(self, packages):
        self.assertTrue(packages)
        for package in packages:
            values = package if isinstance(package, dict) else vars(package)
            for field in UNSOURCED_PRICE_FIELDS:
                self.assertIsNone(values[field], field)

    def test_fallback_offers_have_no_price(self):
        self.assert_no_price(MockAIQualificationAdapter().qualify_visit(TRANSCRIPT, COMPANY).packages)

    def test_prices_returned_by_the_model_are_ignored(self):
        answer = {
            'bant': {'budget_score': 15}, 'detected_needs': ['Fibre'],
            'packages': [{'tier': 'ESSENTIAL', 'name': 'Fibre Pro', 'monthly_price_usd': 199,
                          'gross_margin_percent': 40, 'roi_percent': 300}],
        }
        with patch(GEMINI, return_value=answer) as call:
            result = UnifiedAIQualificationAdapter().qualify_visit(TRANSCRIPT, COMPANY)
        self.assertEqual([p.name for p in result.packages], ['Fibre Pro'])
        self.assert_no_price(result.packages)
        prompt = call.call_args.args[0]
        self.assertNotIn('prix mensuels réalistes', prompt)
        self.assertNotIn('monthly_price_usd', prompt)

    def test_catalogue_offers_added_without_model_packages_have_no_price(self):
        answer = {'bant': {'budget_score': 15}, 'detected_needs': ['Fibre'], 'packages': []}
        with patch(GEMINI, return_value=answer):
            result = UnifiedAIQualificationAdapter().qualify_visit(TRANSCRIPT, COMPANY)
        self.assert_no_price(result.packages)

    def test_report_dossier_and_twin_have_no_price(self):
        enterprise = Enterprise.objects.create(name='Clinique Test', sector='Santé', approximate_size='40')
        prep = self.prepare(enterprise)
        with patch(GEMINI, return_value=None):
            result = GenerateVisitReportWithAIUseCase().execute((prep.id, TRANSCRIPT, prep.salesperson))
        self.assert_no_price(result.tiered_packages)
        dossier = ProspectDossier.objects.get(pk=result.dossier_id)
        self.assert_no_price(dossier.raw_conversation_data['packages'])
        proposed = json.dumps(BusinessTwin.objects.get(prospect_dossier=dossier).proposed_state, ensure_ascii=False)
        self.assertIn('Prix à confirmer', proposed)
        self.assertNotIn('$', proposed)

    def test_prices_saved_in_old_reports_are_hidden(self):
        enterprise = Enterprise.objects.create(name='Ancien rapport')
        report = VisitReport.objects.create(
            preparation=self.prepare(enterprise),
            original_ai_output={'packages': [{'name': 'Pack', 'monthly_price_usd': 180.0, 'roi_percent': 90}]},
        )
        self.assert_no_price(VisitReportSerializer(report).data['tiered_packages'])

    def test_profitability_is_unknown_without_price(self):
        result = ROICalculatorService.evaluate_package_profitability(TieredPackage('ESSENTIAL', 'Fibre'), 1250)
        self.assertIsNone(result['monthly_net_gain_usd'])
        self.assertIsNone(result['roi_percent'])
        self.assertIsNone(result['is_margin_compliant'])

    def test_live_copilot_offers_have_no_price(self):
        needs = ['roaming', 'internet', 'mail', 'virus', 'serveur', 'téléphone', 'caisse', 'agence']
        proposition = CoreAISalesClient().analyze_live_copilot_turn(' '.join(needs), 'Test', 'Services', [], [])[
            'realtime_proposition']
        self.assertEqual(len(proposition['recommended_packages']), 8)
        self.assertTrue(all(p['monthly_price_usd'] is None for p in proposition['recommended_packages']))
        self.assertIsNone(proposition['estimated_total_monthly_usd'])

    def test_toggle_clears_prices_saved_in_an_open_session(self):
        enterprise = Enterprise.objects.create(name='Session ouverte')
        prep = self.prepare(enterprise)
        LiveVisitSession.objects.create(
            preparation=prep, enterprise=enterprise, salesperson=prep.salesperson, session_status='ACTIVE',
            live_proposition={'recommended_packages': [
                {'service_id': 'fibre', 'monthly_price_usd': 150.0, 'checked': True}]},
        )
        proposition = ToggleLivePackageUseCase().execute((enterprise.id, 'fibre', False, prep.salesperson))[
            'realtime_proposition']
        self.assertEqual(proposition['recommended_packages'],
                         [{'service_id': 'fibre', 'monthly_price_usd': None, 'checked': False}])
        self.assertIsNone(proposition['estimated_total_monthly_usd'])

    def test_catalogue_only_shows_a_price_that_was_entered(self):
        common = {'category': ServiceCatalog.CONNECTIVITY, 'description': 'x', 'benefits': 'x'}
        ServiceCatalog.objects.create(name='Fibre sans prix', **common)
        ServiceCatalog.objects.create(name='Fibre avec prix', technical_requirements={'monthly_price_usd': 99}, **common)
        prices = {s['name']: s['monthly_price'] for s in self.client.get('/api/catalog/services/').json()}
        self.assertIsNone(prices['Fibre sans prix'])
        self.assertEqual(prices['Fibre avec prix'], 99.0)

    def test_roi_endpoint_gives_the_loss_but_no_price(self):
        data = self.client.post('/api/twin/calculate-roi/', {'impacted_employees': 10}).json()
        self.assertGreater(data['coi_metrics']['total_monthly_coi_usd'], 0)
        self.assert_no_price(data['tiered_packages'])
        self.assertIn('Prix à confirmer', data['executive_roi_pitch'])
