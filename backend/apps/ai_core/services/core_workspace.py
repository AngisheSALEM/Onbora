"""One permission-scoped account workspace for Web, mobile and legacy adapters."""
from django.conf import settings
from django.utils import timezone
from rest_framework.exceptions import NotFound
from ..access import visible_enterprises,require_visible_enterprise
from ..models import FieldReview,QualificationDecision,ForecastCollectionPolicy,ForecastAnchor
from ..common.assertion_guard import inspect_dossier
from ..dossier.validation import digest
from ..contracts.commercial_g5 import CommercialDecisionPayload
from .account_render import render_account
from .canonical_radar import evaluate,radar_for
from .commercial_decision import catalogue
from ..domain.commercial_policy import POLICY
from .intelligence_sources import read_accounts
from .core_rollout import pilot_scope
from .account_tracking import LEVELS,tracking_for
from ..domain.field_capture import display
from .signal_approach import commercial_signals,signal_action


PROFILE = {'sector':'Secteur','registry_activity':'Activité au registre','city':'Ville',
    'employee_count':'Effectif','site_count':'Nombre de sites'}
INFORMATION = {'sector':('Secteur','Quelle est votre activité principale ?'),
    'city':('Ville','Dans quelle ville se trouve votre siège ?'),
    'employee_count':('Effectif','Combien de personnes travaillent dans l’entreprise ?'),
    'site_count':('Nombre de sites','Combien de sites faut-il raccorder ou équiper ?'),
    'current_provider':('Fournisseur actuel','Quel opérateur utilisez-vous aujourd’hui ?'),
    'contract_end_date':('Fin du contrat en cours','À quelle date votre contrat actuel se termine-t-il ?'),
    'required_bandwidth':('Débit nécessaire','De quel débit avez-vous besoin, et pour quels usages ?'),
    'need_confirmed':('Besoin','Quel problème prioritaire souhaitez-vous résoudre ?'),
    'budget_confirmed':('Budget','Quel budget est prévu pour ce projet, et sur quelle période ?'),
    'decision_maker_verified':('Décideur','Qui valide la décision et qui participe au choix ?'),
    'timeline_confirmed':('Calendrier du projet','À quelle date la solution doit-elle être en service ?')}
MEDDPICC = {'metrics':'Résultats attendus','economic_buyer':'Décideur budgétaire','decision_criteria':'Critères de choix',
    'decision_process':'Processus de décision','paper_process':'Processus contractuel','pain':'Difficulté à résoudre',
    'champion':'Relais interne','competition':'Concurrence'}
FOCUS = {'risk':lambda r:r['tracking']['level'] in ('HIGH','CRITICAL'),
    'renewal':lambda r:r['tracking']['renewal_days'] is not None and r['tracking']['renewal_days']<=90,
    'review':lambda r:r['to_review']>0, 'incomplete':lambda r:r['completeness']['known']<r['completeness']['total']}


def _leads(enterprise,records):
    """Clues already on the account sheet: shown to be confirmed, never counted as known."""
    if enterprise is None: return {}
    budget=(enterprise.budget_status or '').strip()
    contact=' · '.join(filter(None,[(enterprise.contact_name or '').strip(),(enterprise.contact_role or '').strip()]))
    needs=[r['data']['statement'] for r in records if r['kind']=='need' and r['data']['status']=='declared']
    amount=next((r['data']['value'] for r in records if r['kind']=='observation'
        and r['data']['field']=='telecom_budget_monthly' and r['data']['status'] in ('declared','supported')),None)
    if amount: budget=display('telecom_budget_monthly',amount)
    return {'contract_end_date':enterprise.contract_end_date.isoformat() if enterprise.contract_end_date else '',
        'need_confirmed':needs[0] if needs else '','budget_confirmed':'' if budget=='Non précisé' else budget,
        'decision_maker_verified':contact if (enterprise.contact_name or '').strip() else ''}


