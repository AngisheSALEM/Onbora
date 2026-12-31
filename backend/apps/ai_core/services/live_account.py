"""Live assistance reuses admitted account facts; a transcript does not approve an offer."""
from .core_workspace import scoped_account


def live_account_turn(enterprise_id,user):
    bundle=scoped_account(enterprise_id,user,purpose='copilot') if enterprise_id and user else None
    packages=[]
    for offer in (bundle or {}).get('recommendations',[]):
        financials=offer['financials']
        packages.append({'service_id':str(offer['service_id']),'name':offer['name'],'category':'Offre éligible',
            'monthly_price_usd':float(financials['mrr']) if financials.get('currency')=='USD' and financials.get('mrr') is not None else None,
            'pitch_argument':'Besoins et prérequis documentés dans le dossier.', 'objection_killer':'',
            'checked':False,'can_prepare_proposal':offer['can_prepare_proposal']})
    return {'active_sentiment':'À confirmer avec le client',
        'detected_needs':[c['text'] for c in (bundle or {}).get('claims',[]) if c['kind']=='need' and c['status']=='confirmed'],
        'detected_objections':[],'coaching_tip':'Valider les déclarations et les preuves avant toute proposition.',
        'realtime_proposition':{'title':'Proposition à valider','recommended_packages':packages,
            'estimated_total_monthly_usd':None,'closing_readiness_score':None},'provider':'Onbora Core AI',
        'canonical':bundle,'human_validation_required':True}
