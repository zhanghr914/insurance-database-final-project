from pathlib import Path
import json
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT

ROOT=Path(__file__).resolve().parents[1]
doc=Document();sec=doc.sections[0]
sec.top_margin=sec.bottom_margin=Inches(.7);sec.left_margin=sec.right_margin=Inches(.8)
sec.page_width=Inches(8.5);sec.page_height=Inches(11)
for name in ['Normal','Title','Subtitle','Heading 1','Heading 2','Heading 3']:
 st=doc.styles[name];st.font.name='Calibri';st.font.color.rgb=RGBColor(0,0,0)
 st.paragraph_format.space_after=Pt(6)
for e in list(doc.styles.element.iter(qn('w:pBdr'))): e.getparent().remove(e)
doc.styles['Normal'].font.size=Pt(10.5)
doc.styles['Normal'].paragraph_format.line_spacing=1.08
doc.styles['Title'].font.size=Pt(24);doc.styles['Heading 1'].font.size=Pt(16);doc.styles['Heading 2'].font.size=Pt(12)
for name in ['Heading 1','Heading 2']:doc.styles[name].paragraph_format.space_before=Pt(12)
sec.footer.paragraphs[0].alignment=2
p=sec.footer.paragraphs[0];p.add_run('Database Systems Project Part II  |  ')
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');p._p.append(fld)
for r in p.runs:r.font.size=Pt(8)
text=[]
def para(s,style=None):doc.add_paragraph(s,style);text.append(s)
def head(s):doc.add_heading(s,level=1);text.append('\n'+s+'\n')
def sub(s):doc.add_heading(s,level=2);text.append(s)
def table(headers,rows,widths=None):
 t=doc.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
 if widths:
  for c,w in zip(t.columns,widths):c.width=Inches(w)
 for c,v in zip(t.rows[0].cells,headers):c.text=v
 for row in rows:
  for c,v in zip(t.add_row().cells,row):c.text=str(v)
 for ri,row in enumerate(t.rows):
  trpr=row._tr.get_or_add_trPr()
  if ri==0:
   repeat=OxmlElement('w:tblHeader');trpr.append(repeat)
  cant=OxmlElement('w:cantSplit');trpr.append(cant)
  for c in row.cells:
   c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
   tcpr=c._tc.get_or_add_tcPr();b=OxmlElement('w:tcBorders')
   for edge in ['top','left','bottom','right']:
    el=OxmlElement('w:'+edge);el.set(qn('w:val'),'single');el.set(qn('w:sz'),'4');el.set(qn('w:color'),'D9D9D9');b.append(el)
   tcpr.append(b);m=OxmlElement('w:tcMar')
   for edge in ['top','left','bottom','right']:
    el=OxmlElement('w:'+edge);el.set(qn('w:w'),'90');el.set(qn('w:type'),'dxa');m.append(el)
   tcpr.append(m)
   if ri==0 or ri%2==0:
    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'DBEAFE' if ri==0 else 'F5F7FA');tcpr.append(sh)
   for p in c.paragraphs:
    p.paragraph_format.space_after=Pt(2);p.paragraph_format.line_spacing=1
    for r in p.runs:r.font.size=Pt(9);r.bold=ri==0
 text.append(' | '.join(headers));text.extend(' | '.join(map(str,r)) for r in rows)
 doc.add_paragraph().paragraph_format.space_after=Pt(0)
def page():doc.add_page_break()

