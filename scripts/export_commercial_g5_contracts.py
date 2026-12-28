"""Export/check commercial.g5.v1 rules and persisted decision boundaries."""
import argparse,json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
from apps.ai_core.contracts.commercial_g5 import OfferRules,CommercialDecisionPayload
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--check',action='store_true')
args=parser.parse_args()
for label,model in (('offer-rules',OfferRules),('decision',CommercialDecisionPayload)):
    schema=model.model_json_schema()
    schema['$schema']='https://json-schema.org/draft/2020-12/schema'
    schema['$id']='urn:onbora:commercial:'+label+':g5.v1'
    path=root/'backend/resources/contracts'/('commercial-'+label+'.g5.v1.schema.json')
    if args.check:
        assert json.loads(path.read_text(encoding='utf-8'))==schema,'Commercial schema drift'
    else:
        path.write_text(json.dumps(schema,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Commercial G5 contracts verified' if args.check else 'Commercial G5 contracts exported')
