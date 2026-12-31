"""Normalised commercial values read from one literal sentence.

Pure rules: a value is proposed only when the sentence states it without ambiguity. It stays a proposal until a
person keeps it in the field review.
"""
import calendar
import re
from datetime import date

from ..common.assertion_guard import NEGATION, plain

UNITS = {'current_provider': 'text', 'contract_end_date': 'text', 'site_count': 'count',
         'required_bandwidth': 'Mbps', 'telecom_budget_monthly': 'USD/month', 'loss_reason': 'text'}
LOSS_REASONS = {'prix': 'Prix', 'couverture': 'Couverture ou raccordement', 'qualite_service': 'Qualité de service',
    'delai': 'Délai', 'concurrent': 'Engagé avec un concurrent', 'budget': 'Budget indisponible',
    'pas_de_besoin': 'Pas de besoin', 'autre': 'Autre motif'}

# A dot between digits belongs to a number or a date, not to the end of a sentence.
SENTENCE = re.compile(r'(?:[^\n.!?]|\.(?=\d))+[.!?]?')
PROVIDERS = {'Airtel': r'airtel', 'Orange': r'orange', 'Vodacom': r'vodacom', 'Africell': r'africell',
    'Liquid': r'liquid', 'GVA': r'gva|canalbox', 'Microcom': r'microcom', 'CSquared': r'csquared',
    'Orioncom': r'orioncom', 'Raga Net': r'raga ?net', 'Standard Telecom': r'standard telecom',
    'SCPT': r'scpt', 'SOCOF': r'socof', 'Starlink': r'starlink'}
MONTHS = {name: index for index, name in enumerate(('janvier', 'fevrier', 'mars', 'avril', 'mai', 'juin', 'juillet',
    'aout', 'septembre', 'octobre', 'novembre', 'decembre'), 1)}
NUMBERS = {name: index for index, name in enumerate(('deux', 'trois', 'quatre', 'cinq', 'six', 'sept', 'huit',
    'neuf', 'dix', 'onze', 'douze'), 2)}
AMOUNT = r'(?<![\d.,])(\d{1,3}(?:[ .,]\d{3})+|\d+)(?:[.,](\d{1,2}))?'
REASONS = (('prix', r'\b(prix|tarif\w*|cher|chere|couteu\w*)\b'),
    ('couverture', r'\b(couverture|couvert\w*|eligib\w*|raccord\w*)\b'),
    ('qualite_service', r'\b(pannes?|instab\w*|coupures?|qualite|lenteurs?|support)\b'),
    ('delai', r'\b(delais?|retards?)\b'),
    ('concurrent', r'\b(concurren\w*|engage \w+|deja sous contrat|deja signe)\b'),
    ('budget', r'\bbudget\w*\b'),
    ('pas_de_besoin', r'\b(pas|aucun) (de |d.)?(besoin|utilite)\b'))


def _single(values):
    values = set(values)
    return values.pop() if len(values) == 1 else None


def _affirmed(text, match):
    """The clause holding the match carries no negation."""
    start = max(text.rfind(mark, 0, match.start()) for mark in (',', ';', ' mais '))+1
    clause = text[start:match.end()]
    return not NEGATION.search(clause) and not re.search(r"\b(ne|n.\w+) .*\bplus\b|\bancien", clause)


def _matches(pattern, text):
    return [match for match in re.finditer(pattern, text) if _affirmed(text, match)]


def _provider(text):
    if (not re.search(r'\b(fournisseur|operateur|contrat|connexion|ligne|liaison|abonn\w*|chez|utilise|passe par)\b', text)
            or re.search(r'\b(propos\w*|offre|devis)\b', text)):
        return None
    return _single(name for name, pattern in PROVIDERS.items()
                   if _matches(rf'\b(?:{pattern})\b(?! money)', text))


