"""Restore the packaged public/synthetic snapshot to a NEW local database and runtime."""
from pathlib import Path
import argparse,hashlib,json,re,shutil,subprocess
ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser();p.add_argument('database');p.add_argument('--runtime-dir',default='runtime_restored');args=p.parse_args()
    if not re.fullmatch(r'[a-z][a-z0-9_]{0,48}_restore',args.database):raise SystemExit('Use a new disposable database name ending in _restore.')
    runtime=Path(args.runtime_dir).resolve()
    if runtime.exists() and any(runtime.iterdir()):raise SystemExit('Restored runtime destination must be new or empty.')
    backup=json.loads((ROOT/'evidence/backup_restore.json').read_text());dump=(ROOT/'demo_snapshot/database.dump').read_bytes()
    if hashlib.sha256(dump).hexdigest()!=backup['database_dump_sha256']:raise SystemExit('Database dump hash does not match evidence.')
    for a in backup['artifacts']:
        src=ROOT/'demo_snapshot/runtime'/a['path']
        if hashlib.sha256(src.read_bytes()).hexdigest()!=a['sha256']:raise SystemExit('Artifact hash mismatch: '+a['path'])
    docker=['docker','exec','insurance-p4-local']
    sql="DO $$ BEGIN IF NOT EXISTS(SELECT FROM pg_roles WHERE rolname='p4_app') THEN CREATE ROLE p4_app LOGIN; END IF; IF NOT EXISTS(SELECT FROM pg_roles WHERE rolname='anon') THEN CREATE ROLE anon NOLOGIN; END IF; IF NOT EXISTS(SELECT FROM pg_roles WHERE rolname='authenticated') THEN CREATE ROLE authenticated NOLOGIN; END IF; END $$;"
    subprocess.run(docker+['psql','-v','ON_ERROR_STOP=1','-U','postgres','-d','postgres','-c',sql],check=True,stdout=subprocess.DEVNULL)
    # createdb refuses an existing name. No drop/clean or overwrite is performed.
    subprocess.run(docker+['createdb','-U','postgres',args.database],check=True)
    subprocess.run(['docker','exec','-i','insurance-p4-local','pg_restore','--exit-on-error','-U','postgres','-d',args.database],input=dump,check=True)
    shutil.copytree(ROOT/'demo_snapshot/runtime',runtime,dirs_exist_ok=True)
    print('Restored '+args.database+' and verified '+str(len(backup['artifacts']))+' referenced artifacts.')
    print('Launch with DATABASE_URL=postgresql+psycopg://p4_app@127.0.0.1:55439/'+args.database+' RUNTIME_DIR='+str(runtime)+' python scripts/serve.py')


if __name__=='__main__':main()
