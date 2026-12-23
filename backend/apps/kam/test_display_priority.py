from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from sales.models import Enterprise
from kam.models import B2BNewsFeedItem, KamDisplayPriority
from kam.services.display_priority import display_priorities, prioritize_rows, prioritize_sectors
from kam.services.news_feed_service import B2BNewsFeedService


class KamDisplayPriorityTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='presenter', role='KAM', location='Kinshasa')
        self.other = get_user_model().objects.create_user(username='another-kam', role='KAM')
        self.first = Enterprise.objects.create(name='First account', assigned_kam=self.user)
        self.featured = Enterprise.objects.create(name='Featured account', assigned_kam=self.user)
        self.hidden = Enterprise.objects.create(name='Private account', assigned_kam=self.other)
        self.lead = Enterprise.objects.create(name='Featured lead')
        for position, enterprise in enumerate([self.featured, self.hidden, self.lead]):
            KamDisplayPriority.objects.create(user=self.user, enterprise=enterprise, position=position)
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def make_news(self, enterprise, *, location='Kinshasa', age=0):
        return B2BNewsFeedItem.objects.create(enterprise=enterprise, title=enterprise.name,
            summary='Company information', is_web_discovery=True, discovered_location=location,
            published_at=timezone.now() - timedelta(days=age))

    @patch('kam.views.serialize_enterprise_to_kam_visit', side_effect=lambda ent: {'id': str(ent.pk)})
    def test_accounts_are_prioritized_before_pagination_without_granting_access(self, serialize):
        response = self.api.get('/api/kam/accounts/', {'page': 1, 'page_size': 1})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['accounts'][0]['id'], str(self.featured.pk))
        self.assertNotIn(str(self.hidden.pk), [row['id'] for row in response.data['accounts']])

    def test_feed_priority_precedes_photo_and_date_and_is_paginated(self):
        older = self.make_news(self.lead, age=30)
        self.make_news(self.first)
        self.make_news(self.hidden)
        feed = B2BNewsFeedService.get_feed(self.user, feed_type='WEB_DISCOVERY', limit=1)
        self.assertEqual([item.pk for item in feed['items']], [older.pk])
        self.assertEqual(feed['total_count'], 2)

    def test_filters_still_exclude_a_prioritized_lead(self):
        self.make_news(self.lead, location='Kolwezi')
        local = self.make_news(self.first)
        feed = B2BNewsFeedService.get_feed(self.user, feed_type='WEB_DISCOVERY', local_only=True)
        self.assertEqual([item.pk for item in feed['items']], [local.pk])
        feed = B2BNewsFeedService.get_feed(self.user, feed_type='WEB_DISCOVERY', search='First')
        self.assertEqual([item.pk for item in feed['items']], [local.pk])

    def test_other_users_retain_their_original_order(self):
        older = self.make_news(self.lead, age=30)
        newer_account = Enterprise.objects.create(name='Newer lead')
        newer = self.make_news(newer_account)
        feed = B2BNewsFeedService.get_feed(self.other, feed_type='WEB_DISCOVERY')
        self.assertEqual([item.pk for item in feed['items']], [newer.pk, older.pk])
        self.assertEqual(display_priorities(self.other), {})

    def test_comparison_choices_and_metric_rows_keep_unpinned_order(self):
        rows = [{'id': self.first.pk}, {'id': self.featured.pk}, {'id': self.lead.pk}]
        self.assertEqual(prioritize_rows(rows, display_priorities(self.user)), [rows[1], rows[2], rows[0]])
        metrics = [{'accountId': str(row['id'])} for row in rows]
        self.assertEqual(prioritize_rows(metrics, display_priorities(self.user), key='accountId'),
                         [metrics[1], metrics[2], metrics[0]])
        sectors = [{'sector': 'Other', 'enterprises': [rows[0]], 'leader': rows[0]},
                   {'sector': 'Selected', 'enterprises': [rows[2], rows[1]], 'leader': rows[2]}]
        ordered = prioritize_sectors(sectors, self.user)
        self.assertEqual(ordered[0]['enterprises'], [rows[1], rows[2]])
        self.assertEqual(ordered[0]['leader'], rows[2])
