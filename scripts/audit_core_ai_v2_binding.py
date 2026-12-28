"""Read-only local credential binding check. Never print tokens or identity names."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
from dotenv import dotenv_values
from django.conf import settings
from django.contrib.auth.hashers import check_password

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--analysis-db', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
if args.output.exists():
    raise FileExistsError('A new output path is required')
root = Path(__file__).resolve().parents[1]
config = {**dotenv_values(root / '.env'), **dotenv_values(root / 'backend/.env'), **os.environ}
token = config.get('ONBORA_RESEARCH_API_TOKEN', '')
match = re.fullmatch(r'onb_([0-9a-f]{24})\.([A-Za-z0-9_-]{43})', token)
database = args.analysis_db.resolve(strict=True)
before = hashlib.sha256(database.read_bytes()).hexdigest()
settings.configure(USE_TZ=True)
with sqlite3.connect(database.as_uri() + '?mode=ro', uri=True) as connection:
    connection.execute('PRAGMA query_only=ON')
    row = connection.execute('''SELECT c.secret_hash,c.permissions,c.revoked_at,w.active,w.retention_id
        FROM research_clientidentity c JOIN research_workspace w ON w.id=c.workspace_id
        WHERE c.key_id=?''', (match[1] if match else '',)).fetchone()
valid = bool(row and match and check_password(match[2], row[0]))
permissions = json.loads(row[1]) if valid else []
report = {'measured_at_utc': datetime.now(timezone.utc).isoformat(), 'scope': 'local_configuration_and_registry_only',
    'configured_token_present': bool(token), 'credential_matches_registry': valid,
    'identity_active': bool(valid and row[2] is None and row[3]),
    'required_permissions_present': all(p in permissions for p in ('research:create', 'research:read', 'research:cancel')),
    'workspace_binding_fingerprint': hashlib.sha256(str(row[4]).encode()).hexdigest() if valid else None,
    'source_unchanged': before == hashlib.sha256(database.read_bytes()).hexdigest(),
    'runtime_process_or_production_verified': False}
args.output.parent.mkdir(parents=True, exist_ok=True)
with args.output.open('x', encoding='utf-8') as stream:
    json.dump(report, stream, indent=2)
print(json.dumps(report))
