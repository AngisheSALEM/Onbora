"""Export/check the literal G7 change/event contracts used at validation."""
import argparse,json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
from apps.ai_core.contracts.field_review import QuotedChange,ReviewedEvent
parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--check',action='store_true')
args=parser.parse_args()
for name,model in [('field-change.g7.v1',QuotedChange),('field-event.g7.v1',ReviewedEvent)]:
    path=root/'docs/core-ai-v2'/f'{name}.schema.json'
    content=json.dumps(model.model_json_schema(),ensure_ascii=False,indent=2)+'\n'
    if args.check: assert path.read_text(encoding='utf-8')==content,'G7 contract drift'
    else: path.write_text(content,encoding='utf-8')
print('G7 executable change/event contracts verified')
