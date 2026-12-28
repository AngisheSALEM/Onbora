"""Prepare and rebase an explicit account diff; no automatic business confirmation."""
import uuid
from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError
from ..access import require_visible_enterprise
from ..models import FieldReview
from ..dossier.models import DossierHead
from ..dossier.service import register_document,get_dossier,DossierConflict,DossierUnavailable,mutation
from ..dossier.backfill import backfill_account
from ..dossier.validation import digest
from ..dossier.withdrawals import withdrawals
from .field_sources import reviewer,SYSTEMS,candidates,changes,event_candidates


def load_review(review_id,user,lock=False):
    query=FieldReview.objects.select_related('document','enterprise')
    if lock: query=query.select_for_update()
    review=query.filter(pk=review_id).first()
    if not review: raise NotFound('Revue introuvable.')
    require_visible_enterprise(user,review.enterprise_id)
    doc=review.document
    if doc.erased or doc.expires_at<=timezone.now() or (review.enterprise_id,doc.source_key) in withdrawals():
        raise DossierUnavailable()
    return review


def prepare_review(enterprise_id,user,*,text,source_system='manual',external_id=None,occurred_at=None,proposed=None, trusted=False):
    if type(enterprise_id) is not int or enterprise_id<1: raise ValidationError('Identifiant de compte invalide.')
    reviewer(user); require_visible_enterprise(user,enterprise_id)
    if source_system not in SYSTEMS or (source_system=='activation' and not trusted):
        raise ValidationError('Origine de revue invalide.')
    if not isinstance(text,str) or not 1<=len(text.strip())<=30000: raise ValidationError('Ajoutez une source de moins de 30 000 caractères.')
    external_id=external_id or str(uuid.uuid4())
    if not isinstance(external_id,str) or not 1<=len(external_id)<=160: raise ValidationError('Identifiant source invalide.')
    when=occurred_at or timezone.now()
    if timezone.is_naive(when) or when>timezone.now()+timedelta(minutes=5): raise ValidationError('Date de survenue invalide.')
    signature=digest({'account':enterprise_id,'text':text})
    prior=FieldReview.objects.filter(source_system=source_system,external_id=external_id).first()
    if prior:
        require_visible_enterprise(user,prior.enterprise_id)
        if prior.source_hash!=signature: raise DossierConflict()
        return review_payload(load_review(prior.pk,user),user)
    from sales.models import Enterprise
    with transaction.atomic():
        if not DossierHead.objects.filter(pk=enterprise_id,version__gt=0).exists():
            backfill_account(Enterprise.objects.get(pk=enterprise_id),user,dry_run=False)
        dossier=get_dossier(enterprise_id,principal=user)
        # Serialize preparation by account, including source identity replay.
        with mutation(enterprise_id,user,dossier['version']):
            prior=FieldReview.objects.filter(source_system=source_system,external_id=external_id).first()
            if prior:
                if prior.source_hash!=signature: raise DossierConflict()
                return review_payload(load_review(prior.pk,user),user)
            uid=uuid.uuid4()
            doc=register_document(enterprise_id,user,expected_version=dossier['version'],source_key='field:'+str(uid),
                                  content=text,origin='crm',access_status='declared')
            rows=candidates(text,'terrain:'+str(uid)[:12]) if proposed is None else changes(proposed,doc)
            if proposed is None: rows=match_rows(rows,dossier)
            review=FieldReview.objects.create(id=uid,enterprise_id=enterprise_id,owner=user,document=doc,
                source_system=source_system,external_id=external_id,source_hash=signature,base_version=dossier['version'],
                proposed=rows,occurred_at=when,result={'source_occurrence_known':occurred_at is not None})
    return review_payload(review,user)


def match_rows(rows,dossier):
    for row in rows:
        matches=[r for r in dossier['records'] if r['kind']==row['kind'] and (
            r['data'].get('field')==row['field'] if row['kind']=='observation'
            else r['data'].get('statement')==row['statement'])]
        if len(matches)==1:
            row['key']=matches[0]['key']; row['expected_revision']=matches[0]['revision']
    return rows


def review_payload(review,user):
    require_visible_enterprise(user,review.enterprise_id)
    dossier=get_dossier(review.enterprise_id,principal=user)
    prior={r['key']:r for r in dossier['records']}
    return {'schema_version':'field-review.g7.v1','id':str(review.pk),'enterprise_id':review.enterprise_id,
        'base_version':review.base_version,'current_version':dossier['version'],'revision':review.revision,
        'is_current':review.base_version==dossier['version'],'state':review.state,
        'source_system':review.source_system,'occurred_at':review.occurred_at.isoformat() if review.result.get('source_occurrence_known') else None,
        'received_at':review.created_at.isoformat(),
        'source':review.document.content,'changes':review.proposed,'result':review.result,
        'suggested_events':event_candidates(review.document.content),
        'diff':[{'key':row['key'],'before':prior.get(row['key'],{}).get('data'), 'after':row} for row in review.proposed]}


def rebase_review(review_id,user,*,revision,proposed):
    reviewer(user)
    with transaction.atomic():
        review=load_review(review_id,user,True)
        if review.state!='pending' or review.revision!=revision: raise DossierConflict()
        dossier=get_dossier(review.enterprise_id,principal=user)
        rows=match_rows(changes(proposed,review.document),dossier)
        prior={r['key']:r for r in dossier['records']}
        for row in rows: row['expected_revision']=prior.get(row['key'],{}).get('revision',0)
        review.proposed=rows; review.base_version=dossier['version']; review.revision+=1
        review.save(update_fields=['proposed','base_version','revision'])
    return review_payload(review,user)
