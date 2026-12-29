"""Read-only G10 audit on a coherent SQLite copy; no backfill, labels or training."""
import argparse,hashlib,json,os,shutil,sqlite3,subprocess,sys,uuid
from pathlib import Path

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
from onbora import settings as local_settings
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',type=Path,default=root/'docs/core-ai-v2/forecasting-g10-copy.json')
options=parser.parse_args()
assert not options.output.exists(),'A fresh report path is required; accepted evidence must not be overwritten'


def file_hash(path):
    with path.open('rb') as handle: return hashlib.file_digest(handle,'sha256').hexdigest()


def logical_hash(path):
    digest=hashlib.sha256()
    with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as reader:
        reader.execute('BEGIN')
        tables=reader.execute("SELECT name,sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").fetchall()
        for table,ddl in tables:
            digest.update(str(ddl).encode())
            for row in reader.execute('SELECT * FROM "'+table.replace('"','""')+'" ORDER BY rowid'):
                digest.update(json.dumps(row,default=str,ensure_ascii=False).encode())
    return digest.hexdigest()


source=Path(local_settings.DATABASES['default']['NAME']).resolve(strict=True)
assert source==(root/'backend/db.sqlite3').resolve(strict=True)
ledger=Path(local_settings.ONBORA_DOSSIER_WITHDRAWAL_LEDGER)
assert ledger.exists() or not local_settings.ONBORA_DOSSIER_REQUIRE_LEDGER
before=(file_hash(source),logical_hash(source),file_hash(ledger) if ledger.exists() else None)
work=root/'backend/tmp'/('g10-audit-'+uuid.uuid4().hex); work.mkdir(exist_ok=False)
with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(work/'copy.sqlite3') as dst:
    src.backup(dst)
    assert dst.execute('PRAGMA integrity_check').fetchone()==('ok',)
if ledger.exists(): shutil.copyfile(ledger,work/'ledger.jsonl')
else: (work/'ledger.jsonl').write_text('',encoding='utf-8')
copy_before=logical_hash(work/'copy.sqlite3')
(work/'copy_settings.py').write_text("from onbora.test_settings import *\nDATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':"+
    repr(str(work/'copy.sqlite3'))+"}}\nONBORA_DOSSIER_WITHDRAWAL_LEDGER="+repr(str(work/'ledger.jsonl'))+
    "\nONBORA_DOSSIER_REQUIRE_LEDGER=True\n",encoding='utf-8')
code='''
import json,socket
socket.socket.connect=lambda *args: (_ for _ in ()).throw(OSError('External I/O disabled'))
socket.socket.connect_ex=socket.socket.connect
import django
django.setup()
from django.conf import settings
from django.db import connection
from django.contrib.auth import get_user_model
from django.test.utils import CaptureQueriesContext
from apps.ai_core.access import visible_enterprises
from apps.ai_core.forecasting.protocol import ForecastProtocol
from apps.ai_core.forecasting.dataset import build_dataset
from apps.ai_core.forecasting.evaluation import evaluate
from apps.ai_core.models import FieldReview,CommercialEvent
from apps.ai_core.services.core_operations import runtime_checks,operational_metrics
from pathlib import Path
connection.ensure_connection()
with connection.cursor() as cursor: cursor.execute('PRAGMA query_only=ON')
actor=get_user_model().objects.filter(role='ADMIN',is_active=True).first(); assert actor
protocol=ForecastProtocol.model_validate_json((Path(settings.BASE_DIR)/'resources/evals/conversion_protocol_g10_v1.json').read_text())
with CaptureQueriesContext(connection) as queries: dataset=build_dataset(actor,protocol)
assert build_dataset(actor,protocol)==dataset
report,bundle=evaluate(dataset,protocol,fit=False)
assert bundle is None and report['conversion_probability'] is None and not report['production_gate_passed']
report.update(scope='isolated_read_only_copy',accounts_in_scope=visible_enterprises(actor).count(),
    journal_events=CommercialEvent.objects.count(),field_reviews=FieldReview.objects.count(),
    database_queries=len(queries),replay_identical=True,training_performed=False,
    runtime=runtime_checks(),operations=operational_metrics(),
    external_network_calls=0,provider_calls=0,production_deployment=False)
print(json.dumps(report,ensure_ascii=False,allow_nan=False))
'''
env=dict(os.environ,DJANGO_SETTINGS_MODULE='copy_settings',PYTHONPATH=os.pathsep.join([str(work),str(root/'backend')]))
result=subprocess.run([sys.executable,'-c',code],cwd=root/'backend',env=env,capture_output=True,text=True,encoding='utf-8')
assert result.returncode==0,result.stderr
report=json.loads(result.stdout)
after=(file_hash(source),logical_hash(source),file_hash(ledger) if ledger.exists() else None)
report.update(source_file_unchanged=before[0]==after[0],source_logical_unchanged=before[1]==after[1],
    withdrawal_ledger_unchanged=before[2]==after[2],copy_unchanged=copy_before==logical_hash(work/'copy.sqlite3'))
assert report['source_logical_unchanged'] and report['withdrawal_ledger_unchanged'] and report['copy_unchanged']
with options.output.open('x',encoding='utf-8') as handle:
    handle.write(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(report,ensure_ascii=False))
