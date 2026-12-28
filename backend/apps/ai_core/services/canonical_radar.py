"""One explainable radar policy, used by account, portfolio and engine adapters."""
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework.exceptions import NotFound

from ..dossier.validation import digest
from ..models import RadarProjection
from .intelligence_sources import read_accounts

POLICY = 'radar.g8.v1'


def evaluate(item, now=None):
    now = now or timezone.now()
    events = [e for e in item['events'] if e.occurred_at <= now]
    incidents = {}
    for event in events:
        root = event.data.get('root_incident_id')
        if root and event.event_type in ('incident_opened', 'incident_resolved'):
            incidents[root] = event
    opened = [e for e in incidents.values() if e.event_type == 'incident_opened']
    critical = any(e.data.get('severity') == 'critical' for e in opened)
    interactions = [e for e in events if e.event_type == 'interaction']
    last = max((e.occurred_at for e in interactions), default=None)
    days = (now-last).days if last else None
    date_record = item['observations'].get('contract_end_date')
    try:
        end = parse_date(str(date_record['data']['value'])) if date_record else None
    except ValueError:
        end = None
    remaining = (end-timezone.localdate(now)).days if end else None
    signals = []
    if opened:
        signals.append({'code': 'INCIDENT', 'root_count': len(opened), 'critical': critical,
            'event_ids': [str(e.pk) for e in opened]})
    if remaining is not None and remaining <= 180:
        signals.append({'code': 'RENEWAL', 'days': remaining, 'record_ids': [date_record['id']]})
    if days is not None and days > 60:
        signals.append({'code': 'INACTIVITY', 'days': days, 'event_ids': [str(interactions[-1].pk)]})
    # A health percentage is not calibrated; report observed risks and coverage instead.
    risk = 'CRITICAL' if critical else 'HIGH' if opened or (remaining is not None and remaining<=30) else (
        'MEDIUM' if signals else 'UNKNOWN')
    dossier = item['dossier']
    return {'schema_version': POLICY, 'dossier_version': dossier['version'] if dossier else 0,
        'data_status': 'available' if signals else 'insufficient_data',
        'health_score': None, 'churn_risk_score': None, 'risk_level': risk,
        'priority_level': 'P1' if critical else 'P2' if signals else 'P3',
        'action': 'Résoudre l’incident critique avant toute proposition commerciale.' if critical else (
            'Traiter les incidents et vérifier la satisfaction du client.' if opened else
            'Vérifier l’échéance contractuelle et préparer le suivi.' if remaining is not None and remaining<=180 else
            'Compléter les preuves et le suivi du compte.'),
        'signals': signals, 'days_without_action': days, 'last_action_at': last.isoformat() if last else None,
        'renewal_days': remaining, 'is_renewal_imminent': remaining is not None and remaining<=90,
        'incident_roots': len(opened) if incidents else None, 'upsell_opportunities': [],
        'coverage': {'interaction': bool(last), 'contract': end is not None, 'incidents': bool(incidents)},
        'event_ids': [str(e.pk) for e in events], 'as_of': now.isoformat()}


def radar_for(user, enterprise_id, persist=False):
    from ..access import require_visible_enterprise
    require_visible_enterprise(user, enterprise_id)
    item = read_accounts(user, [enterprise_id]).get(enterprise_id)
    if not item:
        raise NotFound('Compte introuvable.')
    data = evaluate(item)
    fingerprint = digest({'dossier': (item['dossier'] or {}).get('content_hash'),
        'events': data['event_ids'], 'date': timezone.localdate().isoformat(), 'policy': POLICY})
    if persist:
        with transaction.atomic():
            RadarProjection.objects.get_or_create(enterprise_id=enterprise_id, fingerprint=fingerprint,
                defaults={'dossier_version': data['dossier_version'], 'data': data})
    # Never serve stored source-derived data without reading current permissions and evidence.
    return {**data, 'fingerprint': fingerprint}
