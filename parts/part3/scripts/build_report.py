from pathlib import Path
import json,csv,zipfile,xml.etree.ElementTree as ET,statistics
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
R=Path(__file__).resolve().parents[1]
m=json.loads((R/'ml/metrics.json').read_text());b=json.loads((R/'evidence/benchmark.json').read_text());cl=json.loads((R/'ml/clustering.json').read_text());cloud=json.loads((R/'evidence/cloud_verification.json').read_text())
doc=Document();s=doc.sections[0];s.page_width=Inches(8.5);s.page_height=Inches(11)
s.top_margin=s.bottom_margin=s.left_margin=s.right_margin=Inches(1)
for name in ['Normal','Title','Heading 1','Heading 2','Caption','Header','Footer']:
 style=doc.styles[name];style.font.name='Times New Roman';style.font.color.rgb=RGBColor(0,0,0)
 style.font.size=Pt(12 if name=='Normal' else 18 if name=='Title' else 15 if name=='Heading 1' else 13 if name=='Heading 2' else 10)
 style.paragraph_format.space_after=Pt(6);style.paragraph_format.line_spacing=1.1
 rf=style.element.get_or_add_rPr().get_or_add_rFonts()
 for attr in list(rf.attrib):
  if attr.endswith('Theme'):del rf.attrib[attr]
 for attr in ['ascii','hAnsi','eastAsia','cs']:rf.set(qn('w:'+attr),'Times New Roman')
for name in ['Heading 1','Heading 2']:doc.styles[name].paragraph_format.keep_with_next=True
for border in doc.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):border.set(qn('w:val'),'nil')
head=s.header.paragraphs[0];head.text='DATABASE SYSTEMS  /  PROJECT PART III';head.style='Header'
foot=s.footer.paragraphs[0];foot.text='Hengrui Zhang and Boyu Wang';foot.style='Footer'
tab=OxmlElement('w:ptab')
for a,v in [('alignment','right'),('relativeTo','margin'),('leader','none')]:tab.set(qn('w:'+a),v)
foot.add_run()._r.append(tab);field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');foot._p.append(field)
plain=['Insurance Data Architecture and Document Analytics'];notes=[]
def p(t,source=None):
 para=doc.add_paragraph(t);plain.append(t)
 if source:
  notes.append(source);rn=para.add_run();el=OxmlElement('w:footnoteReference');el.set(qn('w:id'),str(len(notes)));rn._r.append(el);rn.font.superscript=True
 return para
def h(t):doc.add_heading(t,level=1);plain.extend(['',t.upper(),''])
def page(t):
 h(t);doc.paragraphs[-1].paragraph_format.page_break_before=True
def table(headers,rows,widths=None):
 t=doc.add_table(rows=1,cols=len(headers));t.style='Table Grid';t.autofit=False
 for i,head in enumerate(headers):t.rows[0].cells[i].text=str(head)
 for row in rows:
  cells=t.add_row().cells
  for i,val in enumerate(row):cells[i].text=str(val)
 for ri,row in enumerate(t.rows):
  cant=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(cant)
  for i,cell in enumerate(row.cells):
   if widths:cell.width=Inches(widths[i])
   for para in cell.paragraphs:
    para.paragraph_format.space_after=Pt(4);para.paragraph_format.line_spacing=1.0
    for run in para.runs:run.font.name='Times New Roman';run.font.size=Pt(10.5);run.bold=ri==0
   if ri==0:
    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E8EDF1');cell._tc.get_or_add_tcPr().append(sh)
  if ri==0:
   repeat=OxmlElement('w:tblHeader');row._tr.get_or_add_trPr().append(repeat)
 plain.append(' | '.join(headers));plain.extend(' | '.join(map(str,x)) for x in rows)
 return t
def fig(rel,caption,width=6.3):
 para=doc.add_paragraph();para.alignment=WD_ALIGN_PARAGRAPH.CENTER;para.add_run().add_picture(str(R/rel),width=Inches(width));para.paragraph_format.space_after=Pt(3)
 para=doc.add_paragraph(caption,style='Caption');plain.append(caption+' ['+rel+']')

