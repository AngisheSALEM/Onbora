from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from kam.services.enterprise_comparison_service import EnterpriseComparisonService
from sales.models import AccountProjection, Enterprise, EnterpriseInstalledOffer


class SeedKamComparisonTests(TestCase):
    def setUp(self):
        self.a = Enterprise.objects.create(name='Hôtel A', sector='Hôtellerie, restauration et tourisme')
        self.b = Enterprise.objects.create(name='Hôtel B', sector=self.a.sector)

    def seed(self, **options):
        call_command('seed_kam_comparison', self.a.pk, self.b.pk, stdout=StringIO(), **options)

    @override_settings(DEBUG=True)
    def test_catalog_profiles_produce_comparable_scores_and_can_be_removed(self):
        self.seed()
        ids = list(EnterpriseInstalledOffer.objects.order_by('pk').values_list('pk', flat=True))
        self.seed()
        self.assertEqual(len(ids), 9)
        self.assertEqual(list(EnterpriseInstalledOffer.objects.order_by('pk').values_list('pk', flat=True)), ids)
        self.assertEqual(EnterpriseInstalledOffer.objects.filter(is_demo=True, service__isnull=False).count(), 9)

        with patch.object(EnterpriseComparisonService, 'get_sector_peers_by_sizing', return_value=[]):
            result = EnterpriseComparisonService.compare(self.a.pk, self.b.pk)

        self.assertIsNotNone(result['score_diff'])
        self.assertGreater(result['overall_score_b'], result['overall_score_a'])
        rows = {row['dimension_id']: row for row in result['radar']}
        self.assertEqual((rows['connectivity']['raw_val_a'], rows['connectivity']['raw_val_b']), (100, 200))
        self.assertEqual((rows['equipment']['unit_val_a'], rows['equipment']['unit_val_b']), ('6 SIM', '18 SIM'))
        self.assertTrue(result['meta_a']['has_infrastructure_data'])
        self.assertTrue(result['meta_b']['has_infrastructure_data'])

        real = EnterpriseInstalledOffer.objects.create(enterprise=self.a, installed_offer_name='Contrat CRM')
        self.seed(remove=True)
        self.assertEqual(list(EnterpriseInstalledOffer.objects.values_list('pk', flat=True)), [real.pk])

    @override_settings(DEBUG=True)
    def test_existing_inventory_and_crm_link_prevent_any_write(self):
        offer = EnterpriseInstalledOffer.objects.create(enterprise=self.b, installed_offer_name='Contrat existant')
        with self.assertRaisesMessage(CommandError, 'déjà un parc'):
            self.seed()
        self.assertFalse(self.a.installed_offers.exists())
        offer.delete()
        AccountProjection.objects.create(enterprise=self.b, crm_account_id='crm-100')
        with self.assertRaisesMessage(CommandError, 'sans liaison CRM'):
            self.seed()
        self.assertFalse(EnterpriseInstalledOffer.objects.exists())

    @override_settings(DEBUG=False)
    def test_command_is_disabled_outside_development(self):
        with self.assertRaisesMessage(CommandError, 'SQLite de développement'):
            self.seed()
