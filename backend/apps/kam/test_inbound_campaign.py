from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from kam.models import B2BNewsFeedItem
from kam.services.inbound_campaigns import QUESTIONS
from sales.models import Enterprise


class InboundCampaignTests(APITestCase):
    def test_hotel_diagnostic_reaches_the_campaign_owner_feed(self):
        users = get_user_model()
        kam = users.objects.create_user(username='inbound-kam', password='test-only', role='KAM')
        other = users.objects.create_user(username='other-kam', password='test-only', role='KAM')
        hotel = Enterprise.objects.create(name='Hôtel Horizon', city='Kinshasa', sector='Hôtellerie')
        url = '/api/kam/inbound/'
        draft = {'title': 'Diagnostic hôtel', 'intro': 'Évaluez votre réseau.', 'published': False}
        self.client.force_authenticate(kam)
        response = self.client.put(url, draft, format='json')
        self.assertEqual(response.status_code, 200)
        public = url + 'public/' + str(response.data['id']) + '/'
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(public).status_code, 404)

        self.client.force_authenticate(kam)
        self.client.put(url, {**draft, 'published': True}, format='json')
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(public).status_code, 200)
        self.assertEqual(self.client.post(public, {'answers': {}}, format='json').status_code, 400)
        diagnostic = self.client.post(public, {'answers': dict.fromkeys(QUESTIONS, 'yes')}, format='json')
        self.assertEqual(diagnostic.status_code, 201)
        self.assertEqual(len(diagnostic.data['recommendations']), 5)
        self.assertFalse(B2BNewsFeedItem.objects.exists())

        request = {'diagnostic_id': str(diagnostic.data['diagnostic_id']), 'company': hotel.name,
                   'person': 'Contact hôtel', 'email': 'reception@example.com', 'consent': False}
        self.assertEqual(self.client.post(public + 'visit/', request, format='json').status_code, 400)
        request['consent'] = True
        for _ in range(2):
            self.assertEqual(self.client.post(public + 'visit/', request, format='json').status_code, 204)
        item = B2BNewsFeedItem.objects.get()
        self.assertEqual(item.enterprise, hotel)
        self.assertEqual(item.priority, 'HIGH')
        qualification = url + 'leads/' + request['diagnostic_id'] + '/'
        feed_url = '/api/kam/feed/?type=WEB_DISCOVERY'

        self.client.force_authenticate(other)
        self.assertEqual(self.client.patch(qualification).status_code, 404)
        self.assertFalse(self.client.get(feed_url).data['results'])

        self.client.force_authenticate(kam)
        feed = self.client.get(feed_url)
        self.assertEqual(str(feed.data['results'][0]['id']), str(item.pk))
        self.assertNotIn(request['email'], str(feed.data))
        self.assertEqual(self.client.patch(qualification).status_code, 204)
        campaign = self.client.get(url).data['campaign']
        self.assertEqual(campaign['leads'][0]['email'], request['email'])
        self.assertEqual(campaign['stats'], {'diagnostics': 1, 'requests': 1, 'qualified': 1, 'portfolio': 0})
