"""Literal source adapters shared by field, conversation and post-call flows."""
import re
from uuid import UUID
from pydantic import ValidationError as ContractError
from rest_framework.exceptions import ValidationError, PermissionDenied
from ..contracts.field_review import QuotedChange, ReviewedEvent
from ..common.assertion_guard import NEGATION, PROMPT_INJECTION, plain
from ..common.assertion_guard import CRITICAL
from ..domain.field_capture import SENTENCE,UNITS,capture,is_normalised

SYSTEMS={'manual','meeting_report','session','conversation','extraction','post_call','sector_offer','activation'}


def reviewer(user):
    if not user.is_active or (user.role not in ('KAM','KAM_MANAGER','ADMIN') and not user.is_superuser):
        raise PermissionDenied('Validation commerciale requise.')


def candidates(text, prefix='terrain'):
    rows=[]
    for match in re.finditer(r'[^\n.!?]+[.!?]?',text):
        quote=match.group().strip()
        if len(quote)<8: continue
        start=match.start()+len(match.group())-len(match.group().lstrip())
        common={'quote':quote,'start':start,'end':start+len(quote),'speaker':'unknown','status':'declared'}
        if re.search(r'\b(besoin|demande|souhaite|veut)\b',quote,re.I):
            rows.append(QuotedChange(key=f'{prefix}:{len(rows)}',statement=quote,**common).model_dump())
        for field,pattern in CRITICAL.items():
            if re.search(pattern,plain(quote)) and not NEGATION.search(plain(quote)):
                rows.append(QuotedChange(key=f'{prefix}:{len(rows)}',kind='observation',field=field,value=True,**common).model_dump())
                if field=='contract_signed':
                    rows.append(QuotedChange(key=f'{prefix}:{len(rows)}',kind='observation',field='commercial_outcome',value='won',**common).model_dump())
                    date=re.search(r'\b\d{4}-\d{2}-\d{2}\b',quote)
                    if date:
                        rows.append(QuotedChange(key=f'{prefix}:{len(rows)}',kind='observation',field='contract_signature_date',value=date.group(),**common).model_dump())
        if len(rows)>=30: break
    return (rows+_captured(text,f'{prefix}:valeur'))[:30]


def _captured(text,prefix):
    """One proposal per structured field, always with the sentence that states it."""
    rows={}
    for match in SENTENCE.finditer(text):
        quote=match.group().strip(); start=match.start()+len(match.group())-len(match.group().lstrip())
        for field,value in capture(quote).items():
            if field not in rows:
                rows[field]=QuotedChange(key=f'{prefix}:{field}',kind='observation',field=field,value=value,
                    unit=UNITS[field],quote=quote,start=start,end=start+len(quote)).model_dump()
    return list(rows.values())


def event_candidates(text):
    found=[]
    patterns={'proposal':r'(proposition|devis)', 'refusal':r'(refus|declin)',
              'no_response':r'(aucune reponse|sans reponse)', 'renewal':r'renouv', 'termination':r'resili',
              'incident_opened':r'(incident|panne|coupure)', 'incident_resolved':r'(incident|panne|coupure).*(resolu|retabli|resolved)'}
    for match in re.finditer(r'[^\n.!?]+[.!?]?',text):
        quote=match.group().strip(); start=match.start()+len(match.group())-len(match.group().lstrip())
        for kind,pattern in patterns.items():
            if kind=='incident_opened' and re.search(patterns['incident_resolved'],plain(quote)):
                continue
            if re.search(pattern,plain(quote)):
                found.append({'event_type':kind,'quote':quote,'start':start,'end':start+len(quote),
                    'speaker':'unknown','compensates':None})
    return found[:30]


