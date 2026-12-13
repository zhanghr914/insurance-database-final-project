INSURANCE DATA ARCHITECTURE AND DOCUMENT ANALYTICS
Database Systems Project Part III
Hengrui Zhang and Boyu Wang
Prepared December 2, 2026

START HERE
1. Read report/Insurance_Project3_Report.docx (or the plain-text report).
2. Inspect workflow/quote_to_policy.svg and workflow/use_cases.txt.
3. Inspect physical/physical_extension.svg, data_dictionary.csv and 07_part3_physical.sql and 13_insurance_lookup_index.sql.
4. Review ml/metrics.json, test_predictions.csv and clustering.json.
5. Review evidence/cloud_verification.json and cloud_topic_dashboard.csv for ACTUAL hosted results.
6. Use the report figures and ml/*.png to review charts without executing code.

WHAT WAS ACTUALLY RUN
- Local Docker PostgreSQL 17.12 reconstructed all 51 insurance and 12 lake tables from the Part II frozen scripts. All 16 inherited validation checks passed.
- Seven p3 tables, two inference views and a materialized summary were implemented locally and deployed to the existing Supabase project mdlnqiovxlfsttugiaxz.
- 37 CDC article texts and 16 text pages from the actual Part II SVI PDF were processed. All 16 SVI pages are from ONE original document, not independent reports.
- A grouped training/test split (26/11) evaluated TF-IDF logistic regression. Majority and Naive Bayes comparators were evaluated with training-only grouped CV. A separate final deployment fit uses all 37 articles.
- K-means actually analyzed all 53 text units including the retained Part II PDF.
- Supabase actually stored 25,512 coefficients and 13,559 sparse features, computed 53 SQL predictions and refreshed an aggregate result. All labels/review flags match Python; max probability error is 5.55e-16.
- The independent synthetic local benchmark has 200,000 rows, seven repetitions and result-equality checks. It is NOT a cloud timing or a machine learning dataset.

IMPORTANT INTERPRETATION
11/11 held-out articles were correctly routed, but the test set has only one respiratory article and labels are weak URL-family labels. No clinical or insurance-risk validity is implied.
31/37 CDC suggestions and all 16 SVI pages require review at the fixed uncalibrated 0.65 workflow threshold.
The raw cloud dashboard includes OOD SVI argmax suggestions. These are NOT valid topic labels. Join p3.document.source_kind/review_required to exclude those pages from health topic counts.
No premium, underwriting or policy decision was automated. Quote-to-policy is a documented design, as permitted by assignment section 2.2.
Supabase is AWS-hosted. Training/vectorization ran locally; cloud PostgreSQL performed actual batch model scoring/aggregation. No Azure workspace or AWS-native managed ML/stream service was used. A requirement for hyperscaler-native analytics would be a platform-scope limitation.
Original HTML and model binaries are packaged; no new binary upload to Supabase Storage is claimed. raw_locator identifies a package-relative frozen source path.

EXISTING DEPLOYMENT: DO NOT RECREATE
The existing cloud project already has Part II and Part III schemas/data. Do not rerun inherited/sql/01 or 02. They are intended for an empty database.
physical/10_cloud_verification.sql is read-only.
physical/12_research_dashboard.sql shows interpretable queues, keeping SVI methodology separate.
physical/11_pdf_provenance.sql preserves the original Part II retrieval time; it has already been applied.
physical/13_insurance_lookup_index.sql adds the verified inherited Contract account/status/date index.
physical/09_cloud_score.sql reruns the SAME frozen model's inference and refreshes its summary.
07 and 08 are retry-safe only for the unchanged frozen schema/snapshot; IF NOT EXISTS and ON CONFLICT DO NOTHING are not a model-update migration system. Use a new immutable model ID for changed data/parameters.
Keep schema/table grants restricted. No client credentials or passwords are included.

REPRODUCE FROM FROZEN INPUTS
Use Python 3.12 and a fresh virtual environment:
  python3 -m venv .venv
  .venv/bin/python -m pip install -r scripts/requirements.txt
  .venv/bin/python scripts/train_models.py
This reproduces the training/test split, evaluation, final model and clustering using the included frozen texts; it performs no network collection or cloud writes. Different BLAS/platform versions may cause tiny floating-point differences or exploratory cluster label permutations.

DATABASE IN A NEW, DISPOSABLE POSTGRESQL 17 ENVIRONMENT
For a local Docker example:
  docker run --name insurance-p3-review -e POSTGRES_HOST_AUTH_METHOD=trust -p 127.0.0.1:55438:5432 -d postgres:17
Then:
  .venv/bin/python scripts/verify_database.py
The script targets localhost port 55438 by default. It creates the course schemas in an empty database, validates the model, and builds synthetic p3bench data. If port 55438 is already used, choose a different port and set P3_DATABASE_URL accordingly. This is intended ONLY for a disposable test database, not the existing cloud project.
The script drops/recreates its own named synthetic benchmark index to reestablish the baseline; it does not remove insurance or lake tables.
Alternatively, in a NEW EMPTY Supabase project apply inherited/sql/01, 02, 03 followed by physical/07, 08, 09 and 13. Supabase supplies anon/authenticated roles and the extensions schema. Run inherited/sql/04 and physical/10 to inspect. This package's local model validation script creates the analogous local roles/schema.

SCRIPTS
train_models.py       Frozen evaluation, deployment refit and exploratory clustering.
predict_document.py   Inspect a new local document with the saved model; always requests domain review.
collect_corpus.py     New public source snapshot in a new/empty destination; never silently overwrite frozen submission.
build_payload.py      Create 08 frozen SQL from model/features. No automatic cloud deployment.
verify_database.py    Actual PostgreSQL validation and isolated synthetic benchmark.
build_figures.py      Static source/physical/workflow/model figures.
build_report.py       Word and text report from frozen evidence and figures.
requirements.txt      Exact top-level package versions used.

To collect a new snapshot (optional, not needed to reproduce this submission):
  .venv/bin/python scripts/collect_corpus.py /absolute/path/to/new_snapshot
The collector can change as publisher pages change. It intentionally keeps collection failures and uses the inherited Part II PDF for methodology-page analysis.
Do not regenerate the frozen model or seed under the same deployed model ID and then assume the cloud has been updated.

PACKAGE MAP
report        English Word and text report.
physical      Incremental SQL, complete columns/constraints, index evidence, physical diagrams and benchmark SQL.
workflow      Quote-to-policy activity figure, editable DBML and use-case documentation.
ml            Trained evaluation/deployment/clustering pipelines, portable model, features, split, metrics and charts.
lake          New raw public HTML, extracted text, source manifest and extraction lineage.
inherited     Frozen Part II SQL, complete original model and lake materials.
architecture  Updated reference architecture in SVG/PNG.
evidence      Local checks, cloud verification, exported cloud CSV and reproducibility checks.
scripts       Reproducible code; no credentials and no automatic Brightspace submission.

SUBMISSION
Upload zhang_wang_p3_su26.zip to Brightspace after reviewing the report.
This package has NOT been submitted automatically.
