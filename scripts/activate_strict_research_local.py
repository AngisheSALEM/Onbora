"""Back up the local SQLite database, migrate, then persist strict transport configuration."""
import json, os, re, sqlite3, subprocess, sys, uuid
from pathlib import Path
root=Path(__file__).resolve().parents[1]
work=root/'backend/tmp'/('strict-activation-'+uuid.uuid4().hex)
work.mkdir()
sys.path.insert(0,str(root/'backend'))
os.environ['DJANGO_SETTINGS_MODULE']='onbora.settings'
import django
django.setup()
from django.conf import settings
from django.db import connection
expected=(root/'backend/db.sqlite3').resolve()
assert settings.DATABASES['default']['ENGINE']=='django.db.backends.sqlite3'
assert Path(settings.DATABASES['default']['NAME']).resolve()==expected
connection.close()
with sqlite3.connect(expected.as_uri()+'?mode=ro',uri=True) as source, sqlite3.connect(work/'before.sqlite3') as backup:
    source.backup(backup)
    assert backup.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
result=subprocess.run([sys.executable,'manage.py','migrate','--noinput'],cwd=root/'backend',capture_output=True,text=True)
(work/'migration.private.log').write_text(result.stdout+result.stderr,encoding='utf-8')
assert result.returncode==0, 'Migration failed; inspect private log'
for file in (root/'.env',root/'backend/.env'):
    if file.exists():
        text=file.read_text(encoding='utf-8')
        (work/(file.parent.name+'-env.private')).write_text(text,encoding='utf-8')
        text=re.sub(r'^ONBORA_RESEARCH_ACQUISITION_ENABLED=.*$', 'ONBORA_RESEARCH_ACQUISITION_ENABLED=True', text, flags=re.M)
        if not re.search(r'^ONBORA_RESEARCH_ACQUISITION_ENABLED=',text,re.M):
            text+='\nONBORA_RESEARCH_ACQUISITION_ENABLED=True\n'
        file.write_text(text,encoding='utf-8')
report={'scope':'local_sqlite_and_configuration','backup_directory':work.relative_to(root).as_posix(),'migrations_applied':True,'strict_transport_configured':True,'production_verified':False}
(root/'docs/core-ai-v2/strict-activation-g4.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
