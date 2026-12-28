from django.conf import settings
from ..dossier.validation import digest


def target_fingerprint():
    from accounts.models import DynamicsConnection
    config=DynamicsConnection.objects.filter(pk=1).values('tenant_id','resource_url').first()
    return digest({'instance':settings.ONBORA_CORE_INSTANCE_ID,'target':'DYNAMICS_365',
        'tenant':str(config['tenant_id']) if config else None,'url':config['resource_url'] if config else None})
