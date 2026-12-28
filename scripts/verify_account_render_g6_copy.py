"""No-network G6 consistency drill on a fresh private copy of the G2 restored DB."""
import json
import os
import sqlite3
import subprocess
import sys
import uuid
from pathlib import Path

root=Path(__file__).resolve().parents[1]
report=json.loads((root/'docs/core-ai-v2/recovery-g2-final.json').read_text())
source=(root/report['private_work_directory']/'onbora-restored.sqlite3').resolve()
assert source.is_relative_to((root/'backend/tmp').resolve())
work=root/'backend/tmp'/('g6-render-'+uuid.uuid4().hex)
work.mkdir()
with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as db,sqlite3.connect(work/'copy.sqlite3') as copy:
    db.backup(copy)
(work/'g6_settings.py').write_text("from onbora.test_settings import *\nDATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':"+repr(str(work/'copy.sqlite3'))+"}}\n")
code="""
import json,socket,contextlib,io,time
socket.socket.connect=lambda *args: (_ for _ in ()).throw(OSError('Network disabled'))
import django
django.setup()
from django.core.management import call_command
from django.contrib.auth import get_user_model
from apps.ai_core.dossier.models import DossierHead
from apps.ai_core.services.account_render import render_account
from apps.ai_core.models import QualificationDecision,AIRun
with contextlib.redirect_stdout(io.StringIO()): call_command('migrate',interactive=False,verbosity=0)
actor=get_user_model().objects.filter(role='ADMIN',is_active=True).first()
assert actor
ids=list(DossierHead.objects.filter(version__gt=0).order_by('enterprise_id').values_list('enterprise_id',flat=True))
started=time.perf_counter(); eligible=0; compared=0; degraded=0
for index,pk in enumerate(ids):
    result=render_account(pk,actor)
    eligible+=len(result['recommendations']); degraded+=result['status']=='degraded'
    assert all(set(c['evidence_ids']).issubset({e['id'] for e in result['evidence']}) for c in result['claims'])
    if index<20:
        for purpose in ('copilot','company_sheet','pdf','recommendations'):
            other=render_account(pk,actor,purpose=purpose)
            assert all(result[k]==other[k] for k in ('dossier_version','decision_id','claims','evidence','limitations','recommendations'))
        compared+=1
assert QualificationDecision.objects.count()==len(ids)
assert not AIRun.objects.exclude(model_name='deterministic').exists()
print(json.dumps({'scope':'fresh_copy_of_g2_restored_dataset','accounts':len(ids),'decisions':QualificationDecision.objects.count(),
    'five_surface_comparisons':compared,'eligible_recommendations':eligible,'degraded':degraded,
    'source_references_valid':True,'network_calls':0,'provider_calls':0,'duration_seconds':time.perf_counter()-started}))
"""
env=dict(os.environ,DJANGO_SETTINGS_MODULE='g6_settings',PYTHONPATH=os.pathsep.join([str(work),str(root/'backend')]))
result=subprocess.run([sys.executable,'-c',code],cwd=work,env=env,capture_output=True,text=True,timeout=300)
(work/'verification.private.log').write_text(result.stdout+result.stderr,encoding='utf-8')
assert result.returncode==0,'G6 copy drill failed; inspect private log'
(root/'docs/core-ai-v2/account-render-g6-copy.json').write_text(result.stdout.strip()+'\n',encoding='utf-8')
print(result.stdout)
