"""Batched, permission-scoped reads shared by every G8 projection."""
from django.core.exceptions import ValidationError
from django.db.models import OuterRef, Subquery
from django.utils import timezone
from rest_framework.exceptions import APIException

from ..access import visible_enterprises
from ..common.assertion_guard import inspect_dossier
from ..dossier.models import DossierRecord, DossierSnapshot
from ..dossier.service import _evidence_map, _offer_map, _read_snapshot
from ..dossier.withdrawals import withdrawals
from ..models import CommercialEvent, FieldReview


def validate_snapshots(snapshots, reviews=None, withdrawn=None):
    record_ids = {r['id'] for s in snapshots for r in s.data['records']}
    records = {str(r.pk): r for r in DossierRecord.objects.filter(pk__in=record_ids)}
    evidence, offers = _evidence_map(records.values()), _offer_map(records.values())
    withdrawn = withdrawals() if withdrawn is None else withdrawn
    if reviews is None:
        reviews = {str(r.pk): r for r in FieldReview.objects.filter(
            enterprise_id__in={s.enterprise_id for s in snapshots}).select_related('document')}
    result = {}
    for snapshot in snapshots:
        try:
            dossier = _read_snapshot(snapshot, record_map=records, evidence_map=evidence,
                offer_map=offers, withdrawn=withdrawn, review_map=reviews)
        except (APIException, ValidationError, ValueError):
            continue
        result[(snapshot.enterprise_id,snapshot.version)] = dossier
    return result


def read_versions(user, references):
    references = set(references)
    snapshots = list(DossierSnapshot.objects.filter(enterprise_id__in=visible_enterprises(user),
        version__in={v for _,v in references}).filter(enterprise_id__in={pk for pk,_ in references}))
    result = validate_snapshots([s for s in snapshots if (s.enterprise_id,s.version) in references])
    allowed = set(visible_enterprises(user).filter(pk__in={pk for pk,_ in result}).values_list('pk',flat=True))
    return {key:value for key,value in result.items() if key[0] in allowed}


def read_accounts(user, enterprise_ids=None):
    accounts = visible_enterprises(user)
    if enterprise_ids is not None:
        accounts = accounts.filter(pk__in=enterprise_ids)
    accounts = list(accounts.order_by('pk'))
    ids = [a.pk for a in accounts]
    latest = DossierSnapshot.objects.filter(enterprise_id=OuterRef('enterprise_id')).order_by('-version').values('pk')[:1]
    snapshots = list(DossierSnapshot.objects.filter(enterprise_id__in=ids, pk=Subquery(latest)))
    withdrawn = withdrawals()
    reviews = {str(r.pk): r for r in FieldReview.objects.filter(enterprise_id__in=ids).select_related('document')}
    dossiers = validate_snapshots(snapshots, reviews, withdrawn)
    result = {a.pk: {'account': a, 'dossier': None, 'observations': {}, 'events': []} for a in accounts}
    for (enterprise_id, _), dossier in dossiers.items():
        item = result[enterprise_id]
        item['dossier'] = dossier
        rejected = {r['record_id'] for r in inspect_dossier(dossier)['invalid']}
        conflicts = {r['field'] for r in dossier['contradictions']}
        for record in dossier['records']:
            data = record['data']
            if (record['kind'] == 'observation' and data['status'] == 'supported'
                    and record['id'] not in rejected and data['field'] not in conflicts):
                item['observations'][data['field']] = record
    # Compensation is global: an out-of-window correction still cancels the original.
    events = CommercialEvent.objects.filter(enterprise_id__in=ids, occurred_at__isnull=False,
        commercialevent__isnull=True, compensates__isnull=True).order_by('occurred_at', 'pk')
    for event in events:
        item = result[event.enterprise_id]
        if event.source_ref.startswith('review:'):
            review = reviews.get(event.source_ref.split(':')[1])
            if (not review or review.state != 'validated' or not item['dossier']
                    or str(event.pk) not in review.result.get('event_ids', [])
                    or review.document.erased or review.document.expires_at <= timezone.now()
                    or (event.enterprise_id, review.document.source_key) in withdrawn):
                continue
        elif event.source_system != 'arrowsphere' or event.event_type != 'activation':
            # KAM catalog clicks are interactions, never customer outcomes.
            continue
        item['events'].append(event)
    allowed = set(visible_enterprises(user).filter(pk__in=result).values_list('pk',flat=True))
    return {pk:item for pk,item in result.items() if pk in allowed}