# Explicit page structure makes the submitted report easy to review.
doc.add_paragraph('Insurance Data Architecture\nand Document Analytics',style='Title')
p('Database Systems Project Part III\nCSCI-GA.2433-001\nHengrui Zhang and Boyu Wang\nDecember 2, 2026')
h('1  Implemented result and scope')
p('We extend the Part II insurance architecture with a deployed physical design and a reproducible public-health document analytics workflow. PostgreSQL 17.12 runs both in a local Docker test environment and in the existing Supabase project. The submission adds seven protected tables, two SQL inference views and one materialized summary, while retaining the 51 insurance tables, 12 lake tables and 180 public aggregate observations.')
p('The machine learning task is editorial topic routing for product researchers. A TF-IDF logistic regression model is trained on CDC article text; K-means also analyzes the actual SVI methodology PDF retained from Part II. Neither model predicts individual disease, insurance losses or premiums. This is a deliberate response to the data available: the Part II statistics cover only 12 state/year combinations, three curated counties, and no linked claims outcomes.', 'Hengrui Zhang and Boyu Wang, Insurance Enterprise Hybrid Data Architecture, Database Systems Project Part II, November 18, 2026, sections 2, 6, and 8; supplied team report.')
p('The Part III specification requires physical design and deployment, quote-to-policy workflow documentation, trained learning algorithms, a growing lake, a refined reference architecture and cloud analytics. Our workflow is documented rather than implemented as a live application, as permitted by section 2.2.', 'Jean-Claude Franchitti, Database Systems Project Part III: Logical Schema Optimization and Machine Learning Model Creation (New York University, due December 3, 2026), sections 2-4; supplied assignment PDF.')
table(['Measured result','Evidence'],[['53 SQL predictions agree with Python','Maximum probability difference: 5.55e-16'],['Held-out routing: 11/11 correct','Small weakly labeled test set; respiratory support = 1'],['200,000 synthetic rows benchmarked','Index and summary tests preserve exact results'],['Cloud work actually executed','Supabase SQL inference, persistence and aggregation']], [3.25,3.25])
p('The cloud implementation uses an AWS-hosted managed PostgreSQL platform through Supabase. No Azure workspace, AWS-native ML service or streaming system was provisioned. Training and text vectorization ran locally; cloud inference consumes frozen feature vectors. This distinction is preserved throughout the report.')

page('2  Business use cases and value')
table(['Horizon / use case','Value and decision','How success is evaluated'],[
 ['Short: document routing','Organize health literature for product researchers; keep source traceability.','Grouped macro F1, accuracy, reviewer workload and source retrieval.'],
 ['Medium: product research','Compare document themes with existing products and appropriately scoped public statistics.','Analyst relevance judgments, coverage, refreshed source versions; not modeled revenue.'],
 ['Long: claims/service planning','With authorized linked exposure/outcome data, investigate aggregate demand models.','Time-based validation, baseline error, drift and actuarial review. Not implemented.']], [1.5,2.55,2.45])
p('We prioritize ideas using five dimensions: a named business decision, available and compatible data, ability to measure an outcome, implementation effort, and governance risk. Document routing is feasible now and has a reviewable output. Disease forecasting and rate revision lack adequate outcomes, representative samples and actuarial validation, so they remain future work rather than invented findings.')
p('The workflow-based application has three use cases: request an itemized quote; accept a valid quote version and submit an application; and complete underwriting and issue a policy when issue conditions are met. Actors are the customer or employer representative, workflow service, underwriter and payment provider. workflow/use_cases.txt specifies preconditions, normal flows, alternatives, postconditions and transaction requirements.')
p('Quote and policy are separate business objects. Proposed Quote, QuoteVersion, QuoteCoverage and Application entities are provided in workflow/quote_policy.dbml. A quote records a product, cover breakdown, currency, ratebook version and expiry. Changes create a new version. An application retains the exact accepted version; a declined, abandoned or expired quote does not create an active contract.')
p('Issuance would be one future application transaction: create the Contract, owner/payer roles, benefits, insured-party roles, premium components and status event, and bind the unique Application to that contract. An idempotency key prevents duplicate issuance on retry. Employer eligibility uses effective-dated AccountMember records. A trust payer is distinct from a human owner or insured. Payment references are retained without adding card or banking details.')
p('A walkthrough checks an employee adding spouse cover: a revised rider creates version 2; expired version 1 requires a requote; accepted version 2 becomes pending; missing underwriting data returns to collection; approval and the required payment condition allow issue; a retry returns the same contract. This walkthrough validates the documented design, not a running application.')

