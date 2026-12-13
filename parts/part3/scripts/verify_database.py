from pathlib import Path
import psycopg,json,statistics,time,csv,hashlib,os
R=Path(__file__).resolve().parents[1]
conn=psycopg.connect(os.environ.get('P3_DATABASE_URL','postgresql://postgres@127.0.0.1:55438/postgres'),autocommit=True)
cur=conn.cursor()
cur.execute('SELECT version()');version=cur.fetchone()[0];print(version)
cur.execute("SELECT count(*) FROM pg_namespace WHERE nspname='insurance'")
if cur.fetchone()[0]==0:
 for role in ['anon','authenticated']:
  cur.execute(f"DO $$BEGIN CREATE ROLE {role}; EXCEPTION WHEN duplicate_object THEN NULL; END$$;")
 cur.execute('CREATE SCHEMA IF NOT EXISTS extensions')
 for f in ['01_insurance_core.sql','02_hybrid_extension.sql','03_load_data.sql']:
  cur.execute((R/'inherited/sql'/f).read_text());print('applied',f)
cur.execute((R/'inherited/sql/04_validation.sql').read_text())
oldtests=[]
while True:
 if cur.description:
  columns=[x.name for x in cur.description]; rows=cur.fetchall()
  if columns==['test_name','passed','details']:oldtests=[dict(zip(columns,row)) for row in rows]
 if not cur.nextset():break
(R/'evidence/inherited_validation_local.json').write_text(json.dumps(oldtests,indent=2,default=str))
for f in ['07_part3_physical.sql','08_frozen_model_inputs.sql','09_cloud_score.sql','13_insurance_lookup_index.sql']:
 cur.execute((R/'physical'/f).read_text());print('applied',f)
expected={d['document_id']:d for d in json.loads((R/'ml/document_scores.json').read_text())}
cur.execute('SELECT document_id,predicted_label,uncalibrated_probability,review_required FROM p3.document_prediction ORDER BY document_id')
actual=cur.fetchall();maxerr=max(abs(float(p)-expected[d]['probability']) for d,l,p,r in actual)
checks=[]
def check(name,ok,detail):
 checks.append({'test':name,'passed':bool(ok),'detail':detail});assert ok,(name,detail)
check('python_sql_classification_parity',all(l==expected[d]['predicted_label'] and r==expected[d]['review_required'] for d,l,p,r in actual),f'{len(actual)} documents, maximum probability error {maxerr:.3g}')
check('python_sql_probability_tolerance',maxerr<1e-12,maxerr)
check('all_inputs_scored',len(actual)==len(expected),len(actual))
check('part2_pdf_always_reviewed',all(r for d,l,p,r in actual if d.startswith('SVI')),sum(d.startswith('SVI') for d,l,p,r in actual))
cur.execute("SELECT count(*),bool_and(rowsecurity) FROM pg_tables WHERE schemaname='p3'");n,rls=cur.fetchone();check('p3_rls_enabled',rls,f'{n} tables')
cur.execute("SELECT has_schema_privilege('anon','p3','USAGE'),has_schema_privilege('authenticated','p3','USAGE')");gr=cur.fetchone();check('no_client_schema_access',not any(gr),str(gr))
cur.execute("SELECT count(*) FROM p3.product_research_run");check('product_research_link',cur.fetchone()[0]>0,'Existing Part II product linked without policy/rate changes')
# Integrity tests run inside savepoints, and always roll back.
for name,sql in [
 ('reject_orphan_prediction',"INSERT INTO p3.document_prediction VALUES('cdc-topic-lr-v1','NO-SUCH-DOC','diabetes',.8,true,now())"),
 ('reject_bad_probability',"UPDATE p3.document_prediction SET uncalibrated_probability=1.1 WHERE document_id='CDC-001'"),
 ('reject_duplicate_document',"INSERT INTO p3.document SELECT * FROM p3.document WHERE document_id='CDC-001'"),
 ('reject_bad_tfidf',"UPDATE p3.document_feature SET tfidf=-1 WHERE document_id='CDC-001'")]:
 cur.execute('BEGIN')
 try:cur.execute(sql);check(name,False,'Unexpectedly accepted')
 except psycopg.Error as e:checks.append({'test':name,'passed':True,'detail':e.sqlstate})
 finally:cur.execute('ROLLBACK')
cur.execute('SELECT count(*) FROM p3.document_feature');before=cur.fetchone()[0]
cur.execute((R/'physical/08_frozen_model_inputs.sql').read_text());cur.execute('SELECT count(*) FROM p3.document_feature');check('frozen_seed_idempotence',cur.fetchone()[0]==before,before)
# Index/catalog evidence from the real local PostgreSQL engine.
cur.execute("SELECT schemaname,tablename,indexname,indexdef FROM pg_indexes WHERE schemaname='p3' ORDER BY tablename,indexname")
(R/'evidence/physical_indexes.json').write_text(json.dumps([dict(zip(['schema','table','index','definition'],r)) for r in cur.fetchall()],indent=2))
cur.execute('EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) SELECT * FROM p3.scored_documents');plan=cur.fetchone()[0];(R/'evidence/actual_model_scoring_plan.json').write_text(json.dumps(plan,indent=2))
# Controlled synthetic benchmark, isolated from insurance and ML data.
cur.execute('CREATE SCHEMA IF NOT EXISTS p3bench')
cur.execute('CREATE TABLE IF NOT EXISTS p3bench.policy_workload(policy_id BIGINT PRIMARY KEY,account_id BIGINT NOT NULL,product_id INT NOT NULL,status TEXT NOT NULL,issued_at DATE NOT NULL,premium NUMERIC(12,2) NOT NULL,payload TEXT NOT NULL)')
cur.execute("INSERT INTO p3bench.policy_workload SELECT i,i%10000,i%100,CASE WHEN i%5=0 THEN 'pending' ELSE 'active' END,date '2020-01-01'+(i%1800)::int,25+(i%50000)/100.0,repeat('synthetic benchmark ',8) FROM generate_series(1,200000) i ON CONFLICT DO NOTHING")
cur.execute('ANALYZE p3bench.policy_workload')
query="SELECT policy_id,issued_at,premium FROM p3bench.policy_workload WHERE account_id=1729 AND status='active' ORDER BY issued_at DESC,policy_id DESC LIMIT 20"
def measure(q,n=7):
 times=[];plans=[]
 for _ in range(n):
  cur.execute('EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) '+q);p=cur.fetchone()[0][0];times.append(p['Execution Time']);plans.append(p)
 return {'execution_ms':times,'median_ms':statistics.median(times),'plan':plans[-1]}
