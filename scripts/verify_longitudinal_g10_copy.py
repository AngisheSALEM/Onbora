"""Apply/reverse/reapply G10 longitudinal tables only on a private coherent copy."""
import hashlib,json,os,shutil,sqlite3,subprocess,sys,uuid
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
from onbora import settings as local_settings
output=root/'docs/core-ai-v2/longitudinal-g10-copy.json'
assert not output.exists(),'Fresh evidence path required'


def file_hash(path):
    with path.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()


def logical_hash(path):
    result={}
    with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as conn:
        conn.execute('BEGIN')
        for table,ddl in conn.execute("SELECT name,sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").fetchall():
            value=hashlib.sha256(str(ddl).encode())
            for row in conn.execute('SELECT * FROM "'+table.replace('"','""')+'" ORDER BY rowid'):
                value.update(json.dumps(row,default=str,ensure_ascii=False).encode())
            result[table]=value.hexdigest()
    return result


source=Path(local_settings.DATABASES['default']['NAME']).resolve(strict=True)
assert source==(root/'backend/db.sqlite3').resolve(strict=True)
ledger=Path(local_settings.ONBORA_DOSSIER_WITHDRAWAL_LEDGER)
assert ledger.exists() or not local_settings.ONBORA_DOSSIER_REQUIRE_LEDGER
before=(file_hash(source),logical_hash(source),file_hash(ledger) if ledger.exists() else None)
work=root/'backend/tmp'/('g10-longitudinal-'+uuid.uuid4().hex); work.mkdir(exist_ok=False)
with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(work/'copy.sqlite3') as dst: src.backup(dst)
if ledger.exists(): shutil.copyfile(ledger,work/'ledger.jsonl')
else: (work/'ledger.jsonl').write_text('',encoding='utf-8')
(work/'copy_settings.py').write_text("from onbora.test_settings import *\nDATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':"+
    repr(str(work/'copy.sqlite3'))+"}}\nONBORA_DOSSIER_WITHDRAWAL_LEDGER="+repr(str(work/'ledger.jsonl'))+
    "\nONBORA_DOSSIER_REQUIRE_LEDGER=True\nONBORA_FORECAST_COLLECTION_ENABLED=False\n",encoding='utf-8')
code='''
import contextlib,hashlib,io,json,socket
socket.socket.connect=lambda *args: (_ for _ in ()).throw(OSError('External I/O disabled'))
socket.socket.connect_ex=socket.socket.connect
import django
django.setup()
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.core.management import call_command
from django.contrib.auth import get_user_model
from apps.ai_core.forecasting.persistence import ForecastCollectionPolicy,ForecastAnchor,ForecastOutcome
from apps.ai_core.services.core_operations import runtime_checks
from apps.ai_core.access import visible_enterprises
def business_hashes():
    result={}
    with connection.cursor() as cursor:
        for table in connection.introspection.table_names():
            if table in ('django_migrations','django_content_type','auth_permission') or table.startswith('ai_core_forecast'): continue
            cursor.execute('SELECT * FROM "'+table.replace('"','""')+'" ORDER BY rowid')
            result[table]=hashlib.sha256(json.dumps(cursor.fetchall(),default=str).encode()).hexdigest()
    return result
original=business_hashes()
name='0018_forecastcollectionpolicy_forecastanchor_and_more'
executor=MigrationExecutor(connection)
assert [(m.app_label,m.name) for m,b in executor.migration_plan(executor.loader.graph.leaf_nodes())]==[('ai_core',name)]
with contextlib.redirect_stdout(io.StringIO()):
    call_command('migrate','ai_core',name,interactive=False,verbosity=0)
    assert not any(m.objects.exists() for m in (ForecastCollectionPolicy,ForecastAnchor,ForecastOutcome))
    call_command('migrate','ai_core','0017',interactive=False,verbosity=0)
    assert ForecastAnchor._meta.db_table not in connection.introspection.table_names()
    call_command('migrate','ai_core',name,interactive=False,verbosity=0)
    call_command('check',verbosity=0)
    call_command('makemigrations',check=True,dry_run=True,verbosity=0)
assert business_hashes()==original
with connection.cursor() as cursor:
    cursor.execute('PRAGMA integrity_check'); assert cursor.fetchone()==('ok',)
    cursor.execute('PRAGMA foreign_key_check'); assert not cursor.fetchall()
actor=get_user_model().objects.filter(role='ADMIN',is_active=True).first(); assert actor
out=io.StringIO(); call_command('forecast_collection',user_id=actor.pk,stdout=out)
state=json.loads(out.getvalue())
assert not state['collection_switch'] and not state['approved_policies'] and not state['anchors'] and not state['outcomes']
print(json.dumps({'scope':'isolated_copy_only','migration':name,'applied_reversed_reapplied':True,
    'legacy_business_tables_preserved':True,'foreign_keys_valid':True,'schema_drift':False,
    'accounts':visible_enterprises(actor).count(),'collection':state,'runtime':runtime_checks(),
    'training_performed':False,'external_network_calls':0,'production_gate_passed':False}))
'''
env=dict(os.environ,DJANGO_SETTINGS_MODULE='copy_settings',PYTHONPATH=os.pathsep.join([str(work),str(root/'backend')]))
result=subprocess.run([sys.executable,'-c',code],cwd=root/'backend',env=env,capture_output=True,text=True,encoding='utf-8')
assert result.returncode==0,result.stderr
report=json.loads(result.stdout)
after=(file_hash(source),logical_hash(source),file_hash(ledger) if ledger.exists() else None)
assert before==after,'Active source changed during the copy exercise'
report.update(source_file_unchanged=True,source_logical_unchanged=True,withdrawal_ledger_unchanged=True)
with output.open('x',encoding='utf-8') as stream: json.dump(report,stream,indent=2,ensure_ascii=False)
print(json.dumps(report))
