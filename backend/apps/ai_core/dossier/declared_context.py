"""Import attributable CRM/registry fields as declarations, never public proof."""
def append_declared_context(enterprise, add):
    from sales.services.data_policy import is_operational
    if not is_operational(enterprise): return
    imported=getattr(enterprise,'seed_import',None)
    payload=imported.payload if imported else {}
    values={'name':enterprise.name,'registry_activity':payload.get('activity')}
    for field,value in values.items():
        if value:
            add('context:'+field,'observation',{'field':field,'value':value,'unit':'text',
                'status':'declared','evidence_ids':[], 'legacy_review':{'origin':'CRM' if field=='name' else 'registry'}})
