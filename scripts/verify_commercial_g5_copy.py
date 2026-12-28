"""Evaluate commercial decisions on a fresh copy of the G2 restored dataset only."""
import json,os,sqlite3,subprocess,sys,uuid
from pathlib import Path
root=Path(__file__).resolve().parents[1]
report=json.loads((root/'docs/core-ai-v2/recovery-g2-final.json').read_text())
source=(root/report['private_work_directory']/'onbora-restored.sqlite3').resolve()
assert source.is_relative_to((root/'backend/tmp').resolve())
work=root/'backend/tmp'/('g5-decision-'+uuid.uuid4().hex)
work.mkdir()
with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as db,sqlite3.connect(work/'copy.sqlite3') as copy: db.backup(copy)
(work/'g5_settings.py').write_text("from onbora.test_settings import *\nDATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':"+repr(str(work/'copy.sqlite3'))+"}}\n")
code="""
import json,socket,contextlib,io,time
socket.socket.connect=lambda *args: (_ for _ in ()).throw(OSError('Network disabled'))
import django
django.setup()
from django.core.management import call_command
from django.contrib.auth import get_user_model
from apps.ai_core.models import RetrievalIndexRevision
from apps.ai_core.dossier.models import DossierHead
from apps.ai_core.services.commercial_decision import evaluate_account
from apps.ai_core.models import QualificationDecision
from django.db import connection
with contextlib.redirect_stdout(io.StringIO()): call_command('migrate',interactive=False,verbosity=0)
from django.db.migrations.executor import MigrationExecutor
executor=MigrationExecutor(connection)
parent=next(p.key for p in executor.loader.graph.node_map[('ai_core','0012_qualificationdecision_decisionapproval_and_more')].parents if p.key[0]=='ai_core')
executor.migrate([parent])
assert 'ai_core_qualificationdecision' not in connection.introspection.table_names()
with contextlib.redirect_stdout(io.StringIO()): call_command('migrate',interactive=False,verbosity=0)
actor=get_user_model().objects.filter(role='ADMIN',is_active=True).first()
assert actor
ids=list(DossierHead.objects.filter(version__gt=0).values_list('enterprise_id',flat=True))
stages={}; eligible=0
started=time.perf_counter()
for pk in ids:
    result=evaluate_account(pk,actor)
    stages[result['stage']]=stages.get(result['stage'],0)+1
    eligible+=sum(o['eligibility']=='eligible' for o in result['offers'])
count=QualificationDecision.objects.count()
for pk in ids: evaluate_account(pk,actor)
assert QualificationDecision.objects.count()==count
print(json.dumps({'scope':'fresh_copy_of_g2_restored_dataset','accounts':len(ids),'decisions':count,'stages':stages,'eligible_offers':eligible,'second_run_idempotent':True,'migration_backward_forward':True,'duration_seconds':time.perf_counter()-started,'network_calls':0}))
"""
env=dict(os.environ,DJANGO_SETTINGS_MODULE='g5_settings',PYTHONPATH=os.pathsep.join([str(work),str(root/'backend')]))
result=subprocess.run([sys.executable,'-c',code],cwd=work,env=env,capture_output=True,text=True,timeout=300)
(work/'verification.private.log').write_text(result.stdout+result.stderr,encoding='utf-8')
assert result.returncode==0,'Copy verification failed; inspect private log'
(root/'docs/core-ai-v2/commercial-g5-copy.json').write_text(result.stdout.strip()+'\n',encoding='utf-8')
print(result.stdout)
