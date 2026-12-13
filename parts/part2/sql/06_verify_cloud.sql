-- Run only after uploading all 10 cataloged objects to private insurance-lake.
-- Storage system tables are read only. Objects are uploaded through dashboard/API.
BEGIN;
DO $$ BEGIN
 IF NOT EXISTS(SELECT 1 FROM storage.buckets WHERE id='insurance-lake' AND public=false) THEN
  RAISE EXCEPTION 'Private insurance-lake bucket not found'; END IF;
 IF (SELECT count(*) FROM lake.data_asset a JOIN storage.objects o ON o.bucket_id=a.bucket_name AND o.name=a.object_path WHERE (o.metadata->>'size')::bigint=a.byte_size)<>10 THEN
  RAISE EXCEPTION 'Expected 10 cloud objects with matching paths and byte sizes'; END IF;
END $$;
UPDATE lake.data_asset a SET upload_status='verified'
FROM storage.objects o
WHERE o.bucket_id=a.bucket_name AND o.name=a.object_path AND (o.metadata->>'size')::bigint=a.byte_size;
SELECT jsonb_build_object(
 'project_ref','mdlnqiovxlfsttugiaxz',
 'verified_at',now(),
 'database_version',version(),
 'bucket','insurance-lake',
 'bucket_private',(SELECT NOT public FROM storage.buckets WHERE id='insurance-lake'),
 'cataloged_cloud_objects',(SELECT count(*) FROM lake.data_asset WHERE upload_status='verified'),
 'verification_scope','All 10 catalog paths and byte sizes match Storage metadata. Separate downloaded synthetic attachment SHA-256 check is recorded in download_verification.json.',
 'anonymous_insurance_schema_access',has_schema_privilege('anon','insurance','USAGE'),
 'anonymous_lake_schema_access',has_schema_privilege('anon','lake','USAGE'),
 'files',(SELECT jsonb_agg(jsonb_build_object('path',a.object_path,'expected_bytes',a.byte_size,'cloud_bytes',(o.metadata->>'size')::bigint,'status',a.upload_status) ORDER BY a.object_path)
 FROM lake.data_asset a JOIN storage.objects o ON o.bucket_id=a.bucket_name AND o.name=a.object_path)
) AS cloud_verification;
COMMIT;
