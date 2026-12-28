"""Conservative, repeatable adaptation. Original rows are never updated here."""
from django.db import transaction
from django.utils import timezone
from sales.services.data_policy import admitted_offers
from .models import DossierHead, DossierRecord
from .service import register_document, register_passage, append_record, publish_dossier, register_offer
from .validation import digest


def backfill_account(enterprise, principal, *, dry_run=True):
    from ..access import require_visible_enterprise
    require_visible_enterprise(principal, enterprise.pk)
    counts = {'account': enterprise.pk, 'created': 0, 'preserved': 0, 'rejected_links': 0,
              'dry_run': dry_run}
    if dry_run:
        counts['candidate_observations'] = enterprise.source_observations.count() + enterprise.evidences.count()
        counts['candidate_installed_services'] = len(admitted_offers(enterprise))
        return counts
    # One account is the transaction/restart unit; batches never share a transaction.
    with transaction.atomic():
        head = DossierHead.objects.filter(enterprise=enterprise).first()
        version = head.version if head else 0
        existing = set(DossierRecord.objects.filter(enterprise=enterprise).values_list('key', flat=True))

        def add(key, kind, data, **kwargs):
            if key in existing:
                counts['preserved'] += 1
                return
            append_record(enterprise.pk, principal, expected_version=version, key=key, kind=kind,
                          data=data, source_kind='legacy', legacy_ref=key, **kwargs)
            existing.add(key)
            counts['created'] += 1

        units = {'employee_count': 'count', 'site_count': 'count', 'annual_revenue': 'USD/year',
                 'telecom_budget_monthly': 'USD/month'}
        for field in ('sector', 'city', 'employee_count', 'site_count', 'annual_revenue', 'telecom_budget_monthly'):
            value = getattr(enterprise, field, None)
            if value is not None and value != '':
                if field in ('annual_revenue', 'telecom_budget_monthly'):
                    value = float(value)
                add('crm:' + field, 'observation', {'field': field, 'value': value, 'unit': units.get(field, 'text'),
                    'status': 'declared', 'evidence_ids': [], 'legacy_review': {'origin': 'Enterprise'}})

        links = {}
        from .models import DossierPassage
        for span in DossierPassage.objects.filter(document__enterprise=enterprise,
                document__source_key__startswith='source_observation:', document__erased=False).select_related('document'):
            links[span.document.source_key.split(':', 1)[1]] = str(span.pk)
        for observation in enterprise.source_observations.all().order_by('pk'):
            key = 'source_observation:' + str(observation.pk)
            if not observation.excerpt_text or key in existing:
                continue
            doc = register_document(enterprise.pk, principal, expected_version=version, source_key=key,
                content=observation.excerpt_text, origin='legacy', access_status='legacy_excerpt')
            span = register_passage(doc.pk, principal, expected_version=version,
                start=0, end=len(doc.content), quote=doc.content)
            links[str(observation.pk)] = str(span.pk)
            add(key, 'observation', {'field': 'legacy_source', 'value': observation.excerpt_text,
                'unit': 'text', 'status': 'declared', 'evidence_ids': [str(span.pk)],
                'legacy_review': {'status': observation.status, 'source_type': observation.source_type,
                                  'observed_at': observation.observed_at.isoformat()}})

        for evidence in enterprise.evidences.select_related('observation').order_by('pk'):
            if evidence.observation_id and evidence.observation.enterprise_id != enterprise.pk:
                counts['rejected_links'] += 1
                continue
            key = 'evidence:' + str(evidence.pk)
            ids = [links[str(evidence.observation_id)]] if str(evidence.observation_id) in links else []
            add(key, 'observation', {'field': 'legacy_evidence',
                'value': None if evidence.kind == 'UNKNOWN' else evidence.statement, 'unit': 'text',
                'status': 'unknown' if evidence.kind == 'UNKNOWN' else (
                    'legacy_reviewed' if evidence.review_status == 'CONFIRMED' else 'candidate'),
                'unknown_reason': evidence.statement if evidence.kind == 'UNKNOWN' else None,
                'evidence_ids': ids, 'legacy_review': {'kind': evidence.kind,
                    'status': evidence.review_status, 'reviewer_id': evidence.reviewed_by_id,
                    'reviewed_at': evidence.reviewed_at.isoformat() if evidence.reviewed_at else None}},
                valid_from=evidence.valid_from, valid_until=evidence.valid_until)

        for installed in admitted_offers(enterprise):
            offer = None
            if installed.service_id:
                service = installed.service
                payload = {'name': service.name, 'requirements': service.technical_requirements,
                           'description': service.description}
                offer = register_offer(service, 'legacy-' + digest(payload)[:20], payload)
            add(f'installed:{installed.pk}', 'installed_service', {'name': installed.installed_offer_name,
                'service_id': installed.service_id, 'offer_version_id': str(offer.pk) if offer else None,
                'provenance': 'declared', 'evidence_ids': [], 'provider': installed.provider,
                'contract_status': installed.contract_status, 'monthly_cost': float(installed.monthly_cost_mrr)
                    if installed.monthly_cost_mrr is not None else None,
                'currency': 'USD' if installed.monthly_cost_mrr is not None else None, 'legacy_id': installed.pk})
        from .legacy_research import adapt_research
        from .declared_context import append_declared_context
        append_declared_context(enterprise,add)
        adapt_research(enterprise, principal, version, add, existing)
        snapshot = publish_dossier(enterprise.pk, principal, expected_version=version)
        counts['version'] = snapshot.version
    return counts
