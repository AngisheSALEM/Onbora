"""Audit the frozen private corpus and optionally prepare blank independent worksheets."""
import argparse
import json
from pathlib import Path
import sys

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
from apps.ai_core.review_readiness import inspect_pack,prepare_worksheets

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source',type=Path,default=root/'backend/tmp/core-ai-review-g0/cases.private.jsonl')
parser.add_argument('--manifest',type=Path,default=root/'docs/core-ai-v2/review-manifest.json')
parser.add_argument('--worksheets',type=Path)
parser.add_argument('--report',type=Path)
options=parser.parse_args()
source=options.source.resolve(strict=True)
assert any(source.is_relative_to(root/'backend'/folder) for folder in ('tmp','private'))
manifest=json.loads(options.manifest.read_text(encoding='utf-8'))
rows,report=inspect_pack(source,manifest)
before=report['pack_hash']
if options.worksheets:
    report.update(prepare_worksheets(rows,report,options.worksheets,root/'backend/private'))
    report['private_directory']=options.worksheets.resolve().relative_to(root).as_posix()
assert inspect_pack(source,manifest)[1]['pack_hash']==before
report['source_pack_unchanged']=True
if options.report:
    with options.report.open('x',encoding='utf-8') as handle: json.dump(report,handle,ensure_ascii=False,indent=2)
print(json.dumps(report,ensure_ascii=False))
