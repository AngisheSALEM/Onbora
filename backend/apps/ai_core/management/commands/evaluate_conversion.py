"""Explicit administrator-only local experiment; never updates business objects."""
import json
from pathlib import Path
from tempfile import mkdtemp
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand,CommandError
from rest_framework.exceptions import PermissionDenied
from apps.ai_core.forecasting.protocol import ForecastProtocol,LongitudinalProtocol
from apps.ai_core.forecasting.longitudinal_dataset import build_longitudinal_dataset
from apps.ai_core.forecasting.dataset import build_dataset
from apps.ai_core.forecasting.evaluation import evaluate
from apps.ai_core.forecasting.monitoring import check_artifact,drift
from apps.ai_core.dossier.validation import digest


def inspect_private_candidate(folder,dataset,protocol):
    root=(Path(settings.BASE_DIR)/'private'/'forecasting').resolve()
    folder=folder.resolve(strict=True)
    if not folder.is_relative_to(root): raise ValueError('private_artifact_required')
    artifacts={}
    for name in ('candidate.json','evaluation.json','dataset.json'):
        path=(folder/name).resolve(strict=True)
        if not path.is_relative_to(root) or path.stat().st_size>20_000_000:
            raise ValueError('invalid_artifact')
        artifacts[name]=json.loads(path.read_text(encoding='utf-8'))
    reference=artifacts['dataset.json']
    if reference['data_hash']!=digest(reference['rows']) or reference['data_hash']!=artifacts['candidate.json']['data_hash']:
        raise ValueError('reference_dataset_integrity_mismatch')
    result=check_artifact(artifacts['candidate.json'],artifacts['evaluation.json'],dataset,protocol)
    result['feature_drift']=drift(artifacts['dataset.json']['rows'],dataset['rows'])
    return result


class Command(BaseCommand):
    help='Audit temporel G10 ; --fit entraîne uniquement un candidat privé hors ligne.'

    def add_arguments(self,parser):
        parser.add_argument('--user-id',type=int,required=True)
        parser.add_argument('--protocol',type=Path,required=True)
        parser.add_argument('--fit',action='store_true')
        parser.add_argument('--export-private',action='store_true')
        parser.add_argument('--check-candidate',type=Path)
        parser.add_argument('--longitudinal',action='store_true')

    def handle(self,*args,**options):
        if options['longitudinal'] and options['export_private']:
            raise CommandError('Exports individuels longitudinaux désactivés ; conservation et retrait restent gérés en base.')
        try:
            contract=LongitudinalProtocol if options['longitudinal'] else ForecastProtocol
            protocol=contract.model_validate_json(options['protocol'].read_text(encoding='utf-8'))
            user=get_user_model().objects.get(pk=options['user_id'],is_active=True)
            builder=build_longitudinal_dataset if options['longitudinal'] else build_dataset
            dataset=builder(user,protocol)
            report,bundle=evaluate(dataset,protocol,fit=options['fit'])
            if options['check_candidate']:
                report['artifact_check']=inspect_private_candidate(options['check_candidate'],dataset,protocol)
        except (OSError,ValueError,PermissionDenied,get_user_model().DoesNotExist) as exc:
            raise CommandError('Audit G10 refusé : protocole, accès ou sources invalides.') from exc
        if options['export_private']:
            root=Path(settings.BASE_DIR)/'private'/'forecasting'
            root.mkdir(parents=True,exist_ok=True)
            folder=Path(mkdtemp(prefix='g10-',dir=root))
            artifacts={'protocol.json':protocol.model_dump(),'dataset.json':dataset,'evaluation.json':report}
            if bundle is not None: artifacts['candidate.json']=bundle
            for name,value in artifacts.items():
                with (folder/name).open('x',encoding='utf-8') as handle:
                    json.dump(value,handle,ensure_ascii=False,allow_nan=False,indent=2)
            self.stderr.write('Export privé : '+str(folder))
        self.stdout.write(json.dumps(report,ensure_ascii=False,allow_nan=False))
