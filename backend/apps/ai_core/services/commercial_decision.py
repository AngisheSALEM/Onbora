"""Single canonical OfferFit result, consumed through explicit account adapters."""
from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime, parse_date
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from ..access import require_visible_enterprise, visible_enterprises
from ..contracts.commercial_g5 import OfferRules, CommercialDecisionPayload
from ..domain.commercial_policy import POLICY, coverage, offer_fit, recurring_finance, NEED_TRANSITIONS
from ..dossier.models import DossierHead, DossierSnapshot, DossierOfferVersion, DossierOfferAlias, DossierRecord
from ..dossier.service import get_dossier, mutation, append_record, publish_dossier, DossierUnavailable
from ..dossier.validation import digest
from ..models import QualificationDecision, DecisionApproval, CommercialEvent


def catalogue():
    offers = list(DossierOfferVersion.objects.order_by('service_id', 'version', 'pk'))
    return offers, digest([{'id': str(o.pk), 'hash': o.content_hash} for o in offers])


def evaluate_account(enterprise_id, principal):
    dossier = get_dossier(enterprise_id, principal=principal)
    offers, catalog_hash = catalogue()
    snapshot = DossierSnapshot.objects.get(pk=dossier['id'])
    prior = QualificationDecision.objects.filter(snapshot=snapshot,policy_version=POLICY,catalog_hash=catalog_hash).first()
    if prior:
        return read_decision(prior.pk, principal)
    records = dossier['records']
    facts, refs, disagreements = {}, {}, set()
    for record in records:
        data = record['data']
        if record['kind'] != 'observation' or data['status'] != 'supported':
            continue
        key = data['field']
        if key in facts and facts[key] != data['value']: disagreements.add(key)
        facts[key] = data['value']
        refs.setdefault(key, []).extend(data['evidence_ids'])
    for key in disagreements: facts.pop(key, None)
    critical_fields={'city','budget_confirmed','decision_maker_verified','timeline_confirmed','sales_accepted',
                     'opportunity_opened','commercial_outcome'}
    aliases = {a.alias: a.offer_version.service_id for a in DossierOfferAlias.objects.select_related('offer_version')}
    installed = []
    for record in records:
        if record['kind'] == 'installed_service':
            data = dict(record['data'])
            data['service_id'] = data.get('service_id') or aliases.get(data['name'].strip().casefold())
            installed.append(data)
    needs = [r for r in records if r['kind'] == 'need']
    results = []
    expiries = [snapshot.created_at + timedelta(days=1)]
    expiries += [parse_datetime(e['expires_at']) for e in dossier['evidence']]
    for offer in offers:
        try:
            rules = OfferRules.model_validate(offer.data.get('rules', {})).model_dump()
            critical_fields.update(rules['prerequisites'])
            critical_fields.update(rules['exclusions'])
            if rules['service_id'] != offer.service_id: raise ValueError('catalog_service_mismatch')
            valid_until = parse_datetime(rules['valid_until']) if rules['valid_until'] else None
            if rules['valid_until'] and valid_until is None: raise ValueError('invalid_catalog_expiry')
            if valid_until and (timezone.is_naive(valid_until) or valid_until <= timezone.now()):
                rules['availability'] = 'unavailable'
            if valid_until and timezone.is_aware(valid_until) and valid_until>timezone.now(): expiries.append(valid_until)
        except (ValueError, TypeError):
            results.append({'offer_version_id':str(offer.pk),'service_id':offer.service_id,
                'eligibility':'unknown','reason_codes':['catalog_rules_missing_or_invalid'],'score':None,'need_id':None})
            continue
        for need in needs:
            if need['data']['taxonomy'] not in rules['taxonomies']: continue
            critical = bool(disagreements.intersection({'city', *rules['prerequisites'], *rules['exclusions']})) or any(
                other['data']['taxonomy']==need['data']['taxonomy'] and other['data']['status']=='rejected' for other in needs)
            result = offer_fit(need['data'],rules,facts,installed,critical_conflict=critical)
            results.append({'offer_version_id':str(offer.pk),'service_id':offer.service_id,'need_id':need['id'],
                'evidence_ids':need['data']['evidence_ids'], 'counter_evidence_ids':sorted({eid for r in records
                    if (r['kind']=='observation' and r['data'].get('field') in disagreements) or (
                        r['kind']=='need' and r['data']['taxonomy']==need['data']['taxonomy'] and r['data']['status']=='rejected')
                    for eid in r['data']['evidence_ids']}), **result})
    # One result per offer/version: prefer eligible, then unknown, then rejected;
    # preserve every evaluated need in an explanation list rather than duplicate the offer.
    grouped = {}
    for result in results:
        grouped.setdefault(result['offer_version_id'], []).append(result)
    fits = []
    for entries in grouped.values():
        ordered = sorted(entries, key=lambda r: ({'eligible':0,'unknown':1,'ineligible':2}[r['eligibility']],r.get('need_id') or ''))
        fits.append({**ordered[0], 'need_evaluations': entries})
    bant_fields = ('budget_confirmed','decision_maker_verified','need_confirmed','timeline_confirmed')
    human_facts = {r['data']['field']: r['data']['value'] for r in records if r['kind']=='observation'
                   and r['source_kind']=='human' and r['data']['status']=='supported' and r['data']['field'] not in disagreements}
    bant_values = {key: 1 if human_facts.get(key) is True else 0 if human_facts.get(key) is False else None for key in bant_fields}
    if any(n['data']['status']=='confirmed' for n in needs):
        if human_facts.get('need_confirmed') is False:
            disagreements.add('need_confirmed')
            critical_fields.add('need_confirmed')
        else: bant_values['need_confirmed']=1
    bant = coverage({key:'.25' for key in bant_fields},bant_values)
    critical_disagreements=disagreements.intersection(critical_fields)
    eligible = [fit for fit in fits if fit['eligibility']=='eligible']
    stage = 'MQL' if eligible else 'LEAD'
    if eligible and human_facts.get('sales_accepted') is True: stage='SAL'
    if stage=='SAL' and all(v==1 for v in bant_values.values()): stage='SQL'
    if stage=='SQL' and human_facts.get('opportunity_opened') is True: stage='OPPORTUNITY'
    outcome = human_facts.get('commercial_outcome')
    qualification_status='active' if eligible else 'waiting'
    if critical_disagreements or any('critical_contradiction' in fit['reason_codes'] for fit in fits):
        qualification_status='blocked'
    if human_facts.get('disqualified') is True and human_facts.get('disqualification_reason'):
        qualification_status='disqualified'
    if outcome=='won':
        signature_date=None
        if isinstance(human_facts.get('contract_signature_date'),str):
            try: signature_date=parse_date(human_facts['contract_signature_date'])
            except ValueError: pass
        if human_facts.get('contract_signed') is True and signature_date and signature_date<=timezone.localdate():
            stage='WON'
        else: qualification_status='blocked'
    if outcome=='lost':
        if human_facts.get('loss_reason'): stage='LOST'
        else: qualification_status='blocked'
    for fit in fits:
        prefix='quote.'+str(fit['service_id'])+'.'
        fit['financials']={'mrr':None,'gross_margin':None,'reason':'quote_or_eligibility_missing'}
        if fit['eligibility']=='eligible' and human_facts.get(prefix+'offer_version_id')==fit['offer_version_id']:
            try:
                fit['financials']=recurring_finance(human_facts.get(prefix+'unit_price'),human_facts.get(prefix+'quantity'),
                    human_facts.get(prefix+'unit_cost'),currency=human_facts.get(prefix+'currency'),period=human_facts.get(prefix+'period'))
            except ValueError:
                fit['financials']={'mrr':None,'gross_margin':None,'reason':'invalid_quote_inputs'}
    data = {'schema_version':'decision.g5.v1','policy_version':POLICY,'enterprise_id':enterprise_id,
        'dossier_version':dossier['version'],'catalog_hash':catalog_hash,'stage':stage,
        'qualification_status':qualification_status,'offers':fits,
        'bant':bant,'meddpicc':coverage({k:'.125' for k in ('metrics','economic_buyer','decision_criteria','decision_process',
            'paper_process','pain','champion','competition')},{k:1 if human_facts.get('meddpicc.'+k) is True else None
            for k in ('metrics','economic_buyer','decision_criteria','decision_process','paper_process','pain','champion','competition')}),
        'critical_conflicts':sorted(critical_disagreements),'requires_human_validation':True,'conversion_probability':None,
        'indices':{'documentary_quality':coverage({'exact_passage':'.5','freshness':'.5'},
            {'exact_passage':1 if dossier['evidence'] else None,'freshness':1 if dossier['evidence'] else None}),
            'commercial_signal':{'observed':None,'status':'not_evaluated'},
            'lead_priority':coverage({'need':'.4','budget':'.2','authority':'.2','timeline':'.2'},
                {'need':bant_values['need_confirmed'],'budget':bant_values['budget_confirmed'],
                 'authority':bant_values['decision_maker_verified'],'timeline':bant_values['timeline_confirmed']},veto=bool(critical_disagreements)),
            'risk':{'observed':None,'status':'not_evaluated','policy_version':'risk.p0.v1'}},
        'financials':{'mrr':None,'gross_margin':None},'next_action':'human_review' if eligible else 'discovery',
        'proposal_prerequisites_met':bool(eligible) and stage in ('SQL','OPPORTUNITY') and qualification_status=='active',
        'expires_at':min(expiries).isoformat()}
    CommercialDecisionPayload.model_validate(data)
    with mutation(enterprise_id,principal,dossier['version']):
        decision,_=QualificationDecision.objects.get_or_create(snapshot=snapshot,policy_version=POLICY,catalog_hash=catalog_hash,
            defaults={'data':data,'content_hash':digest(data),'expires_at':min(expiries)})
    return read_decision(decision.pk,principal)


