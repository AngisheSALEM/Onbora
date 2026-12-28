"""Reconcile canonical G8 projections on an isolated copy, with network disabled."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import uuid

root = Path(__file__).resolve().parents[1]
output=root/'docs/core-ai-v2/intelligence-g8-copy.json'
assert not output.exists(),'Use a fresh report path'
sys.path.insert(0, str(root/'backend'))
from onbora import settings as local_settings


def file_hash(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


source = (root/'backend/db.sqlite3').resolve(strict=True)
ledger = Path(local_settings.ONBORA_DOSSIER_WITHDRAWAL_LEDGER)
before, ledger_before = file_hash(source), file_hash(ledger) if ledger.exists() else None
assert ledger.exists() or not local_settings.ONBORA_DOSSIER_REQUIRE_LEDGER
work = root/'backend/tmp'/('g8-intelligence-'+uuid.uuid4().hex)
work.mkdir(exist_ok=False)
with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as src, sqlite3.connect(work/'copy.sqlite3') as target:
    src.backup(target)
if ledger.exists():
    shutil.copyfile(ledger, work/'ledger.jsonl')
else:
    (work/'ledger.jsonl').write_text('',encoding='utf-8')
(work/'copy_settings.py').write_text("from onbora.test_settings import *\nDATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':"+
    repr(str(work/'copy.sqlite3'))+"}}\nONBORA_DOSSIER_WITHDRAWAL_LEDGER="+repr(str(work/'ledger.jsonl'))+
    "\nONBORA_DOSSIER_REQUIRE_LEDGER=True\n",encoding='utf-8')
code = '''
import socket, contextlib, io, json, time
socket.socket.connect=lambda *args: (_ for _ in ()).throw(OSError('Network disabled'))
socket.socket.connect_ex=socket.socket.connect
import django
django.setup()
from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.db import connection, reset_queries
from django.test.utils import CaptureQueriesContext
from apps.ai_core.access import visible_enterprises
from apps.ai_core.dossier.backfill import backfill_account
from apps.ai_core.models import AccountWatch, RadarProjection, CompanyResearchJob
from apps.ai_core.services.intelligence_sources import read_accounts
from apps.ai_core.services.canonical_radar import evaluate, radar_for
from apps.ai_core.services.canonical_comparison import compare
from apps.ai_core.services.canonical_sector import overview
from apps.ai_core.services.account_watch import synchronize, metrics
started=time.monotonic()
with contextlib.redirect_stdout(io.StringIO()): call_command('migrate',interactive=False,verbosity=0)
actor=get_user_model().objects.filter(role='ADMIN',is_active=True).first()
assert actor
accounts=list(visible_enterprises(actor).order_by('pk'))
with contextlib.redirect_stdout(io.StringIO()):
    for account in accounts: backfill_account(account,actor,dry_run=False)
reset_queries()
with CaptureQueriesContext(connection) as captured:
    sources=read_accounts(actor)
radars=[evaluate(item) for item in sources.values()]
job_count=CompanyResearchJob.objects.count()
synchronize(actor); first=AccountWatch.objects.count(); synchronize(actor)
assert AccountWatch.objects.count()==first
assert CompanyResearchJob.objects.count()==job_count
if accounts:
    one=radar_for(actor,accounts[0].pk,True)
    before=RadarProjection.objects.count()
    two=radar_for(actor,accounts[0].pk,True)
    assert one['fingerprint']==two['fingerprint'] and RadarProjection.objects.count()==before
    comparison=compare(actor,accounts[0].pk)
else: comparison={}
sector=overview(actor,include_trace=True)
assert len(sector['reconciliation']['event_ids'])==len(set(sector['reconciliation']['event_ids']))
assert all(r['health_score'] is None and r['churn_risk_score'] is None for r in radars)
print(json.dumps({'scope':'isolated_sqlite_copy_with_withdrawal_ledger','accounts':len(accounts),
    'dossiers_readable':sum(bool(i['dossier']) for i in sources.values()), 'batch_read_queries':len(captured),
    'radar_results':len(radars),'unknown_radar':sum(r['risk_level']=='UNKNOWN' for r in radars),
    'measured_inactivity_accounts':sum(r['days_without_action'] is not None for r in radars),
    'radar_replay_idempotent':True,'watch_coverage':metrics(actor),'watch_replay_idempotent':True,
    'no_job_enqueued':True,'comparison_status':comparison.get('data_status'),
    'canonical_sector_status':sector['data_status'],'source_event_references':len(sector['reconciliation']['event_ids']),
    'external_network_calls':0,'provider_calls':0,'duration_seconds':round(time.monotonic()-started,3)}))
'''
env = dict(os.environ,DJANGO_SETTINGS_MODULE='copy_settings',PYTHONPATH=os.pathsep.join([str(work),str(root/'backend')]))
result = subprocess.run([sys.executable,'-c',code],cwd=work,env=env,capture_output=True,text=True,timeout=300)
(work/'verification.private.log').write_text(result.stdout+result.stderr,encoding='utf-8')
assert result.returncode==0,'Inspect the private G8 copy log'
assert file_hash(source)==before,'Source database changed during exercise'
assert (file_hash(ledger) if ledger.exists() else None)==ledger_before,'Source ledger changed during exercise'
report=json.loads(result.stdout)
report.update(source_database_bytes_unchanged=True,source_withdrawal_ledger_unchanged=True)
output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
