"""Exercise shadow, parallel materialization and non-destructive off on a fresh copy."""
import hashlib,json,os,shutil,sqlite3,subprocess,sys,uuid
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
from onbora import settings as local_settings
output=root/'docs/core-ai-v2/rollout-g9-copy.json'
assert not output.exists(),'Use a fresh report path'


def file_hash(path):
    with path.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()


def logical_state(path):
    result={}
    with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as reader:
        reader.execute('BEGIN')
        for table,ddl in reader.execute("SELECT name,sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").fetchall():
            digest=hashlib.sha256(str(ddl).encode())
            for row in reader.execute('SELECT * FROM "'+table.replace('"','""')+'" ORDER BY rowid'):
                digest.update(json.dumps(row,default=str,ensure_ascii=False).encode())
            result[table]=digest.hexdigest()
    return result


source=(root/'backend/db.sqlite3').resolve(strict=True)
ledger=Path(local_settings.ONBORA_DOSSIER_WITHDRAWAL_LEDGER)
before,ledger_before=file_hash(source),file_hash(ledger) if ledger.exists() else None
logical_before=logical_state(source)
assert ledger.exists() or not local_settings.ONBORA_DOSSIER_REQUIRE_LEDGER
work=root/'backend/tmp'/('g9-rollout-'+uuid.uuid4().hex); work.mkdir(exist_ok=False)
with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(work/'copy.sqlite3') as dst: src.backup(dst)
if ledger.exists(): shutil.copyfile(ledger,work/'ledger.jsonl')
else: (work/'ledger.jsonl').write_text('',encoding='utf-8')
def code_hash():
    return hashlib.sha256(b''.join(p.read_bytes() for p in sorted((root/'backend/apps/ai_core').rglob('*.py')))).hexdigest()
release=code_hash()
(work/'copy_settings.py').write_text("from onbora.test_settings import *\nDATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':"+
    repr(str(work/'copy.sqlite3'))+"}}\nONBORA_DOSSIER_WITHDRAWAL_LEDGER="+repr(str(work/'ledger.jsonl'))+
    "\nONBORA_DOSSIER_REQUIRE_LEDGER=True\nONBORA_CORE_ENVIRONMENT='local'\nONBORA_CORE_V2_ENABLED=True\nONBORA_CORE_RELEASE_ID="+repr(release)+"\n",encoding='utf-8')