page('3  Quote-to-policy activity flow')
fig('workflow/quote_to_policy.png','Figure 1. Activity flow with actor swimlanes. Exception outcomes return to the appropriate earlier step.',6.25)
p('The future service must validate rider-plan compatibility, benefit-party period containment and active role rules transactionally. Some cross-row rules inherited from Part I remain application requirements. Public-document topic suggestions have no path to automatic personal underwriting or pricing decisions.')

page('4  Physical database design')
p('PostgreSQL remains the Part II target. Seven p3 tables store public text/provenance, model versions, parameters, sparse features, predictions and a link to ProductPlan. Composite keys preserve model/document/term and model/class grains; foreign keys and domain checks protect integrity. A new Contract account/status/date covering index supports policy browsing; a partial prediction index supports review queues. Full models, columns and constraints accompany the SQL.')
fig('physical/physical_extension.png','Figure 2. Selected relationships and derived flows; complete constraints are supplied separately.',5.5)
table(['Choice','Reason and cost'],[
 ['GIN text index on document body','Supports English lexeme search; adds build/storage/update work. No measured search speedup claimed at 53 texts.'],
 ['Composite feature index with INCLUDE','Supports model/term lookup while carrying document/value columns; benchmark plans and write costs should be revisited as volume grows.'],
 ['Inherited Contract lookup','Composite account/status/issue-date index supports ordered policy browsing. Existing FK indexes remain; the one-row fixture establishes no speedup.'],
 ['Materialized topic summary','Avoids repeated dashboard aggregation; must refresh after scoring. It is a snapshot, not automatically current.']], [2.1,4.4])

page('5  Optimization evidence and tradeoffs')
p('A controlled local PostgreSQL 17.12 experiment uses 200,000 deterministic synthetic policy rows in the isolated p3bench schema. These records are not customer data and are never used to train the document models. Each query was measured with seven repeated EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) plans. Times are warm, environment-specific database execution times, not network latency or production service guarantees.', 'PostgreSQL Global Development Group, PostgreSQL 17 Documentation, "Using EXPLAIN," accessed December 2, 2026, https://www.postgresql.org/docs/17/using-explain.html.')
fig('physical/performance_comparison.png','Figure 3. Controlled local timings; logarithmic axes. Synthetic load remained local.',5.3)
table(['Workload','Baseline median','Optimized median','Change'],[
 ['Active policies by account',f"{b['baseline_index']['median_ms']:.3f} ms",f"{b['optimized_index']['median_ms']:.3f} ms",'Partial covering index'],
 ['Product/year aggregate',f"{b['baseline_aggregation']['median_ms']:.3f} ms",f"{b['materialized_read']['median_ms']:.3f} ms",'Read stored summary']], [2.2,1.2,1.2,1.9])
p(f"The selective index is (account_id, issued_at DESC, policy_id DESC) INCLUDE(premium) WHERE status='active'. Baseline and optimized ordered results agree exactly. The aggregation produces 500 product/year groups; stored and recomputed results also agree. Refresh took {b['refresh_ms']:.2f} ms in this run. The index uses {b['partial_index_bytes']:,} bytes and the summary including indexes uses {b['materialized_total_bytes']:,} bytes. Source plans and all timings are retained in evidence/benchmark.json.")
p('The deployed p3.topic_dashboard refreshes after scoring; the synthetic summary remains local. Materialization adds storage, refresh work and possible staleness. Partitioning is unjustified for 53 texts and 180 observations. CLUSTER adds rewrite, locking and maintenance costs without a demonstrated need.', 'PostgreSQL Global Development Group, PostgreSQL 17 Documentation, "Materialized Views," accessed December 2, 2026, https://www.postgresql.org/docs/17/rules-materializedviews.html.')