doc.add_heading('Insurance Enterprise Hybrid Data Architecture',0)
para('Logical Schema Optimization and Unstructured Data Collection','Subtitle')
para('Database Systems CSCI GA 2433 001\nHengrui Zhang and Boyu Wang\nNovember 18 2026')
head('1 Project purpose and implemented scope')
para('We extend the insurance enterprise model from Project Part I with a small, governed data lake and a PostgreSQL logical schema deployed on Supabase. The insurer remains the business subject. Public chronic disease and socioeconomic data provide external context for future claims planning and product research. They are not individual diagnoses or insurance outcomes.')
para('The implementation preserves 51 insurance tables and adds 12 catalog and integration tables, two contextual views, 180 aggregate observations, and 10 cataloged files. Insurance example records and the claim attachment are explicitly synthetic. We do not train a prediction model, generate business findings, or change a product ratebook in this part of the project.')
table(['Assignment requirement','Implemented evidence'],[
 ['Small data lake and connection to EDA','lake folder, source manifest, file catalog, lineage and typed links to accounts, products and claims'],
 ['Logical schema creation and optimization','PostgreSQL migrations, complete logical model, dictionary and documented normalization and integrity decisions'],
 ['Suitable reference architecture','Managed relational database and private object storage with collection, governance and future consumption layers'],
 ['Cloud storage and management','Supabase PostgreSQL deployment and private insurance-lake bucket with verification evidence']],[2.1,4.8])
sub('Relationship to Part I')
para('The original account and billing, party and policy roles, producer authorization, premium attribution, payment and claim structures remain in the insurance schema. The lake schema manages external sources and files. The analytics schema exposes read-only contextual views for a privileged project operator. The name mapping in model/part1_to_postgresql.csv traces every original entity to its PostgreSQL table.')

page();head('2 Data collection and suitability')
table(['Collection','Actual scope','Business relevance'],[
 ['CDC Chronic Disease Indicators','168 state-level records for AL, GA and NY; 2019 to 2022; seven questions and two estimate types','Disease burden and modifiable risk-factor context'],
 ['CDC ATSDR SVI 2022','Three raw state county files containing 288 counties; curated selection of three counties and four measures','Socioeconomic and population-age context'],
 ['SVI methodology PDF','Official 17-page document and page-marked text derivative','Definitions, missing values, population universes and ranking limitations'],
 ['Synthetic insurance attachment','One invented text file linked to one invented claim','Demonstration of business-to-file connectivity only']],[1.65,3,2.25])
sub('Chronic disease indicator selection')
para('The CDI snapshot selects diabetes, chronic obstructive pulmonary disease, asthma, obesity, no leisure-time physical activity, current cigarette smoking and depression among adults. The source question codes are DIA01, COPD01, AST02, NPW14, NPW06, TOB04 and MEN02. Records retain original question text, year bounds, data source, estimate type, unit, confidence limits and footnotes. The selection contains 84 crude prevalence and 84 age-adjusted prevalence records. These methods are kept separate rather than averaged or silently substituted.')
sub('Social and demographic factors')
para('The curated SVI selection covers Jefferson County in Alabama, Fulton County in Georgia and Albany County in New York. It retains percentage below 150 percent of the poverty threshold, civilian unemployment percentage, percentage aged 65 or older and total population. The poverty variable is not the percentage below the standard 100 percent poverty threshold. Unemployment and age variables have different population denominators, which are recorded in indicator definitions.')
para('SVI 2022 uses ACS 2018 to 2022 five-year estimates. We retain that interval and do not label these observations as annual 2022 measurements. State-specific raw files also contain relative vulnerability ranks. Those ranks are preserved in the original files but are not loaded as comparable measures across states. The documentation distinguishes state and national ranking universes.')
sub('Coverage and limits')
para('These public aggregate sources support a small integration demonstrator. They do not contain linked insurance claims outcomes, individual heredity or complete individual lifestyle histories. Geographic associations cannot establish personal disease status or causality. The selected states and counties are convenience examples aligned with the Part I business scenarios and are not a representative insurance portfolio.')

page();head('3 Data lake organization and processing')
table(['Zone','Stored material','Control'],[
 ['raw','Original CDI JSON and three original SVI CSV files','Preserve bytes and leading-zero FIPS codes'],
 ['curated','Selected CDI CSV, selected county CSV and extracted PDF text','Explicit selection rules, source-row references and lineage'],
 ['documents','Official SVI PDF and synthetic claim note','Distinguish external methodology from claim evidence'],
 ['metadata','Source metadata and local manifests','URLs, retrieval timestamps, hashes, sizes and collection scope']],[.85,3.3,2.75])
