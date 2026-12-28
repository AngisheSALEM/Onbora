from datetime import timedelta
from tempfile import TemporaryDirectory
from pathlib import Path
from django.test import TestCase, SimpleTestCase, override_settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.exceptions import ValidationError, NotFound
from sales.models import Enterprise
from catalog.models import ServiceCatalog
from .domain.commercial_policy import coverage, recurring_finance, offer_fit
from .dossier.service import register_document, register_passage, append_record, publish_dossier, register_offer
from .dossier.models import DossierOfferAlias
from .services.commercial_decision import evaluate_account, approve_proposal, read_decision, transition_need
from .models import QualificationDecision, CommercialEvent


def rules(service_id=1, **changes):
    return {'service_id':service_id,'availability':'available','taxonomies':['connectivity'],'zones':[],
        'prerequisites':{},'exclusions':{},'source_ref':'catalog:validated',
        'valid_until':(timezone.now()+timedelta(days=10)).isoformat(),**changes}


class PurePolicyTests(SimpleTestCase):
    def test_coverage_zero_and_one(self):
        empty=coverage({'a':'.5','b':'.5'},{'a':None,'b':None})
        self.assertEqual((empty['coverage'],empty['lower'],empty['upper'],empty['observed']),(0,0,100,None))
        full=coverage({'a':'.5','b':'.5'},{'a':1,'b':0})
        self.assertEqual((full['coverage'],full['lower'],full['upper'],full['observed']),(1,50,50,50))

    def test_partial_bounds_and_monotonicity(self):
        for value in (0,.25,.5,.75,1):
            score=coverage({'a':'.25','b':'.75'},{'a':value,'b':None})
            self.assertEqual(score['lower'],25*value)
            self.assertLessEqual(score['lower'],score['observed'])
            self.assertGreaterEqual(score['upper'],score['observed'])

    def test_invalid_weights_values_and_nonfinite_inputs(self):
        for weights,values in (({'a':.3},{'a':1}),({'a':-1,'b':2},{'a':1,'b':1}),
            ({'a':1},{'a':1.1}),({'a':1},{'a':float('nan')}),({'a':True},{'a':1})):
            with self.assertRaises(ValueError): coverage(weights,values)

    def test_veto_does_not_disappear_in_the_score(self):
        self.assertTrue(coverage({'a':1},{'a':1},veto=True)['suspended'])

    def test_financial_inputs_require_quantity_and_period(self):
        self.assertIsNone(recurring_finance(10,None,1,currency='USD',period='month')['mrr'])
        self.assertIsNone(recurring_finance(10,2,1,currency='USD',period='year')['mrr'])
        self.assertEqual(recurring_finance('10.005',2,None,currency='USD',period='month')['mrr'],'20.01')
        self.assertIsNone(recurring_finance(10,2,None,currency='USD',period='month')['gross_margin'])
        self.assertEqual(recurring_finance(10,2,4,currency='USD',period='month')['gross_margin'],'12.00')

    def test_incompatible_offer_is_never_eligible(self):
        result=offer_fit({'taxonomy':'connectivity','status':'confirmed'},rules(exclusions={'banned':True}),{'banned':True},[])
        self.assertEqual(result['eligibility'],'ineligible')

    def test_hypothesis_is_not_ready_even_with_available_catalogue(self):
        result=offer_fit({'taxonomy':'connectivity','status':'hypothesis'},rules(),{},[])
        self.assertEqual(result['eligibility'],'unknown')
        self.assertIn('confirmed_need',result['missing_information'])
        self.assertEqual(result['score']['observed'],100)

    def test_unknown_zone_and_prerequisite_are_not_assumed_true(self):
        result=offer_fit({'taxonomy':'connectivity','status':'confirmed'},rules(zones=['Kinshasa'],prerequisites={'fiber':True}),{},[])
        self.assertEqual(result['eligibility'],'unknown')
        wrong_type=offer_fit({'taxonomy':'connectivity','status':'confirmed'},rules(prerequisites={'fiber':True}),{'fiber':1},[])
        self.assertEqual(wrong_type['eligibility'],'ineligible')