page('6  Data lake extension and provenance')
p('The frozen Part II lake is retained under inherited/lake. New collection adds 37 CDC HTML articles: 14 diabetes-family pages, nine asthma/COPD-family pages and 14 physical-activity/tobacco-family pages. A bounded link traversal starts from recorded seeds, stays within the selected CDC URL families, removes exact text duplicates and stops at the per-family cap. The 37 pages are a convenience corpus, not a representative sample of health or insurance documents. Two attempted seed URLs returned 404 and are retained in acquisition_failures.json.')
p('Original response bytes, source URL, retrieval time, content hash, extraction hash and article title are recorded in corpus_manifest.json. Extraction uses article/main content, removes navigation, scripts and auxiliary rails, and retains substantive headings, paragraphs and list items. The classifier receives extracted body text, not URL, filename, title metadata or the weak label column. Frozen inputs reproduce this submission; a later web collection can differ.', 'Centers for Disease Control and Prevention, public Diabetes, Asthma, COPD, Physical Activity, and Tobacco article families, collected December 2, 2026; exact document URLs, hashes and timestamps are recorded in lake/metadata/corpus_manifest.json. Representative source: https://www.cdc.gov/diabetes/about/index.html.')
p('The original 17-page SVI methodology PDF from Part II is genuinely unstructured material. Sixteen pages contain at least 60 extracted words; the short third page is excluded by the fixed length rule. Each retained page has a page identifier and all belong to source group SVI2022. These are 16 text units from ONE document, not 16 independent reports. They are used in exploratory clustering and out-of-domain scoring, never in supervised train/test evaluation.', 'CDC/ATSDR, CDC SVI 2022 Documentation, May 17, 2024, original PDF retained from Part II, https://svi.cdc.gov/map/data/docs/SVI2022Documentation_5.17.2024.pdf.')
table(['Area','New or retained contents'],[
 ['lake/raw/web','37 original HTML responses'],['lake/curated','Extracted article text and combined document records'],['lake/metadata','URL/hash manifest, extraction lineage and collection failures'],['ml','Frozen split, trained pipelines, portable parameters, features and results'],['inherited/lake','Part II original statistics, methodology PDF, text derivative and catalogs']], [1.7,4.8])
p('The one synthetic claim note from Part II is retained as an integration example and is excluded from training. It contains no genuine diagnosis or outcome label. New raw HTML and model binaries are packaged locally; original binary uploads to Supabase Storage are not claimed for Part III. Cloud p3.document contains the extracted text and source hash; raw_locator is a package-relative path, not a signed cloud URL.')

