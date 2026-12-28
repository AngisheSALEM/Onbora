from datetime import datetime, timedelta, timezone as datetime_timezone
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User
from kam.models import ChurnRadarAssessment, ChurnRadarSnapshot, KamVisitReport
from kam.services.churn_radar_service import ChurnRadarService
from sales.models import Enterprise


class KamPortfolioSeedTests(APITestCase):
    def setUp(self):
        self.kam = User.objects.create_user(username='kam_demo', role=User.KAM, kam_specialization='PME')
        self.other_kam = User.objects.create_user(username='kam_other', role=User.KAM)
        self.real_account = Enterprise.objects.create(name='Compte existant', assigned_kam=self.kam, incident_count=0)
        call_command('seed_kam_portfolios', kam=self.kam.username, stdout=StringIO())
        self.demo_accounts = Enterprise.objects.filter(crm_id__startswith=f'DEMO-KAM-{self.kam.pk}-')

    def test_seed_is_idempotent_and_preserves_existing_accounts(self):
        counts = (Enterprise.objects.count(), KamVisitReport.objects.count(), ChurnRadarSnapshot.objects.count())
        call_command('seed_kam_portfolios', kam=self.kam.username, stdout=StringIO())
        self.assertEqual(counts, (Enterprise.objects.count(), KamVisitReport.objects.count(), ChurnRadarSnapshot.objects.count()))
        self.real_account.refresh_from_db()
        self.assertEqual(self.real_account.name, 'Compte existant')
        self.assertEqual(self.real_account.incident_count, 0)
        self.assertEqual(self.demo_accounts.count(), 16)
        self.assertFalse(Enterprise.objects.filter(assigned_kam=self.other_kam).exists())

    def test_seed_populates_all_dashboard_cohorts_and_conditional_tabs(self):
        summary = ChurnRadarService.get_portfolio_summary(self.kam)['summary_cards']
        for key in ('high_risk', 'renewals', 'upsell', 'no_action'):
            self.assertGreater(summary[key]['count'], 0, key)
        self.assertGreater(summary['high_risk']['healthy_count'], 0)
        combinations = set()
        for assessment in ChurnRadarAssessment.objects.filter(enterprise__in=self.demo_accounts):
            combinations.add((assessment.risk_level != 'LOW', bool(assessment.upsell_opportunities)))
        self.assertEqual(combinations, {(False, False), (True, False), (False, True), (True, True)})

    def test_account_pages_include_all_accounts_without_cross_kam_leaks(self):
        self.client.force_authenticate(self.kam)
        first = self.client.get('/api/kam/accounts/?page=1&page_size=12')
        second = self.client.get('/api/kam/accounts/?page=2&page_size=12')
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.data['count'], 17)
        self.assertEqual(len(first.data['accounts']), 12)
        self.assertEqual(len(second.data['accounts']), 5)
        self.assertFalse({v['id'] for v in first.data['accounts']} & {v['id'] for v in second.data['accounts']})
        self.client.force_authenticate(self.other_kam)
        self.assertEqual(self.client.get('/api/kam/accounts/').data['accounts'], [])
        enterprise = self.demo_accounts.first()
        self.assertEqual(self.client.get(f'/api/kam/accounts/{enterprise.pk}/radar/').status_code, 404)

    def test_briefing_and_radar_are_available_without_external_ai(self):
        self.client.force_authenticate(self.kam)
        enterprise = self.demo_accounts.first()
        briefing = self.client.get(f'/api/kam/pre-call/{enterprise.pk}/')
        self.assertEqual(briefing.status_code, 200)
        self.assertEqual(briefing.data['ai_summary']['status'], 'available')
        self.assertEqual(briefing.data['ai_inference']['status'], 'not_requested')
        self.assertEqual(briefing.data['enterprise_id'], enterprise.pk)
        radar = self.client.get(f'/api/kam/accounts/{enterprise.pk}/radar/')
        self.assertEqual(radar.status_code, 200)
        self.assertEqual(radar.data['enterprise_id'], enterprise.pk)


