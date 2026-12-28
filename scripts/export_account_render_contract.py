"""Export/check the executable G6 envelope without application initialization."""
import argparse
import json
import sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
from apps.ai_core.contracts.account_render import AccountRender

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--check',action='store_true')
args=parser.parse_args()
path=root/'docs/core-ai-v2/account-render.g6.v1.schema.json'
content=json.dumps(AccountRender.model_json_schema(),ensure_ascii=False,indent=2)+'\n'
if args.check:
    assert path.read_text(encoding='utf-8')==content,'Render contract drift'
else:
    path.write_text(content,encoding='utf-8')
print('G6 executable render contract verified')
