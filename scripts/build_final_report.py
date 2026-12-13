"""Generate the evidence-backed final Word report from actual execution artifacts."""
import json
from pathlib import Path
from lxml import etree
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.part import Part
from docx.opc.packuri import PackURI

ROOT=Path(__file__).resolve().parents[1]
v=json.loads((ROOT/'evidence/verification.json').read_text())
backup=json.loads((ROOT/'evidence/backup_restore.json').read_text())
live=json.loads((ROOT/'evidence/live_source_refresh.json').read_text())
status=json.loads((ROOT/'docs/submission_status.json').read_text())
d=Document();sec=d.sections[0]
sec.page_width=Inches(8.5);sec.page_height=Inches(11)
sec.top_margin=sec.bottom_margin=sec.left_margin=sec.right_margin=Inches(1)
for name,size in [('Normal',12),('Title',18),('Heading 1',16),('Heading 2',13),('Caption',10)]:
    st=d.styles[name];st.font.name='Times New Roman';st.font.size=Pt(size);st.font.color.rgb=RGBColor(0,0,0)
    fonts=st.element.get_or_add_rPr().find(qn('w:rFonts'))
    if fonts is not None:
        for key in list(fonts.attrib):
            if 'Theme' in key or 'theme' in key:del fonts.attrib[key]
    st.paragraph_format.space_after=Pt(6);st.paragraph_format.line_spacing=1.1
    if name!='Normal':st.paragraph_format.keep_with_next=True
for border in d.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):border.set(qn('w:val'),'nil')
footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
footer.add_run('Zhang and Wang | Database Systems Final Project | ')
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
for r in footer.runs:r.font.size=Pt(9)
header=sec.header.paragraphs[0];header.text='Insurance Workbench — End-to-End Integration';header.runs[0].font.size=Pt(9)

W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
notes=etree.Element(qn('w:footnotes'),nsmap={'w':W})
for ident,typ in [(-1,'separator'),(0,'continuationSeparator')]:
    f=etree.SubElement(notes,qn('w:footnote'));f.set(qn('w:id'),str(ident));f.set(qn('w:type'),typ)
    etree.SubElement(etree.SubElement(etree.SubElement(f,qn('w:p')),qn('w:r')),qn('w:'+typ))
note_part=Part(PackURI('/word/footnotes.xml'),'application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml',b'',d.part.package)
d.part.relate_to(note_part,'http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes')

def note(p,content):
    ident=len(notes)-1
    run=p.add_run();ref=OxmlElement('w:footnoteReference');ref.set(qn('w:id'),str(ident));run._r.append(ref);run.font.superscript=True
    f=etree.SubElement(notes,qn('w:footnote'));f.set(qn('w:id'),str(ident));np=etree.SubElement(f,qn('w:p'))
    nr=etree.SubElement(np,qn('w:r'));pr=etree.SubElement(nr,qn('w:rPr'));etree.SubElement(pr,qn('w:vertAlign')).set(qn('w:val'),'superscript');etree.SubElement(nr,qn('w:footnoteRef'))
    nr=etree.SubElement(np,qn('w:r'));pr=etree.SubElement(nr,qn('w:rPr'));etree.SubElement(pr,qn('w:sz')).set(qn('w:val'),'18');etree.SubElement(pr,qn('w:rFonts')).set(qn('w:ascii'),'Times New Roman')
    tx=etree.SubElement(nr,qn('w:t'));tx.set('{http://www.w3.org/XML/1998/namespace}space','preserve');tx.text=' '+content

def p(text):return d.add_paragraph(text)
def repository_link():
    para=p('Verified public software repository: ')
    link=OxmlElement('w:hyperlink')
    link.set(qn('r:id'),d.part.relate_to(status['github_url'],'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',is_external=True))
    run=OxmlElement('w:r');props=OxmlElement('w:rPr')
    fonts=OxmlElement('w:rFonts');fonts.set(qn('w:ascii'),'Times New Roman');fonts.set(qn('w:hAnsi'),'Times New Roman');props.append(fonts)
    underline=OxmlElement('w:u');underline.set(qn('w:val'),'single');props.append(underline)
    run.append(props);tx=OxmlElement('w:t');tx.text=status['github_url'];run.append(tx);link.append(run);para._p.append(link)
    return para
