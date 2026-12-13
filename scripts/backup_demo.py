"""Back up this local synthetic demonstration and verify a restore to a new database."""
import hashlib,json,subprocess,sys,shutil,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sqlalchemy import create_engine,text
from app.db import ROOT,RUNTIME

container='insurance-p4-local';db='insurance_final';restored=os.environ.get('P4_RESTORE_DB','insurance_final_restore')
assert restored.endswith('_restore') and restored!=db, 'Restore target must be a new disposable database ending in _restore.'
out=ROOT/'demo_snapshot';out.mkdir(exist_ok=True)
dump=subprocess.run(['docker','exec',container,'pg_dump','-U','postgres','-d',db,'-Fc','--exclude-schema=p4bench'],check=True,capture_output=True).stdout
(out/'database.dump').write_bytes(dump)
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
manifest=[]
for rel in sorted(set(paths)):
    p=(RUNTIME/rel).resolve()
    assert p.is_relative_to(RUNTIME)
    dest=out/'runtime'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
    manifest.append({'path':rel,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size})
result={'database_dump_sha256':hashlib.sha256(dump).hexdigest(),'restored_to':restored,'checks':checks,
        'artifacts':manifest,'scope':'Local synthetic-only database plus public text/model files. Session secrets are excluded.'}
(ROOT/'evidence/backup_restore.json').write_text(json.dumps(result,indent=2))
print('Backup restored successfully; '+str(len(checks))+' table counts matched and '+str(len(manifest))+' referenced artifacts were retained.')
