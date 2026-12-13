-- Incremental physical optimization of the inherited Part II business schema.
-- Supports employer/status policy browsing in issued-date order without changing business rows.
CREATE INDEX IF NOT EXISTS ix_p3_contract_account_status_issued
 ON insurance.contract(origin_account_id,status,issued_on DESC,contract_id DESC)
 INCLUDE(contract_number,product_plan_id);
-- Existing narrow FK indexes remain; removal requires a broader measured workload.
EXPLAIN (ANALYZE,BUFFERS)
SELECT contract_id,contract_number,product_plan_id,issued_on
FROM insurance.contract
WHERE origin_account_id=3 AND status='Active'
ORDER BY issued_on DESC,contract_id DESC LIMIT 20;
-- A sequential scan on the one-row fixture is appropriate; no small-data speedup is claimed.
SELECT indexname,indexdef FROM pg_indexes
WHERE schemaname='insurance' AND indexname='ix_p3_contract_account_status_issued';
