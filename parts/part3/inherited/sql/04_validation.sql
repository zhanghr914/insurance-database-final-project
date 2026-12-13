-- Run after 01-03. Exceptions are caught in subtransactions; rejected test rows do not persist.
BEGIN;
CREATE TEMP TABLE p2_validation_results(test_name text,passed boolean,details text) ON COMMIT DROP;
INSERT INTO p2_validation_results SELECT 'business_tables',count(*)=51,count(*)||' business tables' FROM pg_tables WHERE schemaname='insurance';
INSERT INTO p2_validation_results SELECT 'hybrid_tables',count(*)=12,count(*)||' hybrid tables' FROM pg_tables WHERE schemaname='lake';
INSERT INTO p2_validation_results SELECT 'observations',count(*)=180,count(*)||' observations' FROM lake.observation;
INSERT INTO p2_validation_results SELECT 'asset_catalog',count(*)=10,count(*)||' assets' FROM lake.data_asset;
INSERT INTO p2_validation_results SELECT 'rls_enabled',bool_and(rowsecurity),count(*)||' tables protected by RLS' FROM pg_tables WHERE schemaname IN ('insurance','lake');
INSERT INTO p2_validation_results SELECT 'unstructured_claim_link',count(*)=1,count(*)||' synthetic claim to file links' FROM analytics.claim_file_catalog WHERE is_synthetic;
INSERT INTO p2_validation_results SELECT 'aggregate_context',count(*)=180,count(*)||' contextual rows for three explicitly mapped synthetic accounts' FROM analytics.account_health_context;
INSERT INTO p2_validation_results SELECT 'lineage',count(*)=5,count(*)||' parent to derivative links' FROM lake.asset_lineage;
INSERT INTO p2_validation_results SELECT 'source_document',count(*)=2,count(*)||' dataset to document links' FROM lake.dataset_document;
DO $$ BEGIN
 BEGIN
  INSERT INTO insurance.account_member VALUES (999,3,1,'ALL','2020-01-01','2019-01-01');
  RAISE EXCEPTION 'Invalid period was accepted';
 EXCEPTION WHEN check_violation THEN INSERT INTO p2_validation_results VALUES ('reject_invalid_period',true,'SQLSTATE 23514'); END;
 BEGIN
  INSERT INTO insurance.account_member VALUES (999,3,1,'ALL','2020-01-01',NULL);
  RAISE EXCEPTION 'Overlapping employment period was accepted';
 EXCEPTION WHEN exclusion_violation THEN INSERT INTO p2_validation_results VALUES ('reject_overlap',true,'SQLSTATE 23P01'); END;
 BEGIN
  INSERT INTO lake.claim_document_asset VALUES (999,10,'Invalid FK test');
  RAISE EXCEPTION 'Orphan document was accepted';
 EXCEPTION WHEN foreign_key_violation THEN INSERT INTO p2_validation_results VALUES ('reject_orphan_document',true,'SQLSTATE 23503'); END;
 BEGIN
  INSERT INTO lake.observation SELECT 99999,dataset_id,asset_id,source_row_key,indicator_id,geo_id,period_start,period_end,estimate_type,population_group,value,lower_ci,upper_ci,quality_note FROM lake.observation WHERE observation_id=1;
  RAISE EXCEPTION 'Duplicate observation was accepted';
 EXCEPTION WHEN unique_violation THEN INSERT INTO p2_validation_results VALUES ('reject_duplicate_observation',true,'SQLSTATE 23505'); END;
 BEGIN
  INSERT INTO lake.observation SELECT 99999,dataset_id,asset_id,'bad-percent',indicator_id,geo_id,period_start,period_end,'TEST',population_group,101,NULL,NULL,NULL FROM lake.observation WHERE observation_id=1;
  RAISE EXCEPTION 'Invalid percent was accepted';
 EXCEPTION WHEN check_violation THEN INSERT INTO p2_validation_results VALUES ('reject_percent_over_100',true,'SQLSTATE 23514'); END;
 BEGIN
  INSERT INTO lake.observation SELECT 99999,2,asset_id,'bad-asset-dataset',indicator_id,geo_id,period_start,period_end,'TEST',population_group,value,NULL,NULL,NULL FROM lake.observation WHERE observation_id=1;
  RAISE EXCEPTION 'Mismatched indicator source was accepted';
 EXCEPTION WHEN check_violation THEN INSERT INTO p2_validation_results VALUES ('reject_source_mismatch',true,'SQLSTATE 23514'); END;
 BEGIN
  INSERT INTO lake.observation SELECT 99999,dataset_id,asset_id,'bad-missing-value',indicator_id,geo_id,period_start,period_end,'TEST',population_group,NULL,NULL,NULL,NULL FROM lake.observation WHERE observation_id=1;
  RAISE EXCEPTION 'Unexplained missing value was accepted';
 EXCEPTION WHEN check_violation THEN INSERT INTO p2_validation_results VALUES ('reject_unexplained_missing',true,'SQLSTATE 23514'); END;
END $$;
DO $$ BEGIN IF EXISTS(SELECT FROM p2_validation_results WHERE NOT passed) THEN RAISE EXCEPTION 'Validation failed'; END IF; END $$;
SELECT test_name,passed,details FROM p2_validation_results ORDER BY test_name;
COMMIT;
