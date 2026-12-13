-- Hybrid lake catalog and explicit insurance links. Apply after 01.
BEGIN;
CREATE TABLE lake.data_source (
 source_id BIGINT PRIMARY KEY,
 source_code TEXT NOT NULL UNIQUE,
 publisher TEXT NOT NULL,
 landing_url TEXT NOT NULL,
 usage_notes TEXT NOT NULL
);
CREATE TABLE lake.dataset (
 dataset_id BIGINT PRIMARY KEY,
 source_id BIGINT NOT NULL REFERENCES lake.data_source,
 dataset_code TEXT NOT NULL,
 version_label TEXT NOT NULL,
 title TEXT NOT NULL,
 grain_description TEXT NOT NULL,
 temporal_notes TEXT NOT NULL,
 limitations TEXT NOT NULL,
 UNIQUE(source_id,dataset_code,version_label)
);
CREATE TABLE lake.data_asset (
 asset_id BIGINT PRIMARY KEY,
 dataset_id BIGINT NOT NULL REFERENCES lake.dataset,
 bucket_name TEXT NOT NULL DEFAULT 'insurance-lake',
 object_path TEXT NOT NULL,
 zone TEXT NOT NULL CHECK(zone IN ('raw','curated','documents','metadata')),
 media_type TEXT NOT NULL,
 sha256 CHAR(64) NOT NULL CHECK(sha256 ~ '^[a-f0-9]{64}$'),
 byte_size BIGINT NOT NULL CHECK(byte_size>=0),
 retrieved_at TIMESTAMPTZ NOT NULL,
 source_url TEXT,
 is_synthetic BOOLEAN NOT NULL DEFAULT false,
 upload_status TEXT NOT NULL DEFAULT 'local_only' CHECK(upload_status IN ('local_only','verified')),
 UNIQUE(bucket_name,object_path),
 UNIQUE(asset_id,dataset_id)
);
CREATE TABLE lake.ingestion_run (
 run_id BIGINT PRIMARY KEY,
 asset_id BIGINT NOT NULL REFERENCES lake.data_asset,
 started_at TIMESTAMPTZ NOT NULL,
 completed_at TIMESTAMPTZ,
 status TEXT NOT NULL CHECK(status IN ('succeeded','failed')),
 rows_read INTEGER NOT NULL CHECK(rows_read>=0),
 rows_loaded INTEGER NOT NULL CHECK(rows_loaded>=0 AND rows_loaded<=rows_read),
 processing_notes TEXT NOT NULL,
 CHECK(completed_at IS NULL OR completed_at>=started_at)
);
CREATE TABLE lake.asset_lineage (
 parent_asset_id BIGINT NOT NULL REFERENCES lake.data_asset,
 child_asset_id BIGINT NOT NULL REFERENCES lake.data_asset,
 transformation TEXT NOT NULL,
 PRIMARY KEY(parent_asset_id,child_asset_id),
 CHECK(parent_asset_id<>child_asset_id)
);
CREATE TABLE lake.geography (
 geo_id TEXT PRIMARY KEY,
 geo_level TEXT NOT NULL CHECK(geo_level IN ('state','county')),
 state_fips CHAR(2) NOT NULL CHECK(state_fips ~ '^[0-9]{2}$'),
 county_fips CHAR(3),
 state_abbr CHAR(2) NOT NULL,
 geo_name TEXT NOT NULL,
 parent_geo_id TEXT REFERENCES lake.geography,
 CHECK((geo_level='state' AND county_fips IS NULL AND geo_id=state_fips AND parent_geo_id IS NULL)
    OR (geo_level='county' AND county_fips ~ '^[0-9]{3}$' AND geo_id=state_fips||county_fips AND parent_geo_id=state_fips)),
 UNIQUE(geo_level,state_fips,county_fips)
);
CREATE TABLE lake.indicator (
 indicator_id TEXT PRIMARY KEY,
 source_id BIGINT NOT NULL REFERENCES lake.data_source,
 source_code TEXT NOT NULL,
 label TEXT NOT NULL,
 topic TEXT NOT NULL,
 unit TEXT NOT NULL CHECK(unit IN ('percent','number','rank_0_1')),
 definition_notes TEXT NOT NULL,
 UNIQUE(source_id,source_code)
);
CREATE TABLE lake.observation (
 observation_id BIGINT PRIMARY KEY,
 dataset_id BIGINT NOT NULL REFERENCES lake.dataset,
 asset_id BIGINT NOT NULL,
 source_row_key TEXT NOT NULL,
 indicator_id TEXT NOT NULL REFERENCES lake.indicator,
 geo_id TEXT NOT NULL REFERENCES lake.geography,
 period_start SMALLINT NOT NULL,
 period_end SMALLINT NOT NULL,
 estimate_type TEXT NOT NULL,
 population_group TEXT NOT NULL,
 value NUMERIC(16,6),
 lower_ci NUMERIC(16,6),
 upper_ci NUMERIC(16,6),
 quality_note TEXT,
 FOREIGN KEY(asset_id,dataset_id) REFERENCES lake.data_asset(asset_id,dataset_id),
 UNIQUE(dataset_id,source_row_key),
 UNIQUE(dataset_id,indicator_id,geo_id,period_start,period_end,estimate_type,population_group),
 CHECK(period_end>=period_start),
 CHECK(lower_ci IS NULL OR upper_ci IS NULL OR lower_ci<=upper_ci),
 CHECK(value IS NOT NULL OR quality_note IS NOT NULL)
);
-- Validate semantic units across tables without pretending a CHECK can query another table.
CREATE FUNCTION lake.validate_observation() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE u text; ds bigint; src bigint;
BEGIN
 SELECT unit,source_id INTO u,src FROM lake.indicator WHERE indicator_id=NEW.indicator_id;
 SELECT source_id INTO ds FROM lake.dataset WHERE dataset_id=NEW.dataset_id;
 IF src IS DISTINCT FROM ds THEN RAISE EXCEPTION 'indicator and dataset sources differ' USING ERRCODE='23514'; END IF;
 IF u='percent' AND (NEW.value<0 OR NEW.value>100 OR NEW.lower_ci<0 OR NEW.upper_ci>100) THEN
  RAISE EXCEPTION 'percent outside 0 to 100' USING ERRCODE='23514'; END IF;
 IF u='rank_0_1' AND (NEW.value<0 OR NEW.value>1) THEN
  RAISE EXCEPTION 'rank outside 0 to 1' USING ERRCODE='23514'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER validate_observation BEFORE INSERT OR UPDATE ON lake.observation
