"""Conservative critical-claim checks; uncertain semantics require review."""
import re
import unicodedata

PROMPT_INJECTION = re.compile(r'ignore.{0,30}(instructions|previous)|system prompt|api[_ ]key|<script', re.I)
NEGATION = re.compile(r'\b(non|pas|sans|aucun|not|never|no|unconfirmed)\b', re.I)
CRITICAL = {
    'budget_confirmed': r'budget.{0,40}(confirm|valid|approuv|approved)',
    'decision_maker_verified': r'(decideur|decision maker).{0,40}(identifi|confirm|verifi|valid)',
    'timeline_confirmed': r'(calendrier|echeance|timeline).{0,40}(confirm|valid|agreed)',
    'sales_accepted': r'(commercial|sales).{0,40}accept',
    'opportunity_opened': r'opportunit.{0,40}(ouver|open)',
    'contract_signed': r'(contrat|contract).{0,40}(sign|signed)',
}


def plain(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(value).casefold()) if not unicodedata.combining(c))


def inspect_dossier(dossier):
    evidence = {e['id']: e for e in dossier['evidence']}
    invalid = []
    for record in dossier['records']:
        data = record['data']
        texts = [evidence[eid]['quote'] for eid in data.get('evidence_ids', []) if eid in evidence]
        source = plain(' '.join(texts))
        reason = None
        if any(PROMPT_INJECTION.search(text) for text in texts):
            reason = 'instruction_like_source'
        if record['kind'] == 'need' and data['status'] == 'confirmed':
            if not texts or NEGATION.search(plain(data['statement'])) or not any(data['statement'] in text for text in texts):
                reason = 'need_confirmation_not_entailed'
        field = data.get('field')
        outcome=field=='commercial_outcome' and data.get('status')=='supported'
        if outcome:
            patterns={'won':r'(contrat|vente|opportunit).{0,50}(sign|gagn|won)',
                      'lost':r'(client|contrat|vente|proposition|opportunit).{0,50}(refus|perdu|lost)'}
            pattern=patterns.get(data.get('value'))
            if not pattern or NEGATION.search(source) or not re.search(pattern,source): reason='commercial_outcome_not_entailed'
        if record['kind']=='observation' and data.get('status')=='supported' and field not in CRITICAL and not outcome:
            value=data.get('value')
            from ..domain.field_capture import UNITS, capture
            if value is not None and data.get('unit')==UNITS.get(field) and any(capture(text).get(field)==value for text in texts):
                pass  # The quoted sentence states this normalised value.
            elif value is None or not source or plain(value) not in source or NEGATION.search(source):
                reason='value_not_in_source'
            elif isinstance(value,(int,float)) and not isinstance(value,bool):
                unit=plain(data.get('unit',''))
                meaning={'site_count':r'\b(site|sites|implantation)', 'employee_count':r'\b(effectif|employe|employee)',
                         'unit_price':r'(prix unitaire|unit price)', 'quantity':r'(quantite|quantity)',
                         'unit_cost':r'(cout unitaire|unit cost)'}.get(field.split('.')[-1])
                exact=re.search(r'(?<![\w.,])'+re.escape(str(value))+r'(?![\w.,])',source)
                if (not exact or not meaning or not re.search(meaning,source) or unit in ('','text')
                        or (unit not in ('count',) and unit not in source)):
                    reason='numeric_unit_not_supported'
        if field in CRITICAL and data.get('value') is True and data.get('status') == 'supported':
            if not source or NEGATION.search(source) or not re.search(CRITICAL[field], source):
                reason = 'critical_claim_not_entailed'
        if reason:
            invalid.append({'record_id': record['id'], 'reason_code': reason, 'field': field})
    return {'policy_version': 'assertion.g6.v1', 'passed': not invalid, 'invalid': invalid,
            'requires_review': bool(invalid)}
