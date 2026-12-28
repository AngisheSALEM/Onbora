import json
from unittest.mock import patch

from django.test import TestCase

from accounts.models import User
from kam.models import ProspectDossier
from sales.application.use_cases import GenerateVisitReportWithAIUseCase
from sales.models import Enterprise, VisitPreparation, VisitReport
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