def _day(year, month, day):
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def _contract_end(text):
    if (not re.search(r'\b(contrat|engagement|abonnement)\b', text) or re.search(r'\bsign', text)
            or not re.search(r"\b(expir\w*|echeance|fin|finit|termin\w*|jusqu|echoit|renouvel\w*)", text)):
        return None
    months = '|'.join(MONTHS)
    found = [_day(*m.groups()) for m in _matches(r'\b(\d{4})-(\d{2})-(\d{2})\b', text)]
    found += [_day(m[3], m[2], m[1]) for m in _matches(r'\b(\d{1,2})[/.](\d{1,2})[/.](\d{4})\b', text)]
    found += [_day(m[3], MONTHS[m[2]], m[1]) for m in _matches(rf'\b(\d{{1,2}})(?:er)? ({months}) (\d{{4}})\b', text)]
    found += [_day(m[2], MONTHS[m[1]], calendar.monthrange(int(m[2]), MONTHS[m[1]])[1])
              for m in _matches(rf'\bfin ({months}) ([1-9]\d{{3}})\b', text)]
    return _single(found)


def _sites(text):
    words = '|'.join(NUMBERS)
    return _single(NUMBERS.get(m[1]) or int(m[1]) for m in
                   _matches(rf'\b(\d{{1,4}}|{words}) (?:sites|agences|succursales|implantations)\b', text)) or None


def _bandwidth(text):
    if not re.search(r'\b(besoin|souhait\w*|veut|veulent|demand\w*|requi\w*|necessaire|faut|minimum|passer)\b', text):
        return None
    return _single(int(m[1])*(1000 if m[2][0] == 'g' else 1) for m in
                   _matches(r'(?<![\d.,])(\d{1,5}) ?(mbps|mbit/s|mb/s|megas?|gbps|gbit/s|gb/s)(?!\w)', text)) or None


def _budget(text):
    if 'budget' not in text or not re.search(r'(par mois|/ ?mois|mensuel)', text):
        return None
    found = [m for m in _matches(AMOUNT+r' ?(?:usd|dollars?|\$)', text)]
    return _single(float(re.sub(r'\D', '', m[1])+'.'+(m[2] or '0')) for m in found) or None


def _loss_reason(text):
    if not re.search(r'\b(refus\w*|declin\w*|resili\w*|rejet\w*|(non|pas) retenu\w*|(contrat|affaire|vente|client) perdue?)\b', text):
        return None
    return next((code for code, pattern in REASONS if re.search(pattern, text)), None)


READERS = {'current_provider': _provider, 'contract_end_date': _contract_end, 'site_count': _sites,
           'required_bandwidth': _bandwidth, 'telecom_budget_monthly': _budget, 'loss_reason': _loss_reason}


def capture(sentence):
    """Return the normalised values stated by one sentence, keyed by field."""
    text = re.sub(r'\s', ' ', plain(sentence))
    found = {field: read(text) for field, read in READERS.items()}
    return {field: value for field, value in found.items() if value is not None}


def is_normalised(field, value):
    """Reject a corrected value that would turn a structured field back into free text."""
    if field in ('site_count', 'required_bandwidth', 'telecom_budget_monthly'):
        whole = field == 'site_count'
        return type(value) in ((int,) if whole else (int, float)) and value > 0
    if field == 'contract_end_date':
        try:
            return isinstance(value, str) and date.fromisoformat(value).isoformat() == value
        except ValueError:
            return False
    if field == 'loss_reason':
        return isinstance(value, str) and value in LOSS_REASONS
    return isinstance(value, str) and 0 < len(value.strip()) <= 100


def display(field, value):
    if field == 'contract_end_date':
        return date.fromisoformat(value).strftime('%d/%m/%Y') if is_normalised(field, value) else value
    if field == 'required_bandwidth':
        return f'{value} Mbps'
    if field == 'telecom_budget_monthly':
        return f'{value:,.0f} USD par mois'.replace(',', ' ')
    return LOSS_REASONS.get(value, value) if field == 'loss_reason' else value