def _information(dossier,enterprise=None):
    """The expected items one by one: known with its value, to confirm with its clue, or missing with its question."""
    records=(dossier or {}).get('records',[])
    found={r['data']['field']:(r['data']['value'],r['id']) for r in records if r['kind']=='observation'
        and r['data']['status'] in ('declared','supported')}
    found.update({'need_confirmed':(r['data']['statement'],r['id']) for r in records if r['kind']=='need' and r['data']['status']=='confirmed'})
    leads=_leads(enterprise,records); rows=[]
    for field,(label,question) in INFORMATION.items():
        value,record_id=found.get(field,(None,None))
        known=value not in (None,'',False)
        lead=None if known else leads.get(field) or None
        rows.append({'field':field,'label':label,'question':question,
            'value':('Confirmé' if value is True else display(field,value)) if known else lead and display(field,lead),
            'state':'known' if known else 'to_confirm' if lead else 'missing','record_id':record_id if known else None})
    return rows


def _completeness(information):
    """Count known items; a declaration documents an item without confirming it."""
    missing=[row['label'] for row in information if row['state']!='known']
    return {'known':len(information)-len(missing),'total':len(information),'missing':missing}


def _is_public_statement(record):
    return (record['kind']=='observation' and record['data'].get('field')=='research_statement'
        and record['data']['status']=='candidate')


def _decisions(items):
    _,catalog_hash=catalogue()
    current={}
    for decision in QualificationDecision.objects.filter(snapshot_id__in=[i['dossier']['id'] for i in items.values() if i['dossier']],
            policy_version=POLICY,catalog_hash=catalog_hash,expires_at__gt=timezone.now()).select_related('snapshot'):
        try:
            CommercialDecisionPayload.model_validate(decision.data)
            if digest(decision.data)==decision.content_hash: current[decision.snapshot.enterprise_id]=decision.data
        except ValueError: continue
    return current


def _rows(user):
    items=read_accounts(user); current=_decisions(items); tracked=tracking_for(user,items=items)
    rows=[]
    for pk,item in items.items():
        if pk not in tracked: continue
        dossier=item['dossier']; decision=current.get(pk,{})
        records=(dossier or {}).get('records',[])
        rows.append({'id':pk,'name':item['account'].name,'sector':item['account'].sector or '',
            'city':item['account'].city or '', 'dossier_version':dossier['version'] if dossier else None,
            'stage':decision.get('stage'),'priority':decision.get('indices',{}).get('lead_priority',{}).get('observed'),
            'coverage':decision.get('bant',{}).get('coverage'),
            'facts':len(item['observations']),'confirmed_needs':sum(r['kind']=='need' and r['data']['status']=='confirmed' for r in records),
            'declared':sum(r['kind']=='observation' and r['data']['status']=='declared' and r['data']['field'] in PROFILE for r in records),
            'to_review':sum(map(_is_public_statement,records)),
            'installed_services':sum(r['kind']=='installed_service' for r in records),
            'completeness':_completeness(_information(dossier)),'tracking':tracked[pk][1],
            'sources':len((dossier or {}).get('evidence',[])),'radar':evaluate(item),
            'as_of':(dossier or {}).get('published_at'),'conversion_probability':None})
    allowed=set(visible_enterprises(user).values_list('pk',flat=True))
    return [row for row in rows if row['id'] in allowed]


