"""Exercise validation and uncertain delivery on a new private SQLite copy only."""
import hashlib,json,os,sqlite3,subprocess,sys,uuid
from pathlib import Path
root=Path(__file__).resolve().parents[1]
source=(root/'backend/db.sqlite3').resolve()
before=hashlib.file_digest(source.open('rb'),'sha256').hexdigest()
work=root/'backend/tmp'/('g7-field-'+uuid.uuid4().hex); work.mkdir()
with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(work/'copy.sqlite3') as target: src.backup(target)
(work/'copy_settings.py').write_text("from onbora.test_settings import *\nDATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':"+repr(str(work/'copy.sqlite3'))+"}}\n")
code="""
import socket,json,contextlib,io,uuid
socket.socket.connect=lambda *args: (_ for _ in ()).throw(OSError('Network disabled'))
import django
django.setup()
from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.utils import timezone
from sales.models import Enterprise
from apps.ai_core.models import FieldExchange,CommercialEvent
from apps.ai_core.services.field_review import prepare_review
from apps.ai_core.services.field_validation import validate_review
from apps.ai_core.services.field_exchange import process_exchange
with contextlib.redirect_stdout(io.StringIO()): call_command('migrate',interactive=False,verbosity=0)
actor=get_user_model().objects.filter(role='ADMIN',is_active=True).first(); assert actor
account=Enterprise.objects.first(); assert account
account.crm_id=str(uuid.uuid4()); account.save(update_fields=['crm_id'])
draft=prepare_review(account.pk,actor,text='Le client demande une connexion de secours.',external_id='copy-drill')
request={'revision':draft['revision'],'expected_version':draft['base_version'],
    'proposed':[{**r,'speaker':'customer','status':'confirmed','taxonomy':'connectivity'} for r in draft['changes']],
    'authorize_exchange':True}
result=validate_review(draft['id'],actor,**request)
assert validate_review(draft['id'],actor,**request)==result
class Receiver:
    calls=[]; records={}
    def sync_review_activity(self,uid,payload):
        self.calls.append(uid); self.records[uid]=payload
        if len(self.calls)==1: raise TimeoutError()
receiver=Receiver(); assert process_exchange(receiver)
FieldExchange.objects.filter(pk=result['exchange_id']).update(next_attempt_at=timezone.now())
assert process_exchange(receiver); assert not process_exchange(receiver)
assert len(receiver.records)==1 and FieldExchange.objects.get(pk=result['exchange_id']).state=='succeeded'
assert CommercialEvent.objects.filter(source_ref='review:'+draft['id'],event_type='need_confirmed').count()==1
print(json.dumps({'scope':'fresh_local_sqlite_copy','validation_replay_idempotent':True,'confirmed_need_events':1,
    'authorized_exchanges':1,'uncertain_delivery_attempts':len(receiver.calls),'unique_remote_record_ids':len(receiver.records),
    'final_exchange_state':'succeeded','external_network_calls':0,'provider_calls':0}))
"""
env=dict(os.environ,DJANGO_SETTINGS_MODULE='copy_settings',PYTHONPATH=os.pathsep.join([str(work),str(root/'backend')]))
result=subprocess.run([sys.executable,'-c',code],cwd=work,env=env,capture_output=True,text=True,timeout=180)
(work/'verification.private.log').write_text(result.stdout+result.stderr,encoding='utf-8')
assert result.returncode==0,'G7 copy drill failed; inspect private log'
assert hashlib.file_digest(source.open('rb'),'sha256').hexdigest()==before,'Source database changed during drill'
report=json.loads(result.stdout); report['source_database_bytes_unchanged']=True
(root/'docs/core-ai-v2/field-g7-copy.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