page('7  Machine learning method and evaluation design')
p('Supervised task: route an article to diabetes, respiratory or lifestyle research. The labels are weak editorial labels inferred from publisher URL families, not expert annotations, patient diagnoses or disease-risk outcomes. One article is one evaluation sample. An unlabeled TF-IDF cosine screen groups near-duplicate articles at similarity 0.80 so close copies cannot cross the train/test boundary. The screen finds one connected pair. GroupShuffleSplit with seed 2433 freezes 26 training and 11 test articles; the group overlap is zero.')
p('All predictive vocabulary and inverse-document-frequency fitting occurs inside the training pipeline. Three-fold StratifiedGroupKFold on the training subset compares a majority baseline, Multinomial Naive Bayes (alpha = 1) and logistic regression (C = 1, maximum 2,000 iterations). Each fold learns its own vectorizer. The held-out set is used for final evaluation, not hyperparameter or threshold selection.', 'scikit-learn developers, "Common Pitfalls and Recommended Practices," accessed December 2, 2026, https://scikit-learn.org/stable/common_pitfalls.html.')
p('Features use English stop words, unigrams/bigrams, sublinear term frequency, maximum document frequency 0.95 and L2 normalization. Text becomes a sparse numerical matrix; the raw JSON/CSV files are not relabeled as unstructured data.', 'scikit-learn developers, "Feature Extraction," section on text feature extraction, accessed December 2, 2026, https://scikit-learn.org/stable/modules/feature_extraction.html#text-feature-extraction.')
table(['Candidate','Training CV mean macro F1','Role'],[
 ['Majority',f"{m['cv']['majority']['cv_macro_f1_mean']:.3f}",'Trivial baseline'],['Naive Bayes',f"{m['cv']['naive_bayes']['cv_macro_f1_mean']:.3f}",'Predictive comparison'],['Logistic regression',f"{m['cv']['logistic_regression']['cv_macro_f1_mean']:.3f}",'Preselected portable deployment model']], [1.7,2.15,2.65])
p('Naive Bayes scores higher in training cross-validation. Logistic regression was preselected for interpretable learned weights and direct SQL deployment, not because it wins every metric. We retain this tradeoff rather than describing it as the best-performing algorithm. No architecture or hyperparameter search is performed on the test set.')
p('After frozen evaluation, a separate deployment pipeline is refitted on all 37 CDC articles. Its 8,504 vocabulary terms, three intercepts and 25,512 coefficients are exported. evaluation_pipeline.joblib preserves the training-only fit; deployment_pipeline.joblib is the later refit. Reported holdout metrics belong to the former, not to fitting the final model on its own training data. Load pickle/joblib files only from a trusted copy of this package.')

page('8  Supervised results and review workload')
fig('ml/confusion_matrix.png','Figure 4. Held-out support: five diabetes, five lifestyle and one respiratory article.',4.6)
p(f"The evaluation model classifies all 11 held-out articles correctly: accuracy {m['test_accuracy']:.3f}, macro F1 {m['test_macro_f1']:.3f}. The majority baseline accuracy is {m['majority_test_accuracy']:.3f} and macro F1 is {m['majority_test_macro_f1']:.3f}. With no observed test errors, an empirical bootstrap is degenerate. A document-level Wilson 95% accuracy interval is approximately 0.741-1.000 under independent, representative-sample assumptions, which this convenience corpus only imperfectly satisfies.")
p('These results demonstrate a narrow editorial routing task. Similar publisher style, prominent topic vocabulary and weak labels make the task easier than heterogeneous insurance correspondence. Respiratory test support of one cannot establish reliable class performance. External publishers, expert labels and a larger prospectively frozen test set are needed before wider use. No clinical accuracy, financial benefit or saved staff time has been measured.')
p('For deployment, a model probability below 0.65 sends a suggestion to review; every SVI page is also forced to review because methodology is outside the three trained classes. The threshold is fixed as a workflow setting and is not calibrated on the test set. Of 37 CDC articles, 31 require review and six exceed the threshold. All 16 methodology pages require review. A softmax argmax on those pages is not a valid methodology label and must not be treated as a health-topic finding.')
p('Business implication: start with searchable research queues and human review rather than automatic operational decisions. Review counts measure the current proposed workload, not error detection quality. Future evaluation should measure analyst relevance, multi-topic ambiguity and review time with independent annotations.')