para('A JSON envelope does not make tabular observations unstructured. The CDI JSON contains structured records; the SVI CSV files are structured tables. The PDF methodology and narrative attachment supply actual unstructured content. The PDF is stored as an original object and has a searchable text derivative with page markers. No OCR or clinical fact extraction is claimed.')
sub('Collection and transformation rules')
para('The collection script downloads public files with format checks. The CDI API request includes explicit filters and ordering; the 168-record result is below the 5,000-record request limit, so this frozen selection is not truncated. The exact request URL and retrieval time are preserved. SVI raw files are read as UTF-8 with a byte-order mark, and FIPS codes are treated as strings. County selection uses exact five-digit FIPS codes, not ambiguous names.')
para('Cleaning selects relevant columns without altering the source estimates. Numeric strings are converted to numeric database values. Source suppression or missing-value notes are retained, and SVI -999 is mapped to NULL with a reason. The current CDI selection has no missing estimates. We do not impute values, mix crude and age-adjusted methods, aggregate county percentages into states, or compute new risk scores.')
sub('Metadata and lineage')
para('DataSource identifies the publisher. Dataset defines a version and its grain. DataAsset identifies an object by bucket and path and stores media type, byte size, retrieval timestamp and SHA-256 digest. The file catalog has 10 assets: four raw files, three curated files, two documents and one source metadata file. Local manifests and normalized JSON are additional submission aids and are not all separate cloud objects.')
para('AssetLineage contains five links: CDI JSON to selected CSV, each of three SVI source files to the selected county CSV, and the methodology PDF to extracted text. IngestionRun records source rows read and observation rows loaded. The three SVI runs read 67, 159 and 62 county rows and each emits four observations from one selected county. These counts describe processing, not sample sizes.')

page();head('4 Logical schema and normalization')
sub('Database target and Part I conversion')
para('The target is PostgreSQL on Supabase. We convert SQL Server bracketed identifiers to schema-qualified snake_case names, NVARCHAR to PostgreSQL VARCHAR or TEXT, and DECIMAL to the equivalent exact numeric type. Part I DATETIME2 values become timestamp without time zone because no source timezone is established. Newly collected retrieval and ingestion timestamps use timestamptz. Existing BIGINT identifiers and business unique keys are retained; this project uses explicit deterministic fixture IDs rather than adding unnecessary identity behavior.')
sub('Functional dependencies and normal forms')
para('The operational model retains explicit bridge tables for many-to-many relationships. For example, ContractPartyRole associates a policy, party and role over a validity period; BenefitPartyRole separately models benefit-level participation. A policy owner, payer and insured are not stored as one ambiguous customer field. Employer membership, premium components and producer attribution retain their own grains and histories.')
para('In the extension, source_id determines publisher and landing URL; dataset_id determines version, grain and scope; asset_id determines object location and integrity metadata; indicator_id determines the measure definition and unit; geo_id determines geographic identity and level. Those facts are stored once in their owning entities. Observations reference them, avoiding repeated publisher, filename, measure label and geography descriptions.')
para('The observation candidate key is dataset, indicator, geography, period start, period end, estimate type and population group. Value and confidence limits describe that complete grain. The dataset-specific source-row key is also unique. This avoids partial dependencies on only state and year and keeps different versions or estimation methods distinct. The design normalizes descriptive facts and association tables toward 3NF. Two controlled redundancies remain: dataset_id accompanies asset_id to enforce the composite asset-to-dataset foreign key and dataset-wide observation uniqueness; state codes accompany county identity to validate FIPS shape and support explicit mapping. Zone also mirrors the path prefix for catalog usability. These are documented integrity and navigation tradeoffs, not a claim of strict 3NF for every physical relation. The inherited model has not been mechanically proven against every possible business dependency.')
table(['Decision','Reason and resulting behavior'],[
 ['Separate datasets and files','A versioned dataset can contain several files without repeating its business definition'],
 ['Separate indicators and observations','Definitions and units are centrally maintained; measurements reference a complete grain'],
 ['Separate public geography from sales hierarchy','County and state FIPS are not treated as Part I producer territories'],
 ['Use typed bridge tables','Account, product and claim links have enforceable foreign keys'],
 ['Keep binary and narrative objects in Storage','Relational tables carry locators and metadata, while source files remain retrievable']],[2.05,4.85])