def h(text):d.add_heading(text,2)
def page(title):
    title_p=d.add_heading(title,1);title_p.paragraph_format.page_break_before=True
def table(headers,rows,widths=None):
    t=d.add_table(rows=1,cols=len(headers));t.style='Table Grid';t.autofit=False
    for c,tx in zip(t.rows[0].cells,headers):c.text=tx
    rep=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(rep)
    for row in rows:
        for c,tx in zip(t.add_row().cells,row):c.text=str(tx)
    if widths:
        for col,w in zip(t.columns,widths):col.width=Inches(w)
        for row in t.rows:
            for cell,w in zip(row.cells,widths):cell.width=Inches(w)
    for i,row in enumerate(t.rows):
        for cell in row.cells:
            for para in cell.paragraphs:
                para.paragraph_format.space_after=Pt(4);para.paragraph_format.line_spacing=1.05
                for run in para.runs:run.font.size=Pt(10);run.bold=i==0
    return t
def picture(rel,caption,width=6.35):
    d.add_picture(str(ROOT/rel),width=Inches(width));d.paragraphs[-1].paragraph_format.keep_with_next=True
    q=d.add_paragraph(caption,'Caption');q.paragraph_format.keep_with_next=False

d.add_heading('Insurance Workbench',0)
p('Database Systems Final Project — Part IV\nEnd-to-End Solution Integration and Database Programming')
p('Hengrui Zhang and Boyu Wang\nCSCI-GA.2433-001 · Instructor: Jean-Claude Franchitti\nDecember 13, 2026')
h('Implemented result')
p('The application connects public-health document analytics to human-reviewed insurance product guidance and then to a working quote-to-policy workflow. A background worker versions source data, reuses the Part III classifier, retrains on eligible changes, evaluates a candidate and activates accepted versions. Flask interfaces and SQLAlchemy transactions update the inherited PostgreSQL business database.')
table(['Part IV requirement','Implemented evidence'],[
 ['2.1 Business use cases','Research approval and customer quotation, acceptance, review, simulated payment and issuance.'],
 ['2.2 Workflow and design','Actor-labeled activity diagram, state transitions, use cases and complete physical DDL.'],
 ['2.3 Data-driven module','Versioned collection, classification, durable jobs, gated retraining and model rollback.'],
 ['2.4 Database application / ORM','Authenticated Flask application; mapped p4 entities and reflected insurance ORM; transactional writes.'],
 ['2.5 Execution and optimization','Actual screenshots, PostgreSQL tests, query counts, execution plans and recovery evidence.'],
 ['2.6 Reference architecture','Business, application, DIKW, infrastructure, principles, methods and governance.']], [1.65,4.85])
q=p('Implementation and evidence are local; the prior Part II/III cloud deployment is retained. All customers, prices, payments and policies in this demonstration are synthetic.');note(q,'Jean-Claude Franchitti, Database Systems Project Part IV, “End-to-End Solution Design and Implementation,” pp. 2–3; grading and deliverables, pp. 3–4, Fall 2026 course specification.')
if status.get('github_publication_verified'):
    repository_link()
else:p('Submission status: GitHub publication awaits an account connection. The complete Parts I–IV repository is prepared locally; a verified, grader-accessible GitHub URL must be inserted before final submission.')

page('1. Continuity from Parts I–III')
p('The enterprise remains the group-insurance business defined in the original proposal. Existing customer/party roles, employer membership, product, policy, premium and claims structures remain intact. The final program implements a focused workflow rather than replacing the enterprise model.')
table(['Stage','Retained artifact','Part IV integration'],[
 ['Part I','51 insurance business entities; ER model and case analysis','Original ProductGuideline and Contract structures receive application writes; Owner, Payer and Insured remain distinct.'],
 ['Part II','12 lake tables; 180 aggregate observations; 10 cataloged files','Public statistics and source provenance remain available without being treated as individual diagnoses.'],
 ['Part III','7 p3 tables; 37 CDC texts; 16 pages from one SVI PDF; trained pipelines','Original trained logistic pipeline is imported and hash-verified. Its topic suggestions populate research tasks.'],
 ['Part IV','14 p4 application tables','Adds source/model versions, approvals, quote snapshots, applications, jobs and append-only audit.']], [0.65,2.65,3.2])
