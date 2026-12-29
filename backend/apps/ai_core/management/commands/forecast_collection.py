"""Prepare/audit by default; consent and collection switch are separate actions."""
import json
from pathlib import Path
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand,CommandError
from apps.ai_core.forecasting.longitudinal_contracts import CollectionSpec
from apps.ai_core.forecasting.longitudinal import approve_collection,erase_withdrawn,purge_expired
from apps.ai_core.forecasting.longitudinal_dataset import planned_protocol,policy_fingerprint
from apps.ai_core.forecasting.persistence import ForecastCollectionPolicy,ForecastAnchor,ForecastOutcome


class Command(BaseCommand):
    help='Inspecte la collecte G10 ; approbation et purge uniquement sur options explicites.'

    def add_arguments(self,parser):
        parser.add_argument('--user-id',type=int,required=True)
        parser.add_argument('--approve',type=Path)
        parser.add_argument('--approval-reference')
        parser.add_argument('--purge',action='store_true')

    def handle(self,*args,**options):
        user=get_user_model().objects.get(pk=options['user_id'],is_active=True)
        if user.role!='ADMIN' and not user.is_superuser: raise CommandError('Administration requise.')
        if options['approve'] and options['purge']: raise CommandError('Une opération à la fois.')
        approved=None
        if options['approve']:
            if not options['approval_reference']: raise CommandError('Référence d’approbation explicite requise.')
            spec=CollectionSpec.model_validate_json(options['approve'].read_text(encoding='utf-8'))
            approved=approve_collection(user,spec.model_dump(),options['approval_reference'])
        removed=erase_withdrawn()+purge_expired() if options['purge'] else 0
        scope=settings.ONBORA_CORE_INSTANCE_ID
        result={'schema_version':'forecast.collection.status.g10.v1','collection_switch':settings.ONBORA_FORECAST_COLLECTION_ENABLED,
            'approved_policies':ForecastCollectionPolicy.objects.filter(scope_id=scope).count(),
            'anchors':ForecastAnchor.objects.filter(scope_id=scope).count(),
            'outcomes':ForecastOutcome.objects.filter(anchor__scope_id=scope).count(),
            'purged_objects':removed,'serving_allowed':False,'conversion_probability':None}
        if approved:
            result.update(policy_fingerprint=policy_fingerprint(approved),planned_protocol=planned_protocol(approved),
                calendar_is_future_plan=True)
        self.stdout.write(json.dumps(result,ensure_ascii=False))