class CommercialDecisionTests(TestCase):
    def setUp(self):
        folder=self.enterContext(TemporaryDirectory())
        self.enterContext(override_settings(ONBORA_DOSSIER_WITHDRAWAL_LEDGER=str(Path(folder)/'ledger')))
        self.user=get_user_model().objects.create_user(username='g5',role='KAM')
        self.other=get_user_model().objects.create_user(username='g5-other',role='KAM')
        self.account=Enterprise.objects.create(name='Compte',assigned_kam=self.user)
        self.service=ServiceCatalog.objects.create(name='Secours',category='CONNECTIVITY',description='Accès',benefits='')
        self.offer=register_offer(self.service,'g5.1',{'rules':rules(self.service.pk)})
        text='Nous demandons un accès de secours.'
        self.doc=register_document(self.account.pk,self.user,expected_version=0,source_key='client',
            content=text,origin='client',access_status='declared')
        self.span=register_passage(self.doc.pk,self.user,expected_version=0,start=0,end=len(text),quote=text)

    def need(self,status='confirmed',key='need'):
        return append_record(self.account.pk,self.user,expected_version=0,key=key,kind='need',data={
            'taxonomy':'connectivity','statement':self.doc.content,'status':status,
            'confirmation_basis':'customer_declaration' if status=='confirmed' else None,'evidence_ids':[str(self.span.pk)]})

    def fact(self,key,value):
        labels={'budget_confirmed':'Budget confirmé', 'decision_maker_verified':'Décideur identifié',
                'timeline_confirmed':'Calendrier confirmé','sales_accepted':'Commercial accepte le dossier'}
        text=labels.get(key,str(value))
        doc=register_document(self.account.pk,self.user,expected_version=0,source_key='fact:'+key,
            content=text,origin='client',access_status='declared')
        span=register_passage(doc.pk,self.user,expected_version=0,start=0,end=len(text),quote=text)
        return append_record(self.account.pk,self.user,expected_version=0,key=key,kind='observation',
            data={'field':key,'value':value,'unit':'text','status':'supported','evidence_ids':[str(span.pk)]})

    def publish(self):
        publish_dossier(self.account.pk,self.user,expected_version=0)

    def test_empty_dossier_has_no_fabricated_offer(self):
        self.publish()
        result=evaluate_account(self.account.pk,self.user)
        self.assertEqual(result['offers'],[])
        self.assertFalse(result['can_prepare_proposal'])

    def test_eligible_need_still_requires_human_approval(self):
        self.need();self.publish()
        result=evaluate_account(self.account.pk,self.user)
        self.assertEqual(result['offers'][0]['eligibility'],'eligible')
        self.assertEqual(result['stage'],'MQL')
        self.assertFalse(result['can_prepare_proposal'])
        with self.assertRaises(ValidationError): approve_proposal(result['id'],self.user)

    def test_bant_and_human_approval_are_bound_to_the_version(self):
        self.need()
        for key in ('budget_confirmed','decision_maker_verified','timeline_confirmed','sales_accepted'): self.fact(key,True)
        self.publish()
        result=evaluate_account(self.account.pk,self.user)
        self.assertEqual(result['stage'],'SQL')
        approved=approve_proposal(result['id'],self.user)
        self.assertTrue(approved['can_prepare_proposal'])
        approve_proposal(result['id'],self.user)
        self.assertEqual(CommercialEvent.objects.filter(event_type='proposal_preparation_approved').count(),1)
        self.assertFalse(approved['external_action_authorized'])

    def test_alias_prevents_a_duplicate_acquisition(self):
        self.need()
        DossierOfferAlias.objects.create(alias='Lien secours',offer_version=self.offer)
        append_record(self.account.pk,self.user,expected_version=0,key='installed',kind='installed_service',
            data={'name':'Lien secours','provider':'AUTRE','contract_status':'ACTIVE','provenance':'declared','evidence_ids':[]})
        self.publish()
        result=evaluate_account(self.account.pk,self.user)
        self.assertEqual(result['offers'][0]['eligibility'],'ineligible')

    def test_rejected_need_suspends_other_confirmed_need(self):
        self.need();self.need('rejected',key='negative');self.publish()
        result=evaluate_account(self.account.pk,self.user)
        self.assertTrue(all(o['eligibility']=='ineligible' for o in result['offers']))

    def test_canonical_adapters_share_one_decision(self):
        from .domain.recommendation import recommend_account_services
        from .services.lead_offer_analysis import analyze_account_offers
        self.need();self.publish()
        self.assertEqual(recommend_account_services(self.account.pk,self.user)['id'],analyze_account_offers(self.account.pk,self.user)['id'])
        self.assertEqual(QualificationDecision.objects.count(),1)

    def test_another_kam_cannot_read_or_approve(self):
        self.need();self.publish()
        result=evaluate_account(self.account.pk,self.user)
        with self.assertRaises(NotFound): read_decision(result['id'],self.other)

    def test_approval_is_not_reused_after_dossier_revision(self):
        need=self.need();self.publish()
        result=evaluate_account(self.account.pk,self.user)
        transition_need(self.account.pk,self.user,key='need',expected_version=1,expected_revision=need.revision,target='contradicted')
        self.assertFalse(read_decision(result['id'],self.user)['is_current'])

    def test_obsolete_need_does_not_resurrect_previous_confirmation(self):
        need=self.need();self.publish()
        transition_need(self.account.pk,self.user,key='need',expected_version=1,expected_revision=need.revision,target='obsolete')
        self.assertEqual(evaluate_account(self.account.pk,self.user)['offers'],[])

    def test_ineligible_version_is_excluded_from_approved_proposal(self):
        register_offer(self.service,'blocked',{'rules':rules(self.service.pk,availability='unavailable')})
        self.need()
        for key in ('budget_confirmed','decision_maker_verified','timeline_confirmed','sales_accepted'): self.fact(key,True)
        self.publish()
        result=evaluate_account(self.account.pk,self.user)
        approved=approve_proposal(result['id'],self.user)
        self.assertEqual(approved['authorized_offer_version_ids'],[str(self.offer.pk)])
        self.assertTrue(all(not fit['can_prepare_proposal'] for fit in approved['offers'] if fit['eligibility']!='eligible'))

    def test_changed_catalogue_invalidates_prior_approval(self):
        self.need()
        for key in ('budget_confirmed','decision_maker_verified','timeline_confirmed','sales_accepted'): self.fact(key,True)
        self.publish()
        result=evaluate_account(self.account.pk,self.user)
        approve_proposal(result['id'],self.user)
        register_offer(self.service,'new-version',{'rules':rules(self.service.pk)})
        self.assertFalse(read_decision(result['id'],self.user)['can_prepare_proposal'])

    def test_payload_corruption_is_refused(self):
        self.need();self.publish()
        result=evaluate_account(self.account.pk,self.user)
        QualificationDecision.objects.filter(pk=result['id']).update(data={'proposal_prerequisites_met':True})
        with self.assertRaises(ValidationError): read_decision(result['id'],self.user)

    def test_won_without_signature_proof_stays_blocked(self):
        self.need();self.fact('commercial_outcome','won');self.publish()
        result=evaluate_account(self.account.pk,self.user)
        self.assertNotEqual(result['stage'],'WON')
        self.assertEqual(result['qualification_status'],'blocked')