picture('docs/data_model.png','Figure 1. Selected data relationships. Full keys, checks and types are in migrations/01_part4_schema.sql.',5.0)
p('The original analytical task is editorial topic routing, not prediction of individual disease, premiums or claims losses. A reviewed educational-guidance update is the operational outcome supported by these data. The separate synthetic ratebook supplies demonstration prices.')

page('2. Implemented use cases and business workflow')
table(['Use case / actor','Normal outcome','Important alternatives'],[
 ['Refresh source / worker','Changed raw/text version, classification and review task','Unchanged text skipped; network/format failure recorded; source reversion retained.'],
 ['Review / analyst','Confirm topic, select product, submit proposal','SVI methodology stays out of trained medical-topic labels; returned proposals can be revised.'],
 ['Publish / approver','Create ProductGuideline and immutable release in one transaction','Reject with reason; duplicate approval returns existing release.'],
 ['Quote and accept / customer','Itemized immutable version and application referring to exact accepted offer','Expired or superseded offer rejected; accepted offer cannot be revised.'],
 ['Review / underwriter','Approve, request information or decline','Declined application cannot be issued.'],
 ['Payment and issue / operator, underwriter','Simulated payment confirmation followed by atomic issuance','Failed payment blocks issue; concurrent/repeated issue returns one contract.']], [1.35,2.65,2.5])
picture('docs/workflows.png','Figure 2. Actor-labeled activity graph and exception routes. Modeling notation: activity/workflow graph, not a claim of BPMN 2.0 validation.')
p('Detailed preconditions, postconditions, state transitions and boundaries appear in docs/use_cases.md. The product-guidance flow and policy flow are linked by the immutable release ID captured when each quote version is offered.')

page('3. Transactional quotation and policy issuance')
p('A quotation validates effective product availability, employer membership, AccountPlan participation, rider/plan compatibility and the requested start date. Base and rider amounts come from SYNTHETIC-2026-v1. Changing cover creates another QuoteVersion; accepting an offer retains its exact price, ratebook, guidance release and expiry.')
picture('evidence/04_customer_quote.jpg','Figure 3. Actual customer offer: USD 100 base plus USD 25 rider; published guidance release 1 is captured in quote version 1.')
p('The service locks the application row before issuing. One transaction inserts Contract, Owner/Payer roles, ContractBenefit, BenefitPartyRole, ContractPremium and ContractStatusEvent, then binds the application to the unique contract. Eligibility and product dates are rechecked. A failed transaction exposes no partial policy; concurrent issue requests return the same contract after serialization.')
q=p('An idempotency key and unique application/contract relationships complement row locking. Guideline publication uses a product-specific transaction advisory lock without granting the service UPDATE privileges on ProductPlan.');note(q,'PostgreSQL Global Development Group, “Explicit Locking,” PostgreSQL 17 Documentation, https://www.postgresql.org/docs/17/explicit-locking.html. Row and advisory locks support application-controlled concurrency; measurements and tests here use PostgreSQL 17.12.')
p('This implements the selected course workflow. It does not claim complete production underwriting, multi-jurisdiction producer-license validation, real payments, binding policy documents or actuarial pricing. Future-effective policies are stored as Scheduled.')

page('4. Source updates and the automated data pipeline')
p('The same durable worker serves operator requests and periodic source refreshes. In continuous mode it queues configured public_sources.json URLs every ten minutes, checks for queued duplicates, and polls for work. A one-shot mode drains existing jobs for reproducible demonstrations. No manual SQL import is required during normal operation.')
table(['Step','Implemented behavior'],[
 ['Collect','Direct HTTPS www.cdc.gov only, no redirects, bounded timeouts and a 2 MB response limit; preserve downloaded bytes.'],
 ['Extract and version','Extract substantive HTML text; preserve source URL, raw/text hashes and timestamps. Same current text is skipped; changed or reverted text becomes a new immutable version.'],
 ['Classify and queue','Load a trusted hash-verified model/vectorizer pair, predict document topic, store model-linked result and create a research task. All business publications require review.'],
 ['Check training snapshot','Use the latest eligible version per source. New unlabeled text is not automatically treated as a supervised label. Reviewed text/label changes alter the snapshot hash.'],
 ['Train and publish','Train/evaluate a candidate, save a new artifact/version, pass a regression gate before activation, rescore current documents; prior published evidence stays fixed.'],
 ['Recover','Durable queued/running/succeeded/failed states; operator retry; session advisory lock serializes pipeline writers; interrupted jobs have a 15-minute lease.']], [1.25,5.25])
