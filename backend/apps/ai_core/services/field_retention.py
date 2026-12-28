"""Extend source withdrawal to review receipts and undelivered exchange copies."""
from uuid import UUID
from ..models import FieldReview,FieldExchange
from ..dossier.models import DossierDocument


def related_sources(doc):
    if not doc.source_key.startswith('field:'): return {doc.source_key},[]
    try: review_id=UUID(doc.source_key.split(':')[1])
    except (ValueError,IndexError): return {doc.source_key},[]
    reviews=list(FieldReview.objects.filter(pk=review_id,enterprise_id=doc.enterprise_id).select_related('document'))
    keys={doc.source_key}
    if reviews:
        keys.update(DossierDocument.objects.filter(enterprise_id=doc.enterprise_id,
            source_key__startswith='field:'+str(review_id)+':').values_list('source_key',flat=True))
        keys.update(review.document.source_key for review in reviews)
    return keys,[r.pk for r in reviews]


def redact_reviews(review_ids,enterprise_id):
    if not review_ids: return
    FieldReview.objects.filter(pk__in=review_ids).update(proposed=[],result={},state='withdrawn')
    FieldExchange.objects.filter(review_id__in=review_ids).update(payload={})
    FieldExchange.objects.filter(review_id__in=review_ids).exclude(state='succeeded').update(state='cancelled',
        lease_token=None,lease_until=None,last_error='source_withdrawn')
    from kam.models import KamVisitReport
    ids={str(pk) for pk in review_ids}; changed=[]
    for report in KamVisitReport.objects.filter(enterprise_id=enterprise_id):
        if (report.crm_payload or {}).get('field_review_id') in ids:
            report.crm_payload={**report.crm_payload,'field_validation':{'state':'source_withdrawn'}}
            report.confirmed_needs=[]
            report.bant_scores={**(report.bant_scores or {}),'discovered_needs':[]}
            if report.crm_sync_status!='SYNCED_DYNAMICS': report.crm_sync_status='FAILED'
            changed.append(report)
    if changed: KamVisitReport.objects.bulk_update(changed,['crm_payload','confirmed_needs','bant_scores','crm_sync_status'])
