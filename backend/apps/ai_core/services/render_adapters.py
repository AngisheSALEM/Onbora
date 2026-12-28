"""V1 shapes carry the same admitted statements and immutable references as G6."""
def brief_fields(bundle):
    sources={s['id']:{'evidence_id':s['id'],'url':s['uri'],'title':'Passage du dossier',
                      'publisher':s['origin']} for s in bundle['evidence']}
    facts=[{'text':c['text'],'status':c['status'],'record_id':c['id'],
            'sources':[sources[key] for key in c['evidence_ids'] if key in sources]} for c in bundle['claims']]
    needs=[{'need':c['text'],'status':c['status'],'evidence_ids':c['evidence_ids']}
           for c in bundle['claims'] if c['kind']=='need' and c['status']=='confirmed']
    questions=['Quels usages, contraintes et priorités le client confirme-t-il ?',
               'Qui valide le budget et la décision ?', 'Quelle échéance le client confirme-t-il ?']
    gaps=[item['label'] for item in bundle['limitations'] if item.get('label')]
    return {'canonical':bundle,'ai_summary':{'overview':{'text':bundle['overview'],'sources':list(sources.values())},
        'key_facts':facts,'status':'available' if facts else 'unavailable','gaps':gaps,
        'contradictions':[]},'company_overview':{'company_name':bundle['account_name'],'summary':bundle['overview']},
        'real_needs':needs,'predicted_needs':[],'recommended_solutions':[
            {**offer,'id':str(offer['service_id']),'category':'','description':'','sla':'',
             'requires_confirmation':not offer['can_prepare_proposal']} for offer in bundle['recommendations']],
        'lead_qualification':{'status':bundle['decision']['qualification_status'],'journeys':[],
            'catalog_version':bundle['catalog_version'],'decision_id':bundle['decision_id']},
        'ai_inference':{'status':'not_requested','mode':'deterministic'},
        'detected_business_challenges':[n['need'] for n in needs], 'custom_pitch_angles':[],
        'key_decision_makers':[],'golden_rules':['Valider les besoins avec le client avant de proposer une solution.'],
        'critical_discovery_questions':questions,
        'commercial_preparation':{'questions':questions,'solution_options':[]}}