h('Actual external-source verification')
result=live[-1]
p(f"A live CDC refresh completed as job {result['job_id']}: status {result['status']}, document version {result['result'].get('document_id')}, created={result['result'].get('created')}. It activated model {result['result'].get('model_id')} after the regression gate and scored {result['result'].get('scored')} current text units. The downloaded page and new extraction are distinct from the frozen Part III snapshot; this does not assert that the publisher changed a medical recommendation.")
p('Source text/model artifacts are content-addressed or hash-verified. Original HTML/PDF and historical manifests remain under parts/. The final snapshot contains only referenced runtime files; unreferenced test artifacts and session secrets are excluded. See evidence/live_source_refresh.json and backup_restore.json.')

page('5. Reused learning model and safe retraining')
p('The imported Part III deployment artifact is TF-IDF plus multinomial logistic regression. It routes articles to diabetes, respiratory or lifestyle research. Original labels are weak publisher-family labels; the prior 26/11 grouped evaluation and limitations are retained. SVI methodology pages remain out of domain, and zero-recognized-vocabulary texts are marked methodology_or_unknown.')
picture('evidence/07_model_refresh.jpg','Figure 4. Actual model versions and durable jobs after a live CDC refresh. The accepted replacement is active; earlier model versions and job history remain traceable.')
p('Candidate evaluation excludes all versions of the eleven frozen holdout source URLs and screens training text for cosine similarity ≥0.80 to those holdout texts. Every topic needs at least two remaining training documents. The acceptance rule is macro F1 ≥0.80 and no more than 0.05 below the reference model on the same frozen regression set. A separate deployment fit uses all eligible labels only after the gate passes.')
p('Repeated use of the small frozen holdout is a regression check, not a new independent generalization estimate. A 1.000 score does not establish clinical, actuarial or production reliability. Rejecting a candidate keeps the old model active; operator rollback can restore a previously accepted hash-verified artifact. The TF-IDF vocabulary and classifier are versioned together; features are recomputed for each model. Model suggestions never become training truth without a reviewed label.')

page('6. ORM integration and measured query optimization')
q=p('SQLAlchemy maps the fourteen new workflow entities and reflects the existing insurance tables into ORM classes. Services use explicit session transactions, mapped inserts and bounded JOIN queries. The backend database role is not a superuser and has no BYPASSRLS; browser clients receive no database credentials.');note(q,'SQLAlchemy authors, “Automap,” SQLAlchemy Documentation, https://docs.sqlalchemy.org/en/20/orm/extensions/automap.html. Reflection and automapping allow existing tables to participate in ORM workflows; the installed application version is pinned in requirements.txt.')
table(['Optimization','Reason and tradeoff'],[
 ['Batch research JOIN','One authenticated-user lookup plus one task/document/prediction JOIN per request. Actual SELECT count: 2, independent of rows rendered.'],
 ['Queue index (status,id DESC)','Matches filtered, newest-first review and job queues; avoids a sort and scanning many unrelated states. Adds index storage and write cost.'],
 ['Source/version and unique keys','Indexed source/version lookup and unique prediction/model, quote/version, accepted offer and idempotency grains protect retries and retrieval.'],
 ['Immutable quote snapshots','Deliberately retain price, ratebook and guidance reference rather than recomputing a historical offer from current values. This is controlled business-history redundancy.'],
 ['Bounded pages and explicit loading','Research pages request at most 21 rows; other operational lists are bounded. No lazy-loading loop generates a query per displayed row.'],
 ['No unjustified partitioning','The current corpus has 53 source text units; a production-scale partitioning/distributed-compute claim is not made.']], [1.65,4.85])