page('9  Analysis of Part II unstructured material')
p('K-means clusters all 53 text units, including the 16 pages from the actual Part II SVI PDF. This directly analyzes retained unstructured material rather than merely storing it. A separate vectorizer uses minimum document frequency 2. We compare k = 2 through 6 using in-sample cosine silhouette and select six clusters, the best within that bounded candidate range. Silhouette is 0.174, indicating only modest separation; this is exploratory organization, not a validated latent disease structure.')
table(['Cluster','Units / SVI pages','Representative terms'],[[str(x['cluster']),f"{x['document_count']} / {x['part2_pdf_pages']}",', '.join(x['top_terms'][:5])] for x in cl['clusters']], [0.7,1.5,4.3])
p('Six SVI pages form a geography/ranking-oriented cluster and ten form an ACS/variable-definition cluster. Researchers can distinguish contextual methodology from patient-education articles. A diabetes-oriented cluster also contains COPD text, illustrating imperfect semantic separation. A small physical-activity benefits cluster reflects repeated article structure, not a new medical discovery.')
p(f"Across five alternative random seeds, adjusted Rand agreement with the reference clustering ranges from {min(cl['stability_ARI']):.3f} to {max(cl['stability_ARI']):.3f} (mean {statistics.mean(cl['stability_ARI']):.3f}). Stability is moderate. These pages share one source document; no page-level independence or out-of-sample clustering accuracy is claimed.")
fig('ml/cluster_sizes.png','Figure 5. Counts are text units, not independent people or disease cases.',4.15)

page('10  Cloud inference and enterprise integration')
p('Supabase project mdlnqiovxlfsttugiaxz stores the public text, sparse features, weights and outputs in p3. All seven new tables have RLS, with no anonymous/authenticated schema grants. The SQL Editor executed imports, inference, prediction storage, product linkage and summary refresh. Supabase documents AWS hosting; no specific project region is inferred.', 'Supabase, "Available Regions," accessed December 2, 2026, https://supabase.com/docs/guides/platform/regions; and "Database," https://supabase.com/docs/guides/database/overview.')
p('For each class c, SQL computes z(c) = intercept(c) + sum(TF-IDF(j) x weight(c,j)). It subtracts the maximum class logit before exponentiating and divides by the sum of exponentials. Thus cloud inference is numerically stable softmax over the actual learned weights. Python performs extraction and TF-IDF preprocessing; a new text must first use the saved vectorizer. This is batch model inference, not training in the cloud or an HTTP prediction API.')
table(['Cloud check','Observed result'],[['PostgreSQL version','17.12'],['Documents / sparse feature rows','53 / 13,559'],['Coefficients / predictions','25,512 / 53'],['Python/cloud classification and review parity','53 of 53; max probability error 5.55e-16'],['Inherited tables / observations','51 insurance, 12 lake; 180 observations'],['Source PDF pages requiring review','16 of 16']], [3.3,3.2])
fig('ml/cloud_routing_review.png','Figure 6. CDC articles only; the 16 out-of-domain SVI pages are excluded.',4.6)
p('p3.product_research_run links the model to an existing product as research_only. The raw dashboard includes OOD argmax suggestions: filter source_kind and review_required before interpreting counts. Cloud CSV/JSON preserve the observed results. No customer decision or ratebook is changed.')

page('11  Reference architecture and growth')
fig('architecture/reference_architecture.png','Figure 7. Implemented batch architecture; the quote-to-policy application is a design.',5.7)
p('Business domain: product researchers review document queues; operations staff use the separate quote-to-policy design. Application domain: bounded collection, deterministic extraction, grouped evaluation, frozen training artifacts and cloud batch scoring form the implemented workflow. DIKW domain: original texts are data; source-linked features and standardized outputs are information; analyst-tested interpretations can contribute knowledge; approved business decisions require accountable review.')
p('Infrastructure domain: frozen local lake files and the retained private Part II Storage coexist with managed PostgreSQL. SQL aggregates and exported charts present results. This uses cloud analytical processing on an AWS-hosted managed platform through Supabase; it is not a distributed big-data benchmark, Azure analytics deployment or AWS-native managed ML job. If the course interprets section 3.5 as requiring a hyperscaler-native analytics service, that remains an explicit platform-scope limitation rather than a deployment claim.')
p('Growth design: collect new document versions without overwriting source bytes; record extraction and model versions; schedule bounded batch jobs; replace manual SQL imports with authenticated batch loading; monitor vocabulary coverage, topic drift and review rate; refresh summaries after successful scoring. Benchmark partitioning or distributed compute as volumes grow. Streaming has no demonstrated need for this corpus.')