page();head('5 Integrity and access optimization')
sub('Enforced business and temporal constraints')
para('The migrated schema adds checks for positive validity intervals, percentages within 0 to 100, nonnegative monetary amounts and positive payment applications. PostgreSQL GiST exclusion constraints with btree_gist reject overlapping intervals at four documented grains: same employer and person membership; account, line and employee-class billing route; writing number and SitCode; and benefit and premium code. Date ranges are inclusive at the start and exclusive at the end, with NULL end representing an open interval. Concurrent work for different employers remains possible.')
para('The lake schema enforces source and dataset identities, object locator uniqueness, FIPS shape, observation grain and source-row uniqueness. A composite foreign key ensures that an observation asset belongs to its stated dataset. A trigger checks that indicator and dataset sources match and that percentage and rank values respect their units. NULL estimates require an explanation. Confidence bounds must be ordered when both are present.')
sub('Indexes and storage choices')
para('Foreign-key columns in the inherited model receive indexes to support joins and parent-row validation. The new observation index begins with geography and period end, followed by indicator and estimate type, matching the contextual lookup. Other new indexes support source, dataset, lineage and typed-link joins. Primary and unique keys already create their own supporting indexes. At this demonstrator scale, no measured speedup is claimed and no partitioning or denormalized risk table is justified.')
sub('Access boundaries')
para('All 63 application tables have row-level security enabled. The three application schemas and their objects are not granted to PUBLIC, anon or authenticated. There are no broad client policies. A privileged project operator uses the SQL editor. The two views use security_invoker so future access checks follow the querying user. Storage uses a private bucket and authorized dashboard access. A production app would require explicitly designed user roles and policies; this submission does not expose a public insurance API.')
sub('Rules retained for later operational implementation')
para('The original report contains additional cross-row rules, including active license validation, rider-plan compatibility, benefit-party period containment, commission split finalization, payment balance limits and hierarchy cycle prevention. They remain business requirements; this implementation does not claim to enforce every production rule. The Part II verification targets the implemented database constraints and the new hybrid-data connections. Metadata is writable only by the privileged operator; a production service would also need immutable version policies and transactional upload reconciliation.')

page();head('6 Structured and unstructured data integration')
table(['Insurance entry point','Implemented relationship','Future use'],[
 ['Employer account','Account → AccountGeography → Geography → Observation → Indicator and Dataset','Find contextual state or county factors for a clearly defined group'],
 ['Insurance product','ProductPlan → ProductDataset → Dataset → DatasetDocument → DataAsset','Retrieve research inputs and supporting methodology for product review'],
 ['Insurance claim','Claim → ClaimDocument → ClaimDocumentAsset → DataAsset','Locate a private supporting file using a validated relational link']],[1.25,3.25,2.4])
