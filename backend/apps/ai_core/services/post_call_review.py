from django.db import transaction
from .field_review import prepare_review,load_review,review_payload


def post_call_review(report,user):
    review_id=(report.crm_payload or {}).get('field_review_id')
    if review_id:
        review=review_payload(load_review(review_id,user),user)
    else:
        review=prepare_review(report.enterprise_id,user,text=report.raw_transcript or report.executive_summary,
            source_system='post_call',external_id=f'report:{report.pk}')
        with transaction.atomic():
            report.crm_payload={**(report.crm_payload or {}),'field_review_id':review['id']}
            report.save(update_fields=['crm_payload'])
    return {'report_id':report.pk,'field_review':review,'human_validation_required':True,
            'email_body':report.follow_up_email_draft,'tasks':report.actions_todo,
            'crm_payload':{'external_action_authorized':False},'enterprise_name':report.enterprise.name}
