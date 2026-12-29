"""Export/check the operator evidence contract; an example is never an approval."""
import argparse,json,sys,os
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
os.environ['DJANGO_SETTINGS_MODULE']='onbora.test_settings'
import django
django.setup()
from apps.ai_core.services.release_gates import ReleaseEvidence
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--check',action='store_true')
args=parser.parse_args()
path=root/'docs/core-ai-v2/release.g9.v1.schema.json'
content=json.dumps(ReleaseEvidence.model_json_schema(),ensure_ascii=False,indent=2)+'\n'
if args.check: assert path.read_text(encoding='utf-8')==content,'G9 evidence schema drift'
else: path.write_text(content,encoding='utf-8')
print('G9 evidence contract verified')