b=v['benchmark']
h('Separate local synthetic queue experiment')
table(['Workload','Before','After','Validation'],[[f"{b['rows']:,} synthetic rows; 20 submitted tasks",f"{b['baseline_median_ms']:.3f} ms",f"{b['optimized_median_ms']:.3f} ms",'Exact ordered results equal; seven repeated plans.']], [2.9,0.8,0.8,2.0])
p(f"A covering status/id index uses {b['index_bytes']:,} bytes in this experiment. Times are warm local PostgreSQL execution medians, not browser latency, cloud measurements or business savings. The benchmark uses p4bench, separate from the real application and ML corpus. Complete EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) plans are retained in evidence/verification.json.")

page('7. Final reference architecture')
picture('docs/reference_architecture.png','Figure 5. Final reference architecture. Solid local components were exercised; the earlier Supabase deployment is retained as an explicitly separate historical boundary.',6.35)
p('Foundational principles are: retain source truth; separate public evidence from synthetic/customer facts; preserve transactional correctness; keep versioned decisions reproducible; limit model decision power; apply least privilege; and grow only when measured need justifies added infrastructure.')
p('DIKW mapping: raw public documents are Data; source-linked classifications and standardized records are Information; an analyst’s verified interpretation and approved guidance provide limited operational Knowledge; the accountable decision to publish that guidance and use it in a customer workflow applies that knowledge as Wisdom. This is a business decision trail, not a claim that a topic model discovers medical truth.')

page('8. Governance and methods of operation')
table(['Concern','Concrete mechanism and accountable actor'],[
 ['Data quality / steward','Source allowlist, limits, minimum text length, checksums, semantic topic review and the inherited database constraints. Operator investigates failed jobs; analyst verifies relevance.'],
 ['Lifecycle / operator','Immutable text/model/release/offer history; latest-source selection; append-only audit. No automatic deletion of originals or accepted decisions. Unreferenced files can be reconciled against database paths.'],
 ['Privacy and access / service owner','Public research and synthetic customer fixtures remain distinct. Role/owner checks, hashed passwords, CSRF, cookie controls, escaping, CSP and restricted PostgreSQL service role. No card/bank information.'],
 ['Bias and scope / analyst, approver','Weak labels, one publisher and small holdout are disclosed. SVI methodology is outside trained classes. Topics do not determine personal health, eligibility or premiums.'],
 ['Accountability / approver','A separate role approves a source-linked proposal. Published evidence and accepted quote snapshots cannot be silently rewritten by later model updates.'],
 ['Loss prevention / operator','Database backup plus all referenced raw/model artifacts; restore to a new database with eight count comparisons; model hashes verified before loading.'],
 ['Growth / project maintainer','Bounded worker, durable queues, indexes and modular services. Add distributed processing or partitioning only after workload measurements.']], [1.35,5.15])
h('Plan, deliver and operate')
p('Planning starts with the original What/Why/How/Who/When/Where proposal and selected measurable workflows. Delivery proceeds through reviewed model/schema changes, a disposable-database test suite, end-to-end UI checks and frozen evidence. Operation uses periodic collection, job-status monitoring, explicit model gates, auditable approvals and a tested restore procedure. A changed model or input set receives a new version rather than overwriting a prior submission artifact.')
q=p('The local UI uses hashed fixture passwords, session CSRF tokens, HTTP-only SameSite cookies, escaped templates, bounded input and a restrictive content security policy. The delivered WSGI launcher binds to loopback by default. Remote deployment would require TLS, secure cookies, managed credentials and reviewed database/network permissions.');note(q,'Pallets Projects, “Security Considerations,” Flask Documentation, https://flask.palletsprojects.com/en/stable/web-security/. Application-specific role, CSRF and deployment controls are implemented in app/__init__.py; the local course demonstration is not represented as a production security audit.')

page('9. Verification, failure behavior and recovery')
table(['Executed verification','Observed result'],[
 ['PostgreSQL integration suite','23 tests passed; real PostgreSQL, including commits and two concurrent issuance requests.'],
 ['Workflow correctness','Approval writes original ProductGuideline; quotation retains release; separate Owner/Trust Payer; two cover components total USD 125; atomic rollback and issue retry pass.'],
 ['Exceptions / access','Expired/superseded offers, wrong rider/date, cross-customer access, wrong roles, CSRF omission, declined applications and failed simulated payment are rejected.'],
 ['Pipeline and model lifecycle','Same text skipped, changed and reverted versions retained; unknown vocabulary requires review; failed jobs durable; changed eligible data retrains; failed quality gate retains old model; rollback restores accepted model.'],
 ['Immutable history / database role','Offer/audit updates and application DDL rejected by PostgreSQL; service has no superuser/BYPASSRLS. RLS remains enabled across insurance/lake/p3/p4.'],
 ['Backup and restore','Dump restored to a separate local database; eight source/restored table counts match; 57 referenced raw/model artifacts retained with hashes.']], [1.55,4.95])
