"""Fresh local database installer. Existing cloud data is never reset or replaced."""
import json
import os
from pathlib import Path
import shutil
import sys
import re
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session as AdminSession
from werkzeug.security import generate_password_hash
from app.db import ROOT, RUNTIME, engine, prepare
from app.models import Base, User, Model, Ratebook
from app.pipeline import ingest, digest, dataset_snapshot, score, audit


def load_part3_sql(path=None):
    """Read only the seven installation sections from the unchanged Part III source."""
    path = path or ROOT / 'parts/part3/Physical_Model/physical_model.sql'
    source = Path(path).read_text(encoding='utf-8')
    markers = list(re.finditer(
        r'^-- (?:(?P<file>\d{2}_[A-Za-z0-9_]+\.sql)|SECTION [A-Z]:[^\n]*)[ \t]*$',
        source, re.MULTILINE))
    required = {'01_insurance_core.sql', '02_hybrid_extension.sql', '03_load_data.sql',
                '07_part3_physical.sql', '08_frozen_model_inputs.sql',
                '09_cloud_score.sql', '13_insurance_lookup_index.sql'}
    sections = {}
    for index, marker in enumerate(markers):
        name = marker.group('file')
        if name not in required:
            continue
        if name in sections:
            raise ValueError('Duplicate Part III SQL section: ' + name)
        end = markers[index + 1].start() if index + 1 < len(markers) else len(source)
        section = source[marker.end():end].strip()
        if not section:
            raise ValueError('Empty Part III SQL section: ' + name)
        sections[name] = section
    missing = required - sections.keys()
    if missing:
        raise ValueError('Missing Part III SQL sections: ' + ', '.join(sorted(missing)))
    return sections


def bootstrap():
    sql = load_part3_sql()
    admin = create_engine(os.environ.get('ADMIN_DATABASE_URL', 'postgresql+psycopg://postgres@127.0.0.1:55439/insurance_final'))
    with admin.connect().execution_options(isolation_level='AUTOCOMMIT') as c:
        raw=c.connection.driver_connection
        raw.execute("DO $$ BEGIN IF NOT EXISTS(SELECT FROM pg_roles WHERE rolname='anon') THEN CREATE ROLE anon NOLOGIN; END IF; IF NOT EXISTS(SELECT FROM pg_roles WHERE rolname='authenticated') THEN CREATE ROLE authenticated NOLOGIN; END IF; END $$; CREATE SCHEMA IF NOT EXISTS extensions;")
        if not c.scalar(text("SELECT to_regnamespace('insurance') IS NOT NULL")):
            raw.execute(sql['01_insurance_core.sql'])
        if not c.scalar(text("SELECT to_regclass('lake.data_source') IS NOT NULL")):
            raw.execute(sql['02_hybrid_extension.sql'])
        if not c.scalar(text("SELECT EXISTS(SELECT FROM insurance.company)")):
            raw.execute(sql['03_load_data.sql'])
        if not c.scalar(text("SELECT to_regnamespace('p3') IS NOT NULL")):
            for file in ['07_part3_physical.sql', '08_frozen_model_inputs.sql', '09_cloud_score.sql', '13_insurance_lookup_index.sql']:
                raw.execute(sql[file])
        raw.execute("CREATE SCHEMA IF NOT EXISTS p4; CREATE SEQUENCE IF NOT EXISTS p4.business_id_seq START 1000000;")
    # Reflect inherited schemas with admin access during installation, not application startup.
    Base.metadata.reflect(admin, schema='insurance')
    Base.metadata.create_all(admin, tables=[t for t in Base.metadata.sorted_tables if t.schema == 'p4'])
    with admin.begin() as c:
        c.connection.driver_connection.execute((ROOT / 'migrations/02_access_and_integrity.sql').read_text())
        # Complete synthetic product fixtures absent from the original frozen seed.
        c.exec_driver_sql("""
        INSERT INTO insurance.account_plan(account_plan_id,account_id,product_plan_id,eligibility_rule,valid_from)
          VALUES (100000,3,1,'Synthetic employer membership demonstration','2018-01-01') ON CONFLICT DO NOTHING;
        INSERT INTO insurance.product_rider(product_rider_id,product_plan_id,rider_code,description)
          VALUES (100000,1,'P4_DEMO_RIDER','Synthetic optional supplemental cover') ON CONFLICT DO NOTHING;
        INSERT INTO insurance.party(party_id,party_kind,display_name)
          VALUES (100001,'Trust','Demonstration Family Trust SYNTHETIC') ON CONFLICT DO NOTHING;
        """)
    prepare()
    with AdminSession(admin, expire_on_commit=False) as s, s.begin():
        if not s.query(User).count():
            for username, role, party in [('customer','customer',1),('analyst','analyst',None),('approver','approver',None),('underwriter','underwriter',None),('operator','operator',None)]:
                s.add(User(username=username, role=role, party_id=party, password_hash=generate_password_hash(os.environ.get('DEMO_PASSWORD','CourseDemo!2026'))))
            s.add(Ratebook(id='SYNTHETIC-2026-v1',product_plan_id=1,base_premium=100,rider_premium=25,currency='USD'))
        if not s.query(Model).count():
            docs=json.loads((ROOT/'part4_support/model/documents.json').read_text())
            for d in docs:
                pdf=d['document_id'].startswith('SVI')
                ingest(s, {'source_key':d['url']+('#'+d['document_id'] if pdf else ''),'url':d['url'],
                           'title':d['title'],'text':d['text'],'label':None if pdf else d['topic_label'],
                           'label_basis':'Part III frozen publisher URL-family weak label' if not pdf else 'methodology; excluded from supervised labels',
                           'source_kind':'part2_pdf_page' if pdf else 'cdc_article'})
            src=ROOT/'part4_support/model/deployment_pipeline.joblib'
            dst=RUNTIME/'models/cdc-topic-lr-v1.joblib';dst.parent.mkdir(exist_ok=True);shutil.copy2(src,dst)
            _,dh=dataset_snapshot(s)
            s.add(Model(id='cdc-topic-lr-v1',dataset_hash=dh,artifact_path=str(dst.relative_to(RUNTIME)),
                        artifact_hash=digest(dst.read_bytes()),active=True,status='active',
                        metrics=json.loads((ROOT/'part4_support/model/metrics.json').read_text())))
            s.flush();score(s)
            audit(s,'bootstrap','inherited_snapshot_loaded','part3',{'documents':53,'source':'frozen original Part III engineering archive'})
    print('Database ready. Five LOCAL demonstration accounts: customer, analyst, approver, underwriter, operator.')
    print('Password: value of DEMO_PASSWORD, or documented local-only fixture password CourseDemo!2026.')


if __name__=='__main__':
    bootstrap()
