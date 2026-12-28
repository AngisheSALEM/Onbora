"""Read-only stratified admission audit; no collection or business accuracy claim."""
import argparse, hashlib, json, os, sqlite3, sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'backend'))
os.environ['DJANGO_SETTINGS_MODULE']='onbora.test_settings'
import django
django.setup()
from apps.ai_core.company_analysis.admission import assess
from apps.ai_core.company_analysis.adapter import supported_facts
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--analysis-root',type=Path,required=True)
parser.add_argument('--analysis-db',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
if args.output.exists(): raise FileExistsError('New output required')
sys.path.insert(0,str(args.analysis_root.resolve()))
from research.acquisition import export_acquisition
def dt(value):
    date=datetime.fromisoformat(value)
    return date.replace(tzinfo=timezone.utc) if date.tzinfo is None else date
source=args.analysis_db.resolve()
before=hashlib.sha256(source.read_bytes()).hexdigest()
buckets=defaultdict(list)
with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as db:
    db.execute('PRAGMA query_only=ON')
    for row in db.execute("SELECT id,result,request_payload,expires_at,content_expires_at,evidence_expires_at FROM research_researchjob WHERE state='completed' AND pipeline_version IN ('public-ai-v1','public-v1') ORDER BY created_at,id"):
        result=json.loads(row[1])
        buckets[result['identity']['status']].append((row,result))
    selected=[]
    while len(selected)<180 and any(buckets.values()):
        for key in sorted(buckets):
            if buckets[key] and len(selected)<180: selected.append(buckets[key].pop(0))
    counts=Counter(); reasons=Counter(); strata=Counter()
    class Documents(list):
        def order_by(self,*args): return self
    for row,result in selected:
        docs=Documents(SimpleNamespace(source_id=sid,url=url,title=title,mime_type=mime,collected_at=dt(collected),passages=json.loads(parts)) for sid,url,title,mime,collected,parts in db.execute('SELECT source_id,url,title,mime_type,collected_at,passages FROM research_sourcedocument WHERE job_id=?',(row[0],)))
        job=SimpleNamespace(pk=row[0],state='completed',result=result,request_payload=json.loads(row[2]),expires_at=dt(row[3]),content_expires_at=dt(row[4]) if row[4] else None,evidence_expires_at=dt(row[5]) if row[5] else None,documents=docs)
        packet=export_acquisition(job)
        review=assess(result,packet,remote_job_id=row[0])
        counts['legacy_filter_facts']+=len(supported_facts(result))
        counts['document_admitted_facts']+=len(review['accepted'])
        counts['extracted_facts']+=len(result['facts'])
        counts['retained_documents']+=len(packet['documents'])
        reasons.update(review['diagnostics']['reason_codes'])
        reasons.update(packet['reason_codes'])
        strata[result['identity']['status']]+=1
report={'scope':'read_only_local_stratified_sample','jobs':len(selected),'strata':dict(strata),'counts':dict(counts),'jobs_by_rejection_reason':dict(reasons),'source_unchanged':before==hashlib.sha256(source.read_bytes()).hexdigest(),'independent_accuracy_measured':False,'external_collection_calls':0}
with args.output.open('x',encoding='utf-8') as stream: json.dump(report,stream,indent=2)
print(json.dumps(report))