h('Recorded demonstration inventory')
table(['Schema / output','Observed count'],[[k,str(n)] for k,n in v['inventory'].items()]+[
 ['Document versions / model versions',f"{v['counts']['document_version']} / {v['counts']['model_version']}"],
 ['Predictions / research tasks',f"{v['counts']['prediction']} / {v['counts']['research_task']}"],
 ['Published releases / issued application',f"{v['counts']['guideline_release']} / {v['counts']['policy_application']}"],
 ['Original public observations','180 (retained Part II snapshot)']], [3.7,2.8])
p('Evidence is a captured state, not a promise that future periodic runs keep counts fixed. JUnit output is evidence/tests.xml; live refresh, database plans/counts and recovery checks are separate JSON files. No test-only synthetic queue rows are used as ML training data. Tests refuse databases whose name does not end in _test.')

page('10. Actual application screenshots')
picture('evidence/03_published_guidance.jpg','Figure 6. Approver publication appears in the product catalog and names the inherited database guideline.')
picture('evidence/06_issued_policy.jpg','Figure 7. Issued synthetic policy retains quote version 1, guidance release 1, separate Owner/Payer and a simulated payment reference.')

page('11. Reproduction, repository and submission')
h('Start the application')
p('Use Python 3.12 and Docker Desktop. From the repository root, start the loopback-only PostgreSQL service with docker compose up -d db; create a virtual environment and install requirements.txt; run scripts/bootstrap.py; then run scripts/serve.py and scripts/worker.py in separate terminals. Open http://127.0.0.1:5084. README.md contains exact commands and test-database setup.')
p('Fixture roles are customer, analyst, approver, underwriter and operator. The documented local-only sample password is CourseDemo!2026 unless DEMO_PASSWORD was set before bootstrap. Runtime signing secrets are generated locally and excluded from the submission. The optional compose service uses loopback-bound trust authentication for synthetic local work; do not expose it or reuse it for real records.')
h('Repository layout and recovery')
p('parts/ preserves final Parts I–III artifacts and the original proposal. app/ and migrations/ contain Part IV software and DDL. docs/ provides this Word report and editable diagrams. evidence/ contains actual execution results. demo_snapshot/ contains the frozen public/synthetic PostgreSQL dump and the exact referenced runtime files. Restoring a snapshot also requires those runtime files; copying only the database is insufficient for model loading.')
h('GitHub publication')
if status.get('github_publication_verified'):
    repository_link()
    p('All final Parts I–IV were published with their original directory structure. A public unauthenticated clone matched all 364 initially uploaded files byte for byte. Publication verification is recorded in evidence/github_publication.json.')
else:
    p('Outstanding external requirement: GitHub publication is not verified because no connected account or authorized repository was available during preparation. The complete local repository is ready to publish. This is not a fabricated remote link, and the final submission must not be considered ready until a real, grader-accessible GitHub URL is inserted here.')
h('Final delivery rules')
p('Submit one ZIP named zhang_wang_final-project_fa26.zip via Brightspace by December 18, 2026, end of day, as specified by the instructor. The report must be Microsoft Word, include this documentation and screenshots, and clearly identify the GitHub software link covering final Parts I–IV. The prepared archive has not been submitted to Brightspace. Part IV is graded as the course final exam.')
h('Limits of the demonstrated result')
p('Part IV was verified locally; prior Supabase artifacts remain separate. Prices, payments and policies are synthetic. Production use requires independent model evaluation, secure deployment, real identity/payment integration and the insurer’s complete business rules.')

note_part._blob=etree.tostring(notes,xml_declaration=True,encoding='UTF-8',standalone=True)
target=ROOT/'docs/Insurance_Final_Project_Report.docx';d.save(target)
print(target)