def portfolio(user,*,query='',offset=0,page_size=25,focus=''):
    rows=_rows(user)
    summary={'accounts':len(rows),'documented_accounts':sum(r['dossier_version'] is not None for r in rows),
        'supported_facts':sum(r['facts'] for r in rows),'confirmed_needs':sum(r['confirmed_needs'] for r in rows),
        'declared_facts':sum(r['declared'] for r in rows),'to_review':sum(r['to_review'] for r in rows),
        'installed_services':sum(r['installed_services'] for r in rows),
        'accounts_with_sources':sum(r['sources']>0 for r in rows),
        'risk_accounts':sum(FOCUS['risk'](r) for r in rows)}
    focus_counts={key:sum(map(test,rows)) for key,test in FOCUS.items()}
    if focus: rows=[row for row in rows if FOCUS[focus](row)]
    # Most urgent first, then the best documented accounts.
    filtered=sorted((r for r in rows if query.casefold() in (r['name']+' '+r['sector']+' '+r['city']).casefold()),
        key=lambda r:(-max(LEVELS.index(r['tracking']['level']),2),-r['to_review'],-r['completeness']['known'],r['name'].casefold()))
    end=offset+page_size if page_size is not None else len(filtered)
    return {'schema_version':'workspace.portfolio.v1','summary':summary,'focus_counts':focus_counts,'accounts':filtered[offset:end],
        'total':len(filtered),'next_offset':end if len(filtered)>end else None,
        'collection_enabled':settings.ONBORA_FORECAST_COLLECTION_ENABLED,'conversion_probability':None}


def _public_information(enterprise,item):
    """Research statements stay outside the claims until a person validates them."""
    result=enterprise.scraped_data if isinstance(enterprise.scraped_data,dict) else {}
    def index(key): return {row.get('id'):row for row in result.get(key) or [] if isinstance(row,dict)}
    sources,captures,facts=index('sources'),index('evidence'),index('facts')
    rejected={r['record_id'] for r in inspect_dossier(item['dossier'])['invalid']} if item['dossier'] else set()
    rows=[]
    for record in (item['dossier'] or {}).get('records',[]):
        if not _is_public_statement(record) or record['id'] in rejected: continue
        fact=facts.get(record['key'].split(':',1)[1],{})
        ids={captures.get(eid,{}).get('source_id') for eid in fact.get('evidence_ids') or []}
        links=[{'title':source.get('title') or source.get('publisher') or 'Source publique','url':source['url'],
                'collected_at':source.get('collected_at')} for sid,source in sources.items()
               if sid in ids and str(source.get('url','')).startswith(('https://','http://'))]
        rows.append({'id':record['id'],'text':record['data']['value'],'status':'to_validate',
            'identity_confirmed':(record['data'].get('legacy_review') or {}).get('identity_status')=='confirmed','sources':links})
    return rows


def _details(item,bundle):
    records=(item['dossier'] or {}).get('records',[])
    declared={r['data']['field']:r['data'] for r in records if r['kind']=='observation'
        and r['data']['status'] in ('declared','supported')}
    meddpicc=bundle['decision']['meddpicc']
    return {'profile':[{'field':field,'label':label,'value':declared[field]['value'],'status':declared[field]['status']}
            for field,label in PROFILE.items() if field in declared],
        'meddpicc':[{'field':field,'label':label,'documented':field not in meddpicc['missing']} for field,label in MEDDPICC.items()],
        'installed_services':[{'id':r['id'],'name':r['data']['name'],'provider':r['data'].get('provider'),
            'contract_status':r['data'].get('contract_status'),'provenance':r['data'].get('provenance')}
            for r in records if r['kind']=='installed_service']}


