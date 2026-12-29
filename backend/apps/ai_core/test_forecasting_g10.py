"""G10 isolated fixtures: temporal leakage, real journal integration and closed gates."""
from copy import deepcopy
from datetime import timedelta
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import SimpleTestCase,TestCase,override_settings
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from sales.models import Enterprise
from .dossier.validation import digest
from .dossier.models import DossierDocument,DossierSnapshot,DossierRecord
from .dossier.withdrawals import record_withdrawal
from .models import CommercialEvent,FieldReview,QualificationDecision
from .services.field_review import prepare_review
from .services.field_validation import validate_review
from .forecasting.protocol import ForecastProtocol,FEATURES,instant
from .forecasting.features import vector,extract_features
from .forecasting.statistics import metrics,paired_bootstrap,wilson
from .forecasting.models import fit_logistic,predict,prior,fit_calibrator,calibrate
from .forecasting.dataset import build_dataset
from .forecasting.evaluation import temporal_split,evaluate
from .forecasting.monitoring import drift,check_artifact
from .forecasting.readiness import protocol_readiness

PROTOCOL=Path(settings.BASE_DIR)/'resources/evals/conversion_protocol_g10_v1.json'


def protocol():
    return ForecastProtocol.model_validate_json(PROTOCOL.read_text())


def recent_protocol():
    payload=protocol().model_dump()
    payload.update(horizon_days=7,train_start='2026-11-01T00:00:00Z',train_end='2026-11-10T00:00:00Z',
        validation_end='2026-11-20T00:00:00Z',calibration_end='2026-11-30T00:00:00Z',
        test_end='2026-12-10T00:00:00Z',audit_cutoff='2026-12-10T00:00:00Z')
    return ForecastProtocol.model_validate(payload)


def row(account='a',at='2023-02-01T00:00:00Z',label=1):
    start=instant(at)
    return {'account_group':account,'proposal_id':account+at,'prediction_at':at,
        'horizon_at':(start+timedelta(days=90)).isoformat(),'label':label,
        'label_known_at':(start+timedelta(days=20)).isoformat() if label is not None else None,
        'features':{field:float(label or 0) for field in FEATURES},'state':'observed_terminal' if label is not None else 'censored_open'}


def dataset(rows):
    return {'protocol_hash':digest(protocol().model_dump()),'data_hash':digest(rows),'scope_id':'fixture',
        'rows':rows,'summary':{'rows':len(rows),'censored':sum(r['label'] is None for r in rows)}}


