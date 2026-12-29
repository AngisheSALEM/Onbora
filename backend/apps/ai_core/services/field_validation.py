"""One atomic validation: source spans, dossier, decision, journal and optional outbox."""
from uuid import UUID
from django.core.exceptions import ValidationError as DossierError
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from ..models import CommercialEvent,FieldExchange
from ..dossier.service import (mutation,register_document,register_passage,append_record,publish_dossier,
                              get_dossier,DossierConflict,DossierUnavailable)
from ..dossier.validation import digest
from ..common.assertion_guard import inspect_dossier
from .field_review import load_review
from .field_sources import reviewer,changes,events
from .commercial_decision import evaluate_account


def validate_review(review_id,user,*,revision,expected_version,proposed,reviewed_events=None,authorize_exchange=False,decision='approve'):
    reviewer(user)
    if decision not in ('approve','reject') or type(authorize_exchange) is not bool:
        raise ValidationError('Décision de revue invalide.')
    try:
        with transaction.atomic():
            review=load_review(review_id,user,True)
            rows=changes(proposed,review.document)
            signature=digest({'revision':revision,'version':expected_version,'rows':rows,
                'events':reviewed_events or [],'exchange':authorize_exchange,'decision':decision})
            if review.state!='pending':
                if review.acceptance_hash!=signature: raise DossierConflict()
                return review.result
            if review.revision!=revision or review.base_version!=expected_version: raise DossierConflict()
            with mutation(review.enterprise_id,user,expected_version):
                if decision=='reject':
                    result={'schema_version':'field-result.g7.v1','review_id':str(review.pk),'state':'rejected',
                            'dossier_version':expected_version,'decision_id':None,'record_ids':[],'event_ids':[],'exchange_id':None}
                else:
                    result=_publish(review,user,rows,reviewed_events or [],authorize_exchange)
                review.state='validated' if decision=='approve' else 'rejected'
                review.reviewed_by=user; review.reviewed_at=timezone.now(); review.acceptance_hash=signature; review.result=result
                review.save(update_fields=['state','reviewed_by','reviewed_at','acceptance_hash','result'])
                from ..forecasting.longitudinal import capture_validated_review
                capture_validated_review(review,user)
                return result
    except DossierError:
        raise ValidationError('Les preuves ou les valeurs ne permettent pas cette validation.') from None


def _publish(review,user,rows,event_rows,exchange):
    version=review.base_version; record_ids=[]; accepted=[]
    for index,row in enumerate(rows):
        # Only the individually attributed customer quote receives customer origin.
        doc=register_document(review.enterprise_id,user,expected_version=version,
            source_key=f'field:{review.pk}:quote:{index}',content=row['quote'],
            origin='client' if row['speaker']=='customer' else 'crm',access_status='declared')
        span=register_passage(doc.pk,user,expected_version=version,start=0,end=len(row['quote']),quote=row['quote'])
        data={'evidence_ids':[str(span.pk)]}
        if row['kind']=='need':
            data.update(taxonomy=row['taxonomy'],statement=row['statement'],status=row['status'],
                confirmation_basis='customer_declaration' if row['status']=='confirmed' else None)
        else:
            data.update(field=row['field'],value=row['value'],unit=row['unit'],status=row['status'],
                unknown_reason='À confirmer lors de la revue' if row['status']=='unknown' else None)
        record=append_record(review.enterprise_id,user,expected_version=version,key=row['key'],kind=row['kind'],data=data,
            expected_revision=row['expected_revision'],legacy_ref=f'review:{review.pk}:{index}',
            valid_from=min(review.occurred_at,timezone.now()))
        record_ids.append(str(record.pk)); accepted.append({**row,'record_id':str(record.pk),'evidence_id':str(span.pk)})
    snapshot=publish_dossier(review.enterprise_id,user,expected_version=version)
    dossier=get_dossier(review.enterprise_id,principal=user)
    if any(item['record_id'] in record_ids for item in inspect_dossier(dossier)['invalid']):
        raise ValidationError('Une assertion n’est pas étayée : corrigez son extrait, sa valeur ou son statut.')
    try: qualification=evaluate_account(review.enterprise_id,user)
    except DossierUnavailable:
        if rows: raise
        qualification=None
    checked=events(event_rows,review.document,qualification,review.source_system)
    logged=[_event(review,user,'interaction','interaction',{'record_ids':record_ids})]
    for index,row in enumerate(accepted):
        if row['kind']=='need' and row['status']=='confirmed':
            logged.append(_event(review,user,'need_confirmed','need:'+str(index),{'record_id':row['record_id']}))
    for index,row in enumerate(checked):
        compensates=None
        if row['compensates']:
            try: compensates=CommercialEvent.objects.filter(pk=UUID(row['compensates']),enterprise_id=review.enterprise_id).first()
            except ValueError: raise ValidationError('Événement compensé invalide.') from None
            if not compensates: raise ValidationError('Événement compensé introuvable dans ce compte.')
        logged.append(_event(review,user,row['event_type'],'event:'+str(index),
            {key:row[key] for key in ('start','end','speaker','root_incident_id','severity','service_id','proposal_id')},compensates))
    for outcome in ('won','lost'):
        if (qualification and qualification['stage']==outcome.upper() and not any(r['event_type']==outcome for r in checked)
                and any(r['kind']=='observation' and r['field']=='commercial_outcome' and r['value']==outcome
                        and r['status']=='supported' for r in accepted)):
            logged.append(_event(review,user,outcome,'outcome',{'decision_id':qualification['id']}))
    result={'schema_version':'field-result.g7.v1','review_id':str(review.pk),'state':'validated',
        'source_occurrence_known':review.result.get('source_occurrence_known',False),
        'dossier_version':snapshot.version,'decision_id':qualification['id'] if qualification else None,
        'record_ids':record_ids,'accepted_changes':accepted,'event_ids':[str(e.pk) for e in logged],'exchange_id':None}
    if exchange:
        operation=_exchange(review,user,rows)
        result['exchange_id']=str(operation.pk)
        authorized=_event(review,user,'exchange_authorized','exchange',{'exchange_id':str(operation.pk)})
        result['event_ids'].append(str(authorized.pk))
    from kam.models import KamVisitReport
    confirmed=[row['statement'] for row in accepted if row['kind']=='need' and row['status']=='confirmed']
    KamVisitReport.objects.filter(crm_payload__field_review_id=str(review.pk)).update(confirmed_needs=confirmed)
    return result


