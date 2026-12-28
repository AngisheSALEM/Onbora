from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import connection, close_old_connections
from django.test import TestCase, TransactionTestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.exceptions import NotFound
from rest_framework.test import APIClient
from sales.models import Enterprise, EnterpriseInstalledOffer, SourceObservation, Evidence
from catalog.models import ServiceCatalog
from .access import document_filter_for
from .dossier.models import (DossierHead, DossierDocument, DossierPassage, DossierRecord,
    DossierSnapshot, DossierOfferAlias, DossierDecision)
from .dossier.service import (register_document, register_passage, append_record, publish_dossier,
    get_dossier, register_offer, create_decision, get_decision, DossierConflict, DossierUnavailable)
from .dossier.retention import retire_document, expire_documents
from .dossier.backfill import backfill_account


class DossierTests(TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.enterContext(override_settings(ONBORA_DOSSIER_WITHDRAWAL_LEDGER=str(Path(directory) / 'withdrawals.jsonl')))

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username='dossier-kam', role='KAM')
        cls.other = get_user_model().objects.create_user(username='dossier-other', role='KAM')
        cls.account = Enterprise.objects.create(name='Homonyme', assigned_kam=cls.user)
        cls.hidden = Enterprise.objects.create(name='Homonyme', assigned_kam=cls.other)
        cls.service = ServiceCatalog.objects.create(name='Service', category='CONNECTIVITY', description='Offre', benefits='')

    def doc(self, content='Nous demandons un accès de secours.', **kwargs):
        return register_document(self.account.pk, self.user, expected_version=0, source_key='customer:1',
            content=content, origin='client', access_status='declared', **kwargs)

    def passage(self, doc=None):
        doc = doc or self.doc()
        return register_passage(doc.pk, self.user, expected_version=0, start=0, end=len(doc.content), quote=doc.content)

    def observation(self, key='size', value=3, evidence_ids=None, **kwargs):
        return append_record(self.account.pk, self.user, expected_version=0, key=key, kind='observation',
            data={'field': 'site_count', 'value': value, 'unit': 'count', 'status': 'declared',
                  'evidence_ids': evidence_ids or []}, **kwargs)

    def need(self, evidence=None):
        return append_record(self.account.pk, self.user, expected_version=0, key='need:1', kind='need',
            data={'taxonomy': 'connectivity', 'statement': 'Nous demandons un accès de secours.',
                  'status': 'confirmed' if evidence else 'hypothesis',
                  'confirmation_basis': 'customer_declaration' if evidence else None,
                  'evidence_ids': [str(evidence.pk)] if evidence else []})

    def test_empty_dossier_has_stable_identity_without_fabricated_need(self):
        first = publish_dossier(self.account.pk, self.user, expected_version=0)
        second = publish_dossier(self.account.pk, self.user, expected_version=1)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(get_dossier(self.account.pk, 1, self.user)['records'], [])
        self.assertIsNone(get_dossier(self.account.pk, 1, self.user)['conversion_probability'])

    def test_homonyms_never_merge_and_scope_is_authorized(self):
        publish_dossier(self.account.pk, self.user, expected_version=0)
        publish_dossier(self.hidden.pk, self.other, expected_version=0)
        self.assertNotEqual(DossierHead.objects.get(pk=self.account.pk).canonical_id,
                            DossierHead.objects.get(pk=self.hidden.pk).canonical_id)
        with self.assertRaises(NotFound):
            get_dossier(self.hidden.pk, principal=self.user)

    def test_passage_offsets_are_exact_unicode_codepoints(self):
        doc = self.doc('Équipe : accès réseau')
        passage = register_passage(doc.pk, self.user, expected_version=0, start=9, end=14, quote='accès')
        self.assertEqual(passage.quote, 'accès')
        with self.assertRaises(ValidationError):
            register_passage(doc.pk, self.user, expected_version=0, start=0, end=8, quote='inventé')

    def test_document_reimport_is_idempotent_and_content_changes_version(self):
        doc = self.doc()
        self.assertEqual(self.doc().pk, doc.pk)
        self.assertEqual(self.doc('Nouvelle déclaration').version, 2)

    def test_cross_account_evidence_is_rejected(self):
        passage = self.passage()
        with self.assertRaises(ValidationError):
            append_record(self.hidden.pk, self.other, expected_version=0, key='x', kind='observation',
                data={'field': 'description', 'value': 'x', 'status': 'declared', 'evidence_ids': [str(passage.pk)]})

    def test_unknown_requires_null_and_reason(self):
        for value, reason in ((3, 'unknown'), (None, None)):
            with self.assertRaises(ValidationError):
                append_record(self.account.pk, self.user, expected_version=0, key='x', kind='observation',
                    data={'field': 'site_count', 'value': value, 'status': 'unknown', 'unknown_reason': reason})

    def test_quantities_cannot_drop_units(self):
        with self.assertRaises(ValidationError):
            append_record(self.account.pk, self.user, expected_version=0, key='x', kind='observation',
                data={'field': 'annual_revenue', 'value': 500, 'unit': 'USD/month', 'status': 'declared'})
        with self.assertRaises(ValidationError):
            self.observation(value=2.5)

    def test_confirmation_requires_a_customer_passage(self):
        with self.assertRaises(ValidationError):
            append_record(self.account.pk, self.user, expected_version=0, key='n', kind='need',
                data={'taxonomy': 'cloud', 'statement': 'Besoin supposé', 'status': 'confirmed'})
        self.assertEqual(self.need(self.passage()).data['status'], 'confirmed')

    def test_public_or_legacy_quote_cannot_confirm_customer_need(self):
        doc = register_document(self.account.pk, self.user, expected_version=0, source_key='legacy',
            content='Nous demandons un accès de secours.', origin='legacy', access_status='legacy_excerpt')
        with self.assertRaises(ValidationError):
            self.need(self.passage(doc))

    def test_conflicting_assertions_survive_without_averaging(self):
        one = self.observation()
        two = self.observation(key='other-source', value=7)
        publish_dossier(self.account.pk, self.user, expected_version=0)
        data = get_dossier(self.account.pk, principal=self.user)
        self.assertEqual(len(data['records']), 2)
        self.assertEqual(set(data['contradictions'][0]['record_ids']), {str(one.pk), str(two.pk)})

    def test_expired_and_future_assertions_do_not_become_current(self):
        now = timezone.now()
        self.observation(valid_from=now-timedelta(days=3), valid_until=now-timedelta(days=2))
        self.observation(key='future', valid_from=now+timedelta(days=2))
        publish_dossier(self.account.pk, self.user, expected_version=0)
        self.assertEqual(get_dossier(self.account.pk, principal=self.user)['records'], [])

    def test_versions_are_monotone_and_optimistic_conflicts_do_not_write(self):
        self.observation()
        publish_dossier(self.account.pk, self.user, expected_version=0)
        with self.assertRaises(DossierConflict):
            self.observation(key='stale')
        append_record(self.account.pk, self.user, expected_version=1, expected_revision=1, key='size',
            kind='observation', data={'field': 'site_count', 'value': 4, 'unit': 'count', 'status': 'declared'})
        publish_dossier(self.account.pk, self.user, expected_version=1)
        self.assertEqual(get_dossier(self.account.pk, 1, self.user)['records'][0]['data']['value'], 3)
        self.assertEqual(get_dossier(self.account.pk, 2, self.user)['records'][0]['data']['value'], 4)

    def test_historical_revision_cannot_be_mutated_via_model_save(self):
        record = self.observation()
        record.data['value'] = 8
        with self.assertRaises(ValidationError):
            record.save()

    def test_publication_failure_rolls_back_head_and_snapshot(self):
        self.observation()
        generation = DossierHead.objects.get(pk=self.account.pk).generation
        with patch('apps.ai_core.dossier.service.DossierSnapshot.objects.create', side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                publish_dossier(self.account.pk, self.user, expected_version=0)
        head = DossierHead.objects.get(pk=self.account.pk)
        self.assertEqual((head.version, head.generation), (0, generation))
        self.assertFalse(DossierSnapshot.objects.exists())

    def test_expired_source_blocks_historical_read(self):
        passage = self.passage()
        self.observation(evidence_ids=[str(passage.pk)])
        publish_dossier(self.account.pk, self.user, expected_version=0)
        DossierDocument.objects.update(expires_at=timezone.now()-timedelta(seconds=1))
        with self.assertRaises(DossierUnavailable):
            get_dossier(self.account.pk, principal=self.user)

    def test_source_groups_are_preserved_without_assuming_independence(self):
        passage = self.passage()
        self.observation(evidence_ids=[str(passage.pk)])
        publish_dossier(self.account.pk, self.user, expected_version=0)
        evidence = get_dossier(self.account.pk, principal=self.user)['evidence'][0]
        self.assertEqual(evidence['source_group'], 'unestablished')

    def test_republished_sources_do_not_promote_a_candidate_to_supported(self):
        ids = []
        for index in range(2):
            doc = register_document(self.account.pk, self.user, expected_version=0, source_key=f'media:{index}',
                content='Communiqué repris.', origin='public', access_status='read', source_group='same-release')
            ids.append(str(self.passage(doc).pk))
        append_record(self.account.pk, self.user, expected_version=0, key='public', kind='observation',
            source_kind='research', data={'field': 'news', 'value': 'Communiqué repris.',
                                         'status': 'candidate', 'evidence_ids': ids})
        publish_dossier(self.account.pk, self.user, expected_version=0)
        data = get_dossier(self.account.pk, principal=self.user)
        self.assertEqual(data['records'][0]['data']['status'], 'candidate')
        self.assertEqual({e['source_group'] for e in data['evidence']}, {'same-release'})

    def test_revocation_during_reassembly_is_checked_again(self):
        from .dossier.service import _read_snapshot
        publish_dossier(self.account.pk, self.user, expected_version=0)
        def reassign(snapshot):
            result = _read_snapshot(snapshot)
            Enterprise.objects.filter(pk=self.account.pk).update(assigned_kam=self.other)
            return result
        with patch('apps.ai_core.dossier.service._read_snapshot', side_effect=reassign):
            with self.assertRaises(NotFound):
                get_dossier(self.account.pk, principal=self.user)

    def test_retention_removes_multiple_expired_sources_and_is_idempotent(self):
        for index in range(2):
            doc = register_document(self.account.pk, self.user, expected_version=0, source_key=f'expire:{index}',
                content=f'Texte {index}', origin='public', access_status='read')
            self.observation(key=f'expire-record:{index}', evidence_ids=[str(self.passage(doc).pk)])
        publish_dossier(self.account.pk, self.user, expected_version=0)
        DossierDocument.objects.update(expires_at=timezone.now()-timedelta(seconds=1))
        self.assertEqual(expire_documents(self.user, dry_run=False)['expired_documents'], 2)
        self.assertEqual(expire_documents(self.user, dry_run=False)['expired_documents'], 0)
        self.assertTrue(all(r['data']['value'] is None for r in get_dossier(self.account.pk, principal=self.user)['records']))

    def test_decision_references_need_snapshot_and_stable_catalogue_version(self):
        need = self.need()
        offer = register_offer(self.service, 'v1', {'name': 'Service'})
        publish_dossier(self.account.pk, self.user, expected_version=0)
        decision = create_decision(self.account.pk, self.user, expected_version=1,
            need_id=need.pk, offer_version_id=offer.pk, policy_version='decision.storage.v1')
        data = get_decision(decision.pk, self.user)
        self.assertEqual(data['action'], 'review_required')
        self.assertEqual(data['service_id'], self.service.pk)
        with self.assertRaises(NotFound):
            get_decision(decision.pk, self.other)

    def test_cross_account_need_cannot_enter_decision(self):
        need = self.need()
        offer = register_offer(self.service, 'v1', {'name': 'Service'})
        snapshot = publish_dossier(self.hidden.pk, self.other, expected_version=0)
        with self.assertRaises(ValidationError):
            DossierDecision.objects.create(enterprise=self.hidden, snapshot=snapshot, need=need,
                offer_version=offer, policy_version='x', data={'action': 'abstain', 'counter_evidence_ids': [], 'conversion_probability': None})

    def test_counter_evidence_must_be_in_the_decision_snapshot(self):
        need = self.need()
        passage = self.passage()
        offer = register_offer(self.service, 'v1', {'name': 'Service'})
        publish_dossier(self.account.pk, self.user, expected_version=0)
        with self.assertRaises(ValidationError):
            create_decision(self.account.pk, self.user, expected_version=1, need_id=need.pk,
                offer_version_id=offer.pk, policy_version='x', counter_evidence_ids=[str(passage.pk)])

    def test_offer_versions_and_aliases_are_explicit(self):
        offer = register_offer(self.service, 'v1', {'name': 'Service'})
        self.assertEqual(register_offer(self.service, 'v1', {'name': 'Service'}).pk, offer.pk)
        with self.assertRaises(ValidationError):
            register_offer(self.service, 'v1', {'name': 'Changed'})
        alias = DossierOfferAlias.objects.create(alias='  Secours  ', offer_version=offer)
        self.assertEqual(alias.alias, 'secours')

    def test_recommendation_is_not_installation_proof(self):
        with self.assertRaises(ValidationError):
            append_record(self.account.pk, self.user, expected_version=0, key='i', kind='installed_service',
                data={'name': 'Service', 'provider': 'UNKNOWN', 'contract_status': 'UNKNOWN', 'provenance': 'verified'})

    def test_backfill_dry_run_then_replay_preserves_human_correction(self):
        self.account.site_count = 2
        self.account.save(update_fields=['site_count'])
        self.assertTrue(backfill_account(self.account, self.user)['dry_run'])
        self.assertFalse(DossierHead.objects.exists())
        first = backfill_account(self.account, self.user, dry_run=False)
        append_record(self.account.pk, self.user, expected_version=first['version'], expected_revision=1,
            key='crm:site_count', kind='observation', data={'field': 'site_count', 'value': 8,
                                                       'unit': 'count', 'status': 'declared'})
        backfill_account(self.account, self.user, dry_run=False)
        repeated = backfill_account(self.account, self.user, dry_run=False)
        self.assertEqual(repeated['created'], 0)
        current = get_dossier(self.account.pk, principal=self.user)['records']
        self.assertEqual(next(r for r in current if r['key'] == 'crm:site_count')['data']['value'], 8)

    def test_backfill_keeps_legacy_review_without_new_documentary_confirmation(self):
        observation = SourceObservation.objects.create(enterprise=self.account, source_type='FIELD_VISIT',
            source_uri='legacy:visit', observed_at=timezone.now(), excerpt_text='Ancien constat', status='VERIFIED')
        Evidence.objects.create(enterprise=self.account, observation=observation, kind='FACT',
            statement='Ancien fait', review_status='CONFIRMED', reviewed_by=self.user)
        backfill_account(self.account, self.user, dry_run=False)
        values = list(DossierRecord.objects.values_list('data', flat=True))
        self.assertIn('legacy_reviewed', [v['status'] for v in values])
        self.assertNotIn('supported', [v['status'] for v in values])

    def test_backfill_installed_service_remains_declared(self):
        EnterpriseInstalledOffer.objects.create(enterprise=self.account, installed_offer_name='Parc', service=self.service)
        backfill_account(self.account, self.user, dry_run=False)
        record = DossierRecord.objects.get(kind='installed_service')
        self.assertEqual(record.data['provenance'], 'declared')
        self.assertEqual(record.data['service_id'], self.service.pk)

    def test_withdrawal_redacts_history_invalidates_index_and_prevents_reimport(self):
        passage = self.passage()
        self.observation(evidence_ids=[str(passage.pk)])
        publish_dossier(self.account.pk, self.user, expected_version=0)
        result = retire_document(passage.document_id, self.user, expected_version=1)
        self.assertEqual(result['version'], 2)
        with self.assertRaises(DossierUnavailable):
            get_dossier(self.account.pk, 1, self.user)
        self.assertIsNone(get_dossier(self.account.pk, 2, self.user)['records'][0]['data']['value'])
        self.assertFalse(document_filter_for(self.user)({'doc_type': 'enterprise_profile', 'metadata': {'enterprise_id': self.account.pk}}))
        with self.assertRaises(ValidationError):
            register_document(self.account.pk, self.user, expected_version=2, source_key='customer:1',
                content='Texte réimporté', origin='client', access_status='declared')

    def test_retention_dry_run_does_not_erase(self):
        doc = self.doc()
        DossierDocument.objects.update(expires_at=timezone.now()-timedelta(seconds=1))
        self.assertEqual(expire_documents(self.user)['expired_documents'], 1)
        doc.refresh_from_db()
        self.assertFalse(doc.erased)

    def test_old_backup_cannot_resurrect_a_withdrawn_source(self):
        from .dossier.withdrawals import replay_withdrawals
        passage = self.passage()
        self.observation(evidence_ids=[str(passage.pk)])
        snapshot = publish_dossier(self.account.pk, self.user, expected_version=0)
        payload = snapshot.data
        retire_document(passage.document_id, self.user, expected_version=1)
        # Reintroduce old snapshot bytes as a restored backup would do. The
        # current independent ledger is deliberately not replaced by that backup.
        DossierSnapshot.objects.filter(pk=snapshot.pk).update(data=payload, redacted=False)
        DossierDocument.objects.filter(pk=passage.document_id).update(erased=False)
        for record in payload['records']:
            DossierRecord.objects.filter(pk=record['id']).update(data=record['data'])
        DossierHead.objects.filter(pk=self.account.pk).update(privacy_generation=0)
        with self.assertRaises(DossierUnavailable):
            get_dossier(self.account.pk, 1, self.user)
        self.assertFalse(document_filter_for(self.user)({'doc_type': 'enterprise_profile',
            'metadata': {'enterprise_id': self.account.pk}}))
        self.assertEqual(replay_withdrawals(self.user), 1)
        self.assertEqual(replay_withdrawals(self.user), 0)

    @override_settings(ONBORA_DOSSIER_REQUIRE_LEDGER=True)
    def test_missing_production_ledger_does_not_silently_allow_reimport(self):
        with self.assertRaises(ValidationError):
            self.doc()

    def test_authorized_get_endpoints_preserve_legacy_routes(self):
        publish_dossier(self.account.pk, self.user, expected_version=0)
        client = APIClient()
        self.assertIn(client.get(f'/api/ai/dossiers/{self.account.pk}/').status_code, (401, 403))
        client.force_authenticate(self.user)
        self.assertEqual(client.get(f'/api/v1/ai/dossiers/{self.account.pk}/versions/1/').status_code, 200)
        client.force_authenticate(self.other)
        self.assertEqual(client.get(f'/api/ai/dossiers/{self.account.pk}/').status_code, 404)

    @override_settings(ONBORA_CORE_INSTANCE_ID='')
    def test_unconfigured_instance_fails_closed(self):
        with self.assertRaises(ValidationError):
            publish_dossier(self.account.pk, self.user, expected_version=0)

    def test_read_queries_do_not_grow_per_evidence(self):
        passage = self.passage()
        self.observation(evidence_ids=[str(passage.pk)])
        publish_dossier(self.account.pk, self.user, expected_version=0)
        with CaptureQueriesContext(connection) as one:
            get_dossier(self.account.pk, principal=self.user)
        for index in range(6):
            append_record(self.account.pk, self.user, expected_version=1, key=f'additional:{index}', kind='observation',
                data={'field': 'note', 'value': str(index), 'status': 'declared', 'evidence_ids': [str(passage.pk)]})
        publish_dossier(self.account.pk, self.user, expected_version=1)
        with CaptureQueriesContext(connection) as many:
            get_dossier(self.account.pk, principal=self.user)
        self.assertEqual(len(one), len(many))


class DossierConcurrencyTests(TransactionTestCase):
    def test_two_writers_cannot_publish_the_same_version_twice(self):
        user = get_user_model().objects.create_user(username='concurrent', role='KAM')
        account = Enterprise.objects.create(name='Concurrent', assigned_kam=user)
        DossierHead.objects.create(enterprise=account)
        locked, release = Event(), Event()
        real_create = DossierSnapshot.objects.create

        def held_create(**kwargs):
            locked.set()
            if not release.wait(5):
                raise RuntimeError('concurrency_test_timeout')
            return real_create(**kwargs)

        def publish():
            close_old_connections()
            actor = get_user_model().objects.get(pk=user.pk)
            try:
                return publish_dossier(account.pk, actor, expected_version=0).version
            except DossierConflict:
                return 'conflict'
            finally:
                close_old_connections()
        with patch('apps.ai_core.dossier.service.DossierSnapshot.objects.create', side_effect=held_create):
            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(publish)
                try:
                    self.assertTrue(locked.wait(5))
                    second = pool.submit(publish)
                    self.assertEqual(second.result(timeout=5), 'conflict')
                finally:
                    release.set()
                results = [first.result(timeout=5)]
        self.assertEqual(results.count(1), 1)
        self.assertEqual(DossierSnapshot.objects.filter(enterprise=account, version=1).count(), 1)