para('The account mapping explicitly includes county and state rows. Geography is never inferred from a producer hierarchy. The account_health_context view returns separate observations at their original levels and periods. It uses interval overlap to expose candidate context, not a full temporal-compatibility or point-in-time prediction rule. A real analytical pipeline must select a justified reference period, population and publication cutoff before using those rows.')
sub('Concrete walkthrough')
para('Synthetic Employer NY has account_id 3 and explicit mappings to state 36 and county 36001. A state-level query for 2022 returns the original CDI measures with CRDPREV and AGEADJPREV labels intact. A separate county query returns the four SVI estimates for the full 2018 to 2022 ACS period. The system can trace each result to its original asset, source URL and file hash. It does not interpret the employer population as having the same disease prevalence as the state.')
para('Synthetic policy DEMO-POL-001 and claim DEMO-CLM-001 are linked to documents/synthetic_claim_note.txt through the original ClaimDocument entity and the new typed bridge. The attachment is explicitly invented and contains no diagnosis or actual medical evidence. The separate SVI PDF is associated with the external dataset as methodology; it is not linked to the claim as if it were patient documentation.')
sub('How future insights would feed the EDA')
para('A future claims-planning process could combine authorized insurance exposure and claims histories with geographically and temporally compatible external factors to estimate aggregate service demand. Product researchers could use the registered datasets and methodology to investigate coverage needs, then document a reviewed product change in ProductGuideline or a versioned ratebook reference. Any later prediction output should carry a model version, input dataset versions, evaluation results and an approved use. No such output is fabricated in this submission.')
para('The demonstration SQL provides product-to-document retrieval, separate state and county context lookups, claim-file retrieval and source-lineage tracing. Query results show connectivity and data management capability, rather than a new finding about disease or insurance losses.')

page();head('7 Reference architecture and governance')
doc.add_picture(str(ROOT/'model/architecture.png'),width=Inches(6.6))
para('Figure 1  Implemented data collection and storage layers with future insurance consumption shown by a dashed connection.')
para('Business owners define suitable claims-planning and product-research uses. The collection application validates public files and records provenance. PostgreSQL holds the operational EDA, standardized observations and catalog. Private object storage retains source and narrative files. This division keeps relational integrity close to business facts and preserves flexible source formats without forcing entire documents into business rows.')

page();head('8 Cloud implementation and validation')
para('The hosted project is mdlnqiovxlfsttugiaxz on Supabase. We use its managed PostgreSQL database and private insurance-lake Storage bucket. The project existed before deployment; the database inventory showed no application tables. Deployment used the SQL editor for the ordered migrations and frozen data seed, and the Storage dashboard for file upload. No database password, API secret or signed access URL is included in the submission.')
cloudfile=ROOT/'evidence/cloud_verification.json'
cloud=json.loads(cloudfile.read_text()) if cloudfile.exists() else None
para('All 10 cataloged cloud objects were verified against Storage paths and byte sizes. The private bucket setting and denied anonymous schema access were also checked. The synthetic attachment was downloaded through the authorized dashboard and its SHA-256 matched the packaged original. This is a sampled content check, not a byte-for-byte download verification of every cloud object.')
para('Database verification produced 16 passing checks. The seed was run a second time without increasing observation or asset counts, demonstrating retry behavior for the frozen snapshot. Tests execute invalid inserts in caught subtransactions, so rejected test records do not remain in the business data.')
table(['Verification group','Actual evidence'],[
 ['Model and protection','51 business tables, 12 hybrid tables, RLS enabled on all 63'],
 ['Data and relationships','180 observations, 10 catalog assets, 5 lineage links, 2 methodology links and 1 synthetic claim-file link'],
 ['Invalid inputs rejected','Duplicate observations, invalid periods, overlapping membership, orphan documents, invalid percentages, inconsistent sources and unexplained missing estimates'],
 ['Reproducibility','Frozen seed remains at 180 observations and 10 assets after repeat execution'],
 ['Cloud objects','See cloud_verification.json and Storage screenshots for actual object count, byte-size checks and download verification']],[1.7,5.2])
