from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sqlalchemy.schema import CreateTable,CreateIndex
from app.db import prepare,ROOT,engine
from app.models import Base
prepare()
parts=['-- Generated from the final SQLAlchemy ORM model. Requires inherited insurance schema.\nBEGIN;\nCREATE SCHEMA IF NOT EXISTS p4;\nCREATE SEQUENCE IF NOT EXISTS p4.business_id_seq START 1000000;']
for t in Base.metadata.sorted_tables:
    if t.schema!='p4':continue
    parts.append(str(CreateTable(t).compile(engine))+';')
    for index in sorted(t.indexes,key=lambda i:i.name):parts.append(str(CreateIndex(index).compile(engine))+';')
parts.append('COMMIT;')
(ROOT/'migrations/01_part4_schema.sql').write_text('\n\n'.join(parts))
print('Exported standalone PostgreSQL DDL for all Part IV ORM tables.')
