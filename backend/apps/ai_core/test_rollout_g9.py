"""G9 gates and rollback use isolated fixtures, never production approvals."""
from datetime import timedelta
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import Mock,patch
from django.test import TestCase,override_settings
from django.contrib.auth import get_user_model
from django.conf import settings
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework.exceptions import PermissionDenied,ValidationError
from sales.models import Enterprise
from .models import CoreRollout,RolloutTransition,CoreSurfaceMetric,PilotFeedback,ShadowComparison,CompanyResearchJob,CommercialEvent
from .dossier.validation import digest
from .services.core_rollout import transition,permitted_cohort,cohort_scope,RolloutUnavailable,require_effect
from .services.release_gates import evaluate_evidence
from .services.core_operations import operational_metrics,runtime_checks
from .services.shadow_comparison import compare_shadow
from .company_analysis.jobs import enqueue_research
from .company_analysis.worker import process_next_research
from .services.field_exchange import process_exchange

RELEASE='a'*40


def proof(cohort):
    now=timezone.now()
    return {'schema_version':'release.g9.v1','release_id':RELEASE,'scope_id':settings.ONBORA_CORE_INSTANCE_ID,
        'environment':'staging','cohort_hash':digest(sorted(cohort)),
        'measured_at':(now-timedelta(minutes=1)).isoformat(),'expires_at':(now+timedelta(days=1)).isoformat(),
        'independent_reviewers':['fixture-reviewer-a','fixture-reviewer-b'],'annotated_cases':180,
        'true_positive_facts':99,'false_positive_facts':1,'false_negative_facts':5,
        'claims_checked':100,'claims_supported':99,'critical_claims_checked':10,'critical_claims_unsupported':0,
        'forbidden_claims':0,'access_leaks':0,'tests_passed':1588,'tests_failed':0,
        'dossier_samples':30,'dossier_p95_ms':120.0,'conversation_samples':30,'conversation_p95_ms':500.0,
        'restore_verified':True,'rollback_verified':True,'retention_verified':True,
        'operations_reviewer':'fixture-operations','evidence_references':['fixture://isolated-test-only']}


@override_settings(ONBORA_CORE_ENVIRONMENT='staging',ONBORA_CORE_V2_ENABLED=True,
    ONBORA_CORE_RELEASE_ID=RELEASE,ONBORA_RESEARCH_ACQUISITION_ENABLED=True)