class ForecastMathTests(SimpleTestCase):
    def test_protocol_rejects_naive_dates(self):
        payload=protocol().model_dump(); payload['train_start']='2023-01-01'
        with self.assertRaises(ValueError): ForecastProtocol.model_validate(payload)

    def test_protocol_rejects_future_cutoff(self):
        payload=protocol().model_dump(); payload['audit_cutoff']='2099-01-01T00:00:00Z'
        with self.assertRaises(ValueError): ForecastProtocol.model_validate(payload)

    def test_protocol_rejects_unordered_dates(self):
        payload=protocol().model_dump(); payload['validation_end']=payload['train_end']
        with self.assertRaises(ValueError): ForecastProtocol.model_validate(payload)

    def test_protocol_rejects_short_window_and_unknown_fields(self):
        payload=protocol().model_dump(); payload['validation_end']='2024-08-01T00:00:00Z'
        with self.assertRaises(ValueError): ForecastProtocol.model_validate(payload)
        payload=protocol().model_dump(); payload['closing_status']=True
        with self.assertRaises(ValueError): ForecastProtocol.model_validate(payload)

    def test_missing_features_have_separate_indicator(self):
        values={field:None for field in FEATURES}; values[FEATURES[0]]=0
        self.assertEqual(vector(values)[:4],[0,0,0,1])

    def test_vector_rejects_leaking_or_nonfinite_values(self):
        for value in (float('nan'),float('inf'),True,-1,2):
            values={field:None for field in FEATURES}; values[FEATURES[0]]=value
            with self.assertRaises(ValueError): vector(values)
        with self.assertRaises(ValueError): vector({'won':1})

    def test_metrics_known_values(self):
        result=metrics([0,1],[.25,.75])
        self.assertAlmostEqual(result['brier'],.0625)
        self.assertAlmostEqual(result['log_loss'],.28768207245)
        self.assertEqual(result['pr_auc_average_precision'],1)
        self.assertAlmostEqual(result['ece'],.25)

    def test_average_precision_groups_ties(self):
        self.assertEqual(metrics([1,0,1,0],[.5]*4)['pr_auc_average_precision'],.5)
        self.assertAlmostEqual(metrics([0,1,1],[.9,.8,.7])['pr_auc_average_precision'],7/12)

    def test_empty_and_single_class_are_not_evidence(self):
        self.assertIsNone(metrics([],[])['brier'])
        self.assertIsNone(metrics([1],[.8])['pr_auc_average_precision'])

    def test_metrics_reject_invalid_predictions(self):
        for labels,probabilities in (([1],[]),([None],[.5]),([True],[.5]),([0],[float('nan')]),([0],[2])):
            with self.assertRaises(ValueError): metrics(labels,probabilities)

    def test_wilson_uncertainty_shrinks_without_volume_threshold(self):
        small=wilson(1,2); large=wilson(500,1000)
        self.assertGreater(small[1]-small[0],large[1]-large[0])

    def test_cluster_bootstrap_is_reproducible_and_paired(self):
        rows=[row(str(i),label=i%2) for i in range(12)]
        kwargs={'repetitions':200,'seed':19}
        result=paired_bootstrap(rows,[.5]*12,[.1 if r['label']==0 else .9 for r in rows],**kwargs)
        self.assertEqual(result,paired_bootstrap(rows,[.5]*12,[.1 if r['label']==0 else .9 for r in rows],**kwargs))
        self.assertLess(result['brier_delta_interval_95'][1],0)

    def test_one_group_cannot_prove_gain(self):
        result=paired_bootstrap([row(),row(label=0)],[.5,.5],[.9,.1],repetitions=200)
        self.assertEqual(result['valid_fraction'],0)
        self.assertIsNone(result['brier_delta_interval_95'])

    def test_logistic_learns_and_calibration_preserves_order(self):
        rows=[row(str(i),label=i%2) for i in range(20)]
        model=fit_logistic(rows,.01); predictions=predict(model,rows)
        self.assertLess(metrics([r['label'] for r in rows],predictions)['brier'],.1)
        calibration=fit_calibrator(predictions,[r['label'] for r in rows])
        self.assertLess(calibrate(calibration,[.1])[0],calibrate(calibration,[.9])[0])
        self.assertEqual(prior(rows),.5)

    def test_training_and_calibration_require_two_classes(self):
        with self.assertRaises(ValueError): fit_logistic([row()],.1)
        with self.assertRaises(ValueError): fit_calibrator([.9],[1])

    def test_account_disjoint_and_repeated_proposals_purged(self):
        rows=[row(),row(at='2023-03-01T00:00:00Z'),row(at='2024-08-01T00:00:00Z')]
        parts,purged=temporal_split(rows,protocol())
        self.assertEqual(len(parts['train']),1); self.assertFalse(parts['validation'])
        self.assertEqual(purged,{'repeat_account_proposal_purged':1,'account_overlap_purged':1})

    def test_censored_first_proposal_cannot_be_replaced_by_closed_one(self):
        parts,purged=temporal_split([row(label=None),row(at='2023-03-01T00:00:00Z')],protocol())
        self.assertFalse(parts['train']); self.assertEqual(purged['censored_not_negative'],1)

    def test_horizon_and_late_label_purged(self):
        late=row('late'); late['label_known_at']='2024-07-02T00:00:00Z'
        parts,purged=temporal_split([row(at='2024-06-01T00:00:00Z'),late],protocol())
        self.assertFalse(parts['train']); self.assertEqual(purged['horizon_crosses_boundary'],1)
        self.assertEqual(purged['label_not_known_at_partition_end'],1)

    def test_audit_does_not_fit_and_fingerprint_is_required(self):
        data=dataset([row()])
        with patch('apps.ai_core.forecasting.evaluation.fit_logistic') as fit:
            report,bundle=evaluate(data,protocol()); fit.assert_not_called()
        self.assertIsNone(bundle); self.assertIn('audit_only_fit_not_requested',report['reasons'])
        data['rows'][0]['label']=0
        with self.assertRaises(ValueError): evaluate(data,protocol())

    def test_complete_offline_experiment_keeps_production_closed(self):
        rows=[]
        for index,at in enumerate(('2026-11-02T00:00:00Z','2026-11-11T00:00:00Z','2026-11-21T00:00:00Z','2026-12-01T00:00:00Z')):
            rows.extend(row(f'{index}-{i}',at,i%2) for i in range(20))
        for item in rows:
            at=instant(item['prediction_at'])
            item.update(horizon_at=(at+timedelta(days=7)).isoformat(),label_known_at=(at+timedelta(days=3)).isoformat())
        p=recent_protocol().model_copy(update={'bootstrap_repetitions':200})
        data=dataset(rows); data['protocol_hash']=digest(p.model_dump())
        report,bundle=evaluate(data,p,fit=True)
        self.assertEqual(report['status'],'candidate_evaluated'); self.assertIsNotNone(bundle)
        self.assertFalse(report['production_gate_passed']); self.assertFalse(bundle['serving_allowed'])
        self.assertIn('calibration_uncertainty_too_wide',report['reasons'])
        self.assertIsNone(report['conversion_probability'])

    def test_drift_captures_missingness(self):
        missing=row(); missing['features']={field:None for field in FEATURES}
        self.assertTrue(all(value==1 for value in drift([row()],[missing]).values()))
        self.assertTrue(all(value is None for value in drift([],[]).values()))

    def test_modified_or_withdrawn_dataset_revokes_artifact(self):
        p=recent_protocol()
        data=dataset([row()]); data['protocol_hash']=digest(p.model_dump())
        bundle={'scope_id':'fixture','data_hash':data['data_hash'],'protocol_hash':data['protocol_hash']}
        report={'candidate_hash':digest(bundle),'statistical_candidate_passed':True}
        self.assertTrue(check_artifact(bundle,report,data,p)['artifact_current'])
        changed=dataset([])
        result=check_artifact(bundle,report,changed,p)
        self.assertIn('source_population_changed',result['reasons']); self.assertFalse(result['serving_allowed'])
        bundle['scope_id']='other'
        self.assertIn('candidate_integrity_mismatch',check_artifact(bundle,report,data,p)['reasons'])

    def test_default_protocol_cannot_mature_before_source_expiry(self):
        result=protocol_readiness(protocol())
        self.assertFalse(result['compatible'])
        self.assertIn('horizon_reaches_source_retention',result['reasons'])
        self.assertIn('training_window_exceeds_source_retention',result['reasons'])
        self.assertFalse(result['automatic_retention_extension'])

    def test_recent_short_protocol_is_feasible_without_changing_default(self):
        self.assertTrue(protocol_readiness(recent_protocol())['compatible'])
        self.assertEqual(protocol().horizon_days,90)

    def test_incompatible_protocol_refuses_fit_before_model_is_called(self):
        with patch('apps.ai_core.forecasting.evaluation.fit_logistic') as fit:
            report,bundle=evaluate(dataset([row()]),protocol(),fit=True)
        fit.assert_not_called(); self.assertIsNone(bundle)
        self.assertIn('horizon_reaches_source_retention',report['reasons'])

    def test_older_training_window_is_blocked_even_with_short_horizon(self):
        p=protocol().model_copy(update={'horizon_days':7})
        self.assertIn('training_window_exceeds_source_retention',protocol_readiness(p)['reasons'])

    def test_features_exclude_late_and_closing_facts(self):
        at=instant('2024-01-01T00:00:00Z')
        evidence={'id':'e','captured_at':'2023-01-01T00:00:00Z','quote':'Budget confirmé.'}
        record={'id':'r','kind':'observation','valid_from':'2023-01-01T00:00:00Z',
            'data':{'field':'budget_confirmed','value':True,'status':'supported','evidence_ids':['e']}}
        dossier={'records':[record],'evidence':[evidence],'contradictions':[]}
        values,refs=extract_features(dossier,at,{'r':at})
        self.assertEqual(values['budget_confirmed'],1); self.assertEqual(refs,['e'])
        values,_=extract_features(dossier,at,{'r':at+timedelta(seconds=1)})
        self.assertIsNone(values['budget_confirmed'])
        evidence['captured_at']='2025-01-01T00:00:00Z'
        self.assertIsNone(extract_features(dossier,at,{'r':at})[0]['budget_confirmed'])
        record['data']['field']='commercial_outcome'; record['data']['value']='won'
        self.assertTrue(all(v is None for v in extract_features(dossier,at,{'r':at})[0].values()))


