"""G0 local recovery exercise; all writes target new private copies.

Use a fresh JSON output path. Source databases and the original deletion ledger
are never written. No server or worker is started. Run with Onbora's Python env.
"""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import uuid

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--analysis-root', type=Path, required=True)
parser.add_argument('--analysis-db', type=Path, required=True)
parser.add_argument('--analysis-ledger', type=Path)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--analysis-timeout',type=int,default=60,help='Bounded timeout in seconds for the isolated Analysis exercise (30–300).')
parser.add_argument('--dossier-backfill', action='store_true', help='Exercise dossier backfill on the restored copy only.')
args = parser.parse_args()
if not 30<=args.analysis_timeout<=300: raise ValueError('Analysis timeout must be between 30 and 300 seconds')
root = Path(__file__).resolve().parents[1]
analysis = args.analysis_root.resolve(strict=True)
output = args.output.resolve()
if output.exists():
    raise FileExistsError('A new output path is required')
sources = {'onbora': (root / 'backend/db.sqlite3').resolve(strict=True),
           'analysis': args.analysis_db.resolve(strict=True)}
work = root / 'backend/tmp' / ('g0-recovery-' + uuid.uuid4().hex)
work.mkdir(exist_ok=False)

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def read_db(path):
    connection = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
    connection.execute('PRAGMA query_only=ON')
    return connection

def copy_db(source, target):
    with target.open('xb'):
        pass
    with closing(read_db(source)) as original, closing(sqlite3.connect(target)) as copied:
        original.backup(copied)
        assert copied.execute('PRAGMA integrity_check').fetchone() == ('ok',)
        assert not copied.execute('PRAGMA foreign_key_check').fetchall()

