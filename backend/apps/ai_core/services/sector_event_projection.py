"""An operator's click is an interaction, never inferred customer interest."""
from django.db import transaction
from ..models import CommercialEvent


@transaction.atomic
def project_sector_event(event):
    return CommercialEvent.objects.get_or_create(source_system='sector_offer',external_id=str(event.pk),defaults={
        'event_key':'sector:'+str(event.pk),'event_type':'interaction','enterprise_id':event.enterprise_id,
        'actor':event.recorded_by,'source_ref':'sector:'+str(event.pk),
        'data':{'action':event.kind,'service_id':event.service_id,'customer_interest':None}})[0]
