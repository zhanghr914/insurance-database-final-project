"""Measure actual ORM query counts and a separate synthetic PostgreSQL workload."""
import json,os,statistics,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sqlalchemy import create_engine,event,select,text,func
from app import create_app
from app.db import ROOT,engine,Session
from app.models import *

app=create_app({'TESTING':True});client=app.test_client();client.get('/login')
with client.session_transaction() as b:csrf=b['csrf']
client.post('/login',data={'csrf':csrf,'username':'analyst','password':os.environ.get('DEMO_PASSWORD','CourseDemo!2026')})
queries=[]
def capture(conn,cursor,statement,parameters,context,executemany):queries.append(statement)
event.listen(engine,'before_cursor_execute',capture)
response=client.get('/research?status=pending')
event.remove(engine,'before_cursor_execute',capture)
assert response.status_code==200
assert len(queries)==2,queries  # One authenticated-user lookup and one batch JOIN, independent of rows.
admin=create_engine(os.environ.get('ADMIN_DATABASE_URL','postgresql+psycopg://postgres@127.0.0.1:55439/insurance_final'))
with admin.begin() as c:
    c.execute(text('CREATE SCHEMA IF NOT EXISTS p4bench'))
    c.execute(text('DROP TABLE IF EXISTS p4bench.research_queue'))
    c.execute(text("CREATE TABLE p4bench.research_queue(id bigint PRIMARY KEY,status text NOT NULL,document_id bigint NOT NULL)"))
    c.execute(text("INSERT INTO p4bench.research_queue SELECT i,CASE WHEN i%100=0 THEN 'submitted' ELSE 'published' END,i FROM generate_series(1,100000) i"))
    c.execute(text('ANALYZE p4bench.research_queue'))
    sql="SELECT id,document_id FROM p4bench.research_queue WHERE status='submitted' ORDER BY id DESC LIMIT 20"
    baseline_rows=c.execute(text(sql)).all()
    def plans():return [c.execute(text('EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) '+sql)).scalar()[0] for _ in range(7)]
    baseline=plans()
    c.execute(text('CREATE INDEX p4bench_queue_status_id ON p4bench.research_queue(status,id DESC) INCLUDE(document_id)'))
    c.execute(text('ANALYZE p4bench.research_queue'))
    optimized_rows=c.execute(text(sql)).all();optimized=plans()
    assert baseline_rows==optimized_rows
    index_bytes=c.scalar(text("SELECT pg_relation_size('p4bench.p4bench_queue_status_id')"))
    benchmark={'rows':100000,'repetitions':7,'identical_results':True,'baseline_median_ms':statistics.median(p['Execution Time'] for p in baseline),
               'optimized_median_ms':statistics.median(p['Execution Time'] for p in optimized),'index_bytes':index_bytes,
               'query':sql,'baseline_plans':baseline,'optimized_plans':optimized,
               'scope':'Local PostgreSQL synthetic queue; not customer data, not cloud latency and not an ML dataset.'}
    version=c.scalar(text('SELECT version()'))
    inventory={schema:c.scalar(text('SELECT count(*) FROM pg_tables WHERE schemaname=:schema'),{'schema':schema}) for schema in ['insurance','lake','p3','p4']}
    c.connection.driver_connection.execute((ROOT/'migrations/02_access_and_integrity.sql').read_text())
with Session() as s:
    counts={cls.__tablename__:s.scalar(select(func.count()).select_from(cls)) for cls in [Document,Model,Prediction,Research,Release,Quote,Application,Job,Audit]}
    contracts=list(s.scalars(select(Application.contract_id).where(Application.contract_id.is_not(None))))
    models=[{'id':m.id,'active':m.active,'status':m.status,'artifact_hash':m.artifact_hash,'metrics':m.metrics} for m in s.scalars(select(Model))]
    rls=s.execute(text("SELECT schemaname, count(*) AS tables, bool_and(rowsecurity) AS all_rls FROM pg_tables WHERE schemaname IN ('insurance','lake','p3','p4') GROUP BY schemaname")).mappings().all()
result={'database_version':version,'inventory':inventory,'counts':counts,'issued_contract_ids':contracts,
        'application_database_role':'p4_app (non-superuser; no BYPASSRLS)',
        'research_http_select_count':len(queries),'research_http_queries':queries,'model_versions':models,'rls':[dict(r) for r in rls],
        'benchmark':benchmark}
record=ROOT/'evidence/verification.json'
existing=json.loads(record.read_text()) if record.exists() else {}
existing.update(result)
record.write_text(json.dumps(existing,indent=2,default=str))
print(json.dumps({'inventory':inventory,'counts':counts,'queries_per_research_page':len(queries),'baseline_ms':benchmark['baseline_median_ms'],'optimized_ms':benchmark['optimized_median_ms']},indent=2))
