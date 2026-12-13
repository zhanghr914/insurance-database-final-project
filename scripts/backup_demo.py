"""Back up this local synthetic demonstration and verify a restore to a new database."""
import base64,hashlib,json,subprocess,sys,os,re,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sqlalchemy import create_engine,text
from app.db import ROOT,RUNTIME

container='insurance-p4-local';db='insurance_final';restored=os.environ.get('P4_RESTORE_DB','insurance_final_restore')
assert restored.endswith('_restore') and restored!=db, 'Restore target must be a new disposable database ending in _restore.'
out=ROOT/'demo_snapshot';out.mkdir(exist_ok=True)
dump=subprocess.run(['docker','exec',container,'pg_dump','-U','postgres','-d',db,'-Fc','--exclude-schema=p4bench'],check=True,capture_output=True).stdout
subprocess.run(['docker','exec',container,'createdb','-U','postgres',restored],check=True)
subprocess.run(['docker','exec','-i',container,'pg_restore','--exit-on-error','-U','postgres','-d',restored],input=dump,check=True)
source=create_engine('postgresql+psycopg://postgres@127.0.0.1:55439/'+db)
target=create_engine('postgresql+psycopg://postgres@127.0.0.1:55439/'+restored)
checks=[]
for table in ['insurance.contract','insurance.product_guideline','p4.document_version','p4.model_version','p4.prediction','p4.policy_application','p4.guideline_release','p4.audit_event']:
    with source.connect() as s,target.connect() as t:
        a=s.scalar(text('SELECT count(*) FROM '+table));b=t.scalar(text('SELECT count(*) FROM '+table))
        assert a==b
        checks.append({'table':table,'source':a,'restored':b,'equal':True})
# Retain exactly referenced raw files and model artifacts, without session secrets/test orphans.
with source.connect() as s:
    paths=list(s.scalars(text('SELECT raw_path FROM p4.document_version UNION SELECT artifact_path FROM p4.model_version')))
manifest=[];artifacts={}
for rel in sorted(set(paths)):
    p=(RUNTIME/rel).resolve()
    assert p.is_relative_to(RUNTIME)
    data=p.read_bytes()
    entry={'path':rel,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
    if p.suffix=='.bin' and re.search(r'[\u3400-\u9fff]',data.decode('utf-8',errors='replace')):
        artifacts[rel]=base64.b64encode(data)
        entry['archive_encoding']='base64'
    else:artifacts[rel]=data
    manifest.append(entry)
result={'database_dump_sha256':hashlib.sha256(dump).hexdigest(),'restored_to':restored,'checks':checks,
        'artifacts':manifest,'scope':'Local synthetic-only database plus public text/model files. Session secrets are excluded.'}
with zipfile.ZipFile(out/'demo_backup.zip','w',zipfile.ZIP_DEFLATED,compresslevel=7) as archive:
    archive.writestr('database.dump',dump)
    for rel,data in artifacts.items():archive.writestr('runtime/'+rel,data)
record=ROOT/'evidence/verification.json'
existing=json.loads(record.read_text()) if record.exists() else {}
existing['backup_restore']=result
record.write_text(json.dumps(existing,indent=2))
print('Backup restored successfully; '+str(len(checks))+' table counts matched and '+str(len(manifest))+' referenced artifacts were retained.')
