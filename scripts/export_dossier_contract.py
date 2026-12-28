"""Export the exact runtime payload schema; --check detects drift without writes."""
import argparse
import json
from pathlib import Path
import sys
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'backend'))
from apps.ai_core.dossier.contracts import SnapshotPayload

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--check', action='store_true')
args = parser.parse_args()
schema = SnapshotPayload.model_json_schema()
schema['$schema'] = 'https://json-schema.org/draft/2020-12/schema'
schema['$id'] = 'urn:onbora:dossier:v2.1'
path = root / 'backend/resources/contracts/dossier.v2.1.schema.json'
if args.check:
    assert json.loads(path.read_text(encoding='utf-8')) == schema, 'Runtime schema drift'
else:
    path.write_text(json.dumps(schema, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('dossier.v2.1 schema verified' if args.check else 'dossier.v2.1 schema exported')
