-- Actual database-side linear inference; run after frozen inputs 08.
BEGIN;
INSERT INTO p3.document_prediction(model_id,document_id,predicted_label,uncalibrated_probability,review_required)
SELECT model_id,document_id,predicted_label,probability,review_required FROM p3.scored_documents
ON CONFLICT(model_id,document_id) DO UPDATE SET
 predicted_label=EXCLUDED.predicted_label,uncalibrated_probability=EXCLUDED.uncalibrated_probability,
 review_required=EXCLUDED.review_required,scored_at=now();
INSERT INTO p3.product_research_run(product_plan_id,model_id,intended_use)
SELECT product_plan_id,'cdc-topic-lr-v1','Public health document organization for product research; human review; no price or coverage decision'
FROM insurance.product_plan WHERE product_plan_id=(SELECT min(product_plan_id) FROM insurance.product_plan)
ON CONFLICT DO NOTHING;
REFRESH MATERIALIZED VIEW p3.topic_dashboard;
COMMIT;
SELECT * FROM p3.topic_dashboard ORDER BY predicted_label;
