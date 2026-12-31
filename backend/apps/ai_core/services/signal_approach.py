"""Turn public statements into commercial leads to discuss: a hypothesis, offers to explore and a question.

Nothing here confirms a need, a budget or an eligibility. The statement stays to validate, and the
offers come only from the locally published catalogue.
"""
import re
from datetime import date

from django.utils import timezone

from .commercial_offer_fit import normalized_context, published_offers
from .lead_offer_analysis import analyze_lead_offers

POLICY_VERSION='signals.v1'
STALE_AFTER_DAYS=180
MONTHS=('janvier','fevrier','mars','avril','mai','juin','juillet','aout','septembre','octobre','novembre','decembre')
# Registration, contact details and site notices identify the company; they open no discussion.
ADMINISTRATIVE=re.compile(r'^(autorisation de fonctionnement|siege social|rccm|id nat|phone|telephone|tel|e ?mail)\b|signaler immediatement')

# (code, label, trigger, hypothesis, offers with their reason, question)
EVENTS=(
    ('network_incident','Incident réseau',
     r'(panne|coupure|interruption).{0,60}(reseau|internet|connexion|connectivite)',
     'Une coupure peut arrêter les activités qui dépendent de la connexion.',
     (('liaison_specialisee_internet','Un débit garanti et supervisé, avec une liaison de secours possible.'),),
     'Quelles activités se sont arrêtées pendant la coupure, et quel secours existe aujourd’hui ?'),
    ('new_site','Nouveau site',
     r'(ouvertur|ouvre|inaugur|nouve(au|aux|lle|lles)\b).{0,60}\b(agences?|sites?|usines?|mines?|filiales?|implantations?)\b',
     'Un nouveau site doit être connecté et relié aux outils du siège.',
     (('liaison_specialisee_vpn','Relier le nouveau site au réseau privé de l’entreprise.'),
      ('liaison_specialisee_internet','Donner au site un accès Internet dédié et supervisé.')),
     'Comment ce site est-il connecté aujourd’hui, et qui en supervise le réseau ?'),
    ('online_service','Service en ligne pour les clients',
     r'service en ligne|application mobile|(banque|paiement|boutique) en ligne|mobile banking|e banking|portail client|sur votre compte bancaire|carte bancaire',
     'Un service ouvert aux clients doit rester disponible et protégé contre les intrusions.',
     (('cyber_diagnostic','Mesurer l’exposition du service et prioriser les protections.'),
      ('pentest','Tester la résistance du service en ligne ou de l’application.')),
     'Qui surveille la sécurité et la disponibilité de ce service, et quand a-t-il été testé pour la dernière fois ?'),
    ('financing','Financement annoncé',
     r'(millions?|milliards?) (de dollars|usd|d euros|eur)\b|levee de fonds|eurobond',
     'Un financement peut accélérer des projets internes. Il ne prouve pas un budget pour nos offres.',(),
     'Quels projets ce financement va-t-il accélérer : agences, services numériques, sécurité ?'),
    ('industrial_site','Site industriel ou énergétique',
     r'\b\d+ mw\b|complexe minier|societe miniere|hydroelectri|centrale (solaire|electrique)|turbine|producteur independant d electricite|\busine\b',
     'Des équipements répartis sur un site peuvent demander un suivi à distance et une liaison fiable.',
     (('essentiel_m2m','Transmettre les mesures des équipements vers un outil de supervision.'),
      ('liaison_specialisee_internet','Donner au site un accès Internet dédié et supervisé.')),
     'Quels équipements suivez-vous à distance, et comment le site est-il relié au siège ?'),
    ('multi_site','Présence sur plusieurs sites',
     r'\b(\d+|deux|trois|quatre|cinq|six|sept|huit|neuf|dix) (provinces|concessions|agences|sites|succursales|villes)\b|dans les provinces|implantation nationale|dimension nationale|echelle nationale|plusieurs (sites|agences|villes|provinces)',
     'Des équipes réparties peuvent avoir besoin d’accéder aux mêmes outils depuis chaque site.',
     (('liaison_specialisee_vpn','Relier les sites sur un réseau privé.'),
      ('business_sd_wan','Piloter les liens de tous les sites depuis un seul point.')),
     'Combien de sites doivent échanger, et quelles applications partagent-ils ?'),
    ('partnership','Partenariat annoncé',
     r'(lance|lancent|conclu|signe|signent|annonce|annoncent)\b.{0,80}partenariat|partenariat.{0,60}\b(conclu|signe|lance)\b',
     'Un partenariat peut créer de nouveaux échanges entre équipes, sites ou systèmes.',(),
     'Quelles équipes et quels sites ce partenariat va-t-il mobiliser ?'),
)


def _announced_on(text):
    match=re.search(r'(?:\b(\d{1,2}) )?\b('+'|'.join(MONTHS)+r') (20\d{2})\b',text)
    if not match: return None
    try: return date(int(match[3]),MONTHS.index(match[2])+1,int(match[1] or 1))
    except ValueError: return None


def _classify(statement):
    """Return (code, label, hypothesis, [(service_id, reason)], question), or None without a commercial lead."""
    text=normalized_context(statement)
    if ADMINISTRATIVE.search(text): return None
    for code,label,trigger,hypothesis,offers,question in EVENTS:
        if re.search(trigger,text): return code,label,hypothesis,offers,question
    offers=analyze_lead_offers([(statement,'')])['offers'][:2]
    if not offers: return None
    return ('activity:'+offers[0]['service_id'],'Activité de l’entreprise','L’activité décrite peut créer ce besoin. Il reste à vérifier.',
        [(offer['service_id'],offer['reason']) for offer in offers],offers[0]['question'])


def commercial_signals(statements,installed=(),*,today=None):
    """Group statements by lead. `installed` offer names are never suggested again."""
    today=today or timezone.localdate()
    catalogue=published_offers()
    owned={name.strip().casefold() for name in installed}
    groups={}
    for statement in statements:
        found=_classify(statement['text'])
        if found is None: continue
        code,label,hypothesis,offers,question=found
        group=groups.setdefault(code,{'code':code,'label':label,'hypothesis':hypothesis,'question':question,
            'status':'to_explore','statement_ids':[],'announced_on':None,'to_refresh':False,
            'offers':[{'service_id':key,'name':catalogue[key].name,'reason':reason,'source_url':catalogue[key].source_url,
                'to_check':next(iter(catalogue[key].prerequisites),None)}
                for key,reason in offers if key in catalogue and catalogue[key].name.casefold() not in owned]})
        group['statement_ids'].append(statement['id'])
        announced=_announced_on(normalized_context(statement['text']))
        if announced and (group['announced_on'] is None or announced>group['announced_on']): group['announced_on']=announced
    rows=sorted(groups.values(),key=lambda row:not row['offers'])
    for row in rows:
        if row['announced_on']:
            row['to_refresh']=(today-row['announced_on']).days>STALE_AFTER_DAYS
            row['announced_on']=row['announced_on'].isoformat()
    return rows


def signal_action(signal):
    start=f"Aborder le sujet « {signal['label']} » avec le client"
    return f"{start}, puis explorer {signal['offers'][0]['name']} si le besoin est confirmé." if signal['offers'] else start+'.'
