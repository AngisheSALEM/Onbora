from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient
from sales.models import Enterprise
from .domain.field_capture import capture
from .services.account_tracking import tracking_for
from .services.field_review import prepare_review
from .services.field_validation import validate_review


class CaptureTests(SimpleTestCase):
    def test_stated_values_are_normalised(self):
        for text, expected in (
            ('Le fournisseur actuel est Vodacom.', {'current_provider': 'Vodacom'}),
            ('Leur contrat avec Liquid expire le 30/06/2027.', {'current_provider': 'Liquid', 'contract_end_date': '2027-06-30'}),
            ('Le contrat se termine fin février 2028.', {'contract_end_date': '2028-02-29'}),
            ('L’abonnement court jusqu’au 1er mars 2027.', {'contract_end_date': '2027-03-01'}),
            ('Il faut relier quatre agences.', {'site_count': 4}),
            ('Le client a besoin de 100 Mbps.', {'required_bandwidth': 100}),
            ('Il souhaite 1 Gbps au siège.', {'required_bandwidth': 1000}),
            ('Le budget est de 1.500 USD par mois.', {'telecom_budget_monthly': 1500.0}),
            ('Budget mensuel : 2 000,50 $.', {'telecom_budget_monthly': 2000.5}),
            ('Le client refuse la proposition, trop chère.', {'loss_reason': 'prix'}),
            ('Ils ont résilié à cause des pannes.', {'loss_reason': 'qualite_service'}),
        ):
            self.assertEqual(capture(text), expected, text)

    def test_ambiguous_or_denied_values_are_left_out(self):
        for text in ('Le client utilise Orange Money.', 'Nous avons proposé une offre Orange avec un contrat.',
                'Ils comparent leur fournisseur Airtel et Vodacom.', 'Le contrat n’expire pas le 30/06/2027.',
                'Le contrat a été signé le 30/06/2025 et se termine bientôt.', 'Le contrat expire le 31/02/2027.',
                'Ils ne sont plus clients chez Airtel.', 'Le débit actuel est de 20 Mbps.',
                'Il souhaite passer de 20 Mbps à 100 Mbps.', 'Un financement de 265 millions de dollars.',
                'Le budget annuel est de 5000 USD.', 'Le client refuse la proposition.', 'La liquidité est bonne.'):
            self.assertEqual(capture(text), {}, text)


class StructuredReviewTests(TestCase):
    text = ('Leur fournisseur est Vodacom. Le contrat expire le {end}. Il faut relier 4 sites. '
            'Le client a besoin de 100 Mbps. Le budget est de 1.500 USD par mois.')

    def setUp(self):
        self.user = get_user_model().objects.create_user(username='capture', role='KAM')
        self.end = timezone.localdate()+timedelta(days=60)
        self.account = Enterprise.objects.create(name='Compte terrain', assigned_kam=self.user, site_count=2,
            contract_end_date=timezone.localdate()+timedelta(days=400))
        self.client = APIClient(); self.client.force_authenticate(self.user)

    def prepare(self, text=None):
        return prepare_review(self.account.pk, self.user, text=text or self.text.format(end=f'{self.end:%d/%m/%Y}'))

    def validate(self, draft, rows):
        return validate_review(draft['id'], self.user, revision=draft['revision'], expected_version=draft['base_version'], proposed=rows)

    def values(self, draft):
        return {row['field']: row for row in draft['changes'] if row['kind'] == 'observation'}

    def test_report_becomes_fields_then_account_page_and_tracking(self):
        draft = self.prepare()
        rows = self.values(draft)
        self.assertEqual({field: (row['value'], row['unit']) for field, row in rows.items()}, {
            'current_provider': ('Vodacom', 'text'), 'contract_end_date': (self.end.isoformat(), 'text'),
            'site_count': (4, 'count'), 'required_bandwidth': (100, 'Mbps'), 'telecom_budget_monthly': (1500.0, 'USD/month')})
        self.assertTrue(all(draft['source'][row['start']:row['end']] == row['quote'] for row in rows.values()))
        # Nothing changes before a person keeps the values.
        self.assertIsNone(tracking_for(self.user, [self.account.pk])[self.account.pk][1]['action'])
        self.validate(draft, list(rows.values()))
        data = self.client.get(f'/api/ai/workspace/{self.account.pk}/').data
        items = {item['field']: item for item in data['information']}
        self.assertEqual({field: items[field]['value'] for field in ('current_provider', 'contract_end_date', 'site_count', 'required_bandwidth')},
            {'current_provider': 'Vodacom', 'contract_end_date': f'{self.end:%d/%m/%Y}', 'site_count': 4, 'required_bandwidth': '100 Mbps'})
        self.assertEqual((items['budget_confirmed']['state'], items['budget_confirmed']['value']), ('to_confirm', '1 500 USD par mois'))
        self.assertEqual((data['tracking']['level'], data['tracking']['renewal_days']), ('CRITICAL', 60))
        self.assertEqual(data['tracking']['signals'][0]['source'], 'Compte rendu relu')

    def test_customer_statement_can_support_a_normalised_value(self):
        draft = self.prepare()
        rows = [{**row, 'speaker': 'customer', 'status': 'supported'} for row in self.values(draft).values()]
        self.validate(draft, rows)
        self.assertEqual(self.client.get(f'/api/ai/workspace/{self.account.pk}/').data['radar']['renewal_days'], 60)

    def test_supported_value_must_match_its_sentence(self):
        draft = self.prepare()
        row = {**self.values(draft)['site_count'], 'speaker': 'customer', 'status': 'supported', 'value': 9}
        with self.assertRaises(ValidationError):
            self.validate(draft, [row])

    def test_correction_keeps_a_usable_format(self):
        draft = self.prepare('Le client refuse la proposition, trop chère. Leur contrat expire le 30/06/2027.')
        rows = self.values(draft)
        for field, value in (('loss_reason', 'je ne sais pas'), ('contract_end_date', 'bientôt')):
            with self.assertRaises(ValidationError):
                self.validate(draft, [{**rows[field], 'value': value}])
        self.validate(draft, [{**rows['loss_reason'], 'value': 'delai'}])
        claims = self.client.get(f'/api/ai/workspace/{self.account.pk}/').data['account']['claims']
        self.assertIn('Motif de refus : Délai', [claim['text'] for claim in claims])
