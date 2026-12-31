"""Single tracking policy over recorded CRM and agenda data, merged with validated radar evidence.

Recorded data are declarations: they open a follow-up signal, never a percentage or a probability.
"""
from django.db.models import Prefetch
from django.utils import timezone

from ..access import visible_enterprises
from .canonical_radar import evaluate
from .intelligence_sources import read_accounts

POLICY = 'tracking.v1'
RENEWAL_WINDOW, RENEWAL_CLOSE, FOLLOW_UP_DAYS, INACTIVITY_DAYS = 90, 30, 14, 60
LEVELS = ('UNKNOWN', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL')
FRICTION = ('insatisfaction', 'mécontent', 'panne', 'coupure', 'rupture', 'dégradation', 'litige')
ACTIONS = {
    'PAYMENT': 'Traiter la situation de paiement avant toute nouvelle proposition.',
    'INCIDENT': 'Traiter les incidents et vérifier la satisfaction du client.',
    'FRICTION': 'Organiser un échange de suivi sur les difficultés signalées.',
    'RENEWAL': 'Vérifier l’échéance contractuelle et préparer le renouvellement.',
    'INACTIVITY': 'Reprendre contact et planifier le prochain rendez-vous.',
}


def tracked_enterprises(user):
    from kam.models import KamAppointment, KamVisitReport
    now = timezone.now()
    appointments = KamAppointment.objects.only('enterprise_id', 'scheduled_at')
    return visible_enterprises(user).select_related('churn_assessment', 'crm_record').prefetch_related(
        'installed_offers',
        Prefetch('kam_visit_reports', queryset=KamVisitReport.objects.only(
            'enterprise_id', 'created_at', 'executive_summary', 'raw_transcript').order_by('-created_at')[:3],
            to_attr='radar_recent_reports'),
        Prefetch('kam_appointments', queryset=appointments.filter(scheduled_at__lte=now).order_by('-scheduled_at')[:1],
            to_attr='radar_past_appointments'),
        Prefetch('kam_appointments', queryset=appointments.filter(scheduled_at__gte=now).order_by('scheduled_at')[:1],
            to_attr='radar_next_appointments'))


def _count(number, noun, suffix=''):
    plural = 's' if number > 1 else ''
    return f'{number} {noun}{plural}' + (f' {suffix}{plural}' if suffix else '')


def _signal(code, label, source, *, major=False):
    return {'code': code, 'label': label, 'source': source, 'major': major, 'basis': 'declared'}


def _renewal(enterprise, offers, today):
    dates = [enterprise.contract_end_date] + [o.contract_end_date for o in offers if o.contract_status == 'ACTIVE']
    dates = [value for value in dates if value]
    end = min(dates) if dates else None
    days = (end-today).days if end else None
    if days is None or days > RENEWAL_WINDOW:
        return end, days, None
    label = f"Échéance contractuelle dans {_count(days, 'jour')}" if days >= 0 else f"Échéance contractuelle dépassée de {_count(-days, 'jour')}"
    return end, days, _signal('RENEWAL', label, 'Fiche compte')


def _payment(enterprise):
    health = getattr(getattr(enterprise, 'crm_record', None), 'payment_health', '')
    labels = {'CONTENTIEUX': 'Compte en contentieux', 'RETARD_60J': 'Retard de paiement supérieur à 60 jours',
              'RETARD_30J': 'Retard de paiement signalé'}
    return _signal('PAYMENT', labels[health], 'CRM', major=health != 'RETARD_30J') if health in labels else None


def _friction(enterprise, reports):
    if enterprise.pain_level in ('HIGH', 'CRITICAL', 'Critique'):
        return _signal('FRICTION', 'Niveau de difficulté critique renseigné', 'Fiche compte', major=True)
    for report in reports:
        notes = (report.executive_summary or report.raw_transcript or '').casefold()
        if any(word in notes for word in FRICTION):
            return _signal('FRICTION', 'Difficultés mentionnées dans un compte rendu',
                           f'Visite du {timezone.localtime(report.created_at):%d/%m/%Y}', major=True)
    return None


def track(enterprise, now=None):
    """Evaluate one row loaded by ``tracked_enterprises``."""
    from sales.services.data_policy import admitted_offers
    now = now or timezone.now()
    offers, reports = admitted_offers(enterprise), enterprise.radar_recent_reports
    end, renewal_days, renewal = _renewal(enterprise, offers, timezone.localdate(now))
    incidents = int(enterprise.incident_count or 0) + sum(int(o.unresolved_tickets_count or 0) for o in offers)
    past, following = enterprise.radar_past_appointments, enterprise.radar_next_appointments
    last = max([r.created_at for r in reports[:1]] + [a.scheduled_at for a in past], default=None)
    idle = (now-last).days if last else None
    next_at = following[0].scheduled_at if following else None
    signals = [_payment(enterprise),
        _signal('INCIDENT', _count(incidents, 'incident', 'non résolu'), 'Fiche compte', major=incidents >= 2) if incidents else None,
        _friction(enterprise, reports), renewal,
        _signal('INACTIVITY', f'Aucun échange depuis {idle} jours', 'Agenda et comptes rendus')
            if idle is not None and idle > INACTIVITY_DAYS and not next_at else None]
    signals = [signal for signal in signals if signal]
    majors = sum(signal['major'] for signal in signals)
    close = renewal_days is not None and renewal_days <= RENEWAL_CLOSE
    observed = bool(signals or end or offers or last or enterprise.pain_level)
    level = ('CRITICAL' if majors >= 2 and close else 'HIGH' if majors >= 2 or (majors and close) else
             'MEDIUM' if signals else 'LOW' if observed else 'UNKNOWN')
    return {'schema_version': POLICY, 'level': level, 'basis': 'declared', 'signals': signals,
        'action': ACTIONS[signals[0]['code']] if signals else None, 'renewal_date': end.isoformat() if end else None,
        'renewal_days': renewal_days, 'days_without_action': idle,
        'last_action_at': last.isoformat() if last else None, 'next_action_at': next_at.isoformat() if next_at else None,
        'needs_next_action': idle is not None and idle >= FOLLOW_UP_DAYS and next_at is None}


def merge(tracking, radar):
    """Validated evidence can raise the level; declarations never lower or relabel it."""
    if LEVELS.index(radar['risk_level']) < LEVELS.index(tracking['level']) or radar['risk_level'] == 'UNKNOWN':
        return tracking
    labels = {'INCIDENT': 'Incident validé en revue terrain', 'RENEWAL': 'Échéance contractuelle validée',
              'INACTIVITY': 'Absence d’échange validée'}
    proven = [{'code': s['code'], 'label': labels[s['code']], 'source': 'Preuves validées', 'major': True,
               'basis': 'validated'} for s in radar['signals']]
    return {**tracking, 'level': radar['risk_level'], 'basis': 'validated', 'action': radar['action'],
        'signals': proven+tracking['signals'],
        'renewal_days': radar['renewal_days'] if radar['renewal_days'] is not None else tracking['renewal_days']}


def tracking_for(user, enterprise_ids=None, *, items=None):
    """Return {enterprise_id: (enterprise, tracking)} within the user's current scope."""
    rows = tracked_enterprises(user)
    if enterprise_ids is not None:
        rows = rows.filter(pk__in=enterprise_ids)
    items = read_accounts(user, enterprise_ids) if items is None else items
    return {row.pk: (row, merge(track(row), evaluate(items[row.pk]))) for row in rows if row.pk in items}
