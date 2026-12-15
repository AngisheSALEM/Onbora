"""Lead maturity follows recorded qualification, not catalog suggestions."""
from django.db.models import Exists, OuterRef

from apps.ai_core.company_analysis.adapter import supported_facts
from apps.ai_core.services.commercial_action import recorded_commercial_angle
from discovery.models import QualificationRecord
from kam.models import KamVisitReport
from kam.services.lead_contacts import lead_contacts


LEAD_QUALIFICATION_STATUSES = ('qualified', 'incomplete', 'to_qualify')


def with_lead_qualification(queryset):
    reviewed_reports = KamVisitReport.objects.filter(
        enterprise_id=OuterRef('enterprise_id'),
        crm_payload__reviewed_by__isnull=False,
        confirmed_needs__0__isnull=False,
    ).exclude(crm_payload__reviewed_by=None).exclude(confirmed_needs__0='')
    qualifications = QualificationRecord.objects.filter(
        enterprise_id=OuterRef('enterprise_id'),
    ).exclude(answers={})
    return queryset.annotate(
        lead_has_confirmed_need=Exists(reviewed_reports),
        lead_has_qualification=Exists(qualifications),
    )


def lead_qualification_status(item):
    if not item.is_web_discovery:
        return None

    enterprise = item.enterprise
    confirmed = getattr(item, 'lead_has_confirmed_need', False)
    contacts = lead_contacts(enterprise)
    location = item.discovered_location or getattr(enterprise, 'location', '')
    sector = item.discovered_sector or getattr(enterprise, 'sector', '')

    if confirmed and (location or '').strip() and (sector or '').strip() and contacts:
        return 'qualified'
    if (confirmed or contacts or item.lead_offer_analysis.get('offers')
            or recorded_commercial_angle(item.commercial_angle) or item.recommended_offer
            or getattr(item, 'lead_has_qualification', False)):
        return 'incomplete'

    research = getattr(enterprise, 'scraped_data', None)
    if isinstance(research, dict) and any(
        fact['field'] in {'activities', 'description', 'news', 'projects_partnerships', 'products_services'}
        for fact in supported_facts(research)
    ):
        return 'incomplete'
    return 'to_qualify'
