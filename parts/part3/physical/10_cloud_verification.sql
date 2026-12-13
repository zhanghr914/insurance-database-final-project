-- Read-only cloud inventory and inference parity. No secrets or customer data.
SELECT jsonb_build_object(
 'server_version',current_setting('server_version'),
 'documents',(SELECT count(*) FROM p3.document),
 'features',(SELECT count(*) FROM p3.document_feature),
 'coefficients',(SELECT count(*) FROM p3.model_coefficient),
 'predictions',(SELECT count(*) FROM p3.document_prediction),
 'pdf_review_count',(SELECT count(*) FROM p3.document_prediction WHERE document_id LIKE 'SVI-%' AND review_required),
 'p3_tables',(SELECT count(*) FROM pg_tables WHERE schemaname='p3'),
 'all_p3_rls',(SELECT bool_and(rowsecurity) FROM pg_tables WHERE schemaname='p3'),
 'anon_schema_usage',has_schema_privilege('anon','p3','USAGE'),
 'authenticated_schema_usage',has_schema_privilege('authenticated','p3','USAGE'),
 'business_tables',(SELECT count(*) FROM pg_tables WHERE schemaname='insurance'),
 'lake_tables',(SELECT count(*) FROM pg_tables WHERE schemaname='lake'),
 'inherited_observations',(SELECT count(*) FROM lake.observation),
 'product_links',(SELECT count(*) FROM p3.product_research_run),
 'model_hash',(SELECT artifact_sha256 FROM p3.model_run WHERE model_id='cdc-topic-lr-v1'),
 'prediction_rows',(SELECT jsonb_agg(jsonb_build_object('document_id',document_id,'label',predicted_label,'probability',uncalibrated_probability,'review',review_required) ORDER BY document_id) FROM p3.document_prediction),
 'dashboard',(SELECT jsonb_agg(to_jsonb(t)) FROM p3.topic_dashboard t)
) AS verification;
