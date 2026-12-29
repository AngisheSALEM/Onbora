"""Prospective collection with a virtual clock; no altered source-retention dates."""
import json
from copy import deepcopy
from datetime import timedelta
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import transaction,connection
from django.test import TestCase,override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from sales.models import Enterprise
from .models import FieldReview,CommercialEvent
from .dossier.models import DossierHead,DossierDocument
from .dossier.retention import retire_document,expire_documents
from .dossier.withdrawals import record_withdrawal,withdrawal_details,withdrawals,replay_withdrawals
from .services.field_review import prepare_review
from .services.field_validation import validate_review
from .forecasting.persistence import ForecastCollectionPolicy,ForecastAnchor,ForecastOutcome
from .forecasting.longitudinal import approve_collection,capture_validated_review,purge_expired
from .forecasting.longitudinal_dataset import planned_protocol,build_longitudinal_dataset
from .forecasting.longitudinal_contracts import CollectionSpec
from .forecasting.protocol import LongitudinalProtocol
from .forecasting.readiness import protocol_readiness
from .forecasting.evaluation import evaluate


@override_settings(ONBORA_FORECAST_COLLECTION_ENABLED=True)
class LongitudinalTests(TestCase):
    def setUp(self):
        folder=self.enterContext(TemporaryDirectory())
        self.ledger=Path(folder)/'ledger.jsonl'
        self.enterContext(override_settings(ONBORA_DOSSIER_WITHDRAWAL_LEDGER=str(self.ledger)))
        self.admin=get_user_model().objects.create_user(username='long-admin',role='ADMIN')
        self.kam=get_user_model().objects.create_user(username='long-kam',role='KAM')
        self.account=Enterprise.objects.create(name='Compte G10 isolé',assigned_kam=self.kam)
        self.start=timezone.now()-timedelta(days=480)
        self.spec=json.loads((Path(settings.BASE_DIR)/'resources/evals/longitudinal_collection_g10_v1.json').read_text())
        with self.at(0): self.policy=approve_collection(self.admin,self.spec,'fixture-policy-review')

    def at(self,days):
        return patch('django.utils.timezone.now',return_value=self.start+timedelta(days=days))

    def proposal(self,days=1,dated=True):
        with self.at(days):
            text='Budget confirmé. Le commercial présente une proposition.'
            draft=prepare_review(self.account.pk,self.kam,text=text,external_id='prospective-proposal',
                occurred_at=timezone.now() if dated else None)
            proposed=[{**r,'speaker':'customer','status':'supported'} for r in draft['changes']]
            result=validate_review(draft['id'],self.kam,revision=draft['revision'],expected_version=draft['base_version'],
                proposed=proposed,reviewed_events=[{'event_type':'proposal','quote':text,'start':0,'end':len(text),'speaker':'seller'}])
            return FieldReview.objects.get(pk=draft['id']),result

    def loss(self,days=30):
        with self.at(days):
            text='Le client confirme : proposition perdue pour le prix.'
            proposed=[{'key':field,'kind':'observation','field':field,'value':value,'status':'supported',
                'speaker':'customer','quote':text,'start':0,'end':len(text)} for field,value in [('commercial_outcome','lost'),('loss_reason','prix')]]
            draft=prepare_review(self.account.pk,self.kam,text=text,external_id='prospective-loss',occurred_at=timezone.now(),proposed=proposed)
            result=validate_review(draft['id'],self.kam,revision=draft['revision'],expected_version=draft['base_version'],proposed=draft['changes'],
                reviewed_events=[{'event_type':'lost','quote':text,'start':0,'end':len(text),'speaker':'customer',
                    'proposal_id':str(CommercialEvent.objects.get(event_type='proposal').pk)}])
            return result

    def protocol(self):
        return LongitudinalProtocol.model_validate(planned_protocol(self.policy))

    def test_frozen_numeric_values_and_real_capture_date(self):
        self.proposal()
        anchor=ForecastAnchor.objects.get()
        self.assertEqual(anchor.recorded_at,self.start+timedelta(days=1))
        self.assertEqual(anchor.expires_at-anchor.recorded_at,timedelta(days=540))
        self.assertEqual(anchor.data['features']['budget_confirmed'],1)
        self.assertEqual(anchor.data['features'].keys(),set(('budget_confirmed','decision_maker_verified',
            'timeline_confirmed','sales_accepted','opportunity_opened','confirmed_need_coverage')))
        self.assertNotIn('Budget confirmé',json.dumps(anchor.data))
        self.assertNotIn(self.account.name,json.dumps(anchor.data))

    @override_settings(ONBORA_FORECAST_COLLECTION_ENABLED=False)
    def test_collection_off_has_no_forecast_queries_or_anchor(self):
        with CaptureQueriesContext(connection) as queries: self.proposal()
        self.assertFalse(ForecastAnchor.objects.exists())
        self.assertFalse(any('ai_core_forecast' in row['sql'] for row in queries.captured_queries))

    def test_switch_without_policy_does_not_collect(self):
        self.policy.delete(); self.proposal()
        self.assertFalse(ForecastAnchor.objects.exists())

    def test_policy_administrator_required(self):
        with self.assertRaises(PermissionDenied): approve_collection(self.kam,self.spec,'fixture')

    def test_unapproved_or_altered_policy_is_not_used(self):
        ForecastCollectionPolicy.objects.filter(pk=self.policy.pk).update(content_hash='0'*64)
        self.proposal(); self.assertFalse(ForecastAnchor.objects.exists())

    def test_unknown_event_date_is_not_invented(self):
        self.proposal(dated=False); self.assertFalse(ForecastAnchor.objects.exists())

    def test_replay_is_idempotent_and_late_capture_is_refused(self):
        review,_=self.proposal()
        with self.at(1),transaction.atomic(): capture_validated_review(review,self.kam)
        anchor=ForecastAnchor.objects.get(); anchor_id=anchor.pk
        with self.at(2),transaction.atomic(): capture_validated_review(review,self.kam)
        self.assertEqual(ForecastAnchor.objects.get().pk,anchor_id)

    def test_capture_outside_validation_transaction_is_refused(self):
        # TestCase itself is atomic; emulate a missing outer transaction for this guard.
        review,_=self.proposal()
        with patch.object(connection,'in_atomic_block',False):
            with self.assertRaises(ValueError): capture_validated_review(review,self.kam)

    def test_old_review_cannot_be_backfilled_after_new_approval(self):
        with self.at(2):
            review,_=self.proposal(days=1)
        ForecastAnchor.objects.all().delete()
        ForecastCollectionPolicy.objects.all().delete()
        with self.at(3): approve_collection(self.admin,self.spec,'new-policy')
        with self.at(3),transaction.atomic(): capture_validated_review(review,self.kam)
        self.assertFalse(ForecastAnchor.objects.exists())

    def test_terminal_features_do_not_modify_original_anchor(self):
        self.proposal(); before=ForecastAnchor.objects.get().content_hash
        self.loss()
        self.assertEqual(ForecastAnchor.objects.get().content_hash,before)
        self.assertEqual(ForecastOutcome.objects.get().data['label'],0)

    def test_no_negative_label_from_open_opportunity(self):
        self.proposal()
        with self.at(480): data=build_longitudinal_dataset(self.admin,self.protocol())
        self.assertIsNone(data['rows'][0]['label']); self.assertEqual(data['rows'][0]['state'],'censored_open')

    def test_source_expiry_allows_only_separately_approved_attestation(self):
        self.proposal(); self.loss()
        with self.at(92): expire_documents(self.admin,dry_run=False)
        self.assertTrue(DossierDocument.objects.filter(erased=True).exists())
        self.assertTrue(all(reason=='expiry' for reason in withdrawal_details().values()))
        self.assertEqual(ForecastAnchor.objects.count(),1)
        with self.at(480):
            p=self.protocol(); data=build_longitudinal_dataset(self.admin,p)
            self.assertTrue(protocol_readiness(p)['compatible'])
            self.assertEqual(data['rows'][0]['label'],0,data['summary'])
            report,bundle=evaluate(data,p)
        self.assertFalse(report['production_gate_passed']); self.assertIsNone(bundle)
        self.assertIsNone(report['conversion_probability'])

    def test_expiry_intent_can_be_upgraded_to_explicit_withdrawal(self):
        review,_=self.proposal()
        with self.at(92): expire_documents(self.admin,dry_run=False)
        head=DossierHead.objects.get(pk=self.account.pk)
        retire_document(review.document_id,self.admin,expected_version=head.version)
        self.assertFalse(ForecastAnchor.objects.exists())
        self.assertEqual(withdrawal_details()[(self.account.pk,review.document.source_key)],'withdrawal')

    def test_explicit_withdrawal_erases_labels_and_blocks_restore(self):
        review,_=self.proposal(); self.loss()
        saved=deepcopy(ForecastAnchor.objects.get())
        record_withdrawal(self.account.pk,review.document.source_key)
        with self.at(480):
            data=build_longitudinal_dataset(self.admin,self.protocol())
            self.assertFalse(data['rows']); self.assertEqual(data['summary']['proposal_population'],0)
        replay_withdrawals(self.admin)
        self.assertFalse(ForecastAnchor.objects.exists()); self.assertFalse(ForecastOutcome.objects.exists())
        ForecastAnchor.objects.bulk_create([saved])
        with self.at(480): self.assertFalse(build_longitudinal_dataset(self.admin,self.protocol())['rows'])
        replay_withdrawals(self.admin); self.assertFalse(ForecastAnchor.objects.exists())

    def test_current_source_cannot_be_marked_expired_to_avoid_withdrawal(self):
        review,_=self.proposal()
        with self.at(2),self.assertRaises(ValidationError):
            retire_document(review.document_id,self.admin,expected_version=DossierHead.objects.get(pk=self.account.pk).version,reason='expiry')

    def test_metadata_tampering_is_detected(self):
        self.proposal()
        ForecastAnchor.objects.update(recorded_at=self.start+timedelta(days=2))
        with self.at(480): data=build_longitudinal_dataset(self.admin,self.protocol())
        self.assertFalse(data['rows']); self.assertIn('anchor_integrity_invalid',data['summary']['rejected'])

    def test_correction_censors_previous_outcome(self):
        self.proposal(); self.loss()
        with self.at(40):
            CommercialEvent.objects.create(event_key='cancel-loss',event_type='correction',enterprise=self.account,
                compensates=CommercialEvent.objects.get(event_type='lost'))
        with self.at(480): data=build_longitudinal_dataset(self.admin,self.protocol())
        self.assertIsNone(data['rows'][0]['label'])

    def test_own_retention_expires_and_purges(self):
        self.proposal(); self.loss()
        with self.at(542):
            self.assertFalse(build_longitudinal_dataset(self.admin,self.protocol())['rows'])
            self.assertGreater(purge_expired(),0)
        self.assertFalse(ForecastAnchor.objects.exists()); self.assertFalse(ForecastOutcome.objects.exists())

    def test_scope_and_acl_are_not_relaxed(self):
        self.proposal()
        with self.at(480),self.assertRaises(PermissionDenied): build_longitudinal_dataset(self.kam,self.protocol())
        with self.at(480),override_settings(ONBORA_CORE_INSTANCE_ID='other-instance'):
            self.assertFalse(build_longitudinal_dataset(self.admin,self.protocol())['rows'])

    def test_future_calendar_is_a_plan_not_an_evaluable_dataset(self):
        future=deepcopy(self.policy); future.approved_at=timezone.now()
        future.collect_until=future.approved_at+timedelta(days=540)
        with self.assertRaises(ValueError): LongitudinalProtocol.model_validate(planned_protocol(future))

    def test_calendar_cannot_be_selected_after_seeing_labels(self):
        self.proposal(); self.loss()
        with self.at(480):
            p=self.protocol().model_copy(update={'train_start':(self.start+timedelta(days=1)).isoformat()})
            data=build_longitudinal_dataset(self.admin,p)
        self.assertFalse(data['rows']); self.assertIn('pre_registered_calendar_mismatch',data['summary']['rejected'])

    def test_observation_error_rolls_back_business_validation(self):
        with patch('apps.ai_core.forecasting.longitudinal.capture_validated_review',side_effect=RuntimeError('stop')):
            with self.assertRaises(RuntimeError): self.proposal()
        self.assertFalse(CommercialEvent.objects.exists()); self.assertFalse(ForecastAnchor.objects.exists())

    def test_collection_status_has_no_implicit_approval(self):
        output=StringIO()
        call_command('forecast_collection',user_id=self.admin.pk,stdout=output)
        self.assertEqual(ForecastCollectionPolicy.objects.count(),1)
        self.assertFalse(json.loads(output.getvalue())['serving_allowed'])

    def test_old_ledger_entries_remain_explicit_withdrawals(self):
        self.ledger.write_text(json.dumps({'scope_id':settings.ONBORA_CORE_INSTANCE_ID,'enterprise_id':self.account.pk,'source_key':'old'})+'\n')
        self.assertEqual(withdrawal_details()[(self.account.pk,'old')],'withdrawal')
        self.assertIn((self.account.pk,'old'),withdrawals())

    def test_spec_does_not_allow_raw_text_or_silent_retention_changes(self):
        for key,value in (('raw_text_stored',True),('retention_days',1000),('automatic_training',True)):
            spec={**self.spec,key:value}
            with self.assertRaises(ValueError): CollectionSpec.model_validate(spec)

    def test_inactive_approver_stops_new_collection(self):
        self.admin.is_active=False; self.admin.save(update_fields=['is_active'])
        self.proposal(); self.assertFalse(ForecastAnchor.objects.exists())

    def test_expired_approval_stops_new_collection(self):
        self.proposal(days=541); self.assertFalse(ForecastAnchor.objects.exists())

    def test_immutable_rows_cannot_be_updated_by_save(self):
        self.proposal(); anchor=ForecastAnchor.objects.get()
        with self.assertRaises(ValidationError): anchor.save()
        with self.assertRaises(ValidationError): self.policy.save()

    def test_new_approval_does_not_enable_collection_switch(self):
        output=StringIO()
        path=Path(settings.BASE_DIR)/'resources/evals/longitudinal_collection_g10_v1.json'
        with override_settings(ONBORA_FORECAST_COLLECTION_ENABLED=False):
            call_command('forecast_collection',user_id=self.admin.pk,approve=path,
                approval_reference='fixture-reviewed-policy',stdout=output)
        self.assertFalse(json.loads(output.getvalue())['collection_switch'])
        self.assertEqual(ForecastCollectionPolicy.objects.count(),2)

    def test_missing_approval_reference_is_rejected(self):
        from django.core.management.base import CommandError
        path=Path(settings.BASE_DIR)/'resources/evals/longitudinal_collection_g10_v1.json'
        with self.assertRaises(CommandError): call_command('forecast_collection',user_id=self.admin.pk,approve=path,stdout=StringIO())
        self.assertEqual(ForecastCollectionPolicy.objects.count(),1)

    def test_future_outcomes_are_not_read_before_planned_audit(self):
        self.proposal(); self.loss()
        with self.at(100),self.assertRaises(ValueError):
            build_longitudinal_dataset(self.admin,self.protocol())

    def test_unmanaged_longitudinal_exports_are_disabled(self):
        from django.core.management.base import CommandError
        with self.assertRaisesMessage(CommandError,'Exports individuels longitudinaux désactivés'):
            call_command('evaluate_conversion',user_id=self.admin.pk,protocol=Path('unused'),
                longitudinal=True,export_private=True,stdout=StringIO())