def account_workspace(enterprise_id,user):
    bundle=render_account(enterprise_id,user)
    radar=radar_for(user,enterprise_id)
    items=read_accounts(user,[enterprise_id])
    tracked=tracking_for(user,[enterprise_id],items=items)
    if enterprise_id not in tracked: raise NotFound('Compte introuvable.')
    enterprise,tracking=tracked[enterprise_id]
    item=items[enterprise_id]
    reviews=list(FieldReview.objects.filter(enterprise_id=enterprise_id).order_by('-created_at').values('id','state','revision','created_at')[:10])
    anchors=ForecastAnchor.objects.filter(scope_id=settings.ONBORA_CORE_INSTANCE_ID,enterprise_id=enterprise_id,expires_at__gt=timezone.now())
    from ..dossier.withdrawals import withdrawal_details
    if any(pk==enterprise_id and reason=='withdrawal' for (pk,_),reason in withdrawal_details().items()): anchors=anchors.none()
    from datetime import timedelta
    collection={'enabled':settings.ONBORA_FORECAST_COLLECTION_ENABLED,
        'approved':ForecastCollectionPolicy.objects.filter(scope_id=settings.ONBORA_CORE_INSTANCE_ID,collect_until__gt=timezone.now()).exists(),
        'observations':anchors.count(),'mature_observations':anchors.filter(recorded_at__lte=timezone.now()-timedelta(days=90)).count(),
        'conversion_probability':None}
    require_visible_enterprise(user,enterprise_id)
    details=_details(item,bundle)
    public=_public_information(enterprise,item)
    signals=commercial_signals(public,[service['name'] for service in details['installed_services']])
    information=_information(item['dossier'],enterprise)
    return {'schema_version':'workspace.account.v1','account':bundle,'radar':radar,'reviews':reviews,
        'tracking':tracking,'information':information,'completeness':_completeness(information),**details,
        'public_information':public,'commercial_signals':signals,
        'collection':collection,'next_action':tracking['action'] if tracking['signals'] else (
            'Examiner les offres éligibles et valider la qualification.' if bundle['recommendations'] else
            signal_action(signals[0]) if signals else
            'Compléter les preuves, le budget, le décideur et l’échéance avec le client.')}


def scoped_account(enterprise_id,user,*,purpose='brief',use_model=False):
    with pilot_scope(): return render_account(enterprise_id,user,purpose=purpose,use_model=use_model)


def lead_rows(user):
    with pilot_scope():
        return [{'enterprise_id':item['id'],'name':item['name'],'sector':item['sector'],'city':item['city'],
            'segment':'','lead_score':item['priority'],'scoring_tier':'UNQUALIFIED' if item['priority'] is None else
            'TIER_1_PRIORITY' if item['priority']>=80 else 'TIER_2_PROSPECT','conversion_probability':None,
            'estimated_mrr_usd':None,'score_drivers':[],
            'recommended_approach':item['tracking']['action'] or 'Compléter les preuves et valider la qualification.',
            'current_operator':'Non renseigné','contact_name':'','contact_role':'','is_visited':False,
            'completeness':item['completeness'],'to_review':item['to_review'],'tracking_level':item['tracking']['level'],
            'stage':item['stage'],'coverage':item['coverage'],'policy_version':POLICY}
            for item in portfolio(user,page_size=None)['accounts']]


def risk_rows(user):
    with pilot_scope():
        rows=[(pk,ent,data) for pk,(ent,data) in tracking_for(user).items() if data['level'] in ('CRITICAL','HIGH','MEDIUM')]
        rows.sort(key=lambda row:(-LEVELS.index(row[2]['level']),-len(row[2]['signals']),row[1].name))
        count=lambda level:sum(data['level']==level for _,_,data in rows)
        return {'critical_churn_count':count('CRITICAL'),'high_churn_count':count('HIGH'),'medium_churn_count':count('MEDIUM'),
            'churn_alerts':[{'id':'core-'+str(pk),'enterprise_id':pk,'enterprise_name':ent.name,'sector':ent.sector or '',
                'churn_risk_level':data['level'],'churn_score':None,'basis':data['basis'],'at_stake_monthly_revenue_usd':None,
                'signals_detected':[signal['label'] for signal in data['signals']],
                'retention_action_plan':{'urgency':'IMMEDIATE_48H' if data['level']=='CRITICAL' else 'PLANNED_7D',
                    'action':data['action'],'recommended_talk_track':''}} for pk,ent,data in rows],
            'total_upsell_potential_mrr':None,'upsell_opportunities':[],'ai_engine':'Onbora Core AI'}