class RadarSnapshotCalendarTests(TestCase):
    def test_seed_preserves_snapshot_ids_and_dates_across_timezone_boundaries(self):
        cases = (
            ('Europe/Paris', '2026-12-27T23:30:00+00:00'),
            ('America/New_York', '2026-12-28T01:30:00+00:00'),
            ('Europe/Paris', '2026-10-25T23:30:00+00:00'),
            ('Europe/Paris', '2026-04-01T22:30:00+00:00'),
        )
        for index, (zone, instant) in enumerate(cases):
            with self.subTest(zone=zone, instant=instant), timezone.override(zone):
                kam = User.objects.create_user(username=f'calendar_kam_{index}', role=User.KAM)
                now = datetime.fromisoformat(instant)
                with patch('django.utils.timezone.now', return_value=now):
                    call_command('seed_kam_portfolios', kam=kam.username, stdout=StringIO())
                    snapshots = ChurnRadarSnapshot.objects.filter(enterprise__assigned_kam=kam)
                    before = list(snapshots.order_by('pk').values_list('pk', 'calculated_at'))
                    self.assertEqual(len(before), 80)
                    expected_days = {timezone.localdate(now) - timedelta(days=days) for days in (0, 7, 30, 60, 90)}
                    self.assertEqual({timezone.localdate(at) for _, at in before}, expected_days)
                    call_command('seed_kam_portfolios', kam=kam.username, stdout=StringIO())
                    self.assertEqual(list(snapshots.order_by('pk').values_list('pk', 'calculated_at')), before)

    def test_refresh_reuses_the_snapshot_on_the_same_local_day(self):
        enterprise = Enterprise.objects.create(name='Compte suivi près de minuit')
        with timezone.override('Europe/Paris'):
            for minute in (30, 45):
                now = datetime(2026, 12, 27, 23, minute, tzinfo=datetime_timezone.utc)
                with patch('django.utils.timezone.now', return_value=now):
                    ChurnRadarService.refresh_account_assessment(enterprise, use_ai=False)
            self.assertEqual(enterprise.churn_snapshots.count(), 1)

    def test_refresh_creates_a_snapshot_when_local_day_changes(self):
        enterprise = Enterprise.objects.create(name='Compte passant au lendemain local')
        with timezone.override('Europe/Paris'):
            for hour in (22, 23):
                now = datetime(2026, 12, 27, hour, 30, tzinfo=datetime_timezone.utc)
                with patch('django.utils.timezone.now', return_value=now):
                    ChurnRadarService.refresh_account_assessment(enterprise, use_ai=False)
            snapshots = list(enterprise.churn_snapshots.all())
            self.assertEqual(len(snapshots), 2)
            self.assertEqual({timezone.localdate(item.calculated_at).isoformat() for item in snapshots},
                             {'2026-12-27', '2026-12-28'})


class ChurnReportScoringTests(TestCase):
    def test_critical_pain_uses_the_stored_french_choice(self):
        enterprise = Enterprise.objects.create(name='Client insatisfait', pain_level='Critique')
        score = ChurnRadarService.calculate_deterministic_health_score(enterprise)
        self.assertIn('Insatisfaction client ou signaux de friction opérationnelle détectés', score['risk_reasons'])

    def test_visit_report_summary_is_read_for_customer_dissatisfaction(self):
        kam = User.objects.create_user(username='report_kam', role=User.KAM)
        enterprise = Enterprise.objects.create(name='Client avec rapport', assigned_kam=kam, pain_level='Faible')
        KamVisitReport.objects.create(kam=kam, enterprise=enterprise, executive_summary='Le client signale des coupures et son insatisfaction.')
        score = ChurnRadarService.calculate_deterministic_health_score(enterprise)
        self.assertIn('Insatisfaction client ou signaux de friction opérationnelle détectés', score['risk_reasons'])
