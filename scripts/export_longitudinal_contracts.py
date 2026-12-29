"""Export/check executable longitudinal collection contracts without a database."""
import argparse
import json
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
from apps.ai_core.forecasting.longitudinal_contracts import CollectionSpec,AnchorPayload,OutcomePayload
from apps.ai_core.forecasting.protocol import LongitudinalProtocol
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--check',action='store_true')
options=parser.parse_args()
for name,contract in (('forecast.collection.g10.v1',CollectionSpec),('forecast.anchor.g10.v1',AnchorPayload),
    ('forecast.outcome.g10.v1',OutcomePayload),('forecast.longitudinal.protocol.g10.v1',LongitudinalProtocol)):
    path=root/'backend/resources/contracts'/(name+'.schema.json')
    schema=contract.model_json_schema()
    if options.check:
        assert json.loads(path.read_text(encoding='utf-8'))==schema,name+' schema drift'
    else:
        path.write_text(json.dumps(schema,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print('Four longitudinal G10 contracts verified' if options.check else 'Four longitudinal G10 contracts exported')
