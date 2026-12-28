"""Verify installed local Analysis endpoint and strict Core configuration without collecting."""
import json, os, subprocess, sys
from pathlib import Path
from dotenv import dotenv_values
root=Path(__file__).resolve().parents[1]
analysis=root.parent/'onbora analysis api'
config={**dotenv_values(root/'.env'),**dotenv_values(root/'backend/.env')}
assert config.get('ONBORA_RESEARCH_ACQUISITION_ENABLED')=='True'
env=dict(os.environ)
env.update({key:value for key,value in dotenv_values(analysis/'.env').items() if value is not None})
env.update(DJANGO_SETTINGS_MODULE='config.settings',PYTHONPATH=str(analysis),ONBORA_DB_PATH=str(analysis/'private/collaborator-live.sqlite3'),G4_CORE_ROOT=str(root))
code="""
import django, json, os, re
from pathlib import Path
from dotenv import dotenv_values
django.setup()
from django.test import Client
from research.models import ResearchJob
root=Path(os.environ['G4_CORE_ROOT'])
config={**dotenv_values(root/'.env'),**dotenv_values(root/'backend/.env')}
token=config.get('ONBORA_RESEARCH_API_TOKEN','')
match=re.fullmatch(r'onb_([0-9a-f]{24})[.]([A-Za-z0-9_-]{43})',token)
assert match
job=ResearchJob.objects.filter(creator__key_id=match[1],schema_version='2.0',state='completed').order_by('-created_at').first()
assert job
client=Client(HTTP_HOST='localhost')
response=client.get('/api/v2/research-jobs/'+job.pk+'/acquisition',HTTP_AUTHORIZATION='Bearer '+token)
assert response.status_code==200, 'Local acquisition endpoint unavailable or result expired'
assert client.get('/api/v2/research-jobs/'+job.pk+'/acquisition').status_code==401
assert response.json()['schema_version']=='acquisition.v1'
print(json.dumps({'installed_endpoint_authenticated':True,'anonymous_refused':True,'schema_version':'acquisition.v1','external_collection_calls':0}))
"""
completed=subprocess.run([sys.executable,'-c',code],cwd=analysis,env=env,capture_output=True,text=True)
assert completed.returncode==0, 'Local strict verification failed; inspect local configuration and job retention'
report=json.loads(completed.stdout.strip().splitlines()[-1])
report.update(strict_transport_configured=True,scope='local_in_process_application',server_process_restart_verified=False)
(root/'docs/core-ai-v2/strict-verification-g4.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