def read_decision(decision_id, principal):
    decision=QualificationDecision.objects.select_related('snapshot').filter(pk=decision_id).first()
    if not decision: raise NotFound('Décision introuvable.')
    account_id=decision.snapshot.enterprise_id
    dossier=get_dossier(account_id,decision.snapshot.version,principal)
    from ..common.assertion_guard import inspect_dossier
    semantic_gate=inspect_dossier(dossier)
    if decision.content_hash!=digest(decision.data): raise ValidationError('Décision incohérente ; recalcul requis.')
    CommercialDecisionPayload.model_validate(decision.data)
    if (decision.data['enterprise_id']!=account_id or decision.data['dossier_version']!=decision.snapshot.version or
        decision.data['catalog_hash']!=decision.catalog_hash or decision.data['policy_version']!=decision.policy_version or
        parse_datetime(decision.data['expires_at'])!=decision.expires_at):
        raise ValidationError('Références de décision incohérentes.')
    if decision.expires_at<=timezone.now(): raise DossierUnavailable()
    current=DossierHead.objects.get(pk=account_id).version==decision.snapshot.version
    _,catalog_hash=catalogue()
    current=current and catalog_hash==decision.catalog_hash
    approval=DecisionApproval.objects.select_related('actor').filter(decision=decision).first()
    approved=bool(approval and approval.actor and approval.actor.is_active and visible_enterprises(approval.actor).filter(pk=account_id).exists())
    require_visible_enterprise(principal,account_id)
    ready=bool(current and approved and decision.data['proposal_prerequisites_met'] and semantic_gate['passed'])
    fit_views=[{**fit,'can_prepare_proposal':bool(ready and fit['eligibility']=='eligible')} for fit in decision.data['offers']]
    safe_data=dict(decision.data)
    if not semantic_gate['passed']:
        safe_data.update(stage='LEAD',qualification_status='blocked',proposal_prerequisites_met=False,next_action='human_review')
        for key in ('bant','meddpicc'):
            safe_data[key]={**safe_data[key],'observed':None,'suspended':True}
        safe_data['indices']={key:{**value,'observed':None,'suspended':True}
                              for key,value in safe_data['indices'].items()}
        fit_views=[{**fit,'eligibility':'unknown','financials':{'mrr':None,'gross_margin':None,'reason':'semantic_review_required'}} for fit in fit_views]
    return {'id':str(decision.pk),**safe_data,'offers':fit_views,'is_current':current,'approved':approved,
            'semantic_gate':semantic_gate,
            'authorized_offer_version_ids':[fit['offer_version_id'] for fit in fit_views if fit['can_prepare_proposal']],
            'can_prepare_proposal':ready,'effective_stage':'PROPOSAL' if ready else safe_data['stage'],
            'authorized_next_action':'prepare_proposal' if ready else safe_data['next_action'],
            'external_action_authorized':False}


