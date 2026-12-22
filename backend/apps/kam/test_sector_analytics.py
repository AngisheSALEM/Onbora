from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from catalog.models import ServiceCatalog
from kam.models import KamVisitReport, SectorOfferEvent
from sales.models import Enterprise, EnterpriseInstalledOffer


class SectorAnalyticsTests(APITestCase):
    def test_counts_distinct_accounts_using_attributable_events(self):
        users = get_user_model()
        kam = users.objects.create_user(username='sector-kam', role='KAM')
        other = users.objects.create_user(username='other-sector-kam', role='KAM')
        client = users.objects.create_user(username='sector-client', role='CLIENT_B2B',
                                           company_name='Hôtel', email='hotel@example.com')
        account = Enterprise.objects.create(name='Hôtel', sector='Hôtellerie', segment='PME', assigned_kam=kam,
                                            contact_email=client.email)
        second = Enterprise.objects.create(name='Deuxième hôtel', sector=account.sector, assigned_kam=kam)
        hidden = Enterprise.objects.create(name='Autre portefeuille', sector=account.sector, assigned_kam=other)
        fibre = ServiceCatalog.objects.create(name='Fibre', category='CONNECTIVITY')
        cloud = ServiceCatalog.objects.create(name='Cloud', category='CLOUD')
        for _ in range(2):
            EnterpriseInstalledOffer.objects.create(enterprise=account, service=fibre, installed_offer_name='Fibre')
        EnterpriseInstalledOffer.objects.create(enterprise=second, service=fibre, installed_offer_name='Fibre',
                                                contract_status='TERMINATED', provider='CONCURRENT')
        EnterpriseInstalledOffer.objects.create(enterprise=second, service=cloud, installed_offer_name='Cloud',
                                                contract_status='TERMINATED')
        for item in (account, second):
            KamVisitReport.objects.create(enterprise=item, kam=kam, confirmed_needs=['Coupures Internet'],
                                          crm_payload={'reviewed_by': kam.pk})
        self.client.force_authenticate(client)
        for _ in range(2):
            self.assertEqual(self.client.get(f'/api/catalog/services/{fibre.pk}/').status_code, 200)
        self.assertEqual(SectorOfferEvent.objects.filter(kind='VIEWED').count(), 1)
        self.client.force_authenticate(kam)
        endpoint = '/api/kam/sector-analytics/'
        for company, service, kind in ((account, fibre, 'PROPOSED'), (second, fibre, 'DECLINED'),
                                       (account, cloud, 'UPSELL')):
            self.assertEqual(self.client.post(endpoint, {'account': company.pk, 'offer': service.pk,
                                                        'kind': kind}, format='json').status_code, 204)
        SectorOfferEvent.objects.create(enterprise=hidden, service=fibre, kind='VIEWED', day=timezone.localdate())
        data = self.client.get(endpoint).data
        self.assertEqual(data['company_count'], 2)
        self.assertEqual(data['chart'], [{'sector': account.sector, 'accounts': 2, 'recorded': 2,
                                         'active': 1, 'terminated': 1, 'upsells': 1}])
        self.assertEqual(data['offers'][0], {'id': fibre.pk, 'name': fibre.name, 'views': 1,
                                           'proposed': 2, 'not_adopted': 1, 'declined': 1,
                                           'active': 1, 'terminated': 0, 'upsells': 0})
        self.assertTrue(any(row['segment'] == 'PME' and row['need'] == 'Coupures Internet' for row in data['needs']))
        data = self.client.get(endpoint, {'offer': fibre.pk}).data
        self.assertEqual(data['chart'], [{'sector': account.sector, 'accounts': 2, 'recorded': 1,
                                         'active': 1, 'terminated': 0, 'upsells': 0}])
        for kind in ('ACTIVATE', 'TERMINATE', 'TERMINATE'):
            self.assertEqual(self.client.post(endpoint, {'account': second.pk, 'offer': fibre.pk,
                                                        'kind': kind}, format='json').status_code, 204)
        self.assertEqual(self.client.get(endpoint, {'offer': fibre.pk}).data['chart'][0]['terminated'], 1)
