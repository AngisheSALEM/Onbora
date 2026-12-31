from datetime import date,timedelta
from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from sales.models import Enterprise
from kam.models import KamAppointment,RelationshipCoverage
from .services.account_tracking import merge,tracking_for
from .services.signal_approach import commercial_signals,signal_action
from .services.live_account import live_account_turn


class CoreWorkspaceTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username='workspace',role='KAM')
        self.other=get_user_model().objects.create_user(username='other-workspace',role='KAM')
        self.account=Enterprise.objects.create(name='Compte autorisé',assigned_kam=self.user)
        self.hidden=Enterprise.objects.create(name='Compte caché',assigned_kam=self.other)
        self.client=APIClient();self.client.force_authenticate(self.user)

    def test_portfolio_is_scoped(self):
        response=self.client.get('/api/ai/workspace/')
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.data['summary']['accounts'],1)
        self.assertNotIn(self.hidden.name,str(response.data))

    def test_account_has_canonical_decision_and_no_probability(self):
        response=self.client.get(f'/api/ai/workspace/{self.account.pk}/')
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.data['account']['schema_version'],'render.g6.v1')
        self.assertIsNone(response.data['account']['decision']['conversion_probability'])
        self.assertFalse(response.data['collection']['enabled'])

    def test_hidden_account_is_not_exposed(self):
        self.assertEqual(self.client.get(f'/api/ai/workspace/{self.hidden.pk}/').status_code,404)

    def test_invalid_pagination(self):
        self.assertEqual(self.client.get('/api/ai/workspace/?offset=-1').status_code,400)

    def test_live_unconfirmed_transcript_does_not_invent_offers_or_price(self):
        data=live_account_turn(self.account.pk,self.user)
        self.assertEqual(data['detected_needs'],[])
        self.assertEqual(data['realtime_proposition']['recommended_packages'],[])
        self.assertIsNone(data['realtime_proposition']['closing_readiness_score'])
        self.assertIsNone(data['realtime_proposition']['estimated_total_monthly_usd'])

    def test_anonymous_is_rejected(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get('/api/ai/workspace/').status_code,401)


class AccountTrackingTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username='tracking',role='KAM')
        self.other=get_user_model().objects.create_user(username='tracking-other',role='KAM')
        self.client=APIClient();self.client.force_authenticate(self.user)

    def account(self,name='Compte',**fields):
        return Enterprise.objects.create(name=name,assigned_kam=self.user,**fields)

    def level(self,account):
        return tracking_for(self.user,[account.pk])[account.pk][1]

    def test_levels_follow_recorded_signals(self):
        soon=timezone.localdate()+timedelta(days=10)
        self.assertEqual(self.level(self.account('vide'))['level'],'UNKNOWN')
        self.assertEqual(self.level(self.account('a',incident_count=1))['level'],'MEDIUM')
        # Without one of the critical rules, two major declarations stop at HIGH.
        self.assertEqual(self.level(self.account('b',incident_count=2,pain_level='CRITICAL'))['level'],'HIGH')
        critical=self.level(self.account('c',incident_count=2,contract_end_date=soon))
        self.assertEqual((critical['level'],critical['signals'][0]['code']),('CRITICAL','RENEWAL'))
        self.assertEqual({s['basis'] for s in critical['signals']},{'declared'})

    def test_contract_end_opens_at_180_120_and_90_days(self):
        for days,level,severity in ((90,'CRITICAL','critical'),(91,'MEDIUM','warning'),(120,'MEDIUM','warning'),
                (121,'LOW','info'),(180,'LOW','info'),(181,'LOW',None)):
            data=self.level(self.account(str(days),contract_end_date=timezone.localdate()+timedelta(days=days)))
            self.assertEqual((data['level'],data['signals'][0]['severity'] if data['signals'] else None),(level,severity),days)

    def test_single_champion_is_critical_until_a_budget_owner_is_known(self):
        account=self.account()
        RelationshipCoverage.objects.create(enterprise=account,contact_name='A',contact_role='DSI',role_classification='CHAMPION')
        data=self.level(account)
        self.assertEqual((data['level'],data['signals'][0]['code']),('CRITICAL','MONO_CHAMPION'))
        RelationshipCoverage.objects.create(enterprise=account,contact_name='B',contact_role='DAF',role_classification='ECONOMIC_BUYER')
        self.assertEqual(self.level(account)['level'],'LOW')

    def test_contact_older_than_60_days_is_reported_even_with_a_next_meeting(self):
        account=self.account(); now=timezone.now()
        contact=RelationshipCoverage.objects.create(enterprise=account,contact_name='A',contact_role='DAF',
            role_classification='ECONOMIC_BUYER',last_interaction_at=now-timedelta(days=60))
        self.assertEqual(self.level(account)['signals'],[])
        RelationshipCoverage.objects.filter(pk=contact.pk).update(last_interaction_at=now-timedelta(days=61))
        KamAppointment.objects.create(enterprise=account,kam=self.user,title='Suivi',scheduled_at=now+timedelta(days=3))
        data=self.level(account)
        self.assertEqual((data['level'],data['signals'][0]['code'],data['needs_next_action']),('MEDIUM','INACTIVITY',False))

    def test_cancelled_meeting_is_neither_a_contact_nor_a_next_action(self):
        account=self.account(); now=timezone.now()
        for days in (-20,5):
            KamAppointment.objects.create(enterprise=account,kam=self.user,title='Annulé',status='CANCELLED',scheduled_at=now+timedelta(days=days))
        data=self.level(account)
        self.assertEqual((data['days_without_action'],data['next_action_at']),(None,None))

    def test_overdue_contract_is_reported_as_overdue(self):
        data=self.level(self.account(contract_end_date=timezone.localdate()-timedelta(days=5)))
        self.assertEqual(data['renewal_days'],-5)
        self.assertIn('dépassée',data['signals'][0]['label'])

    def test_validated_radar_raises_but_never_lowers(self):
        base={'level':'HIGH','basis':'declared','signals':[],'action':'x','renewal_days':None}
        radar={'risk_level':'LOW','signals':[],'action':'y','renewal_days':None}
        self.assertEqual(merge(base,radar),base)
        raised=merge(base,{**radar,'risk_level':'CRITICAL','signals':[{'code':'INCIDENT'}]})
        self.assertEqual((raised['level'],raised['basis'],raised['signals'][0]['basis']),('CRITICAL','validated','validated'))

    def test_portfolio_and_kam_radar_agree(self):
        self.account('risque',incident_count=2,pain_level='CRITICAL')
        self.account('calme')
        Enterprise.objects.create(name='Hors périmètre',assigned_kam=self.other,incident_count=5,pain_level='CRITICAL')
        data=self.client.get('/api/ai/workspace/?focus=risk').data
        self.assertEqual([row['name'] for row in data['accounts']],['risque'])
        self.assertEqual(data['focus_counts']['risk'],1)
        self.assertEqual(len(self.client.get('/api/kam/churn-radar/risk/').data),1)
        self.assertEqual(self.client.get('/api/kam/portfolio-summary/').data['summary_cards']['high_risk']['count'],1)

    def test_unknown_focus_is_rejected(self):
        self.assertEqual(self.client.get('/api/ai/workspace/?focus=autre').status_code,400)

    def test_account_lists_open_questions_without_claiming_confirmation(self):
        account=self.account(sector='Banque',city='Kinshasa')
        self.client.get(f'/api/ai/workspace/{account.pk}/')
        data=self.client.get(f'/api/ai/workspace/{account.pk}/').data
        items={item['label']:item for item in data['information']}
        self.assertEqual(len(items),data['completeness']['total'])
        self.assertEqual((items['Secteur']['state'],items['Secteur']['value']),('known','Banque'))
        self.assertEqual((items['Budget']['state'],items['Budget']['value'],items['Budget']['record_id']),('missing',None,None))
        self.assertIn(items['Secteur']['record_id'],{claim['id'] for claim in data['account']['claims']})
        self.assertTrue(items['Budget']['question'])
        self.assertTrue({'Besoin','Budget'}<=set(data['completeness']['missing']))
        self.assertEqual({item['status'] for item in data['profile']},{'declared'})

    def test_sheet_clues_are_to_confirm_and_never_counted_as_known(self):
        account=self.account(sector='Banque',city='Goma',contact_name='Mme Test',contact_role='DSI',budget_status='En arbitrage')
        self.client.get(f'/api/ai/workspace/{account.pk}/')
        data=self.client.get(f'/api/ai/workspace/{account.pk}/').data
        items={item['label']:item for item in data['information']}
        self.assertEqual((items['Décideur']['state'],items['Décideur']['value']),('to_confirm','Mme Test · DSI'))
        self.assertEqual((items['Budget']['state'],items['Budget']['value']),('to_confirm','En arbitrage'))
        self.assertEqual(data['completeness']['known'],2)
        self.assertIn('Décideur',data['completeness']['missing'])


class CommercialSignalTests(TestCase):
    today=date(2026,12,31)

    def signals(self,*texts,installed=()):
        return commercial_signals([{'id':str(i),'text':text} for i,text in enumerate(texts)],installed,today=self.today)

    def test_online_service_gives_offers_to_explore_and_a_question(self):
        row,=self.signals('RawbankOnline est un service en ligne pour gérer vos comptes.')
        self.assertEqual((row['code'],row['status']),('online_service','to_explore'))
        self.assertEqual({offer['service_id'] for offer in row['offers']},{'cyber_diagnostic','pentest'})
        self.assertTrue(row['question'] and row['offers'][0]['to_check'])
        self.assertIn('Cyber Diagnostic si le besoin est confirmé',signal_action(row))

    def test_financing_never_becomes_an_offer_and_old_news_is_flagged(self):
        row,=self.signals('Kinshasa, 4 mars 2026 – la banque annonce un financement de 265 millions de dollars.')
        self.assertEqual((row['code'],row['offers'],row['announced_on'],row['to_refresh']),('financing',[],'2026-03-04',True))

    def test_administrative_statements_open_no_lead(self):
        self.assertEqual(self.signals('Autorisation de fonctionnementDécret N°40/2001','Siege socialKinshasa','RCCM : CD/KNG/RCCM/21-B-02010',
            'Merci de signaler immédiatement l’incident à l’adresse signalements@exemple.cd.'),[])

    def test_same_lead_is_grouped_and_installed_offer_is_removed(self):
        row,=self.signals('Un service en ligne pour nos clients.','Notre application mobile est disponible.',installed=['Cyber Diagnostic'])
        self.assertEqual(row['statement_ids'],['0','1'])
        self.assertEqual([offer['service_id'] for offer in row['offers']],['pentest'])
