-- SYNTHETIC benchmark only, separate schema. Never use as ML training data.
CREATE SCHEMA IF NOT EXISTS p3bench;
CREATE TABLE IF NOT EXISTS p3bench.policy_workload(policy_id BIGINT PRIMARY KEY,account_id BIGINT NOT NULL,product_id INT NOT NULL,status TEXT NOT NULL,issued_at DATE NOT NULL,premium NUMERIC(12,2) NOT NULL,payload TEXT NOT NULL);
INSERT INTO p3bench.policy_workload SELECT i,i%10000,i%100,CASE WHEN i%5=0 THEN 'pending' ELSE 'active' END,date '2020-01-01'+(i%1800)::int,25+(i%50000)/100.0,repeat('synthetic benchmark ',8) FROM generate_series(1,200000) i ON CONFLICT DO NOTHING;
ANALYZE p3bench.policy_workload;
EXPLAIN (ANALYZE,BUFFERS) SELECT policy_id,issued_at,premium FROM p3bench.policy_workload WHERE account_id=1729 AND status='active' ORDER BY issued_at DESC,policy_id DESC LIMIT 20;
CREATE INDEX IF NOT EXISTS ix_p3bench_account_active ON p3bench.policy_workload(account_id,issued_at DESC,policy_id DESC) INCLUDE(premium) WHERE status='active';
VACUUM ANALYZE p3bench.policy_workload;
EXPLAIN (ANALYZE,BUFFERS) SELECT policy_id,issued_at,premium FROM p3bench.policy_workload WHERE account_id=1729 AND status='active' ORDER BY issued_at DESC,policy_id DESC LIMIT 20;
CREATE MATERIALIZED VIEW IF NOT EXISTS p3bench.product_year_summary AS SELECT product_id,extract(year FROM issued_at)::int AS year,sum(premium) AS total_premium,count(*) AS policy_count FROM p3bench.policy_workload GROUP BY product_id,extract(year FROM issued_at)::int;