def changes(values,document):
    if not isinstance(values,list) or len(values)>30: raise ValidationError('Limitez la revue à 30 modifications.')
    try: rows=[QuotedChange.model_validate(value).model_dump() for value in values]
    except (ContractError,TypeError): raise ValidationError('Modification ou attribution invalide.') from None
    if len({r['key'] for r in rows})!=len(rows): raise ValidationError('Une information est modifiée deux fois.')
    for row in rows:
        exact_quote(row,document.content)
        if PROMPT_INJECTION.search(row['quote']): raise ValidationError('Ce passage contient des instructions à écarter.')
        if row['kind']=='need':
            if not row['statement']: row['statement']=row['quote']
            if row['statement'] not in row['quote']: raise ValidationError('Le besoin doit conserver son extrait littéral.')
            if row['status']=='confirmed' and (NEGATION.search(plain(row['quote'])) or not re.search(
                    r'\b(besoin|demande|souhait|veux|voulons|need|want|request)',plain(row['quote']))):
                raise ValidationError('La confirmation exige une demande client explicite.')
        elif row['field'] in UNITS and row['status']!='unknown':
            if not is_normalised(row['field'],row['value']):
                raise ValidationError('Corrigez la valeur : elle doit garder un format exploitable (nombre, date ou choix de la liste).')
            row['unit']=UNITS[row['field']]
        elif row['field'] in CRITICAL and row['status']=='supported' and row['value'] is False:
            if not NEGATION.search(plain(row['quote'])) or not re.search(CRITICAL[row['field']],plain(row['quote'])):
                raise ValidationError('La négation de cette information doit être explicite dans la source.')
    return rows


def exact_quote(row,text):
    if not 0<=row['start']<row['end']<=len(text) or text[row['start']:row['end']]!=row['quote']:
        raise ValidationError('Le passage ne correspond pas à la source.')


def events(values,document,decision,source_system):
    if not isinstance(values,list) or len(values)>30: raise ValidationError('Événements invalides.')
    try: rows=[ReviewedEvent.model_validate(value).model_dump() for value in values]
    except (ContractError,TypeError): raise ValidationError('Événement ou source invalide.') from None
    words={'refusal':r'(refus|declin|reject)', 'no_response':r'(sans reponse|aucune reponse|no response)',
           'renewal':r'(renouv|renew)', 'termination':r'(resili|terminat|cancel)', 'proposal':r'(propos|devis|quote)',
           'won':r'(sign|gagn|won)', 'lost':r'(perdu|lost|refus)', 'activation':r'(activ)',
           'incident_opened':r'(incident|panne|coupure)', 'incident_resolved':r'(resolu|retabli|resolved)'}
    for row in rows:
        exact_quote(row,document.content)
        kind=row['event_type']; text=plain(row['quote'])
        if PROMPT_INJECTION.search(text) or (kind in words and not re.search(words[kind],text)):
            raise ValidationError('Événement non étayé par ce passage.')
        if kind in ('refusal','renewal','termination','won','lost') and row['speaker']!='customer':
            raise ValidationError('Une déclaration client est requise pour cet événement.')
        if kind.startswith('incident_'):
            if (not row['root_incident_id'] or row['root_incident_id'] not in row['quote']
                    or row['speaker']!='customer' or NEGATION.search(text)
                    or (row['severity']=='critical' and not re.search(r'(critique|critical)',text))):
                raise ValidationError('Incident racine, état et criticité doivent être confirmés dans l’extrait client.')
        elif row['root_incident_id'] or row['severity']:
            raise ValidationError('Référence d’incident inattendue.')
        if row['service_id']:
            from catalog.models import ServiceCatalog
            if not ServiceCatalog.objects.filter(pk=row['service_id']).exists():
                raise ValidationError('Offre du catalogue introuvable.')
        if row['proposal_id']:
            try:
                UUID(row['proposal_id'])
            except ValueError:
                raise ValidationError('Identifiant de proposition invalide.') from None
            from ..models import CommercialEvent
            if not CommercialEvent.objects.filter(pk=row['proposal_id'], enterprise_id=document.enterprise_id,
                    event_type='proposal', commercialevent__isnull=True).exists():
                raise ValidationError('Proposition source introuvable dans ce compte.')
        if kind in ('won','lost') and (not decision or decision['stage']!=kind.upper()):
            raise ValidationError('La qualification documentée ne confirme pas cette issue.')
        if kind=='activation' and source_system!='activation':
            raise ValidationError('L’activation exige une réception authentifiée du fournisseur.')
        if (kind=='correction')!=(row['compensates'] is not None):
            raise ValidationError('Une correction doit référencer l’événement compensé.')
    return rows
