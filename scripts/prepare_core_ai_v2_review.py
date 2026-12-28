"""Create a private stratified review pack from completed local Analysis jobs.

Annotations remain empty. A generated pack is not a benchmark result.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--analysis-db', type=Path, required=True)
parser.add_argument('--output-directory', type=Path, required=True)
parser.add_argument('--manifest', type=Path, required=True)
parser.add_argument('--size', type=int, default=180)
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
target = args.output_directory.resolve()
private = (root / 'backend/tmp').resolve()
if not target.is_relative_to(private) or target.exists() or args.manifest.exists() or not 150 <= args.size <= 300:
    raise ValueError('New private output directory, new manifest and size 150–300 required')
source = args.analysis_db.resolve(strict=True)
before = hashlib.sha256(source.read_bytes()).hexdigest()
buckets = defaultdict(list)
with sqlite3.connect(source.as_uri() + '?mode=ro', uri=True) as connection:
    connection.execute('PRAGMA query_only=ON')
    rows = connection.execute('''SELECT id,company_id,request_payload,result,created_at,pipeline_version
        FROM research_researchjob WHERE state='completed' AND pipeline_version IN ('public-ai-v1','public-v1')
        ORDER BY created_at,id''').fetchall()
for job_id, company_id, request_raw, result_raw, created, pipeline in rows:
    request, result = json.loads(request_raw), json.loads(result_raw or '{}')
    result = result.get('result', result)
    identity = result.get('identity', {}).get('status', 'missing')
    stratum = identity + (':facts' if result.get('facts') else ':no_facts')
    key = hashlib.sha256(('analysis-review:' + job_id).encode()).hexdigest()
    # Group by company, falling back to request identity; never split one company across sets.
    group = hashlib.sha256(str(company_id if company_id else request.get('company', request)).encode()).hexdigest()
    case = {'case_id': key, 'group_id': group, 'source_job_id': job_id, 'created_at': created,
            'pipeline': pipeline, 'stratum': stratum, 'request': request, 'result': result,
            'split': 'test' if int(group[:8], 16) % 5 == 0 else 'development',
            'annotation_a': None, 'annotation_b': None, 'adjudication': None,
            'annotation_status': 'pending_independent_review'}
    buckets[stratum].append(case)
selected = []
while len(selected) < args.size and any(buckets.values()):
    for stratum in sorted(buckets):
        if buckets[stratum] and len(selected) < args.size:
            selected.append(buckets[stratum].pop(0))
if len(selected) != args.size:
    raise ValueError('Not enough eligible jobs')
target.mkdir(parents=True, exist_ok=False)
with (target / 'cases.private.jsonl').open('x', encoding='utf-8') as stream:
    for case in selected:
        stream.write(json.dumps(case, ensure_ascii=False) + '\n')
(target / 'REVIEW.md').write_text('Deux relecteurs indépendants annotent identité, attribution, passage exact, '
    'statut de besoin et abstention sans voir la réponse de l’autre. Arbitrer les désaccords. '
    'Ne pas ajuster les règles sur le split test. Les versions de documents manquantes sont une limite à noter, '
    'jamais une permission de reconstruire un texte. Ne pas publier ce répertoire privé.\n', encoding='utf-8')
manifest = {'prepared_at_utc': datetime.now(timezone.utc).isoformat(), 'cases': len(selected),
    'population': len(rows), 'source': 'local_analysis_completed_public_pipelines',
    'strata': dict(Counter(case['stratum'] for case in selected)),
    'splits': dict(Counter(case['split'] for case in selected)),
    'private_directory': target.relative_to(root).as_posix(),
    'pack_hash': hashlib.sha256((target / 'cases.private.jsonl').read_bytes()).hexdigest(),
    'annotations_completed': 0, 'independent_review_completed': False,
    'source_database_unchanged': before == hashlib.sha256(source.read_bytes()).hexdigest()}
with args.manifest.open('x', encoding='utf-8') as stream:
    json.dump(manifest, stream, ensure_ascii=False, indent=2)
print(json.dumps(manifest))