page('12  Governance, validation and reproduction')
p('Data governance separates public literature, aggregate health context and synthetic insurance fixtures. Neither a state prevalence nor a document topic establishes a customer diagnosis. Maintain publisher attribution, source versions, hashes and period/geographic definitions. The SVI PDF retains its 2018-2022 ACS interpretation; no county-to-state label duplication or cross-state rank comparison is introduced.')
p('The privileged project operator controls schema changes and imports. RLS is enabled and client schema access is denied; there is no public insurance API. A future application needs reviewed role policies, upload reconciliation, tested recovery, retention decisions and audit logging. Frozen model versions link to parameters and evaluation. The fixed review rule rejects automatic use of out-of-domain methodology pages. Review and calibration remain future evaluation tasks.')
p('Verification includes the 16 inherited Part II integrity checks and 14 Part III/local checks, all passing. The latter include Python/SQL parity, foreign-key rejection, invalid probability and feature rejection, duplicate rejection, idempotent frozen feature loading, RLS/access boundaries, product linkage, and exact index/materialization result equality. Cloud verification separately confirms the actual hosted counts, access state and prediction parity. Local benchmark timings must not be reported as cloud timings.')
table(['Step','Reproduce or inspect'],[
 ['1. Inspect frozen results','Open ml/metrics.json, clustering.json, split_manifest.csv and evidence/*.json.'],
 ['2. Train locally','Install scripts/requirements.txt; run python scripts/train_models.py. Use frozen texts; do not recollect into this snapshot.'],
 ['3. Fresh database only','Apply inherited SQL 01-03, then physical SQL 07-09 and 13. Use an empty database; Supabase roles/extensions are assumed.'],
 ['4. Existing cloud project','Already deployed. Do not rerun inherited schema creation. 10_cloud_verification.sql is read-only; 09 reruns scoring.'],
 ['5. Local verification / benchmark','Use a disposable PostgreSQL 17 database and scripts/verify_database.py. p3bench is synthetic and local.'],
 ['6. New collection','Run scripts/collect_corpus.py with a new destination argument. Results may change upstream; frozen submission files remain authoritative.']], [1.5,5.0])
p('The submission ZIP includes this Word/text report, editable DBML and SVG diagrams, physical SQL, trained and portable model files, frozen source data, reproducible scripts, chart outputs, cloud exports and verification evidence. The workflow application is intentionally not implemented. This package has not been submitted to Brightspace automatically.')

page('13  Requirement coverage and operating notes')
table(['Specification','Implemented artifact / evidence'],[
 ['2.1 Physical design, reasoning, deployment','physical/07 and 13 SQL, physical_extension.svg, data_dictionary.csv, evidence/benchmark.json and cloud_verification.json.'],
 ['2.2 Quote and policy workflow','workflow/use_cases.txt, quote_to_policy.svg and quote_policy.dbml; actor and exception flows; no application implementation claimed.'],
 ['3.1 Refined use cases and benefit horizons','Section 2 of this report; feasible document routing now, richer product/claims analysis later.'],
 ['3.2 Select and train learning algorithms','TF-IDF logistic regression, Naive Bayes comparison, majority baseline and K-means. Frozen grouped evaluation, trained artifacts and actual results.'],
 ['3.3 Continue lake and scalable platform','37 original CDC HTML files, text derivatives, Part II PDF page analysis, manifests and lifecycle/growth design.'],
 ['3.4 Refine reference architecture','architecture/reference_architecture.svg; business, application, DIKW, infrastructure and governance.'],
 ['3.5 Cloud analytical services and results','Actual Supabase/AWS-hosted PostgreSQL batch scoring and aggregation; cloud exports. No hyperscaler-native analytics/streaming service claim.'],
 ['4 Deliverables','Physical model, ML models, implementation details and report in zhang_wang_p3_su26.zip.']], [1.85,4.65])