class ForecastJournalTests(TestCase):
    def setUp(self):
        folder=self.enterContext(TemporaryDirectory())
        self.enterContext(override_settings(ONBORA_DOSSIER_WITHDRAWAL_LEDGER=str(Path(folder)/'ledger')))
        self.admin=get_user_model().objects.create_user(username='forecast-admin',role='ADMIN')
        self.kam=get_user_model().objects.create_user(username='forecast-kam',role='KAM')
        self.account=Enterprise.objects.create(name='Fixture G10',assigned_kam=self.kam)
        self.p=protocol().model_copy(update={'horizon_days':30})
        self.at=timezone.now()-timedelta(days=60); self.proposal=self.make_proposal()

    def make_proposal(self):
        text='Le commercial présente une proposition au client.'
        draft=prepare_review(self.account.pk,self.kam,text=text,external_id='proposal-1',occurred_at=self.at)
        result=validate_review(draft['id'],self.kam,revision=draft['revision'],expected_version=draft['base_version'],
            proposed=[],reviewed_events=[{'event_type':'proposal','quote':text,'start':0,'end':len(text),'speaker':'seller'}])
        review=FieldReview.objects.get(pk=draft['id'])
        FieldReview.objects.filter(pk=review.pk).update(reviewed_at=self.at)
        DossierDocument.objects.filter(pk=review.document_id).update(captured_at=self.at,expires_at=self.at+timedelta(days=90))
        DossierSnapshot.objects.filter(enterprise=self.account).update(created_at=self.at)
        QualificationDecision.objects.filter(pk=result['decision_id']).update(created_at=self.at)
        CommercialEvent.objects.filter(pk__in=result['event_ids']).update(ingested_at=self.at)
        return CommercialEvent.objects.get(event_type='proposal')

    def test_reviewed_proposal_is_censored_and_no_writes(self):
        before=CommercialEvent.objects.count()
        data=build_dataset(self.admin,self.p)
        self.assertEqual(data['summary']['rows'],1,data['summary']); self.assertEqual(data['summary']['censored'],1)
        self.assertIsNone(data['rows'][0]['label']); self.assertEqual(CommercialEvent.objects.count(),before)
        self.assertNotIn(self.account.name,str(data))

    def make_outcome(self,kind='lost',days=10):
        when=self.at+timedelta(days=days)
        text='Le client confirme : proposition perdue pour le prix.' if kind=='lost' else 'Le client confirme : contrat signé le 2024-01-31.'
        facts=[('commercial_outcome',kind),('loss_reason','prix')] if kind=='lost' else [
            ('commercial_outcome','won'),('contract_signed',True),('contract_signature_date','2024-01-31')]
        proposed=[{'key':field,'kind':'observation','field':field,'value':value,'status':'supported',
            'speaker':'customer','quote':text,'start':0,'end':len(text)} for field,value in facts]
        draft=prepare_review(self.account.pk,self.kam,text=text,external_id='outcome-1',occurred_at=when,proposed=proposed)
        result=validate_review(draft['id'],self.kam,revision=draft['revision'],expected_version=draft['base_version'],
            proposed=draft['changes'],reviewed_events=[{'event_type':kind,'quote':text,'start':0,'end':len(text),
                'speaker':'customer','proposal_id':str(self.proposal.pk)}])
        FieldReview.objects.filter(pk=draft['id']).update(reviewed_at=when)
        DossierDocument.objects.filter(enterprise=self.account).exclude(captured_at=self.at).update(
            captured_at=when,expires_at=when+timedelta(days=90))
        DossierSnapshot.objects.filter(enterprise=self.account,version=result['dossier_version']).update(created_at=when)
        DossierRecord.objects.filter(pk__in=result['record_ids']).update(created_at=when)
        QualificationDecision.objects.filter(pk=result['decision_id']).update(created_at=when)
        CommercialEvent.objects.filter(pk__in=result['event_ids']).update(ingested_at=when)
        return CommercialEvent.objects.get(event_type=kind)

    def test_explicit_documented_loss_is_negative(self):
        outcome=self.make_outcome()
        data=build_dataset(self.admin,self.p)
        self.assertEqual(data['rows'][0]['label'],0,data['summary'])
        self.assertEqual(data['rows'][0]['outcome_event_id'],str(outcome.pk))

    def test_explicit_signed_win_is_positive_without_closing_features(self):
        self.make_outcome('won')
        data=build_dataset(self.admin,self.p)
        self.assertEqual(data['rows'][0]['label'],1,data['summary'])
        self.assertTrue(all(value is None for value in data['rows'][0]['features'].values()))

    def test_late_outcome_and_preexisting_outcome_are_censored(self):
        self.make_outcome(days=40)
        data=build_dataset(self.admin,self.p)
        self.assertEqual(data['rows'][0]['state'],'censored_outcome_outside_horizon')
        CommercialEvent.objects.filter(event_type='lost').update(occurred_at=self.at)
        self.assertEqual(build_dataset(self.admin,self.p)['rows'][0]['state'],'censored_preexisting_outcome')

    def test_compensated_outcome_returns_to_open(self):
        outcome=self.make_outcome()
        CommercialEvent.objects.create(event_key='cancel-loss',event_type='correction',enterprise=self.account,
            compensates=outcome,ingested_at=self.at+timedelta(days=40))
        self.assertEqual(build_dataset(self.admin,self.p)['rows'][0]['state'],'censored_open')

    def test_actual_query_count_does_not_grow_with_duplicate_proposals(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        with CaptureQueriesContext(connection) as first: build_dataset(self.admin,self.p)
        for index in range(8):
            CommercialEvent.objects.create(event_key='unknown-'+str(index),event_type='proposal',enterprise=self.account,
                occurred_at=self.at,ingested_at=self.at)
        with CaptureQueriesContext(connection) as second: build_dataset(self.admin,self.p)
        self.assertEqual(len(first),len(second))

    def test_nonadmin_and_inactive_admin_rejected(self):
        with self.assertRaises(PermissionDenied): build_dataset(self.kam,protocol())
        self.admin.is_active=False
        with self.assertRaises(PermissionDenied): build_dataset(self.admin,self.p)

    def test_undated_or_future_ingestion_not_training(self):
        CommercialEvent.objects.filter(pk=self.proposal.pk).update(occurred_at=None)
        self.assertFalse(build_dataset(self.admin,self.p)['rows'])
        CommercialEvent.objects.filter(pk=self.proposal.pk).update(occurred_at=self.at,ingested_at=timezone.now()+timedelta(days=1))
        self.assertFalse(build_dataset(self.admin,self.p)['rows'])

    def test_compensated_proposal_is_excluded(self):
        CommercialEvent.objects.create(event_key='fix',event_type='correction',enterprise=self.account,compensates=self.proposal,ingested_at=self.at)
        data=build_dataset(self.admin,self.p)
        self.assertFalse(data['rows']); self.assertEqual(data['summary']['compensated_proposals'],1)

    def test_unlinked_loss_never_becomes_negative(self):
        CommercialEvent.objects.create(event_key='loss',event_type='lost',enterprise=self.account,ingested_at=self.at,occurred_at=self.at)
        data=build_dataset(self.admin,self.p)
        self.assertIsNone(data['rows'][0]['label'])
        self.assertEqual(data['summary']['rejected']['outcome_without_explicit_proposal_link'],1)

    def test_unverified_linked_loss_is_censored(self):
        CommercialEvent.objects.create(event_key='loss',event_type='lost',enterprise=self.account,ingested_at=self.at,occurred_at=self.at,
            data={'proposal_id':str(self.proposal.pk)})
        data=build_dataset(self.admin,self.p)
        self.assertEqual(data['rows'][0]['state'],'censored_unverified_outcome'); self.assertIsNone(data['rows'][0]['label'])

    def test_withdrawn_parent_removes_even_event_only_review(self):
        review=FieldReview.objects.get(pk=self.proposal.source_ref.split(':')[1])
        record_withdrawal(self.account.pk,review.document.source_key)
        self.assertFalse(build_dataset(self.admin,self.p)['rows'])

    def test_late_validation_not_reconstructed_as_early_knowledge(self):
        later=instant('2026-12-29T01:00:00Z')
        FieldReview.objects.update(reviewed_at=later)
        self.assertFalse(build_dataset(self.admin,self.p)['rows'])

    def test_decision_tampering_is_rejected(self):
        decision=QualificationDecision.objects.first(); data=deepcopy(decision.data); data['stage']='SQL'
        QualificationDecision.objects.filter(pk=decision.pk).update(data=data)
        self.assertFalse(build_dataset(self.admin,self.p)['rows'])

    def test_invalid_long_retention_is_not_accepted_as_mature_data(self):
        DossierDocument.objects.filter(enterprise=self.account).update(expires_at=timezone.now()+timedelta(days=90))
        data=build_dataset(self.admin,self.p)
        self.assertFalse(data['rows']); self.assertIn('source_retention_policy_mismatch',data['summary']['rejected'])

    def test_original_90_day_horizon_cannot_keep_parent_source_at_maturity(self):
        review=FieldReview.objects.get(pk=self.proposal.source_ref.split(':')[1])
        DossierDocument.objects.filter(pk=review.document_id).update(
            captured_at=timezone.now()-timedelta(days=91),expires_at=timezone.now()-timedelta(days=1))
        self.assertFalse(build_dataset(self.admin,self.p)['rows'])

    def test_command_audit_does_not_fit_or_write_artifact(self):
        output=StringIO()
        with patch('apps.ai_core.forecasting.evaluation.fit_logistic') as fit:
            call_command('evaluate_conversion',user_id=self.admin.pk,protocol=PROTOCOL,stdout=output)
            fit.assert_not_called()
        self.assertIn('insufficient_data',output.getvalue())

    def test_private_export_contains_no_source_text_and_cannot_enable_serving(self):
        with TemporaryDirectory() as folder,override_settings(BASE_DIR=Path(folder)):
            call_command('evaluate_conversion',user_id=self.admin.pk,protocol=PROTOCOL,export_private=True,
                stdout=StringIO(),stderr=StringIO())
            paths=list((Path(folder)/'private/forecasting').iterdir())
            self.assertEqual(len(paths),1)
            exported=json.loads((paths[0]/'dataset.json').read_text(encoding='utf-8'))
            self.assertNotIn('présente',str(exported)); self.assertFalse((paths[0]/'candidate.json').exists())
            report=json.loads((paths[0]/'evaluation.json').read_text(encoding='utf-8'))
            self.assertFalse(report['production_gate_passed'])

    def test_artifact_inspection_rebuilds_dataset_and_rejects_outside_private_root(self):
        from django.core.management.base import CommandError
        with TemporaryDirectory() as folder:
            with self.assertRaises(CommandError):
                call_command('evaluate_conversion',user_id=self.admin.pk,protocol=PROTOCOL,
                    check_candidate=Path(folder),stdout=StringIO())

    def test_artifact_check_detects_changed_sources_via_command(self):
        data=build_dataset(self.admin,self.p)
        bundle={'scope_id':data['scope_id'],'data_hash':data['data_hash'],'protocol_hash':data['protocol_hash']}
        with TemporaryDirectory() as folder,override_settings(BASE_DIR=Path(folder)):
            target=Path(folder)/'private/forecasting/candidate'; target.mkdir(parents=True)
            for name,value in {'candidate.json':bundle,'dataset.json':data,
                'evaluation.json':{'candidate_hash':digest(bundle),'statistical_candidate_passed':True}}.items():
                (target/name).write_text(json.dumps(value),encoding='utf-8')
            FieldReview.objects.update(state='withdrawn')
            output=StringIO()
            call_command('evaluate_conversion',user_id=self.admin.pk,protocol=PROTOCOL,check_candidate=target,stdout=output)
            result=json.loads(output.getvalue())['artifact_check']
            self.assertIn('source_population_changed',result['reasons']); self.assertFalse(result['serving_allowed'])

    def test_tampered_reference_dataset_cannot_define_drift(self):
        from django.core.management.base import CommandError
        data=build_dataset(self.admin,self.p)
        bundle={'scope_id':data['scope_id'],'data_hash':data['data_hash'],'protocol_hash':data['protocol_hash']}
        reference=deepcopy(data); reference['rows'][0]['features']['budget_confirmed']=1
        with TemporaryDirectory() as folder,override_settings(BASE_DIR=Path(folder)):
            target=Path(folder)/'private/forecasting/candidate'; target.mkdir(parents=True)
            for name,value in {'candidate.json':bundle,'dataset.json':reference,
                'evaluation.json':{'candidate_hash':digest(bundle),'statistical_candidate_passed':True}}.items():
                (target/name).write_text(json.dumps(value),encoding='utf-8')
            with self.assertRaises(CommandError):
                call_command('evaluate_conversion',user_id=self.admin.pk,protocol=PROTOCOL,check_candidate=target,stdout=StringIO())