code='''
import contextlib,io,json,socket,time,math,hashlib
socket.socket.connect=lambda *args: (_ for _ in ()).throw(OSError('External I/O disabled'))
socket.socket.connect_ex=socket.socket.connect
import django
django.setup()
from django.conf import settings
from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.db import connection
assert str(connection.settings_dict['NAME']).endswith('copy.sqlite3')
from django.test import override_settings
from rest_framework.test import APIClient
from rest_framework.exceptions import ValidationError
from apps.ai_core.access import visible_enterprises
from apps.ai_core.dossier.backfill import backfill_account
from apps.ai_core.dossier.service import get_dossier
from apps.ai_core.vector_search.canonical import build_index
from apps.ai_core.models import DossierSnapshot,RetrievalIndexRevision,ShadowComparison,CompanyResearchJob,CommercialEvent,FieldExchange,FieldReview
from sales.models import Enterprise,EnterpriseInstalledOffer
from kam.models import KamVisitReport,PreCallBriefing
from apps.ai_core.services.core_rollout import transition
from apps.ai_core.services.shadow_comparison import compare_shadow
from apps.ai_core.services.core_operations import operational_metrics
from apps.ai_core.company_analysis.worker import process_next_research
from apps.ai_core.services.field_exchange import process_exchange
from apps.ai_core.services.release_gates import evaluate_evidence
started=time.monotonic()
with contextlib.redirect_stdout(io.StringIO()): call_command('migrate',interactive=False,verbosity=0)
actor=get_user_model().objects.filter(role='ADMIN',is_active=True).first(); assert actor
accounts=list(visible_enterprises(actor).order_by('pk'))
tables=[model._meta.db_table for model in (Enterprise,EnterpriseInstalledOffer,KamVisitReport,PreCallBriefing,
    CompanyResearchJob,CommercialEvent,FieldExchange,FieldReview)]
def counts():
    with connection.cursor() as cursor:
        result={}
        for table in tables:
            cursor.execute('SELECT * FROM '+table+' ORDER BY rowid')
            result[table]=hashlib.sha256(json.dumps(cursor.fetchall(),default=str).encode()).hexdigest()
        return result
original=counts()
with contextlib.redirect_stdout(io.StringIO()):
    for account in accounts: backfill_account(account,actor,dry_run=False)
    for account in accounts: build_index(account.pk,actor)
    first=(DossierSnapshot.objects.count(),RetrievalIndexRevision.objects.count())
    for account in accounts: backfill_account(account,actor,dry_run=False)
    for account in accounts: build_index(account.pk,actor)
assert first==(DossierSnapshot.objects.count(),RetrievalIndexRevision.objects.count())
client=APIClient(); client.force_authenticate(actor)
read_times=[]; copilot_times=[]
sample=accounts[:30]
with override_settings(ALLOWED_HOSTS=['testserver']):
    for account in sample:
        t=time.monotonic(); get_dossier(account.pk,principal=actor); read_times.append((time.monotonic()-t)*1000)
        t=time.monotonic(); response=client.post(f'/api/ai/dossiers/{account.pk}/render/',{'purpose':'copilot'},format='json')
        assert response.status_code==200
        copilot_times.append((time.monotonic()-t)*1000)
row=transition(actor,mode='shadow',expected_generation=0,release_id=settings.ONBORA_CORE_RELEASE_ID)
shadow=compare_shadow(actor); n=ShadowComparison.objects.count()
assert compare_shadow(actor)==shadow and ShadowComparison.objects.count()==n
try:
    transition(actor,mode='pilot',expected_generation=1,release_id=settings.ONBORA_CORE_RELEASE_ID,cohort=[accounts[0].pk])
    raise AssertionError('Unproven pilot enabled')
except ValidationError: pass
transition(actor,mode='off',expected_generation=1)
with override_settings(ALLOWED_HOSTS=['testserver']):
    assert client.get('/api/kam/intelligence/portfolio/').status_code==503
assert not process_next_research() and not process_exchange()
assert counts()==original
def p95(values): return round(sorted(values)[math.ceil(.95*len(values))-1],3) if values else None
print(json.dumps({'scope':'isolated_copy_only','accounts':len(accounts),'parallel_dossier_and_index_replay_idempotent':True,
    'shadow':shadow,'shadow_replay_idempotent':True,'unproven_pilot_blocked':True,'off_blocks_reads_and_new_effects':True,
    'legacy_business_table_data_preserved':True,'dossier_read_samples':len(read_times),'dossier_read_p95_ms':p95(read_times),
    'deterministic_copilot_samples':len(copilot_times),'deterministic_copilot_http_p95_ms':p95(copilot_times),
    'real_provider_conversation_p95_ms':None,'monitoring':operational_metrics(),'production_gate_passed':False,
    'missing_evidence':['independent_annotations','actual_kam_pilot','production_load','remote_runtime_verification'],
    'external_network_calls':0,'provider_calls':0,'duration_seconds':round(time.monotonic()-started,3)}))
'''
env=dict(os.environ,DJANGO_SETTINGS_MODULE='copy_settings',PYTHONPATH=os.pathsep.join([str(work),str(root/'backend')]))
result=subprocess.run([sys.executable,'-c',code],cwd=work,env=env,capture_output=True,text=True,timeout=600)
(work/'verification.private.log').write_text(result.stdout+result.stderr,encoding='utf-8')
assert result.returncode==0,'Inspect the private G9 copy log'
assert (file_hash(ledger) if ledger.exists() else None)==ledger_before
assert code_hash()==release,'Code changed during the exercise; rerun against the final revision'
logical_after=logical_state(source)
changed_tables=sorted(table for table in set(logical_before)|set(logical_after) if logical_before.get(table)!=logical_after.get(table))
report=json.loads(result.stdout)
report.update(source_database_bytes_unchanged=file_hash(source)==before,source_application_tables_unchanged=not changed_tables,
    source_changed_tables=changed_tables,source_connection_mode='read_only',code_fingerprint=release,
    source_withdrawal_ledger_unchanged=True)
output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