FOR EACH ROW EXECUTE FUNCTION lake.validate_observation();
CREATE TABLE lake.dataset_document (
 dataset_id BIGINT NOT NULL REFERENCES lake.dataset,
 asset_id BIGINT NOT NULL REFERENCES lake.data_asset,
 document_role TEXT NOT NULL,
 PRIMARY KEY(dataset_id,asset_id)
);
CREATE TABLE lake.product_dataset (
 product_plan_id BIGINT NOT NULL REFERENCES insurance.product_plan,
 dataset_id BIGINT NOT NULL REFERENCES lake.dataset,
 intended_use TEXT NOT NULL,
 PRIMARY KEY(product_plan_id,dataset_id)
);
CREATE TABLE lake.account_geography (
 account_id BIGINT NOT NULL REFERENCES insurance.account,
 geo_id TEXT NOT NULL REFERENCES lake.geography,
 valid_from DATE NOT NULL,
 valid_to DATE,
 mapping_basis TEXT NOT NULL,
 PRIMARY KEY(account_id,geo_id,valid_from),
 CHECK(valid_to IS NULL OR valid_to>valid_from)
);
-- Typed link retains the original ClaimDocument identity and enforces one object per document.
CREATE TABLE lake.claim_document_asset (
 claim_document_id BIGINT PRIMARY KEY REFERENCES insurance.claim_document,
 asset_id BIGINT NOT NULL REFERENCES lake.data_asset,
 relation_notes TEXT NOT NULL
);
CREATE INDEX ix_observation_context ON lake.observation(geo_id,period_end,indicator_id,estimate_type);
CREATE INDEX ix_observation_asset ON lake.observation(asset_id,dataset_id);
CREATE INDEX ix_asset_dataset ON lake.data_asset(dataset_id);
CREATE INDEX ix_dataset_source ON lake.dataset(source_id);
CREATE INDEX ix_ingestion_asset ON lake.ingestion_run(asset_id);
CREATE INDEX ix_lineage_child ON lake.asset_lineage(child_asset_id);
CREATE INDEX ix_indicator_source ON lake.indicator(source_id);
CREATE INDEX ix_geography_parent ON lake.geography(parent_geo_id);
CREATE INDEX ix_document_asset ON lake.dataset_document(asset_id);
CREATE INDEX ix_product_dataset ON lake.product_dataset(dataset_id);
CREATE INDEX ix_account_geography_geo ON lake.account_geography(geo_id);
CREATE INDEX ix_claim_asset ON lake.claim_document_asset(asset_id);
-- Candidate context, not a prediction or underwriting decision. State estimates and county
-- ACS periods remain distinct rows; no automatic ecological or cross-period combination.
CREATE VIEW analytics.account_health_context WITH(security_invoker=true) AS
SELECT a.account_id,a.account_name,g.geo_id,g.geo_level,o.period_start,o.period_end,
 i.indicator_id,i.label,i.unit,o.estimate_type,o.population_group,o.value,o.quality_note,
 d.title,d.version_label,x.bucket_name,x.object_path,x.sha256,m.valid_from,m.valid_to
FROM insurance.account a JOIN lake.account_geography m USING(account_id)
JOIN lake.geography g USING(geo_id)
JOIN lake.observation o USING(geo_id)
JOIN lake.indicator i USING(indicator_id)
JOIN lake.dataset d ON d.dataset_id=o.dataset_id
JOIN lake.data_asset x ON x.asset_id=o.asset_id
WHERE (make_date(o.period_end,12,31)>=m.valid_from AND
 (m.valid_to IS NULL OR make_date(o.period_start,1,1)<m.valid_to));
CREATE VIEW analytics.claim_file_catalog WITH(security_invoker=true) AS
SELECT c.claim_number,cd.document_type,x.bucket_name,x.object_path,x.sha256,x.is_synthetic,x.upload_status
FROM insurance.claim c JOIN insurance.claim_document cd USING(claim_id)
JOIN lake.claim_document_asset l USING(claim_document_id)
JOIN lake.data_asset x USING(asset_id);
DO $$ DECLARE r record; BEGIN
 FOR r IN SELECT tablename FROM pg_tables WHERE schemaname='lake' LOOP
 EXECUTE format('ALTER TABLE lake.%I ENABLE ROW LEVEL SECURITY',r.tablename);
 END LOOP;
END $$;
REVOKE ALL ON ALL TABLES IN SCHEMA lake,analytics FROM PUBLIC,anon,authenticated;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA lake FROM PUBLIC,anon,authenticated;
COMMIT;
SELECT 'hybrid_schema_created' AS status;
