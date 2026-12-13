-- Preserve the original Part II acquisition time for reused methodology pages.
-- New CDC rows retain their own Part III retrieval timestamps.
UPDATE p3.document d SET retrieved_at=a.retrieved_at
FROM lake.data_asset a
WHERE d.source_kind='part2_pdf_page' AND d.source_sha256=a.sha256
 AND a.media_type='application/pdf';
SELECT count(*) AS methodology_pages,min(retrieved_at) AS source_retrieved_at,
 max(retrieved_at) AS latest_source_retrieved_at
FROM p3.document WHERE source_kind='part2_pdf_page';
