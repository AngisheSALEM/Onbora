"""Never replay stored account facts as a current authorized dossier."""
def current_message(message):
    data={'id':str(message.id),'role':message.role,'content':message.content,
          'action_type':message.action_type,'action_payload':message.action_payload,
          'action_result':message.action_result,'action_status':message.action_status,
          'created_at':message.created_at.isoformat()}
    result=message.action_result or {}
    if message.action_type=='RESEARCH_BRIEF' and isinstance(result,dict) and type(result.get('account_id')) is int:
        data.update(content='Consultez le dossier de référence ci-dessous pour les faits, les sources et les prochaines validations.',
                    action_payload={},action_result={key:result[key] for key in
                        ('account_id','dossier_version','decision_id') if key in result})
    return data