def inventory(path):
    with closing(read_db(path)) as connection:
        tables = [name for name, in connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        return {name: connection.execute('SELECT COUNT(*) FROM "' + name.replace('"', '""') + '"').fetchone()[0] for name in tables}

before = {name: digest(path) for name, path in sources.items()}
for name, source in sources.items():
    copy_db(source, work / (name + '-working.sqlite3'))

# This startup guard is inherited by the Analysis restore command's children.
(work / 'sitecustomize.py').write_text('''import ipaddress, socket
_connect = socket.socket.connect
_connect_ex = socket.socket.connect_ex
def _allowed(address):
    if isinstance(address, tuple):
        try:
            if ipaddress.ip_address(str(address[0])).is_loopback:
                return
        except ValueError:
            pass
    raise OSError('External connections disabled for G0 drill')
def _guard(sock, address):
    _allowed(address)
    return _connect(sock, address)
def _guard_ex(sock, address):
    _allowed(address)
    return _connect_ex(sock, address)
socket.socket.connect = _guard
socket.socket.connect_ex = _guard_ex
''', encoding='utf-8')

def run(code, checkout, python, settings_module, extra=None, timeout_seconds=60):
    env = {key: value for key, value in os.environ.items() if not key.startswith(('ONBORA_', 'GEMINI_', 'GOOGLE_', 'APIFY', 'DATABASE_', 'DB_'))}
    env.update(DJANGO_SETTINGS_MODULE=settings_module, ONBORA_RESEARCH_MODE='fixture',
               ONBORA_ENVIRONMENT='local', ONBORA_AI_PROVIDER='fake', GEMINI_API_KEY='',
               PYTHONPATH=os.pathsep.join((str(work), str(checkout))),
               PYTHONIOENCODING='utf-8', G0_WORK=str(work))
    env.update(extra or {})
    completed = subprocess.run([str(python), '-c', code], cwd=work, env=env,
                               capture_output=True, text=True, encoding='utf-8', timeout=timeout_seconds)
    if completed.returncode:
        (work / 'failure.private.log').write_text(completed.stdout + completed.stderr, encoding='utf-8')
        raise RuntimeError('Isolated drill failed; inspect private log in ' + str(work))
    return json.loads(completed.stdout)

copy_db(work / 'onbora-working.sqlite3', work / 'onbora-backup.sqlite3')
copy_db(work / 'onbora-backup.sqlite3', work / 'onbora-restored.sqlite3')
assert inventory(work / 'onbora-backup.sqlite3') == inventory(work / 'onbora-restored.sqlite3')
(work / 'g0_onbora_settings.py').write_text(
    "from onbora.test_settings import *\nDATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': "
    + repr(str(work / 'onbora-restored.sqlite3')) + "}}\n", encoding='utf-8')
onbora_result = run('''
import contextlib, io, json
import django
django.setup()
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
executor = MigrationExecutor(connection)
executor.loader.check_consistent_history(connection)
original_applied = set(executor.loader.applied_migrations)
original_targets = [node for node in original_applied if node in executor.loader.graph.node_map and not any(
    child.key[0] == node[0] and child.key in original_applied
    for child in executor.loader.graph.node_map[node].children)]
pending = [migration.name for migration, backwards in executor.migration_plan(executor.loader.graph.leaf_nodes())]
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    call_command('migrate', interactive=False, verbosity=0)
    call_command('check', verbosity=0)
    call_command('makemigrations', check=True, dry_run=True, verbosity=0)
    MigrationExecutor(connection).migrate(original_targets)
    rollback_applied = set(MigrationExecutor(connection).loader.applied_migrations)
    assert rollback_applied == original_applied
    call_command('migrate', interactive=False, verbosity=0)
print(json.dumps({'migration_history_consistent': True, 'pending_migrations_before': pending,
    'migrate_check_and_model_drift_check': 'passed', 'rollback_and_second_forward': 'passed'}))
''', root / 'backend', Path(sys.executable), 'g0_onbora_settings')
before_counts = inventory(work / 'onbora-backup.sqlite3')
after_counts = inventory(work / 'onbora-restored.sqlite3')
# Django metadata legitimately grows when new models are introduced.
metadata_tables = {'django_migrations', 'django_content_type', 'auth_permission'}
onbora_result['table_counts_preserved_after_restore_and_migrate'] = all(
    after_counts.get(table) == count for table, count in before_counts.items() if table not in metadata_tables)
onbora_result['new_tables'] = sorted(set(after_counts) - set(before_counts))
assert onbora_result['table_counts_preserved_after_restore_and_migrate']

if args.dossier_backfill:
    onbora_result['dossier_backfill'] = run('''
import contextlib, io, json, hashlib
import django
django.setup()
from django.contrib.auth import get_user_model
from django.db import connection
from apps.ai_core.access import visible_enterprises
from apps.ai_core.dossier.backfill import backfill_account
from apps.ai_core.dossier.service import get_dossier, compare_legacy_dossier
from apps.ai_core.dossier.models import DossierSnapshot, DossierRecord
from sales.models import Enterprise, SourceObservation, Evidence, EnterpriseInstalledOffer
def originals():
    result = {}
    with connection.cursor() as cursor:
        for model in (Enterprise, SourceObservation, Evidence, EnterpriseInstalledOffer):
            table = model._meta.db_table
            cursor.execute('SELECT * FROM ' + table + ' ORDER BY id')
            result[table] = hashlib.sha256(json.dumps(cursor.fetchall(), default=str).encode()).hexdigest()
    return result
before_originals = originals()
actor = get_user_model().objects.filter(is_active=True, role='ADMIN').first()
if not actor:
    actor = get_user_model().objects.filter(is_active=True, is_superuser=True).first()
assert actor, 'An existing active administrator is required in the copied database'
accounts = list(visible_enterprises(actor).order_by('pk'))
before = (DossierSnapshot.objects.count(), DossierRecord.objects.count())
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    for account in accounts:
        backfill_account(account, actor, dry_run=True)
    assert before == (DossierSnapshot.objects.count(), DossierRecord.objects.count())
    first = [backfill_account(account, actor, dry_run=False) for account in accounts]
    after_first = (DossierSnapshot.objects.count(), DossierRecord.objects.count())
    second = [backfill_account(account, actor, dry_run=False) for account in accounts]
    assert after_first == (DossierSnapshot.objects.count(), DossierRecord.objects.count())
    for account in accounts:
        get_dossier(account.pk, principal=actor)
        compare_legacy_dossier(account.pk, actor)
assert before_originals == originals()
print(json.dumps({'accounts': len(accounts), 'dry_run_no_writes': True, 'second_run_no_duplicates': True,
    'records': after_first[1], 'snapshots': after_first[0], 'legacy_tables_unchanged': True,
    'all_dossiers_readable_and_comparable': True, 'rejected_legacy_links': sum(r['rejected_links'] for r in first)}))
''', root / 'backend', Path(sys.executable), 'g0_onbora_settings', timeout_seconds=300)

ledger_source = args.analysis_ledger or analysis / 'private/deletions.jsonl'
ledger_before = digest(ledger_source) if ledger_source.exists() else None
ledger_target = work / 'deletions.jsonl'
if ledger_source.exists():
    shutil.copyfile(ledger_source, ledger_target)
else:
    assert inventory(work / 'analysis-working.sqlite3').get('research_deletionreceipt', 0) == 0
analysis_result = run('''
import contextlib, io, json, os
from pathlib import Path
import django
django.setup()
from django.conf import settings
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from research.models import ResearchJob
from research.operations import control_state
from research.recovery import backup_database, restore_database
from dotenv import dotenv_values
from django.test import Client
import re
from research.retention import delete_job, replay_deletions
work = Path(os.environ['G0_WORK'])
executor = MigrationExecutor(connection)
executor.loader.check_consistent_history(connection)
pending = [migration.name for migration, backwards in executor.migration_plan(executor.loader.graph.leaf_nodes())]
initial_count = ResearchJob.objects.count()
job_id = ResearchJob.objects.order_by('pk').values_list('pk', flat=True).first()
assert job_id is not None
backup_database(work / 'analysis-bundle')
# Deletion is on the working copy and its private ledger only.
delete_job(job_id)
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    report = restore_database(work / 'analysis-bundle', work / 'analysis-restored.sqlite3')
connection.close()
settings.DATABASES['default']['NAME'] = str(work / 'analysis-restored.sqlite3')
connection.settings_dict['NAME'] = str(work / 'analysis-restored.sqlite3')
assert not ResearchJob.objects.filter(pk=job_id).exists()
assert ResearchJob.objects.count() < initial_count
after = ResearchJob.objects.count()
replay_deletions(apply=True)
assert ResearchJob.objects.count() == after
control = control_state()
assert not control.admission_open and not control.collection_open
assert not Path(str(work / 'analysis-restored.sqlite3') + '.restore-pending').exists()
core_root = Path(os.environ['G0_CORE_ROOT'])
local_config = {**dotenv_values(core_root / '.env'), **dotenv_values(core_root / 'backend/.env')}
credential = local_config.get('ONBORA_RESEARCH_API_TOKEN', '')
match = re.fullmatch(r'onb_([0-9a-f]{24})[.]([A-Za-z0-9_-]{43})', credential)
own_job = ResearchJob.objects.filter(creator__key_id=match[1]).first() if match else None
authenticated_read = False
if own_job:
    api = Client(HTTP_HOST='localhost')
    response = api.get('/api/v2/research-jobs/' + own_job.pk, HTTP_AUTHORIZATION='Bearer ' + credential)
    assert response.status_code == 200, 'Local restored API did not accept the configured Core identity'
    assert api.get('/api/v2/research-jobs/' + own_job.pk).status_code == 401
    authenticated_read = True
print(json.dumps({'migration_history_consistent': True, 'pending_migrations_before': pending,
    'application_backup_restore': 'passed', 'deletion_after_backup_not_resurrected': True,
    'deletion_replay_idempotent': True, 'restored_admission_and_collection_closed': True,
    'restore_marker_cleared_after_checks': True, 'authenticated_api_read_on_restored_copy': authenticated_read,
    'duration_seconds': report['duration_seconds']}))
''', analysis, Path(sys.executable), 'config.settings',
    {'ONBORA_DB_PATH': str(work / 'analysis-working.sqlite3'), 'ONBORA_DELETION_LEDGER_PATH': str(ledger_target),
     'G0_CORE_ROOT': str(root)},timeout_seconds=args.analysis_timeout)

source_unchanged = {name: digest(path) == before[name] for name, path in sources.items()}
assert all(source_unchanged.values())
ledger_unchanged = (digest(ledger_source) if ledger_source.exists() else None) == ledger_before
assert ledger_unchanged
report = {'measured_at_utc': datetime.now(timezone.utc).isoformat(), 'scope': 'local_isolated_copies_only',
          'private_work_directory': work.relative_to(root).as_posix(), 'source_database_bytes_unchanged': source_unchanged,
          'source_deletion_ledger_unchanged': ledger_unchanged,
          'python_runtime': sys.version.split()[0],
          'network': 'non_loopback_connections_blocked', 'onbora': onbora_result, 'analysis': analysis_result,
          'analysis_timeout_seconds':args.analysis_timeout,
          'limitations': ['No production restore, server or worker launched.', 'The deletion exercise modifies only isolated copies.',
                         'Application concurrency and cloud recovery are not established by this exercise.']}
output.parent.mkdir(parents=True, exist_ok=True)
with output.open('x', encoding='utf-8') as stream:
    json.dump(report, stream, ensure_ascii=False, indent=2)
    stream.write('\n')
print(json.dumps(report, indent=2))
