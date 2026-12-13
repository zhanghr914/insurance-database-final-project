-- Incremental Part IV: application role cannot perform DDL or delete audit/business rows.
DO $$BEGIN
 IF NOT EXISTS(SELECT FROM pg_roles WHERE rolname='p4_app') THEN CREATE ROLE p4_app LOGIN; END IF;
END$$;
GRANT USAGE ON SCHEMA insurance,p4 TO p4_app;
GRANT SELECT ON ALL TABLES IN SCHEMA insurance TO p4_app;
GRANT SELECT,INSERT,UPDATE ON ALL TABLES IN SCHEMA p4 TO p4_app;
REVOKE UPDATE ON p4.audit_event,p4.quote_version,p4.quote_coverage,p4.guideline_release,p4.prediction,p4.demo_ratebook FROM p4_app;
GRANT USAGE,SELECT ON ALL SEQUENCES IN SCHEMA p4 TO p4_app;
GRANT INSERT ON insurance.product_guideline,insurance.contract,insurance.contract_party_role,
 insurance.contract_benefit,insurance.benefit_party_role,insurance.contract_premium,insurance.contract_status_event TO p4_app;
DO $$DECLARE r record; BEGIN
 FOR r IN SELECT tablename FROM pg_tables WHERE schemaname IN ('insurance','p4') LOOP
  -- Policies name a backend service role only. End-user ownership/roles are enforced by services.
  IF EXISTS(SELECT FROM pg_tables WHERE schemaname='insurance' AND tablename=r.tablename) THEN
   EXECUTE format('DROP POLICY IF EXISTS p4_backend_read ON insurance.%I',r.tablename);
   EXECUTE format('CREATE POLICY p4_backend_read ON insurance.%I FOR SELECT TO p4_app USING(true)',r.tablename);
  ELSE
   EXECUTE format('ALTER TABLE p4.%I ENABLE ROW LEVEL SECURITY',r.tablename);
   EXECUTE format('DROP POLICY IF EXISTS p4_backend ON p4.%I',r.tablename);
   EXECUTE format('CREATE POLICY p4_backend ON p4.%I TO p4_app USING(true) WITH CHECK(true)',r.tablename);
  END IF;
 END LOOP;
 FOREACH r.tablename IN ARRAY ARRAY['product_guideline','contract','contract_party_role','contract_benefit','benefit_party_role','contract_premium','contract_status_event'] LOOP
  EXECUTE format('DROP POLICY IF EXISTS p4_backend_insert ON insurance.%I',r.tablename);
  EXECUTE format('CREATE POLICY p4_backend_insert ON insurance.%I FOR INSERT TO p4_app WITH CHECK(true)',r.tablename);
 END LOOP;
END$$;
REVOKE ALL ON SCHEMA p4 FROM PUBLIC,anon,authenticated;
REVOKE ALL ON ALL TABLES IN SCHEMA p4 FROM PUBLIC,anon,authenticated;
DROP INDEX IF EXISTS p4.ix_p4_research_queue;
CREATE INDEX ix_p4_research_queue ON p4.research_task(status,id DESC);
ALTER TABLE p4.document_version DROP CONSTRAINT IF EXISTS document_version_source_id_text_hash_key;
CREATE INDEX IF NOT EXISTS ix_p4_document_source_version ON p4.document_version(source_id,id DESC);
CREATE OR REPLACE FUNCTION p4.reject_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'Immutable version or audit record cannot be updated/deleted'; END$$;
DO $$DECLARE n text; BEGIN
 FOREACH n IN ARRAY ARRAY['audit_event','quote_version','quote_coverage','guideline_release','prediction'] LOOP
  EXECUTE format('DROP TRIGGER IF EXISTS immutable_record ON p4.%I',n);
  EXECUTE format('CREATE TRIGGER immutable_record BEFORE UPDATE OR DELETE ON p4.%I FOR EACH ROW EXECUTE FUNCTION p4.reject_mutation()',n);
 END LOOP;
END$$;
CREATE OR REPLACE FUNCTION p4.keep_document_content() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF ROW(NEW.source_id,NEW.body_text,NEW.text_hash,NEW.raw_hash,NEW.raw_path,NEW.title,NEW.source_kind)
 IS DISTINCT FROM ROW(OLD.source_id,OLD.body_text,OLD.text_hash,OLD.raw_hash,OLD.raw_path,OLD.title,OLD.source_kind)
 THEN RAISE EXCEPTION 'Document text/provenance is immutable; ingest a new version'; END IF;
 RETURN NEW;
END$$;
DROP TRIGGER IF EXISTS immutable_document ON p4.document_version;
CREATE TRIGGER immutable_document BEFORE UPDATE ON p4.document_version FOR EACH ROW EXECUTE FUNCTION p4.keep_document_content();
CREATE OR REPLACE FUNCTION p4.keep_model_content() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF ROW(NEW.id,NEW.dataset_hash,NEW.artifact_path,NEW.artifact_hash,NEW.metrics::jsonb,NEW.created_at)
 IS DISTINCT FROM ROW(OLD.id,OLD.dataset_hash,OLD.artifact_path,OLD.artifact_hash,OLD.metrics::jsonb,OLD.created_at)
 THEN RAISE EXCEPTION 'Model artifact and evaluation are immutable; register a new version'; END IF;
 RETURN NEW;
END$$;
DROP TRIGGER IF EXISTS immutable_model ON p4.model_version;
CREATE TRIGGER immutable_model BEFORE UPDATE ON p4.model_version FOR EACH ROW EXECUTE FUNCTION p4.keep_model_content();