def _exchange(review,user,rows):
    from .exchange_target import target_fingerprint
    try: account_guid=str(UUID(review.enterprise.crm_id))
    except (ValueError,TypeError,AttributeError): raise ValidationError('Liez le compte à son identifiant CRM avant de demander cet échange.') from None
    description='\n'.join(row['statement'] if row['kind']=='need' else row['quote'] for row in rows)
    operation,_=FieldExchange.objects.get_or_create(review=review,defaults={'actor':user,'target_fingerprint':target_fingerprint(),'payload':{
        'subject':'Compte rendu commercial validé','notetext':description or 'Interaction validée sans modification du dossier.',
        'objectid_account@odata.bind':f'/accounts({account_guid})'}})
    return operation


def authorize_report_exchange(report,user):
    reviewer(user)
    review_id=(report.crm_payload or {}).get('field_review_id')
    if not review_id: raise ValidationError('Préparez et validez le diff du dossier avant cet échange.')
    with transaction.atomic():
        review=load_review(review_id,user,True)
        if review.state!='validated': raise ValidationError('Validez le diff du dossier avant cet échange.')
        dossier=get_dossier(review.enterprise_id,principal=user)
        if dossier['version']!=review.result['dossier_version']: raise DossierConflict()
        operation=_exchange(review,user,review.result.get('accepted_changes',[]))
        CommercialEvent.objects.get_or_create(event_key='exchange:'+str(operation.pk),defaults={
            'event_type':'exchange_authorized','enterprise_id':review.enterprise_id,'actor':user,'source_ref':'review:'+str(review.pk)})
        return {'outbox_operation_id':str(operation.pk),'outbox_status':operation.state,
                'report_sync_status':'SYNCED_DYNAMICS' if operation.state=='succeeded' else 'FAILED' if operation.state in ('failed','cancelled') else 'PENDING',
                'remote_activity_id':str(operation.pk) if operation.state=='succeeded' else None}


def _event(review,user,kind,suffix,data,compensates=None):
    event,_=CommercialEvent.objects.get_or_create(event_key=f'field:{review.pk}:{suffix}',defaults={
        'event_type':kind,'enterprise_id':review.enterprise_id,'actor':user,'source_ref':'review:'+str(review.pk),
        'source_system':review.source_system,'external_id':review.external_id+':'+suffix,
        'occurred_at':review.occurred_at if review.result.get('source_occurrence_known') else None,
        'data':{**data,'source_occurrence_known':review.result.get('source_occurrence_known',False)},'compensates':compensates})
    return event
