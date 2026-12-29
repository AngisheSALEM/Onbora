"""Source withdrawal invalidates every materialized revision before returning."""
from django.utils import timezone
from .models import DossierHead, DossierDocument, DossierPassage, DossierRecord, DossierSnapshot, DossierDecision
from .service import mutation, publish_dossier


def retire_document(document_id, principal, *, expected_version, reason='withdrawal'):
    from ..models import AIVectorDocument
    from ..models import RetrievalIndexRevision
    from ..models import QualificationDecision
    from sales.models import Enterprise
    doc = DossierDocument.objects.get(pk=document_id)
    if reason=='expiry' and doc.expires_at>timezone.now():
        from .validation import require
        require(False,'cannot_expire_current_source')
    with mutation(doc.enterprise_id, principal, expected_version) as head:
        from .withdrawals import record_withdrawal
        # Durable intent precedes mutation. A failed transaction stays unreadable
        # through the ledger until replay completes; a failed ledger write aborts.
        record_withdrawal(doc.enterprise_id, doc.source_key,reason=reason)
        if reason=='withdrawal':
            from ..forecasting.longitudinal import erase_withdrawn
            erase_withdrawn({(doc.enterprise_id,doc.source_key):reason})
        if doc.erased:
            return {'version': head.version, 'source_key': doc.source_key, 'erased': True}
        from ..services.field_retention import related_sources,redact_reviews
        source_keys,review_ids=related_sources(doc)
        for key in sorted(source_keys): record_withdrawal(doc.enterprise_id,key,reason=reason)
        redact_reviews(review_ids,doc.enterprise_id)
        DossierHead.objects.filter(pk=doc.enterprise_id).update(privacy_generation=head.generation)
        ids = {str(pk) for pk in DossierPassage.objects.filter(document__enterprise_id=doc.enterprise_id,
            document__source_key__in=source_keys).values_list('pk', flat=True)}
        documents = DossierDocument.objects.filter(enterprise_id=doc.enterprise_id, source_key__in=source_keys)
        # Tombstones retain identifiers and hashes, never the withdrawn text or URI.
        documents.update(content='', uri='', erased=True)
        DossierPassage.objects.filter(document__in=documents).update(quote='')
        for record in DossierRecord.objects.filter(enterprise_id=doc.enterprise_id):
            if not ids.intersection(record.data.get('evidence_ids', [])):
                continue
            if record.kind == 'observation':
                data = {'field': record.data['field'], 'value': None, 'unit': record.data.get('unit'),
                        'status': 'unknown', 'unknown_reason': 'source_withdrawn', 'evidence_ids': []}
            elif record.kind == 'need':
                data = {'taxonomy': record.data['taxonomy'], 'statement': 'Besoin à requalifier',
                        'status': 'unknown', 'evidence_ids': []}
            else:
                data = {'name': 'Service à renseigner', 'provider': 'UNKNOWN', 'contract_status': 'UNKNOWN',
                        'provenance': 'unknown', 'evidence_ids': []}
            DossierRecord.objects.filter(pk=record.pk).update(data=data)
        DossierSnapshot.objects.filter(enterprise_id=doc.enterprise_id).update(data={}, redacted=True)
        QualificationDecision.objects.filter(snapshot__enterprise_id=doc.enterprise_id).update(data={})
        RetrievalIndexRevision.objects.filter(enterprise_id=doc.enterprise_id).delete()
        DossierDecision.objects.filter(enterprise_id=doc.enterprise_id).update(data={})
        # Invalidate legacy derived copies; original CRM/visit records remain authoritative.
        Enterprise.objects.filter(pk=doc.enterprise_id).update(scraped_data={}, ai_hypotheses=[],
                                                              ai_lead_scoring_data={}, ai_churn_data={},
                                                              ai_tailored_pitch='', recommended_solution='')
        from kam.models import PreCallBriefing, ChurnRadarAssessment
        PreCallBriefing.objects.filter(enterprise_id=doc.enterprise_id).delete()
        ChurnRadarAssessment.objects.filter(enterprise_id=doc.enterprise_id).delete()
        AIVectorDocument.objects.filter(doc_id=f'enterprise_profile_{doc.enterprise_id}').delete()
        snapshot = publish_dossier(doc.enterprise_id, principal, expected_version=expected_version)
        return {'version': snapshot.version, 'source_key': doc.source_key, 'erased': True}


def expire_documents(principal, *, limit=100, dry_run=True):
    from ..access import visible_enterprises
    from .models import DossierHead
    ids = list(DossierDocument.objects.filter(enterprise__in=visible_enterprises(principal),
        erased=False, expires_at__lte=timezone.now()).order_by('expires_at').values_list('pk', flat=True)[:limit])
    if not dry_run:
        for document_id in ids:
            doc = DossierDocument.objects.get(pk=document_id)
            head = DossierHead.objects.get(pk=doc.enterprise_id)
            retire_document(document_id, principal, expected_version=head.version,reason='expiry')
    return {'expired_documents': len(ids), 'dry_run': dry_run}