sub('Governance across the data lifecycle')
para('Data stewards review source definitions and collection scope; insurance analysts review business applicability; the project operator controls uploads and schema changes. Public statistics and synthetic examples are separated from any future real customer information. Dataset versions, hashes and file provenance support reproducibility. RLS, private storage and restricted schema grants limit access. A production retention policy would need business and legal approval; no unapproved automatic deletion schedule is implemented.')
para('In DIKW terms, the raw files are data; standardized observations and definitions provide information; tested and reviewed analytical relationships would contribute knowledge; and accountable business decisions would apply that knowledge. The latter two stages are future work. Reviews must consider ecological bias, geographic proxies, population mismatch and uneven source coverage before any insurance decision use.')
sub('Validation limits')
para('Passing integrity tests establishes the behaviors tested, not clinical accuracy, actuarial validity or production readiness. SVI margins of error remain in the raw files but are not imported into the current observation model. Source releases and coverage differ. A production system needs publication-date controls, role-specific policies, restore testing, automated ingestion, monitoring and an independent analytical evaluation.')

page();head('9 Reproduction and submission guide')
para('For a new empty Supabase project, apply sql/01_insurance_core.sql, then 02_hybrid_extension.sql, then 03_load_data.sql. The first two migrations intentionally create new schemas and are not destructive reset scripts. Do not rerun them against the already deployed project. The seed is rerunnable for this unchanged frozen snapshot. Run 04_validation.sql to verify the database and use 05_demonstration_queries.sql for the walkthrough.')
para('Create a private insurance-lake bucket and upload the 10 cataloged files using the exact object paths in lake/metadata/asset_catalog.json. After uploading, run the separate cloud verification SQL. Storage system tables are read for verification only; object creation, download and removal use the Storage interface or API. The supplied collection script can retrieve a new public snapshot into a separate directory. Reproducing this submission uses the frozen files and SQL, because upstream releases may change.')
table(['Package area','Contents'],[
 ['report','This Word report and a plain-text copy'],
 ['sql','Core schema, hybrid extension, frozen data load, tests, demonstration and cloud verification'],
 ['model','Complete DBML, HTML dictionary, CSV dictionary, SVG ER diagrams, editable Graphviz sources and Part I traceability'],
 ['lake','Frozen source files, curated data, documents, metadata and catalogs'],
 ['scripts','Collection and preparation scripts plus dependency notes'],
 ['evidence','Cloud screenshots, exported validation results and data profiles']],[1.1,5.8])
sub('References')
refs=[
 '[1] NYU Database Systems Project Part II. Logical Schema Optimization and Unstructured Data Collection. Due November 19 2026. Supplied assignment, sections 2 to 4.',
 '[2] Project Part I team submission. Insurance Enterprise Data Model report, ER diagrams and SQL Server import script. Hengrui Zhang and Boyu Wang.',
 '[3] CDC. U.S. Chronic Disease Indicators. Dataset hksd-2xuw. https://data.cdc.gov/Chronic-Disease-Indicators/U-S-Chronic-Disease-Indicators/hksd-2xuw . Exact API query, retrieval timestamp and source metadata are in the manifest.',
 '[4] CDC ATSDR. SVI data download. https://svi.cdc.gov/dataDownloads/data-download.html . Alabama, Georgia and New York state county CSVs for 2022; exact URLs are in the manifest.',
 '[5] CDC ATSDR. SVI 2022 Documentation, May 17 2024. https://svi.cdc.gov/map/data/docs/SVI2022Documentation_5.17.2024.pdf . Local original and page-marked derivative included.',
 '[6] Supabase. Database overview. https://supabase.com/docs/guides/database/overview . Storage buckets. https://supabase.com/docs/guides/storage/buckets/fundamentals . Storage schema. https://supabase.com/docs/guides/storage/schema/design .',
 '[7] PostgreSQL. Constraints and range types. https://www.postgresql.org/docs/current/ddl-constraints.html and https://www.postgresql.org/docs/current/rangetypes.html .'
]
for s in refs:para(s)
doc.core_properties.title='Insurance Enterprise Hybrid Data Architecture'
doc.core_properties.author='Hengrui Zhang and Boyu Wang'
doc.core_properties.subject='Database Systems Project Part II'
doc.save(ROOT/'report/Insurance_Project2_Report.docx')
(ROOT/'report/Insurance_Project2_Report.txt').write_text('\n\n'.join(text))
print('Report saved')