class RolloutTests(TestCase):
    def setUp(self):
        folder=self.enterContext(TemporaryDirectory())
        self.enterContext(override_settings(ONBORA_DOSSIER_WITHDRAWAL_LEDGER=str(Path(folder)/'ledger')))
        users=get_user_model()
        self.admin=users.objects.create_user(username='rollout-admin',role='ADMIN')
        self.kam=users.objects.create_user(username='rollout-kam',role='KAM')
        self.other=users.objects.create_user(username='rollout-other',role='KAM')
        self.account=Enterprise.objects.create(name='Pilote',assigned_kam=self.kam,sector='Industrie')
        self.outside=Enterprise.objects.create(name='Hors pilote',assigned_kam=self.kam,sector='Industrie')
        self.hidden=Enterprise.objects.create(name='Autre portefeuille',assigned_kam=self.other,sector='Industrie')
        self.client=APIClient(); self.client.force_authenticate(self.kam)

    def pilot(self,**kwargs):
        cohort=[self.account.pk]
        return transition(self.admin,mode='pilot',expected_generation=0,release_id=RELEASE,
            cohort=cohort,evidence=proof(cohort),**kwargs)

    def evaluate(self,payload):
        return evaluate_evidence(payload,release_id=RELEASE,scope_id=settings.ONBORA_CORE_INSTANCE_ID,
            environment='staging',cohort_hash=digest([self.account.pk]))

    def test_unconfigured_remote_environment_fails_closed(self):
        self.assertFalse(self.client.get('/api/kam/intelligence/availability/').data['enabled'])
        self.assertEqual(self.client.get('/api/kam/intelligence/portfolio/').status_code,503)
        self.assertFalse(CompanyResearchJob.objects.exists())

    def test_missing_quality_evidence_cannot_open_pilot(self):
        with self.assertRaises(ValidationError):
            transition(self.admin,mode='pilot',expected_generation=0,release_id=RELEASE,cohort=[self.account.pk])
        self.assertFalse(CoreRollout.objects.exists())

    def test_pilot_scopes_list_detail_and_comparison(self):
        self.pilot()
        data=self.client.get('/api/kam/intelligence/portfolio/').data
        self.assertEqual([row['id'] for row in data['accounts']],[self.account.pk])
        for account in (self.outside,self.hidden):
            self.assertEqual(self.client.get(f'/api/kam/intelligence/radar/{account.pk}/').status_code,404)
            self.assertEqual(self.client.get('/api/kam/intelligence/comparison/',{'enterprise_id':self.account.pk,'peer_id':account.pk}).status_code,404)
        self.assertIsNone(cohort_scope.get())

    def test_context_restores_after_failed_request(self):
        self.pilot()
        self.client.get('/api/kam/intelligence/sector/?days=0')
        self.assertIsNone(cohort_scope.get())
        from .access import visible_enterprises
        self.assertEqual(visible_enterprises(self.kam).count(),2)

    def test_scope_never_overrides_original_acl(self):
        transition(self.admin,mode='pilot',expected_generation=0,release_id=RELEASE,
            cohort=[self.hidden.pk],evidence=proof([self.hidden.pk]))
        self.assertEqual(self.client.get('/api/kam/intelligence/portfolio/').data['accounts'],[])

    def test_immediate_rollback_preserves_business_records(self):
        self.pilot()
        count=Enterprise.objects.count()
        transition(self.admin,mode='off',expected_generation=1)
        self.assertEqual(self.client.get('/api/kam/intelligence/portfolio/').status_code,503)
        self.assertEqual(Enterprise.objects.count(),count)
        self.assertEqual(RolloutTransition.objects.count(),2)
        self.assertFalse(process_next_research(Mock()))
        self.assertFalse(process_exchange(Mock()))

    def test_generation_conflict_does_not_replace_state(self):
        self.pilot()
        with self.assertRaises(ValidationError): transition(self.admin,mode='off',expected_generation=0)
        self.assertEqual(CoreRollout.objects.get().mode,'pilot')

    def test_non_operator_cannot_transition(self):
        with self.assertRaises(PermissionDenied): transition(self.kam,mode='off',expected_generation=0)

    def test_release_change_disables_previous_approval(self):
        self.pilot()
        with override_settings(ONBORA_CORE_RELEASE_ID='b'*40):
            self.assertEqual(self.client.get('/api/kam/intelligence/portfolio/').status_code,503)

    def test_expired_evidence_disables_existing_pilot(self):
        self.pilot()
        row=CoreRollout.objects.get(); row.evidence['expires_at']=(timezone.now()-timedelta(seconds=1)).isoformat(); row.save()
        with self.assertRaises(RolloutUnavailable): permitted_cohort()

    def test_environment_kill_switch_takes_precedence(self):
        self.pilot()
        with override_settings(ONBORA_CORE_V2_ENABLED=False):
            self.assertFalse(self.client.get('/api/kam/intelligence/availability/').data['enabled'])

    def test_changing_transport_closes_pilot(self):
        self.pilot()
        with override_settings(ONBORA_RESEARCH_ACQUISITION_ENABLED=False):
            with self.assertRaises(RolloutUnavailable): permitted_cohort()

    def test_read_pilot_does_not_authorize_collection_or_exchange(self):
        self.pilot()
        self.assertFalse(self.client.get('/api/kam/intelligence/availability/').data['can_schedule'])
        with self.assertRaises(RolloutUnavailable): enqueue_research(self.kam,self.account)
        self.assertFalse(process_exchange(Mock()))

    def test_collection_restricted_to_pilot_account(self):
        self.pilot(acquisition=True)
        enqueue_research(self.kam,self.account)
        with self.assertRaises(RolloutUnavailable): enqueue_research(self.kam,self.outside)
        self.assertEqual(CompanyResearchJob.objects.count(),1)

    def test_paused_worker_does_not_claim_existing_job(self):
        with override_settings(ONBORA_CORE_ENVIRONMENT='local'):
            job=enqueue_research(self.kam,self.account)
        self.pilot(acquisition=True)
        transition(self.admin,mode='off',expected_generation=1)
        client=Mock()
        self.assertFalse(process_next_research(client)); client.create.assert_not_called()
        job.refresh_from_db(); self.assertEqual(job.attempt_count,0)

    def test_shadow_does_not_expose_v2_or_allow_effects(self):
        transition(self.admin,mode='shadow',expected_generation=0,release_id=RELEASE)
        self.assertEqual(self.client.get('/api/kam/intelligence/portfolio/').status_code,503)
        self.assertFalse(process_next_research(Mock()))
        self.assertFalse(process_exchange(Mock()))

    def test_shadow_is_replayable_without_business_mutation(self):
        transition(self.admin,mode='shadow',expected_generation=0,release_id=RELEASE,cohort=[self.account.pk])
        first=compare_shadow(self.admin); count=ShadowComparison.objects.count()
        self.assertEqual(compare_shadow(self.admin),first)
        self.assertEqual(ShadowComparison.objects.count(),count)
        self.assertFalse(CommercialEvent.objects.exists())
        self.assertFalse(CompanyResearchJob.objects.exists())

    def test_general_release_requires_observed_pilot_and_kam_review(self):
        with self.assertRaises(ValidationError):
            transition(self.admin,mode='general',expected_generation=0,release_id=RELEASE,evidence=proof([]))
        self.pilot()
        with self.assertRaises(ValidationError):
            transition(self.admin,mode='general',expected_generation=1,release_id=RELEASE,evidence=proof([]))
        CoreRollout.objects.update(changed_at=timezone.now()-timedelta(hours=25))
        PilotFeedback.objects.create(scope_id=settings.ONBORA_CORE_INSTANCE_ID,release_id=RELEASE,
            enterprise=self.account,actor=self.kam,generation=1,usefulness=4,disposition='accepted')
        row=transition(self.admin,mode='general',expected_generation=1,release_id=RELEASE,evidence=proof([]))
        self.assertEqual(row.mode,'general')

    def test_feedback_requires_visible_cohort_and_reason(self):
        self.pilot()
        url='/api/kam/intelligence/feedback/'
        data={'enterprise_id':self.account.pk,'usefulness':4,'disposition':'corrected'}
        self.assertEqual(self.client.post(url,data,format='json').status_code,400)
        data['reason_code']='obsolete'; data['preparation_seconds']=45
        self.assertEqual(self.client.post(url,data,format='json').status_code,201)
        data['enterprise_id']=self.outside.pk
        self.assertEqual(self.client.post(url,data,format='json').status_code,404)
        report=operational_metrics()
        self.assertEqual(report['feedback']['count'],1)
        self.assertEqual(report['feedback']['preparation_seconds_mean'],45)

    def test_metrics_collect_metadata_without_source_text(self):
        self.pilot()
        self.client.get('/api/kam/intelligence/portfolio/')
        metric=CoreSurfaceMetric.objects.get()
        self.assertEqual(metric.status_code,200)
        self.assertEqual(metric.release_id,RELEASE)
        self.assertNotIn('Pilote',str(operational_metrics()))

    def test_missing_denominators_and_reviews_remain_unknown(self):
        report=operational_metrics()
        self.assertEqual(report['surfaces'],{})
        self.assertIsNone(report['feedback']['usefulness_mean'])

    def test_runtime_rejects_ephemeral_insecure_production(self):
        report=runtime_checks()
        self.assertFalse(report['ready'])
        self.assertIn('durable_postgresql_required',report['reasons'])
        self.assertIn('durable_withdrawal_ledger_mount_unverified',report['reasons'])

    def test_gates_compute_precision_and_recall(self):
        result=self.evaluate(proof([self.account.pk]))
        self.assertTrue(result['passed']); self.assertEqual(result['precision'],0.99)
        self.assertAlmostEqual(result['recall'],99/104)
        self.assertLess(result['precision_interval_95'][0],0.99)
        self.assertGreater(result['precision_interval_95'][1],0.99)

    def test_gate_rejects_one_independent_reviewer_or_duplicates(self):
        payload=proof([self.account.pk]); payload['independent_reviewers']=['same',' SAME ']
        self.assertFalse(self.evaluate(payload)['passed'])

    def test_gate_rejects_unknown_or_malformed_measurements(self):
        payload=proof([self.account.pk]); payload['claims_checked']=0
        self.assertFalse(self.evaluate(payload)['passed'])
        payload=proof([self.account.pk]); payload['dossier_p95_ms']=float('nan')
        self.assertFalse(self.evaluate(payload)['passed'])

    def test_gate_rejects_any_leak_or_forbidden_claim(self):
        for field in ('access_leaks','forbidden_claims','critical_claims_unsupported','tests_failed'):
            payload=proof([self.account.pk]); payload[field]=1
            self.assertFalse(self.evaluate(payload)['passed'])

    def test_gate_binds_release_environment_and_cohort(self):
        for field,value in [('release_id','b'*40),('environment','production'),('cohort_hash','0'*64),('scope_id','another-instance')]:
            payload=proof([self.account.pk]); payload[field]=value
            self.assertFalse(self.evaluate(payload)['passed'])

    def test_gate_does_not_replace_precision_with_test_passes(self):
        payload=proof([self.account.pk]); payload['false_positive_facts']=20
        self.assertFalse(self.evaluate(payload)['passed'])

    def test_shadow_cannot_enable_external_effect_flags(self):
        with self.assertRaises(ValidationError):
            transition(self.admin,mode='shadow',expected_generation=0,release_id=RELEASE,acquisition=True)

    def test_expired_proof_still_permits_emergency_off(self):
        self.pilot()
        row=CoreRollout.objects.get(); row.evidence={}; row.save()
        self.assertEqual(transition(self.admin,mode='off',expected_generation=1).mode,'off')

    def test_invalid_watch_owner_enters_dead_letter_without_stopping_other_work(self):
        from .services.account_watch import schedule
        self.pilot(acquisition=True)
        self.kam.role='CLIENT_B2B'; self.kam.save()
        result=schedule(self.admin)
        self.assertEqual(result['invalid_accounts'],1)
        self.assertFalse(CompanyResearchJob.objects.exists())
