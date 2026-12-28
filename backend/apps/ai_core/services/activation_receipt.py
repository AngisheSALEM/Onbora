"""Authenticated passive receipts; no activation or provisioning command is sent."""
from hmac import compare_digest
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.exceptions import AuthenticationFailed,ValidationError,NotFound
from sales.models import Enterprise
from ..models import CommercialEvent
from ..dossier.validation import digest
from ..dossier.service import DossierConflict


def receive_activation(payload,authorization):
    expected=getattr(settings,'ONBORA_ACTIVATION_WEBHOOK_TOKEN','')
    if not expected or not compare_digest(authorization.encode('utf-8'),('Bearer '+expected).encode('utf-8')):
        raise AuthenticationFailed('Authentification du fournisseur requise.')
    if not isinstance(payload,dict): raise ValidationError('Notification invalide.')
    uid=payload.get('event_id'); tenant=payload.get('tenant_id'); services=payload.get('activated_services')
    try: when=parse_datetime(str(payload.get('activation_date','')))
    except ValueError: when=None
    if (not isinstance(uid,str) or not 1<=len(uid)<=128 or not isinstance(tenant,str)
            or not 1<=len(tenant)<=150 or payload.get('status')!='ACTIVE' or not isinstance(services,list)
            or not 1<=len(services)<=100 or any(not isinstance(s,str) or not 1<=len(s)<=100 for s in services)
            or not when or timezone.is_naive(when) or when>timezone.now()):
        raise ValidationError('Identifiant, date et services activés explicites requis.')
    signature=digest(payload)
    with transaction.atomic():
        accounts=list(Enterprise.objects.select_for_update().filter(arrowsphere_tenant_id=tenant)[:2])
        if len(accounts)!=1: raise NotFound('Rattachement du tenant introuvable ou ambigu.')
        account=accounts[0]
        event,created=CommercialEvent.objects.get_or_create(source_system='arrowsphere',external_id=uid,defaults={
            'event_key':'activation:'+uid,'event_type':'activation','enterprise':account,'source_ref':'arrowsphere:'+uid,
            'occurred_at':when,'data':{'payload_hash':signature,'services':services}})
        if event.enterprise_id!=account.pk or event.data.get('payload_hash')!=signature: raise DossierConflict()
        if created:
            account.sync_status='SYNCED'; account.save(update_fields=['sync_status'])
    return {'status':'SUCCESS','event_id':str(event.pk),'duplicate':not created,'unlocked_services':services}
