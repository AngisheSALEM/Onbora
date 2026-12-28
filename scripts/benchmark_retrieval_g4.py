"""Technical FR/EN retrieval fixture, not the independent business benchmark."""
import json, math, os, sys, time, importlib.util
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
os.environ['DJANGO_SETTINGS_MODULE']='onbora.test_settings'
import django
django.setup()
from apps.ai_core.vector_search.bm25 import rank
from apps.ai_core.vector_search.service import VectorSearchService, cosine_similarity
rows=[{'id':str(i),'text':text} for i,text in enumerate(['fibre reseau secours connectivity backup','cloud sauvegarde backup recovery','securite parefeu firewall security','telephonie collaboration voice phone','paiement mobile payment wallet','aucun contrat actif no active contract'])]
queries=[('fibre secours','0','fr'),('connectivity','0','en'),('cloud sauvegarde','1','fr'),('cloud recovery','1','en'),('parefeu','2','fr'),('firewall security','2','en'),('telephonie','3','fr'),('voice phone','3','en'),('paiement mobile','4','fr'),('mobile payment','4','en'),('contrat actif','5','fr'),('active contract','5','en')]
legacy=object.__new__(VectorSearchService)
report={'case_type':'authored_technical_fixture','queries':len(queries),'independent_annotation':False,'models':{},'dense_benchmark_available':False,'sentence_transformers_installed':importlib.util.find_spec('sentence_transformers') is not None}
for name in ('bm25','lexical_hash_768d'):
    bylang={}
    for query,target,language in queries:
        started=time.perf_counter()
        if name=='bm25': found=rank(query,rows)
        else:
            vector=legacy._fallback_hash_vector(query)
            found=sorted([dict(row,score=cosine_similarity(vector,legacy._fallback_hash_vector(row['text']))) for row in rows],key=lambda row:(-row['score'],row['id']))
        ids=[row['id'] for row in found[:3]]
        position=ids.index(target)+1 if target in ids else None
        bylang.setdefault(language,[]).append({'recall_at_3':float(position is not None),'mrr_at_3':1/position if position else 0,'ndcg_at_3':1/math.log2(position+1) if position else 0,'latency_ms':(time.perf_counter()-started)*1000})
    report['models'][name]={language:{key:sum(row[key] for row in values)/len(values) for key in values[0]} for language,values in bylang.items()}
(root/'docs/core-ai-v2/retrieval-g4-benchmark.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