cur.execute('DROP INDEX IF EXISTS p3bench.ix_p3bench_account_active')
cur.execute(query);before_rows=cur.fetchall();base=measure(query)
cur.execute("CREATE INDEX IF NOT EXISTS ix_p3bench_account_active ON p3bench.policy_workload(account_id,issued_at DESC,policy_id DESC) INCLUDE(premium) WHERE status='active'")
cur.execute('VACUUM ANALYZE p3bench.policy_workload');optimized=measure(query);cur.execute(query);check('index_results_unchanged',cur.fetchall()==before_rows,'Exact ordered rows agree')
agg="SELECT product_id,extract(year FROM issued_at)::int AS year,sum(premium) AS total_premium,count(*) AS policy_count FROM p3bench.policy_workload GROUP BY product_id,extract(year FROM issued_at)::int"
cur.execute(agg);aggrows=sorted(cur.fetchall());aggbase=measure(agg)
cur.execute('CREATE MATERIALIZED VIEW IF NOT EXISTS p3bench.product_year_summary AS '+agg)
cur.execute('CREATE UNIQUE INDEX IF NOT EXISTS uq_p3bench_product_year ON p3bench.product_year_summary(product_id,year)');cur.execute('ANALYZE p3bench.product_year_summary')
aggopt=measure('SELECT * FROM p3bench.product_year_summary');cur.execute('SELECT * FROM p3bench.product_year_summary');check('materialization_results_unchanged',sorted(cur.fetchall())==aggrows,f'{len(aggrows)} product/year groups')
start=time.perf_counter();cur.execute('REFRESH MATERIALIZED VIEW p3bench.product_year_summary');refresh_ms=(time.perf_counter()-start)*1000
cur.execute("SELECT pg_total_relation_size('p3bench.policy_workload'),pg_relation_size('p3bench.ix_p3bench_account_active'),pg_total_relation_size('p3bench.product_year_summary')");sizes=cur.fetchone()
benchmark={'engine':version,'environment':'Local Docker PostgreSQL 17; loopback; NOT Supabase timings','rows':200000,'data':'Deterministic synthetic workload, NOT training data or real customers','repetitions':7,'cache':'Warm repeated EXPLAIN ANALYZE; no cold-cache control; hardware/environment-specific','index_query':query,'baseline_index':base,'optimized_index':optimized,'index_median_speedup':base['median_ms']/optimized['median_ms'],'aggregate_query':agg,'baseline_aggregation':aggbase,'materialized_read':aggopt,'materialized_median_speedup':aggbase['median_ms']/aggopt['median_ms'],'refresh_ms':refresh_ms,'total_policy_relation_bytes':sizes[0],'partial_index_bytes':sizes[1],'materialized_total_bytes':sizes[2],'limitations':'Two separate plans; no partitioning/clustering benchmark; synthetic workload does not establish production SLA'}
(R/'evidence/benchmark.json').write_text(json.dumps(benchmark,indent=2,default=str));(R/'evidence/validation_local.json').write_text(json.dumps({'engine':version,'checks':checks,'probability_max_abs_error':maxerr},indent=2,default=str))
print('checks',len(checks),'parity',maxerr,'index speedup',benchmark['index_median_speedup'],'materialization',benchmark['materialized_median_speedup'])
# Save reproducible SQL as explicit separate workload; optional only on test database.
(R/'physical/benchmark_workload.sql').write_text("-- SYNTHETIC benchmark only, separate schema. Never use as ML training data.\nCREATE SCHEMA IF NOT EXISTS p3bench;\nCREATE TABLE IF NOT EXISTS p3bench.policy_workload(policy_id BIGINT PRIMARY KEY,account_id BIGINT NOT NULL,product_id INT NOT NULL,status TEXT NOT NULL,issued_at DATE NOT NULL,premium NUMERIC(12,2) NOT NULL,payload TEXT NOT NULL);\nINSERT INTO p3bench.policy_workload SELECT i,i%10000,i%100,CASE WHEN i%5=0 THEN 'pending' ELSE 'active' END,date '2020-01-01'+(i%1800)::int,25+(i%50000)/100.0,repeat('synthetic benchmark ',8) FROM generate_series(1,200000) i ON CONFLICT DO NOTHING;\nANALYZE p3bench.policy_workload;\nEXPLAIN (ANALYZE,BUFFERS) "+query+";\nCREATE INDEX IF NOT EXISTS ix_p3bench_account_active ON p3bench.policy_workload(account_id,issued_at DESC,policy_id DESC) INCLUDE(premium) WHERE status='active';\nVACUUM ANALYZE p3bench.policy_workload;\nEXPLAIN (ANALYZE,BUFFERS) "+query+";\nCREATE MATERIALIZED VIEW IF NOT EXISTS p3bench.product_year_summary AS "+agg+";\n")
conn.close()
