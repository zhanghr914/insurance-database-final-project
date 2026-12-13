-- A. Policy product to external sources and methodological files.
SELECT p.plan_name,d.title,d.version_label,pd.intended_use,x.object_path
FROM insurance.product_plan p
JOIN lake.product_dataset pd USING(product_plan_id)
JOIN lake.dataset d USING(dataset_id)
LEFT JOIN lake.dataset_document dd ON dd.dataset_id=d.dataset_id
LEFT JOIN lake.data_asset x ON x.asset_id=dd.asset_id;

-- B. Exact state-level context, preserving estimate type and annual period.
-- This returns source data to demonstrate connectivity. It is not a prediction.
SELECT account_name,geo_level,period_start,period_end,label,estimate_type,value,unit,object_path
FROM analytics.account_health_context
WHERE account_id=3 AND geo_level='state' AND period_start=2022
ORDER BY label,estimate_type;

-- C. County ACS context kept separate from annual state-level prevalence.
SELECT account_name,geo_level,period_start,period_end,label,value,unit,quality_note
FROM analytics.account_health_context
WHERE account_id=3 AND geo_level='county'
ORDER BY label;

-- D. Relational claim to private object locator. Download through Storage dashboard/API.
SELECT * FROM analytics.claim_file_catalog;

-- E. Trace each cleaned file back to source files and processing definition.
SELECT c.object_path AS derived_file,p.object_path AS source_file,l.transformation,p.source_url,p.sha256
FROM lake.asset_lineage l
JOIN lake.data_asset p ON p.asset_id=l.parent_asset_id
JOIN lake.data_asset c ON c.asset_id=l.child_asset_id;

-- F. Deployment checks.
SELECT schemaname,count(*) AS tables,bool_and(rowsecurity) AS all_rls_enabled
FROM pg_tables WHERE schemaname IN ('insurance','lake') GROUP BY schemaname;
SELECT upload_status,count(*) FROM lake.data_asset GROUP BY upload_status;
