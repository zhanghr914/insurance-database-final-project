-- Project III incremental migration. Existing insurance/lake objects are retained.
-- Execute once as project operator; no grants to client roles are introduced.
BEGIN;
CREATE SCHEMA IF NOT EXISTS p3;
CREATE TABLE IF NOT EXISTS p3.document (
 document_id TEXT PRIMARY KEY,
 source_url TEXT NOT NULL,
 title TEXT NOT NULL,
 body_text TEXT NOT NULL CHECK(length(body_text)>0),
 source_sha256 CHAR(64) NOT NULL CHECK(source_sha256 ~ '^[a-f0-9]{64}$'),
 source_kind TEXT NOT NULL CHECK(source_kind IN ('cdc_article','part2_pdf_page')),
 weak_label TEXT,
 source_group TEXT NOT NULL,
 retrieved_at TIMESTAMPTZ NOT NULL,
 raw_locator TEXT NOT NULL,
 CHECK(weak_label IS NULL OR weak_label IN ('diabetes','respiratory','lifestyle'))
);
CREATE TABLE IF NOT EXISTS p3.model_run (
 model_id TEXT PRIMARY KEY,
 algorithm TEXT NOT NULL,
 fit_scope TEXT NOT NULL,
 parameters JSONB NOT NULL,
 evaluation JSONB NOT NULL,
 artifact_sha256 CHAR(64) NOT NULL CHECK(artifact_sha256 ~ '^[a-f0-9]{64}$'),
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS p3.model_class (
 model_id TEXT NOT NULL REFERENCES p3.model_run,
 class_label TEXT NOT NULL,
 intercept DOUBLE PRECISION NOT NULL,
 PRIMARY KEY(model_id,class_label)
);
CREATE TABLE IF NOT EXISTS p3.model_coefficient (
 model_id TEXT NOT NULL,
 term_id INTEGER NOT NULL CHECK(term_id>=0),
 class_label TEXT NOT NULL,
 weight DOUBLE PRECISION NOT NULL,
 PRIMARY KEY(model_id,term_id,class_label),
 FOREIGN KEY(model_id,class_label) REFERENCES p3.model_class
);
CREATE TABLE IF NOT EXISTS p3.document_feature (
 model_id TEXT NOT NULL REFERENCES p3.model_run,
 document_id TEXT NOT NULL REFERENCES p3.document,
 term_id INTEGER NOT NULL CHECK(term_id>=0),
 tfidf DOUBLE PRECISION NOT NULL CHECK(tfidf>=0 AND tfidf<=1),
 PRIMARY KEY(model_id,document_id,term_id)
);
CREATE TABLE IF NOT EXISTS p3.document_prediction (
 model_id TEXT NOT NULL,
 document_id TEXT NOT NULL REFERENCES p3.document,
 predicted_label TEXT NOT NULL,
 uncalibrated_probability DOUBLE PRECISION NOT NULL CHECK(uncalibrated_probability BETWEEN 0 AND 1),
 review_required BOOLEAN NOT NULL,
 scored_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 PRIMARY KEY(model_id,document_id),
 FOREIGN KEY(model_id,predicted_label) REFERENCES p3.model_class
);
CREATE INDEX IF NOT EXISTS ix_p3_document_search ON p3.document USING gin(to_tsvector('english',body_text));
CREATE INDEX IF NOT EXISTS ix_p3_feature_term ON p3.document_feature(model_id,term_id) INCLUDE(document_id,tfidf);
CREATE INDEX IF NOT EXISTS ix_p3_prediction_review ON p3.document_prediction(model_id,document_id) WHERE review_required;
-- SQL inference consumes the exact sparse TF-IDF features made by the frozen Python vectorizer.
-- SQL implements the learned linear logits and numerically stable softmax, not text preprocessing.
CREATE OR REPLACE VIEW p3.linear_scores WITH(security_invoker=true) AS
SELECT f.model_id,f.document_id,c.class_label,
 c.intercept+sum(f.tfidf*w.weight) AS logit
FROM p3.document_feature f JOIN p3.model_class c USING(model_id)
JOIN p3.model_coefficient w ON w.model_id=f.model_id AND w.term_id=f.term_id AND w.class_label=c.class_label
GROUP BY f.model_id,f.document_id,c.class_label,c.intercept;
CREATE OR REPLACE VIEW p3.scored_documents WITH(security_invoker=true) AS
WITH shifted AS (
 SELECT *,logit-max(logit) OVER(PARTITION BY model_id,document_id) AS stable_logit FROM p3.linear_scores
), probabilities AS (
 SELECT *,exp(stable_logit)/sum(exp(stable_logit)) OVER(PARTITION BY model_id,document_id) AS probability FROM shifted
), ranked AS (
 SELECT *,row_number() OVER(PARTITION BY model_id,document_id ORDER BY probability DESC,class_label) AS rn FROM probabilities
)
SELECT s.model_id,s.document_id,s.class_label AS predicted_label,s.probability,
 (d.source_kind='part2_pdf_page' OR s.probability<0.65) AS review_required
FROM ranked s JOIN p3.document d USING(document_id) WHERE rn=1;
CREATE MATERIALIZED VIEW IF NOT EXISTS p3.topic_dashboard AS
SELECT model_id,predicted_label,count(*) AS document_count,
 count(*) FILTER(WHERE review_required) AS review_count,
 avg(uncalibrated_probability) AS mean_uncalibrated_probability,
 max(scored_at) AS last_score_at
FROM p3.document_prediction GROUP BY model_id,predicted_label WITH NO DATA;
CREATE UNIQUE INDEX IF NOT EXISTS uq_p3_topic_dashboard ON p3.topic_dashboard(model_id,predicted_label);
-- Trace research outputs to an existing insurance product, with reviewed intended use.
CREATE TABLE IF NOT EXISTS p3.product_research_run (
 product_plan_id BIGINT NOT NULL REFERENCES insurance.product_plan,
 model_id TEXT NOT NULL REFERENCES p3.model_run,
 intended_use TEXT NOT NULL,
 review_status TEXT NOT NULL DEFAULT 'research_only' CHECK(review_status IN ('research_only','reviewed')),
 PRIMARY KEY(product_plan_id,model_id)
);
DO $$DECLARE t record; BEGIN
 FOR t IN SELECT tablename FROM pg_tables WHERE schemaname='p3' LOOP
  EXECUTE format('ALTER TABLE p3.%I ENABLE ROW LEVEL SECURITY',t.tablename);
 END LOOP;
END$$;
REVOKE ALL ON SCHEMA p3 FROM PUBLIC,anon,authenticated;
REVOKE ALL ON ALL TABLES IN SCHEMA p3 FROM PUBLIC,anon,authenticated;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA p3 FROM PUBLIC,anon,authenticated;
COMMIT;
