"""G8 provenance, reconciliation, scheduling, ACL and batched-read regressions."""
import uuid
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
from django.contrib.auth import get_user_model
from django.db import connection, transaction
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.test import APIClient
from sales.models import Enterprise
from catalog.models import ServiceCatalog
from .models import AccountWatch, CommercialEvent, CompanyResearchJob, RadarProjection, WatchNotification
from .dossier.models import DossierHead
from .dossier.service import register_document, register_passage, append_record, publish_dossier
from .dossier.retention import retire_document
from .services.field_review import prepare_review
from .services.field_validation import validate_review
from .services.intelligence_sources import read_accounts
from .services.canonical_radar import radar_for
from .services.canonical_comparison import compare, gower
from .services.canonical_sector import overview
from .services.account_watch import schedule, settle, retry, metrics, deliver_notifications


class IntelligenceTests(TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.enterContext(override_settings(ONBORA_DOSSIER_WITHDRAWAL_LEDGER=str(Path(directory)/'ledger')))
        self.user = get_user_model().objects.create_user(username='g8', role='KAM')
        self.other = get_user_model().objects.create_user(username='g8-other', role='KAM')
        self.account = self.company('Compte A')
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def company(self, name, owner=None):
        return Enterprise.objects.create(name=name, sector='Industrie', city='Kinshasa', assigned_kam=owner or self.user)

    def review_event(self, kind='proposal', text='Le client accepte la proposition.', account=None, when=True, **kwargs):
        account = account or self.account
        draft = prepare_review(account.pk, self.user, text=text, external_id=str(uuid.uuid4()),
            occurred_at=timezone.now()-timedelta(days=1) if when is True else when or None)
        result = validate_review(draft['id'], self.user, revision=draft['revision'], expected_version=draft['base_version'],
            proposed=[], reviewed_events=[{'event_type':kind,'quote':text,'start':0,'end':len(text),
                'speaker':'customer', **kwargs}])
        return CommercialEvent.objects.get(pk=result['event_ids'][-1])

    def publish(self, account=None, employee=100, sites=10):
        account = account or self.account
        version = DossierHead.objects.filter(pk=account.pk).values_list('version', flat=True).first() or 0
        text = f'Effectif : {employee} employés. Présence : {sites} sites. Secteur Industrie. Ville Kinshasa.'
        doc = register_document(account.pk, self.user, expected_version=version, source_key=str(uuid.uuid4()),
            content=text, origin='client', access_status='declared')
        span = register_passage(doc.pk, self.user, expected_version=version, start=0, end=len(text), quote=text)
        for field,value,unit in [('employee_count',employee,'count'),('site_count',sites,'count'),
                ('sector','Industrie','text'),('city','Kinshasa','text')]:
            append_record(account.pk, self.user, expected_version=version, key=field, kind='observation',
                data={'field':field,'value':value,'unit':unit,'status':'supported','evidence_ids':[str(span.pk)]})
        publish_dossier(account.pk, self.user, expected_version=version)
        return doc

    def test_absent_history_is_unknown_on_all_adapters(self):
        from kam.services.radar_service import SignalRuleEvaluator
        from kam.services.churn_radar_service import ChurnRadarService
        from .churn_radar.service import ChurnRadarEngine
        outputs = [radar_for(self.user,self.account.pk), SignalRuleEvaluator.evaluate_canonical(self.account.pk,self.user),
            ChurnRadarService.evaluate_canonical(self.account.pk,self.user), ChurnRadarEngine().analyze_account(self.account.pk,self.user)]
        self.assertEqual(len({r['fingerprint'] for r in outputs}),1)
        for row in outputs:
            self.assertIsNone(row['days_without_action'])
            self.assertEqual(row['risk_level'],'UNKNOWN')
            self.assertEqual(row['signals'],[])

    def test_root_incident_deduplicated_and_resolution_first(self):
        for _ in range(2):
            self.review_event('incident_opened','Incident racine INC-1 critique : coupure confirmée.',
                root_incident_id='INC-1',severity='critical')
        radar = radar_for(self.user,self.account.pk,persist=True)
        self.assertEqual(radar['incident_roots'],1)
        self.assertEqual(radar['risk_level'],'CRITICAL')
        self.assertIn('Résoudre',radar['action'])
        self.assertEqual(radar['upsell_opportunities'],[])

    def test_incident_resolution_removes_open_risk(self):
        self.review_event('incident_opened','Incident INC-1 critique confirmé.',root_incident_id='INC-1',severity='critical',
            when=timezone.now()-timedelta(days=2))
        self.review_event('incident_resolved','Incident INC-1 résolu.',root_incident_id='INC-1')
        radar = radar_for(self.user,self.account.pk)
        self.assertEqual(radar['incident_roots'],0)
        self.assertFalse(any(s['code']=='INCIDENT' for s in radar['signals']))

    def test_root_and_critical_claim_require_exact_source(self):
        with self.assertRaises(ValidationError):
            self.review_event('incident_opened','Incident INC-1 déclaré.',root_incident_id='INC-1',severity='critical')
        self.assertFalse(CommercialEvent.objects.exists())

    def test_undated_event_never_becomes_dated_inactivity(self):
        self.review_event(when=False)
        self.assertIsNone(radar_for(self.user,self.account.pk)['days_without_action'])

    def test_compensation_outside_window_excludes_original(self):
        original = self.review_event()
        self.review_event('correction','Correction de la déclaration précédente.',compensates=str(original.pk))
        self.assertNotIn(str(original.pk),radar_for(self.user,self.account.pk)['event_ids'])

    def test_repeat_persist_one_projection_per_fingerprint(self):
        radar_for(self.user,self.account.pk,True)
        radar_for(self.user,self.account.pk,True)
        self.assertEqual(RadarProjection.objects.count(),1)
        self.review_event()
        radar_for(self.user,self.account.pk,True)
        self.assertEqual(RadarProjection.objects.count(),2)

    def test_read_radar_is_side_effect_free(self):
        self.assertEqual(self.api.get(f'/api/kam/intelligence/radar/{self.account.pk}/').status_code,200)
        self.assertFalse(RadarProjection.objects.exists())

    def test_old_contact_is_measured_inactivity(self):
        self.review_event(when=timezone.now()-timedelta(days=70))
        self.assertTrue(any(s['code']=='INACTIVITY' for s in radar_for(self.user,self.account.pk)['signals']))

    def test_overdue_contract_is_not_dropped(self):
        version = 0
        text = 'Fin du contrat : 2020-01-01.'
        doc = register_document(self.account.pk,self.user,expected_version=version,source_key='contract',content=text,origin='client',access_status='declared')
        passage = register_passage(doc.pk,self.user,expected_version=version,start=0,end=len(text),quote=text)
        append_record(self.account.pk,self.user,expected_version=version,key='end',kind='observation',
            data={'field':'contract_end_date','value':'2020-01-01','unit':'text','status':'supported','evidence_ids':[str(passage.pk)]})
        publish_dossier(self.account.pk,self.user,expected_version=version)
        self.assertLess(radar_for(self.user,self.account.pk)['renewal_days'],0)

    def test_unauthorized_pair_is_not_disclosed(self):
        hidden = self.company('Secret',self.other)
        with self.assertRaises(NotFound): compare(self.user,self.account.pk,hidden.pk)
        self.assertEqual(self.api.get(f'/api/kam/intelligence/radar/{hidden.pk}/').status_code,404)

    def test_no_peer_abstains(self):
        self.assertIsNone(compare(self.user,self.account.pk)['selected_peer'])

    def test_gower_zero_range_is_omitted_not_perfect(self):
        entry = {'value':100,'as_of':timezone.now(),'record_id':'a'}
        result = gower({'employee_count':entry},{'employee_count':entry},{'employee_count':0})
        self.assertIsNone(result['distance'])
        self.assertEqual(result['coverage'],0)
        self.assertFalse(result['eligible'])

    def test_gower_different_periods_abstains(self):
        from .services.canonical_comparison import features
        a = {'value':'Industrie','as_of':timezone.now(),'record_id':'a'}
        b = {**a,'as_of':a['as_of']-timedelta(days=100)}
        self.assertFalse(gower({'sector':a},{'sector':b},{})['eligible'])
        item={'dossier':{'evidence':[{'id':'e','captured_at':timezone.now().isoformat()}]},
            'observations':{'site_count':{'id':'r','valid_from':'2010-01-01T00:00:00+00:00',
                'data':{'value':10,'evidence_ids':['e']}}}}
        self.assertEqual(features(item,timezone.now()),{})

    def test_comparison_only_verified_attributes_and_no_sales_transfer(self):
        peer = self.company('Compte B')
        self.publish()
        self.publish(peer,employee=101,sites=11)
        self.publish(self.company('Compte C'),employee=200,sites=20)
        result = compare(self.user,self.account.pk)
        self.assertEqual(result['selected_peer']['id'],peer.pk)
        self.assertEqual(result['commercial_recommendations'],[])
        self.assertIsNone(result['conversion_probability'])

    def test_withdrawal_invalidates_cached_projection_and_comparison(self):
        doc = self.publish()
        radar_for(self.user,self.account.pk,True)
        retire_document(doc.pk,self.user,expected_version=1)
        self.assertEqual(read_accounts(self.user)[self.account.pk]['observations'],{})

    def test_empty_and_small_cohort_never_zero_rates(self):
        result = overview(self.user,sector='Inconnu')
        self.assertEqual(result['company_count'],0)
        self.assertIsNone(result['rates']['resolved_proposal_win_rate'])
        self.review_event()
        self.assertIsNone(overview(self.user)['flows']['proposal'])

    def test_click_is_not_customer_proposal(self):
        CommercialEvent.objects.create(event_key='click',event_type='interaction',enterprise=self.account,
            source_system='sector_offer',data={'action':'PROPOSED'})
        self.assertEqual(read_accounts(self.user)[self.account.pk]['events'],[])

    def test_sector_distinct_accounts_reconcile_with_events(self):
        service = ServiceCatalog.objects.create(name='Connectivité',category='CONNECTIVITY')
        for i in range(5):
            account = self.account if i==0 else self.company(f'Population {i}')
            self.review_event(account=account,service_id=service.pk)
        self.review_event(service_id=service.pk)
        data = overview(self.user,include_trace=True)
        self.assertEqual(data['flows']['proposal'],5)
        self.assertEqual(data['offers'][0]['proposed'],5)
        self.assertEqual(len(set(data['reconciliation']['event_ids'])),12)
        self.assertIsNone(data['rates']['retention_rate'])
        self.assertIsNone(data['revenue']['realized'])

    def test_batched_query_count_constant(self):
        self.publish()
        with CaptureQueriesContext(connection) as captured:
            read_accounts(self.user)
        initial = len(captured)
        self.publish(self.company('Compte B'),employee=102)
        with CaptureQueriesContext(connection) as captured:
            read_accounts(self.user)
        self.assertEqual(initial,len(captured))

    def test_watch_tracks_all_accounts_and_fair_rotation(self):
        for i in range(6): self.company(f'Veille {i}')
        first = schedule(self.user)
        self.assertEqual(AccountWatch.objects.count(),7)
        self.assertEqual(len(first['jobs']),3)
        selected = set(AccountWatch.objects.filter(state='running').values_list('enterprise_id',flat=True))
        for job in CompanyResearchJob.objects.all():
            job.state='completed'; job.application_diagnostics={'accepted':0}; job.save(); settle(job)
        schedule(self.user)
        second = set(AccountWatch.objects.filter(state='running').values_list('enterprise_id',flat=True))
        self.assertFalse(selected & second)

    def test_watch_backoff_circuit_dead_letter_and_admin_retry(self):
        schedule(self.user)
        row = AccountWatch.objects.get(enterprise=self.account)
        for failure in range(1,6):
            job = CompanyResearchJob.objects.get(pk=row.job_id)
            job.state='failed'; job.save()
            row.state='running'; row.save(); settle(job); row.refresh_from_db()
            self.assertGreater(row.next_due,timezone.now())
            if failure==3: self.assertEqual(row.state,'circuit_open')
        self.assertEqual(row.state,'dead_letter')
        with self.assertRaises(PermissionDenied): retry(self.user,self.account.pk)
        admin = get_user_model().objects.create_user(username='g8-admin',role='ADMIN')
        retry(admin,self.account.pk)
        row.refresh_from_db(); self.assertEqual(row.state,'due')

    def test_watch_budget_is_not_waived_by_retry(self):
        schedule(self.user)
        row=AccountWatch.objects.get(enterprise=self.account)
        row.state='waiting'; row.next_due=timezone.now(); row.attempts_in_budget=3; row.save()
        schedule(self.user)
        row.refresh_from_db(); self.assertEqual(row.delay_reason,'budget_exhausted')

    def test_coverage_includes_untracked_and_unknown_cost(self):
        data=metrics(self.user)
        self.assertEqual(data['untracked'],1)
        self.assertEqual(data['coverage_last_24h'],0)
        self.assertIsNone(data['cost_per_accepted_fact'])

    def test_outbox_is_atomic_idempotent_and_visible_after_commit(self):
        self.publish()
        schedule(self.user)
        job=CompanyResearchJob.objects.get()
        job.state='completed'; job.application_diagnostics={'accepted':2,'dossier_version':1}; job.save()
        with self.captureOnCommitCallbacks(execute=True):
            settle(job)
            self.assertEqual(WatchNotification.objects.get().state,'pending')
        settle(job); deliver_notifications()
        self.assertEqual(WatchNotification.objects.count(),1)
        self.assertEqual(WatchNotification.objects.get().state,'delivered')
        response=self.api.get('/api/kam/intelligence/watch/')
        self.assertEqual(len(response.data['notifications']),1)
        self.assertEqual(response.data['coverage']['accepted_facts'],2)

    def test_rollback_never_delivers_notification(self):
        self.publish(); schedule(self.user)
        job=CompanyResearchJob.objects.get()
        job.state='completed'; job.application_diagnostics={'accepted':1,'dossier_version':1}; job.save()
        try:
            with transaction.atomic():
                settle(job)
                raise RuntimeError('rollback')
        except RuntimeError:
            pass
        self.assertFalse(WatchNotification.objects.exists())

    def test_revoked_notification_is_cancelled(self):
        self.publish(); schedule(self.user)
        job=CompanyResearchJob.objects.get()
        WatchNotification.objects.create(job=job,recipient=self.user,enterprise=self.account,dossier_version=1)
        self.account.assigned_kam=self.other; self.account.save()
        deliver_notifications()
        self.assertEqual(WatchNotification.objects.get().state,'cancelled')

    def test_invalid_filters_and_cross_scope_never_start_jobs(self):
        self.assertEqual(self.api.get('/api/kam/intelligence/sector/?days=0').status_code,400)
        hidden=self.company('Secret',self.other)
        self.assertEqual(self.api.post('/api/kam/intelligence/watch/',{'enterprise_id':hidden.pk},format='json').status_code,404)
        self.assertFalse(CompanyResearchJob.objects.exists())

    @override_settings(ONBORA_RESEARCH_ACQUISITION_ENABLED=True)
    def test_strict_job_ingestion_outbox_notification_and_http_screen(self):
        from .test_company_research import observation
        from .test_ingestion_g3 import packet
        from .company_analysis.worker import process_next_research
        data=observation()
        self.account.name=data['result']['subject']['name']
        self.account.city='Kinshasa'; self.account.website='https://example.com'; self.account.save()
        scheduled=schedule(self.user)
        self.assertEqual(scheduled['queued'],1)
        data['operation']='refresh'
        client=Mock()
        client.create.return_value=(data,1)
        client.acquisition.return_value=(packet(data),1)
        process_next_research(client)
        self.assertFalse(WatchNotification.objects.exists())
        with self.captureOnCommitCallbacks(execute=True):
            process_next_research(client)
        self.assertEqual(WatchNotification.objects.get().state,'delivered')
        result=self.api.get('/api/kam/intelligence/watch/').data
        self.assertEqual(len(result['notifications']),1)
        self.assertEqual(result['coverage']['accepted_facts'],2)
        self.assertEqual(result['coverage']['coverage_last_24h'],1)
        self.assertEqual(result['coverage']['due_coverage_last_24h'],1)
        self.assertEqual(result['coverage']['request_units'],2)
        self.assertIsNotNone(result['items'][0]['last_attempt'])
        client.create.assert_called_once()
        client.acquisition.assert_called_once()
        self.assertFalse(process_next_research(client))
        self.assertEqual(WatchNotification.objects.count(),1)

    def test_terminal_job_reconciles_after_worker_interruption(self):
        schedule(self.user)
        job=CompanyResearchJob.objects.get()
        job.state='failed'; job.save()
        schedule(self.user)
        row=AccountWatch.objects.get()
        self.assertEqual(row.failures,1)
        self.assertEqual(row.state,'waiting')

    def test_anonymized_sector_http_never_returns_trace_identifiers(self):
        result=self.api.get('/api/kam/intelligence/sector/').data
        self.assertNotIn('event_ids',result['reconciliation'])
        self.assertNotIn('record_ids',result['reconciliation'])

    def test_undated_and_future_events_do_not_enter_window(self):
        self.review_event(when=False)
        data=overview(self.user,include_trace=True)
        self.assertEqual(data['reconciliation']['event_ids'],[])

    def test_saturated_owner_does_not_lock_each_account(self):
        for i in range(20): self.company(f'Veille de capacité {i}')
        schedule(self.user)
        with CaptureQueriesContext(connection) as queries:
            schedule(self.user)
        self.assertLess(len(queries),20)
        self.assertEqual(AccountWatch.objects.filter(delay_reason='concurrency_budget').count(),18)

    def test_verified_stock_and_contract_money_exclude_competitors_and_unquoted_price(self):
        from .dossier.service import register_offer
        service=ServiceCatalog.objects.create(name='Fibre',category='CONNECTIVITY')
        offer=register_offer(service,'g8',{'name':'Fibre'})
        for i in range(5):
            account=self.account if i==0 else self.company(f'Contrat {i}')
            quote='Abonnement actif : 100 USD/month.'
            doc=register_document(account.pk,self.user,expected_version=0,source_key='contract',content=quote,origin='client',access_status='declared')
            passage=register_passage(doc.pk,self.user,expected_version=0,start=0,end=len(quote),quote=quote)
            for key,provider,price in [('own','ORANGE_BUSINESS',100.0),('other','CONCURRENT',100.0),('unquoted','ORANGE_BUSINESS',999.0)]:
                append_record(account.pk,self.user,expected_version=0,key=key,kind='installed_service',data={
                    'name':'Fibre','service_id':service.pk,'offer_version_id':str(offer.pk),'provenance':'verified',
                    'provider':provider,'contract_status':'ACTIVE','monthly_cost':price,'currency':'USD','evidence_ids':[str(passage.pk)]})
            publish_dossier(account.pk,self.user,expected_version=0)
        data=overview(self.user)
        self.assertEqual(data['stock']['active_verified_accounts'],5)
        self.assertEqual(data['revenue']['verified_recurring'],500)
        self.assertIsNone(data['revenue']['realized'])

    def test_reassignment_during_batch_read_is_rechecked(self):
        from .services.intelligence_sources import validate_snapshots
        self.publish()
        def change(*args,**kwargs):
            result=validate_snapshots(*args,**kwargs)
            Enterprise.objects.filter(pk=self.account.pk).update(assigned_kam=self.other)
            return result
        with patch('apps.ai_core.services.intelligence_sources.validate_snapshots',side_effect=change):
            self.assertEqual(read_accounts(self.user),{})

    def test_unassigned_account_does_not_distort_watch_denominator(self):
        schedule(self.user)
        self.account.assigned_kam=None; self.account.save()
        admin=get_user_model().objects.create_user(username='g8-denominator',role='ADMIN')
        result=metrics(admin)
        self.assertEqual(result['eligible'],0)
        self.assertEqual(result['tracked'],0)
        self.assertIsNone(result['due_coverage_last_24h'])
