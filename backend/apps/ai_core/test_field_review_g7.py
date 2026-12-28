from datetime import timedelta
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import Mock,patch
from django.test import TestCase,override_settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework.exceptions import ValidationError,NotFound,PermissionDenied
from sales.models import Enterprise
from .models import FieldReview,FieldExchange,CommercialEvent
from .dossier.models import DossierHead,DossierRecord
from .dossier.service import DossierConflict,get_dossier,publish_dossier,append_record
from .dossier.withdrawals import record_withdrawal
from .services.field_review import prepare_review,load_review,rebase_review
from .services.field_validation import validate_review
from .services.field_exchange import process_exchange
from .services.activation_receipt import receive_activation


class FieldReviewTests(TestCase):
    def setUp(self):
        folder=self.enterContext(TemporaryDirectory())
        self.enterContext(override_settings(ONBORA_DOSSIER_WITHDRAWAL_LEDGER=str(Path(folder)/'ledger')))
        self.user=get_user_model().objects.create_user(username='g7',role='KAM')
        self.other=get_user_model().objects.create_user(username='g7-other',role='KAM')
        self.account=Enterprise.objects.create(name='Compte terrain',assigned_kam=self.user,
            crm_id='6b068a7e-8ec5-48a4-998f-26b8f88b260e',arrowsphere_tenant_id='tenant-1')
        self.text='Le client demande une connexion de secours.'

    def prepare(self,**kwargs):
        return prepare_review(self.account.pk,self.user,text=self.text,external_id='visit-1',**kwargs)

    def request(self,draft,**kwargs):
        rows=[{**row,'speaker':'customer','status':'confirmed','taxonomy':'connectivity'} for row in draft['changes']]
        return dict(revision=draft['revision'],expected_version=draft['base_version'],proposed=rows,**kwargs)

    def test_visit_diff_validation_dossier_event_outbox_once(self):
        draft=self.prepare()
        before=DossierHead.objects.get(pk=self.account.pk).version
        self.assertFalse(CommercialEvent.objects.exists()); self.assertFalse(FieldExchange.objects.exists())
        request=self.request(draft,authorize_exchange=True)
        result=validate_review(draft['id'],self.user,**request)
        self.assertEqual(result,validate_review(draft['id'],self.user,**request))
        self.assertEqual(result['dossier_version'],before+1)
        self.assertEqual(CommercialEvent.objects.filter(event_type='need_confirmed').count(),1)
        self.assertEqual(FieldExchange.objects.count(),1)
        record=next(r for r in get_dossier(self.account.pk,principal=self.user)['records'] if r['kind']=='need')
        self.assertEqual(record['data']['status'],'confirmed')
        with self.assertRaises(DossierConflict): validate_review(draft['id'],self.user,**self.request(draft))

    def test_source_replay_and_collision(self):
        draft=self.prepare(); self.assertEqual(self.prepare()['id'],draft['id'])
        with self.assertRaises(DossierConflict):
            prepare_review(self.account.pk,self.user,text='Autre texte',external_id='visit-1')

    def test_seller_and_unknown_speaker_never_confirm_need(self):
        draft=self.prepare()
        for speaker in ('seller','unknown','interpretation'):
            request=self.request(draft); request['proposed'][0]['speaker']=speaker
            with self.assertRaises(ValidationError): validate_review(draft['id'],self.user,**request)
        self.assertEqual(FieldReview.objects.get(pk=draft['id']).state,'pending')

    def test_exact_span_and_timecodes_are_preserved(self):
        draft=self.prepare(); request=self.request(draft)
        request['proposed'][0].update(start_ms=1000,end_ms=5000)
        result=validate_review(draft['id'],self.user,**request)
        self.assertEqual(result['accepted_changes'][0]['start_ms'],1000)
        self.assertEqual(result['accepted_changes'][0]['quote'],self.text)

    def test_fabricated_source_and_value_are_refused(self):
        draft=self.prepare(); request=self.request(draft)
        request['proposed'][0]['quote']='Un besoin inventé'
        with self.assertRaises(ValidationError): validate_review(draft['id'],self.user,**request)
        request=self.request(draft)
        request['proposed'][0].update(kind='observation',field='budget_confirmed',value=True,status='supported')
        with self.assertRaises(ValidationError): validate_review(draft['id'],self.user,**request)
        self.assertFalse(CommercialEvent.objects.exists())

    def test_atomic_rollback_when_outbox_cannot_be_created(self):
        draft=self.prepare(); version=draft['base_version']
        with patch('apps.ai_core.services.field_validation._exchange',side_effect=RuntimeError('stop')):
            with self.assertRaises(RuntimeError): validate_review(draft['id'],self.user,**self.request(draft,authorize_exchange=True))
        self.assertEqual(DossierHead.objects.get(pk=self.account.pk).version,version)
        self.assertFalse(DossierRecord.objects.filter(kind='need').exists())
        self.assertFalse(CommercialEvent.objects.exists())
        self.assertEqual(FieldReview.objects.get(pk=draft['id']).state,'pending')

    def test_concurrent_version_requires_rebase_and_second_validation(self):
        draft=self.prepare()
        append_record(self.account.pk,self.user,expected_version=draft['base_version'],key='other',kind='observation',
            data={'field':'city','value':'Kinshasa','unit':'text','status':'declared','evidence_ids':[]})
        publish_dossier(self.account.pk,self.user,expected_version=draft['base_version'])
        request=self.request(draft)
        with self.assertRaises(DossierConflict): validate_review(draft['id'],self.user,**request)
        new=rebase_review(draft['id'],self.user,revision=draft['revision'],proposed=request['proposed'])
        self.assertEqual(new['revision'],2); self.assertEqual(new['changes'][0]['speaker'],'customer')
        self.assertEqual(FieldReview.objects.get(pk=draft['id']).state,'pending')
        self.assertEqual(validate_review(draft['id'],self.user,**self.request(new))['state'],'validated')

    def test_correct_existing_record_is_a_revision_not_overwrite(self):
        draft=self.prepare(); result=validate_review(draft['id'],self.user,**self.request(draft))
        old=DossierRecord.objects.get(pk=result['record_ids'][0])
        newer=prepare_review(self.account.pk,self.user,text=self.text,external_id='visit-2',proposed=[{
            **draft['changes'][0],'status':'rejected','speaker':'customer','expected_revision':1}])
        validate_review(newer['id'],self.user,revision=1,expected_version=newer['base_version'],proposed=newer['changes'])
        old.refresh_from_db(); self.assertEqual(old.data['status'],'confirmed')
        self.assertEqual(DossierRecord.objects.filter(key=old.key).count(),2)

    def test_no_exchange_without_explicit_authorization(self):
        draft=self.prepare(); validate_review(draft['id'],self.user,**self.request(draft))
        self.assertFalse(FieldExchange.objects.exists())
        self.assertFalse(process_exchange(Mock()))

    def test_unknown_crm_identity_rolls_back_request(self):
        draft=self.prepare(); self.account.crm_id='CRM-inconnu'; self.account.save(update_fields=['crm_id'])
        with self.assertRaises(ValidationError): validate_review(draft['id'],self.user,**self.request(draft,authorize_exchange=True))
        self.assertFalse(CommercialEvent.objects.exists())

    def test_worker_retries_uncertain_delivery_with_same_remote_identity(self):
        draft=self.prepare(); result=validate_review(draft['id'],self.user,**self.request(draft,authorize_exchange=True))
        remote={}; calls=[]
        def send(uid,payload):
            remote[uid]=payload; calls.append(uid)
            if len(calls)==1: raise TimeoutError()
        client=Mock(); client.sync_review_activity.side_effect=send
        self.assertTrue(process_exchange(client))
        FieldExchange.objects.filter(pk=result['exchange_id']).update(next_attempt_at=timezone.now())
        self.assertTrue(process_exchange(client)); self.assertFalse(process_exchange(client))
        self.assertEqual(len(remote),1); self.assertEqual(calls[0],calls[1])
        self.assertEqual(FieldExchange.objects.get().state,'succeeded')

    def test_worker_recovers_expired_lease_and_bounds_failures(self):
        draft=self.prepare(); validate_review(draft['id'],self.user,**self.request(draft,authorize_exchange=True))
        FieldExchange.objects.update(state='processing',lease_until=timezone.now()-timedelta(seconds=1),attempts=4)
        client=Mock(); client.sync_review_activity.side_effect=TimeoutError('private response')
        process_exchange(client)
        row=FieldExchange.objects.get(); self.assertEqual(row.state,'failed')
        self.assertNotIn('private',row.last_error)

    def test_source_withdrawal_or_revoked_access_cancels_exchange(self):
        draft=self.prepare(); validate_review(draft['id'],self.user,**self.request(draft,authorize_exchange=True))
        record_withdrawal(self.account.pk,load_review(draft['id'],self.user).document.source_key)
        client=Mock(); process_exchange(client); client.sync_review_activity.assert_not_called()
        self.assertEqual(FieldExchange.objects.get().state,'cancelled')

    def test_acl_and_unqualified_role(self):
        draft=self.prepare()
        with self.assertRaises(NotFound): load_review(draft['id'],self.other)
        self.user.role='CLIENT_B2B'; self.user.save(update_fields=['role'])
        with self.assertRaises(PermissionDenied): validate_review(draft['id'],self.user,**self.request(draft))

    @override_settings(ONBORA_ACTIVATION_WEBHOOK_TOKEN='local-test-token')
    def test_passive_activation_deduplicates_and_rejects_collision(self):
        payload={'event_id':'provider-1','tenant_id':'tenant-1','status':'ACTIVE','activated_services':['SERVICE'],
            'activation_date':(timezone.now()-timedelta(seconds=1)).isoformat()}
        result=receive_activation(payload,'Bearer local-test-token')
        self.assertFalse(result['duplicate']); self.assertTrue(receive_activation(payload,'Bearer local-test-token')['duplicate'])
        self.assertEqual(CommercialEvent.objects.filter(event_type='activation').count(),1)
        with self.assertRaises(DossierConflict): receive_activation({**payload,'activated_services':['OTHER']},'Bearer local-test-token')

    def test_activation_requires_authentication_and_explicit_fields(self):
        client=APIClient()
        self.assertIn(client.post('/api/sales/integrations/arrowsphere/webhook/',{},format='json').status_code,(401,403))

    def test_refusal_is_distinct_from_silence(self):
        text='Le client refuse la proposition. Aucune réponse à la relance.'
        draft=prepare_review(self.account.pk,self.user,text=text)
        events=[]
        for quote,kind,speaker in [('Le client refuse la proposition.','refusal','customer'),('Aucune réponse à la relance.','no_response','seller')]:
            start=text.index(quote); events.append({'event_type':kind,'quote':quote,'start':start,'end':start+len(quote),'speaker':speaker})
        validate_review(draft['id'],self.user,revision=1,expected_version=draft['base_version'],proposed=[],reviewed_events=events)
        self.assertEqual(set(CommercialEvent.objects.values_list('event_type',flat=True)),{'interaction','refusal','no_response'})

    def test_compensating_event_keeps_original_immutable(self):
        original=CommercialEvent.objects.create(event_key='original',event_type='refusal',enterprise=self.account,actor=self.user,source_ref='review')
        draft=prepare_review(self.account.pk,self.user,text='Correction de la décision.')
        event={'event_type':'correction','quote':'Correction de la décision.','start':0,'end':len('Correction de la décision.'),
               'speaker':'seller','compensates':str(original.pk)}
        validate_review(draft['id'],self.user,revision=1,expected_version=draft['base_version'],proposed=[],reviewed_events=[event])
        self.assertEqual(CommercialEvent.objects.filter(compensates=original).count(),1)
        original.refresh_from_db(); self.assertEqual(original.event_type,'refusal')

    def test_api_versioned_shape_and_validation(self):
        client=APIClient(); client.force_authenticate(self.user)
        response=client.post(f'/api/ai/dossiers/{self.account.pk}/field-reviews/',{'text':self.text},format='json')
        self.assertEqual(response.status_code,201,response.data)
        draft=response.data
        result=client.post(f"/api/ai/field-reviews/{draft['id']}/validate/",self.request(draft),format='json')
        self.assertEqual(result.status_code,200,result.data)
        self.assertEqual(result.data['schema_version'],'field-result.g7.v1')

    def test_report_save_publishes_selected_customer_claims_atomically_and_replays_once(self):
        from kam.models import KamAppointment,KamVisitReport
        client=APIClient(); client.force_authenticate(self.user)
        appointment=KamAppointment.objects.create(enterprise=self.account,kam=self.user,title='Revue',scheduled_at=timezone.now())
        url=f'/api/kam/appointments/{appointment.pk}'
        with patch('apps.ai_core.meeting_report.service.MeetingReportEngine.call_gemini_json',return_value=None):
            prepared=client.post(url+'/report-draft/',{'notes':self.text},format='json')
            self.assertEqual(prepared.status_code,200,prepared.data)
            second=client.post(url+'/report-draft/',{'notes':self.text},format='json')
        self.assertEqual(prepared.data['field_review']['id'],second.data['field_review']['id'])
        payload={**prepared.data['draft'],'draft_token':prepared.data['draft_token'],
                 'dossier_review':self.request(prepared.data['field_review'],authorize_exchange=True)}
        saved=client.post(url+'/report-complete/',payload,format='json')
        self.assertEqual(saved.status_code,201,saved.data)
        report=KamVisitReport.objects.get(); self.assertEqual(len(report.confirmed_needs),1)
        self.assertEqual(report.crm_payload['field_validation']['state'],'validated')
        self.assertEqual(client.post(url+'/report-complete/',payload,format='json').status_code,201)
        self.assertEqual(FieldExchange.objects.count(),1); self.assertEqual(KamVisitReport.objects.count(),1)
        self.assertEqual(CommercialEvent.objects.filter(event_type='need_confirmed').count(),1)

    def test_report_validation_failure_rolls_back_report_and_visit_status(self):
        from kam.models import KamAppointment,KamVisitReport
        client=APIClient(); client.force_authenticate(self.user)
        appointment=KamAppointment.objects.create(enterprise=self.account,kam=self.user,title='Revue',scheduled_at=timezone.now())
        url=f'/api/kam/appointments/{appointment.pk}'
        with patch('apps.ai_core.meeting_report.service.MeetingReportEngine.call_gemini_json',return_value=None):
            prepared=client.post(url+'/report-draft/',{'notes':self.text},format='json').data
        self.account.crm_id=''; self.account.save(update_fields=['crm_id'])
        response=client.post(url+'/report-complete/',{**prepared['draft'],'draft_token':prepared['draft_token'],
            'dossier_review':self.request(prepared['field_review'],authorize_exchange=True)},format='json')
        self.assertEqual(response.status_code,400,response.data)
        self.assertFalse(KamVisitReport.objects.exists()); appointment.refresh_from_db()
        self.assertEqual(appointment.status,'SCHEDULED'); self.assertFalse(CommercialEvent.objects.exists())

    def test_role_and_budget_are_not_confirmed_from_title_or_score(self):
        from kam.models import KamVisitReport
        from kam.views import serialize_kam_visit_report
        report=KamVisitReport.objects.create(enterprise=self.account,kam=self.user,
            bant_scores={'authority':25,'timeline':25,'budget':25,'decision_maker_contacted':True})
        self.account.contact_role='Directeur Général'; self.account.save(update_fields=['contact_role'])
        result=serialize_kam_visit_report(report)['bant_scores']
        self.assertFalse(result['decision_maker_contacted']); self.assertFalse(result['budget_discussed'])
        self.assertFalse(result['has_explicit_timeline'])

    def test_occurrence_and_ingestion_are_distinct(self):
        occurred=timezone.now()-timedelta(days=2)
        draft=self.prepare(occurred_at=occurred)
        validate_review(draft['id'],self.user,**self.request(draft))
        event=CommercialEvent.objects.get(event_type='interaction')
        self.assertEqual(event.occurred_at,occurred)
        self.assertGreater(event.ingested_at,event.occurred_at)

    def test_shared_literal_adapters_never_infer_customer_confirmation(self):
        from .services.conversation import ConversationService
        from .services.extraction import QualificationExtractor
        from .post_call.service import PostCallExecutionEngine
        from .meeting_report.service import MeetingReportEngine
        for adapter in (ConversationService,QualificationExtractor,PostCallExecutionEngine,MeetingReportEngine):
            draft=adapter.prepare_account_review(self.account.pk,self.user,transcript=self.text)
            self.assertEqual(draft['schema_version'],'field-review.g7.v1')
            self.assertEqual(draft['changes'][0]['status'],'declared')
            self.assertEqual(draft['changes'][0]['speaker'],'unknown')
        self.assertFalse(CommercialEvent.objects.exists())

    def test_sector_click_is_not_canonical_customer_interest(self):
        from catalog.models import ServiceCatalog
        from kam.models import SectorOfferEvent
        from .services.sector_event_projection import project_sector_event
        service=ServiceCatalog.objects.create(name='Offre',category='CLOUD')
        click=SectorOfferEvent.objects.create(enterprise=self.account,service=service,kind='DECLINED',
            day=timezone.localdate(),recorded_by=self.user)
        event=project_sector_event(click); project_sector_event(click)
        self.assertEqual(event.event_type,'interaction'); self.assertIsNone(event.data['customer_interest'])
        self.assertEqual(CommercialEvent.objects.count(),1)

    def test_revoked_actor_cancels_before_transport(self):
        draft=self.prepare(); validate_review(draft['id'],self.user,**self.request(draft,authorize_exchange=True))
        self.account.assigned_kam=self.other; self.account.save(update_fields=['assigned_kam'])
        client=Mock(); process_exchange(client); client.sync_review_activity.assert_not_called()
        self.assertEqual(FieldExchange.objects.get().state,'cancelled')

    def test_stale_worker_cannot_finalize_another_lease(self):
        import uuid
        draft=self.prepare(); validate_review(draft['id'],self.user,**self.request(draft,authorize_exchange=True))
        client=Mock(); client.sync_review_activity.side_effect=lambda *args: FieldExchange.objects.update(lease_token=uuid.uuid4())
        process_exchange(client)
        self.assertEqual(FieldExchange.objects.get().state,'processing')
        self.assertFalse(CommercialEvent.objects.filter(event_type='exchange_delivered').exists())

    def test_transport_is_one_patch_to_stable_note_identity(self):
        from kam.integrations.dynamics.client import DataverseClient
        client=DataverseClient(tenant_id='tenant',client_id='client',client_secret='local-test',
            resource_url='https://crm.example',simulation_mode=False)
        response=Mock(status_code=204)
        uid='c330e461-e89f-4edf-bcdf-e8a92fa67440'
        with patch.object(client,'_get_access_token',return_value='local-test'),patch('kam.integrations.dynamics.client.requests.request',return_value=response) as http:
            self.assertEqual(client.sync_review_activity(uid,{'subject':'Revue'})['annotationid'],uid)
        self.assertEqual(http.call_count,1); self.assertEqual(http.call_args.args[0],'PATCH')
        self.assertIn(f'annotations({uid})',http.call_args.args[1]); self.assertFalse(http.call_args.kwargs['allow_redirects'])

    def test_unsupported_false_boolean_is_not_a_valid_correction(self):
        draft=prepare_review(self.account.pk,self.user,text='Budget confirmé.')
        row={**draft['changes'][0],'speaker':'customer','status':'supported','value':False}
        with self.assertRaises(ValidationError): validate_review(draft['id'],self.user,revision=1,
            expected_version=draft['base_version'],proposed=[row])

    def test_win_requires_customer_signature_date_and_reviewed_outcome(self):
        quote=f'Le contrat est signé le {timezone.localdate().isoformat()}.'
        draft=prepare_review(self.account.pk,self.user,text=quote)
        self.assertEqual(len(draft['changes']),3)
        self.assertTrue(all(row['status']=='declared' for row in draft['changes']))
        rows=[{**row,'speaker':'customer','status':'supported'} for row in draft['changes']]
        result=validate_review(draft['id'],self.user,revision=1,expected_version=draft['base_version'],proposed=rows)
        from .services.commercial_decision import read_decision
        self.assertEqual(read_decision(result['decision_id'],self.user)['stage'],'WON')
        self.assertEqual(CommercialEvent.objects.filter(event_type='won').count(),1)

    def test_rejection_of_draft_does_not_publish_claim_or_queue_exchange(self):
        draft=self.prepare()
        result=validate_review(draft['id'],self.user,**self.request(draft,decision='reject'))
        self.assertEqual(result['state'],'rejected')
        self.assertFalse(FieldExchange.objects.exists()); self.assertFalse(CommercialEvent.objects.exists())
        self.assertFalse(DossierRecord.objects.filter(kind='need').exists())

    def test_parent_withdrawal_invalidates_derived_quotes_and_erases_review_payloads(self):
        from .dossier.retention import retire_document
        from .dossier.service import DossierUnavailable
        draft=self.prepare(); result=validate_review(draft['id'],self.user,**self.request(draft,authorize_exchange=True))
        parent=load_review(draft['id'],self.user).document
        record_withdrawal(self.account.pk,parent.source_key)
        with self.assertRaises(DossierUnavailable): get_dossier(self.account.pk,principal=self.user)
        retire_document(parent.pk,self.user,expected_version=result['dossier_version'])
        review=FieldReview.objects.get(pk=draft['id']); outbox=FieldExchange.objects.get()
        self.assertEqual(review.proposed,[]); self.assertEqual(review.result,{})
        self.assertEqual((outbox.state,outbox.payload),('cancelled',{}))
        dossier=get_dossier(self.account.pk,principal=self.user)
        self.assertNotIn(self.text,str(dossier))

    def test_quote_withdrawal_cascades_to_original_review(self):
        from .dossier.models import DossierPassage
        from .dossier.retention import retire_document
        draft=self.prepare(); result=validate_review(draft['id'],self.user,**self.request(draft))
        span=DossierPassage.objects.get(pk=result['accepted_changes'][0]['evidence_id'])
        retire_document(span.document_id,self.user,expected_version=result['dossier_version'])
        review=FieldReview.objects.select_related('document').get(pk=draft['id'])
        self.assertTrue(review.document.erased)
        self.assertEqual(review.state,'withdrawn')

    def test_destination_change_requires_new_authorization(self):
        draft=self.prepare(); validate_review(draft['id'],self.user,**self.request(draft,authorize_exchange=True))
        client=Mock()
        with patch('apps.ai_core.services.exchange_target.target_fingerprint',return_value='another-destination'):
            process_exchange(client)
        client.sync_review_activity.assert_not_called()
        self.assertEqual(FieldExchange.objects.get().state,'cancelled')

    def test_erasure_scrubs_payload_without_rewriting_historical_delivery(self):
        from .dossier.retention import retire_document
        draft=self.prepare(); result=validate_review(draft['id'],self.user,**self.request(draft,authorize_exchange=True))
        process_exchange(Mock())
        review=load_review(draft['id'],self.user)
        retire_document(review.document_id,self.user,expected_version=result['dossier_version'])
        row=FieldExchange.objects.get()
        self.assertEqual(row.state,'succeeded'); self.assertEqual(row.payload,{})
        self.assertIsNotNone(row.completed_at)

    def test_unknown_occurrence_is_not_replaced_with_ingestion_time(self):
        draft=self.prepare(); self.assertIsNone(draft['occurred_at'])
        validate_review(draft['id'],self.user,**self.request(draft))
        event=CommercialEvent.objects.get(event_type='interaction')
        self.assertIsNone(event.occurred_at); self.assertIsNotNone(event.ingested_at)
