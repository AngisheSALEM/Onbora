"""Validate the frozen design boundaries and generated runtime dossier schema."""
import argparse
from copy import deepcopy
from datetime import datetime
import hashlib
import json
import re
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--freeze', action='store_true', help='Create a new manifest, never overwrite it.')
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
paths = ['backend/resources/contracts/core-ai-v2.draft.schema.json',
         'backend/resources/contracts/dossier.v2.1.schema.json',
         'backend/resources/contracts/research-v2.schema.json']
hashes = {path: hashlib.sha256(json.dumps(json.loads((root / path).read_text(encoding='utf-8')),
    sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest() for path in paths}
target = json.loads((root / paths[0]).read_text(encoding='utf-8'))
assert len(target['$defs']) == 15
for path in paths:
    Draft202012Validator.check_schema(json.loads((root / path).read_text(encoding='utf-8')))
checker = FormatChecker()
@checker.checks('date-time', raises=ValueError)
def date_time(value):
    if not isinstance(value, str):
        return True
    return bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})', value)
                and datetime.fromisoformat(value).tzinfo is not None)
validator = Draft202012Validator({'$ref': '#/$defs/DecisionRecord', '$defs': target['$defs']}, format_checker=checker)
example = json.loads((root / 'backend/resources/contracts/examples/core-ai-v2-decision.draft.json').read_text(encoding='utf-8'))
validator.validate(example)
mutations = [({'conversion_probability': 0.7}), ({'dossier_version': 0}), ({'enterprise_id': ''}),
             ({'unexpected': 'field'}), ({'as_of': 'invalid'}), ({'next_action': 'uncontrolled_action'}),
             ({'next_action': 'propose'}), ({'evidence_ids': ['same', 'same']})]
for change in mutations:
    invalid = deepcopy(example)
    invalid.update(change)
    assert not validator.is_valid(invalid), 'Contract failed to reject mutation: ' + ','.join(change)
manifest = {'freeze_version': 'g0.contracts.1', 'design_definitions': 15, 'files_sha256': hashes,
    'hash_normalization': 'sorted canonical JSON, UTF-8, compact separators; independent of line endings',
    'design_boundary': 'Existing draft1 identifier retained; accepted as target design, not a runtime switch.',
    'runtime_boundary': 'dossier.v2.1 plus unchanged Research 2.0; other contracts integrated in later planned stages.',
    'structural_checks': 12, 'independent_business_annotation': False}
path = root / 'docs/core-ai-v2/contracts.freeze.json'
if args.freeze:
    with path.open('x', encoding='utf-8') as stream:
        json.dump(manifest, stream, indent=2)
else:
    assert json.loads(path.read_text(encoding='utf-8')) == manifest, 'Frozen contract changed without a new review/version'
print('15 design definitions, runtime dossier and Research contract verified; 12 structural checks passed.')
