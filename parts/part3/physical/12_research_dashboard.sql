-- Research queue dashboard: separate out-of-domain methodology from health topics.
-- Label suggestions are document topics, never patient diagnoses.
SELECT CASE WHEN d.source_kind='part2_pdf_page'
       THEN 'methodology: review only' ELSE p.predicted_label END AS research_queue,
 count(*) AS document_count,
 count(*) FILTER(WHERE p.review_required) AS review_count,
 round(avg(p.uncalibrated_probability)::numeric,3) AS mean_uncalibrated_probability
FROM p3.document_prediction p JOIN p3.document d USING(document_id)
WHERE p.model_id='cdc-topic-lr-v1'
GROUP BY 1 ORDER BY 1;