def approve_proposal(decision_id, principal):
    if getattr(principal,'role','') not in ('KAM','KAM_MANAGER','ADMIN') and not principal.is_superuser:
        raise PermissionDenied('Validation commerciale requise.')
    current=read_decision(decision_id,principal)
    if not current['is_current'] or not current['proposal_prerequisites_met'] or not current['semantic_gate']['passed']:
        raise ValidationError('La décision doit être requalifiée avant validation.')
    decision=QualificationDecision.objects.get(pk=decision_id)
    with mutation(decision.snapshot.enterprise_id,principal,decision.snapshot.version):
        approval,_=DecisionApproval.objects.get_or_create(decision=decision,defaults={'actor':principal})
        CommercialEvent.objects.get_or_create(event_key='g5-approval:'+str(decision.pk),defaults={
            'event_type':'proposal_preparation_approved','actor':approval.actor,
            'enterprise_id':decision.snapshot.enterprise_id,'source_ref':str(decision.pk)})
    return read_decision(decision_id,principal)


def transition_need(enterprise_id, principal, *, key, expected_version, expected_revision, target, evidence_ids=None):
    old=DossierRecord.objects.filter(enterprise_id=enterprise_id,key=key,revision=expected_revision,kind='need').first()
    require_visible_enterprise(principal,enterprise_id)
    if not old: raise NotFound('Besoin introuvable.')
    source='contradicted' if old.data['status']=='rejected' else old.data['status']
    if target not in NEED_TRANSITIONS.get(source,set()): raise ValidationError('Transition de besoin refusée.')
    data=dict(old.data)
    data['status']='rejected' if target=='contradicted' else old.data['status'] if target=='obsolete' else target
    if evidence_ids is not None: data['evidence_ids']=evidence_ids
    data['confirmation_basis']='customer_declaration' if data['status']=='confirmed' else None
    with mutation(enterprise_id,principal,expected_version):
        append_record(enterprise_id,principal,expected_version=expected_version,expected_revision=expected_revision,
            key=key,kind='need',data=data,valid_from=old.valid_from if target=='obsolete' else None,
            valid_until=timezone.now() if target=='obsolete' else None)
        return publish_dossier(enterprise_id,principal,expected_version=expected_version)