p('Operating boundaries: keep the frozen model ID immutable. If input data or learned parameters change, use a new model ID and preserve the prior evaluation. Input SQL uses ON CONFLICT DO NOTHING for retrying the same snapshot; it is not a general update or model-replacement mechanism. Prediction refresh is an explicit operation. No private key, password or signed URL is required to inspect this submission.')
p('Primary references are provided as native footnotes at the claims they support. Reproduction evidence refers to actual artifacts in this archive. The public article manifest is the full corpus bibliography, including individual source URLs and acquisition hashes. The model and charts describe the observed course demonstrator, with the limits stated in the relevant sections.')

report=R/'report/Insurance_Project3_Report.docx';doc.save(report)
# Add native OOXML footnote part and relationship, retaining standard separators.
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'};W=NS['w'];F=ET.Element('{'+W+'}footnotes')
for id_,kind in [(-1,'separator'),(0,'continuationSeparator')]:
 f=ET.SubElement(F,'{'+W+'}footnote',{'{'+W+'}type':kind,'{'+W+'}id':str(id_)});pp=ET.SubElement(f,'{'+W+'}p');rr=ET.SubElement(pp,'{'+W+'}r');ET.SubElement(rr,'{'+W+'}'+kind)
for i,text in enumerate(notes,1):
 f=ET.SubElement(F,'{'+W+'}footnote',{'{'+W+'}id':str(i)});pp=ET.SubElement(f,'{'+W+'}p');pr=ET.SubElement(pp,'{'+W+'}pPr');st=ET.SubElement(pr,'{'+W+'}pStyle');st.set('{'+W+'}val','FootnoteText')
 rr=ET.SubElement(pp,'{'+W+'}r');rp=ET.SubElement(rr,'{'+W+'}rPr');ET.SubElement(rp,'{'+W+'}vertAlign',{'{'+W+'}val':'superscript'});ET.SubElement(rr,'{'+W+'}footnoteRef')
 rr=ET.SubElement(pp,'{'+W+'}r');rp=ET.SubElement(rr,'{'+W+'}rPr');ET.SubElement(rp,'{'+W+'}rFonts',{'{'+W+'}ascii':'Times New Roman','{'+W+'}hAnsi':'Times New Roman'});ET.SubElement(rp,'{'+W+'}sz',{'{'+W+'}val':'18'});tt=ET.SubElement(rr,'{'+W+'}t',{'{http://www.w3.org/XML/1998/namespace}space':'preserve'});tt.text=' '+text
with zipfile.ZipFile(report) as z:parts={n:z.read(n) for n in z.namelist()}
ET.register_namespace('w',W)
parts['word/footnotes.xml']=ET.tostring(F,encoding='utf-8',xml_declaration=True)
rels=ET.fromstring(parts['word/_rels/document.xml.rels']);RN='http://schemas.openxmlformats.org/package/2006/relationships';ET.SubElement(rels,'{'+RN+'}Relationship',{'Id':'rIdP3Footnotes','Type':'http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes','Target':'footnotes.xml'});ET.register_namespace('',RN);parts['word/_rels/document.xml.rels']=ET.tostring(rels,encoding='utf-8',xml_declaration=True)
ct=ET.fromstring(parts['[Content_Types].xml']);ET.SubElement(ct,'{http://schemas.openxmlformats.org/package/2006/content-types}Override',{'PartName':'/word/footnotes.xml','ContentType':'application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml'});ET.register_namespace('','http://schemas.openxmlformats.org/package/2006/content-types');parts['[Content_Types].xml']=ET.tostring(ct,encoding='utf-8',xml_declaration=True)
with zipfile.ZipFile(report,'w',zipfile.ZIP_DEFLATED) as z:
 for n,data in parts.items():z.writestr(n,data)
(R/'report/Insurance_Project3_Report.txt').write_text('\n\n'.join(plain)+'\n\nSOURCE NOTES\n'+'\n'.join(f'{i}. {t}' for i,t in enumerate(notes,1)))
print('Report',report,'paragraphs',len(doc.paragraphs),'notes',len(notes))
