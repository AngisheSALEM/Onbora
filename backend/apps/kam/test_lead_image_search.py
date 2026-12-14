from datetime import timedelta
from unittest.mock import patch

from asgiref.sync import sync_to_async
from asgiref.testing import ApplicationCommunicator
from django.test import TestCase, TransactionTestCase
from rest_framework.authtoken.models import Token

from accounts.models import User
from django.utils import timezone

from kam.lead_photo_socket import lead_photo_socket
from kam.models import B2BNewsFeedItem
from kam.serializers import B2BNewsFeedItemSerializer
from kam.services.lead_image_search import refresh_lead_photos, select_photo


class LeadImageSearchTests(TestCase):
    def setUp(self):
        self.lead = B2BNewsFeedItem.objects.create(
            title='Fiche entreprise', summary='Activité hôtelière', is_web_discovery=True,
            discovered_company_name='Établissements Favour', discovered_location='Kongo-Central',
        )
        self.photo = 'https://encrypted-tbn0.gstatic.com/images?q=abc'
        self.source = 'https://annuaire.example/favour'

    def test_photo_requires_identity_location_or_official_domain(self):
        row = {'title': 'Établissements Favour au Kongo-Central', 'link': self.source, 'thumbnail': self.photo}
        self.assertEqual(select_photo(self.lead, [row]), (self.photo, self.source))
        cached_photo = 'https://serpapi.com/searches/0123abcd/images/abcd0123.jpeg'
        self.assertEqual(select_photo(self.lead, [{**row, 'thumbnail': cached_photo}]), (cached_photo, self.source))
        self.assertIsNone(select_photo(self.lead, [{**row, 'thumbnail': 'https://serpapi.com/search.json?q=abc'}]))
        self.assertIsNone(select_photo(self.lead, [{**row, 'title': 'Établissements Favour Paris'}]))
        self.assertIsNone(select_photo(self.lead, [{**row, 'thumbnail': 'https://gstatic.com.example/abc'}]))
        self.lead.discovered_website = 'favour.example'
        self.assertEqual(select_photo(self.lead, [{
            **row, 'title': 'Favour', 'link': 'https://favour.example/photos/',
        }]), (self.photo, 'https://favour.example/photos/'))

    def test_refresh_is_due_every_24_hours_and_preserves_last_photo(self):
        with patch('kam.services.lead_image_search.search_photo', side_effect=[(self.photo, self.source), None]) as search:
            self.assertEqual(refresh_lead_photos('fixture-key', limit=25), (1, 1))
            self.assertEqual(refresh_lead_photos('fixture-key', limit=25), (0, 0))
            B2BNewsFeedItem.objects.update(photo_checked_at=timezone.now() - timedelta(hours=24, minutes=1))
            self.assertEqual(refresh_lead_photos('fixture-key', limit=25), (1, 0))
        self.assertEqual(search.call_count, 2)
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.company_photo_url, self.photo)
        self.assertEqual(B2BNewsFeedItemSerializer(self.lead).data['company_photo_source_url'], self.source)


class LeadPhotoSocketTests(TransactionTestCase):
    def setUp(self):
        kam = User.objects.create_user(username='lead-photo-kam', role=User.KAM)
        self.token = Token.objects.create(user=kam).key
        self.lead = B2BNewsFeedItem.objects.create(
            title='Hôtel', summary='Profil', is_web_discovery=True,
        )

    async def test_socket_notifies_after_a_photo_changes(self):
        async def application(scope, receive, send):
            await lead_photo_socket(receive, send)

        with patch('kam.lead_photo_socket.POLL_SECONDS', 0.05):
            socket = ApplicationCommunicator(application, {'type': 'websocket'})
            await socket.send_input({'type': 'websocket.connect'})
            self.assertEqual((await socket.receive_output())['type'], 'websocket.accept')
            await socket.send_input({'type': 'websocket.receive', 'text': self.token})
            self.assertIn('lead.photos.updated', (await socket.receive_output())['text'])
            await sync_to_async(B2BNewsFeedItem.objects.filter(pk=self.lead.pk).update)(
                company_photo_url='https://encrypted-tbn0.gstatic.com/images?q=abc',
                photo_changed_at=timezone.now(),
            )
            self.assertIn('lead.photos.updated', (await socket.receive_output())['text'])
            await socket.send_input({'type': 'websocket.disconnect'})
            await socket.wait()
