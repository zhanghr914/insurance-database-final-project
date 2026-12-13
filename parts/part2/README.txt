INSURANCE ENTERPRISE HYBRID DATA ARCHITECTURE
Database Systems Project Part II
Hengrui Zhang and Boyu Wang

START HERE
1. Read report/Insurance_Project2_Report.docx.
2. Open model/Logical_Model.html for the browsable complete logical model.
3. Open model/hybrid_extension.svg for the new ER relationships, or full_model.svg for all 63 tables.
4. Review evidence/database_validation.json and evidence/cloud_verification.json.

DEPLOYED PROJECT
Supabase project ref: mdlnqiovxlfsttugiaxz
Database: PostgreSQL 17.12 as reported by the live database.
Application schemas: insurance, lake, analytics.
Storage: private insurance-lake bucket.
In Supabase Table Editor, change the schema selector from public to insurance or lake.
There are 51 inherited business tables, 12 hybrid tables, 2 views, 180 public aggregate observations and 10 cataloged cloud files.
Insurance fixture records and the claim note are synthetic and explicitly marked.

DO NOT RECREATE THE EXISTING DEPLOYMENT
01 and 02 create new schemas; they are for a new empty project. They deliberately fail rather than overwrite an existing schema.
03 is rerunnable for the unchanged frozen snapshot; it does not replace existing rows.
04 reruns 16 database integrity and integration checks in a transaction.
05 contains non-destructive demonstration queries.
06 verifies the private bucket and all 10 cloud object paths and byte sizes, then updates only the project file catalog upload status.
Object uploads and downloads use Supabase Storage dashboard/API. Never write directly to storage.objects to simulate an upload.

REPRODUCE IN AN EMPTY SUPABASE PROJECT
1. Execute SQL files 01, 02, 03 in order using the privileged SQL Editor.
2. Run 04. All 16 checks should pass.
3. Create a PRIVATE bucket named insurance-lake.
4. Upload the 10 files in lake/metadata/asset_catalog.json to the exact object paths.
   raw: 4 files; curated: 3 files; documents: 2 files; metadata: cdi_source_metadata.json.
   Other local metadata manifests are submission aids, not separate cataloged cloud objects.
5. Run 06; confirm 10 verified objects and denied anonymous schema access.
6. Use 05 for the insurance integration walkthrough.

REPRODUCIBILITY AND EVIDENCE
Frozen files and SQL reproduce this submission. Upstream public sources can change.
source_manifest.json records exact URLs, timestamps, sizes and SHA-256 hashes for acquired source files.
asset_catalog.json records the 10 upload locators and original local metadata. Its local_only statuses reflect pre-upload preparation; live status is recorded in cloud_verification.json.
download_verification.json records an actual authenticated download of the synthetic attachment and matching SHA-256. This is sampled download verification, not a full download/hash check of all objects.
Screenshots document core creation, import, tests, repeat seed, Storage and final verification.

COLLECTION AND PREPARATION SCRIPTS
Python 3.10+ is sufficient for collection; preparation also requires pypdf. Report generation requires python-docx.
Install dependencies from scripts/requirements.txt in a suitable Python environment if needed.
python scripts/collect_data.py /absolute/path/to/a/new/snapshot
The default collector destination is fresh_collection under this package, so frozen inputs are not overwritten.
Run preparation scripts only on a separate working copy; they regenerate files and will not deploy anything to Supabase automatically.
The complete DBML and Graphviz .dot files are editable model sources. SVG and HTML require no special modeling software.

SCOPE
This project prepares governed data and schema for future insurance analysis. No prediction, clinical diagnosis, personal health linkage, premium recommendation or actual business finding is claimed.
State CDI and county SVI measures remain at their original grains and periods. SVI 2022 uses ACS 2018-2022; state-relative ranks are not compared across states.
RLS is enabled on all application tables; anonymous and authenticated client roles have no application-schema grants. Privileged SQL Editor access is used for this course demonstrator.

SUBMISSION
Submit zhang_wang_p2_su26.zip to Brightspace after reviewing the report and assignment checklist.
This package has not been submitted to Brightspace automatically.
