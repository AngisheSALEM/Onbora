from copy import deepcopy
from datetime import timedelta
import hashlib
from unittest.mock import Mock
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from .test_company_research import observation
from .company_analysis.acquisition_contract import fingerprint
from .company_analysis.admission import assess
from .company_analysis.jobs import enqueue_research
from .company_analysis.worker import process_next_research
from .company_analysis.replay import replay
from .dossier.models import DossierRecord
from .models import ResearchIngestionAttempt
from sales.models import Enterprise


def packet(data):
    result = data['result']
    capture = result['evidence'][0]
    text = capture['excerpt']
    signature = hashlib.sha256(text.encode()).hexdigest()
    return {'schema_version': 'acquisition.v1', 'job_id': data['job_id'],
        'subject_hash': fingerprint(result['subject']), 'documents': [{'source_id': capture['source_id'],
            'url': result['sources'][0]['url'], 'version': signature, 'content_hash': signature,
            'text': text, 'read_state': 'read', 'representation': 'retained_normalized_text',
            'collected_at': (timezone.now()-timedelta(minutes=1)).isoformat(),
            'expires_at': (timezone.now()+timedelta(days=1)).isoformat(), 'mime_type': 'text/html'}],
        'passages': [{'evidence_id': capture['id'], 'source_id': capture['source_id'],
                      'start': 0, 'end': len(text), 'quote': text}], 'reason_codes': [], 'partial': False}


class G3Tests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='g3', role='KAM')
        self.admin = get_user_model().objects.create_user(username='g3-admin', role='ADMIN')
        self.account = Enterprise.objects.create(name='Entreprise Démonstration Onbora', city='Kinshasa',
            website='https://example.com', assigned_kam=self.user)
        self.data = observation()

    def test_absent_document_never_promotes_candidate(self):
        result = assess(self.data['result'])
        self.assertEqual(result['diagnostics']['accepted'], 0)

    def test_exact_retained_passage_admits_only_literal_values(self):
        result = assess(self.data['result'], packet(self.data), remote_job_id=self.data['job_id'])
        self.assertEqual(len(result['accepted']), 2)

    def test_wrong_offsets_and_hash_are_rejected(self):
        for mutation in ('offset', 'hash', 'expired', 'private_url'):
            proof = packet(self.data)
            data = deepcopy(self.data)
            if mutation == 'offset': proof['passages'][0]['start'] = 1
            if mutation == 'hash': proof['documents'][0]['content_hash'] = '0'*64
            if mutation == 'expired': proof['documents'][0]['expires_at'] = (timezone.now()-timedelta(days=2)).isoformat()
            if mutation == 'private_url':
                proof['documents'][0]['url'] = data['result']['sources'][0]['url'] = 'https://127.0.0.1/'
            self.assertEqual(assess(data['result'], proof, remote_job_id=data['job_id'])['diagnostics']['accepted'], 0)

    def test_source_withdrawal_blocks_admission(self):
        proof = packet(self.data)
        key = 'public-source:' + hashlib.sha256(proof['documents'][0]['url'].encode()).hexdigest()
        result = assess(self.data['result'], proof, remote_job_id=self.data['job_id'], withdrawn_keys={key})
        self.assertEqual(result['diagnostics']['accepted'], 0)

    @override_settings(ONBORA_RESEARCH_ACQUISITION_ENABLED=True)
    def test_two_phase_worker_materializes_proofs_without_extra_creation(self):
        job = enqueue_research(self.user, self.account)
        client = Mock()
        client.create.return_value = (self.data, 1)
        client.acquisition.return_value = (packet(self.data), 1)
        process_next_research(client)
        job.refresh_from_db()
        self.assertEqual(job.ingestion_phase, 'documents')
        client.acquisition.assert_not_called()
        process_next_research(client)
        job.refresh_from_db()
        self.assertEqual(job.state, 'completed', job.error_code)
        self.assertEqual(job.application_diagnostics['accepted'], 2)
        self.assertEqual(DossierRecord.objects.filter(data__status='supported').count(), 2)
        self.assertEqual(ResearchIngestionAttempt.objects.filter(job=job).count(), 2)
        client.create.assert_called_once()

    def test_replay_dry_run_and_saved_replay_do_not_collect_again(self):
        job = enqueue_research(self.user, self.account)
        client = Mock()
        client.create.return_value = (self.data, 1)
        process_next_research(client)
        job.refresh_from_db()
        before = job.replays.count()
        self.assertTrue(replay(job, self.admin)['eligible'])
        self.assertEqual(job.replays.count(), before)
        result = replay(job, self.admin, apply=True)
        self.assertIn('replay_id', result)
        process_next_research(client)
        client.create.assert_called_once()

    def test_version_change_during_collection_is_not_overwritten(self):
        from .dossier.service import publish_dossier
        job = enqueue_research(self.user, self.account)
        publish_dossier(self.account.pk, self.user, expected_version=0)
        client = Mock()
        client.create.return_value = (self.data, 1)
        process_next_research(client)
        job.refresh_from_db()
        self.assertEqual(job.error_code, 'dossier_version_conflict')
