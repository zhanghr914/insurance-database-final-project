# Insurance Workbench — Final Database Systems Project

Hengrui Zhang and Boyu Wang · CSCI-GA.2433-001 · Part IV, Fall 2026

The application connects public-document topic routing to reviewed insurance product guidance, then carries the approved guidance into versioned quotes and a transactional policy-issuance workflow. It reuses the Part I–III insurance model, lake, frozen text corpus and trained classifier. All insurance records and prices are synthetic demonstrations.

## Current prepared computer

The verified app is available at http://127.0.0.1:5084 while its server is running. The companion `StartPart4.command` in the output directory starts the local database, installer, WSGI server and worker using the prepared environment. Stop an existing app on port 5084 before starting another copy. The script preserves the database. On this prepared computer it also selects `work/live_runtime`, keeping generated runtime files outside the delivery directory; when running commands manually here, set `RUNTIME_DIR` to that directory. On a new computer, runtime files are generated locally in `runtime/`.

## Quick start on a new computer (Python 3.12 and Docker Desktop)

Run from this repository directory. Ports bind to loopback. The Compose database uses local demonstration trust authentication; do not expose it to a shared network or use it for real customer data.

```bash
docker compose up -d db
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/bootstrap.py
.venv/bin/python scripts/serve.py
```

In a second terminal:

```bash
.venv/bin/python scripts/worker.py
```

Open http://127.0.0.1:5084. Local fixture accounts are `customer`, `analyst`, `approver`, `underwriter`, `operator`; the fixture password is `CourseDemo!2026` unless `DEMO_PASSWORD` was set **before bootstrap**. These are deliberately documented local sample credentials. The generated session signing secret stays in ignored `runtime/.session_secret` and is not distributed.

The installer is incremental: it retains inherited schemas, adds p4, and seeds missing synthetic demonstration records. It never resets the old Supabase deployment. Do not point the fresh-bootstrap installer at an arbitrary existing business database. For remote PostgreSQL/Supabase, an administrator must first review the packaged incremental DDL, service-role grants, credentials and TLS configuration; Part IV was verified locally, not redeployed to Supabase.

## Demonstrate the completed flow

1. Sign in as analyst. Research queue → a CDC article (for the retained demo, task 37) → confirm topic → associate Synthetic health plan → submit educational guidance.
2. Sign out; sign in as approver. Submitted queue → approve with a reason. Products & guidance now shows the published content and inherited business guideline ID.
3. Sign in as customer. Select product and optional synthetic rider → request quote. The quote retains the published release and ratebook; base USD 100 + rider USD 25 = USD 125 monthly.
4. Accept the current version. Underwriter approves with a reason. Operator records a **simulated** payment result. Underwriter issues the policy. Owner, trust payer, insured roles, benefit/premium records and status are written atomically.
5. Operator → Data & models: refresh a CDC URL or register ≥30 words of source text. The worker preserves versions, classifies, and checks the eligible training snapshot. Analyst-verified labels or changes to eligible source text trigger retraining, a frozen-holdout regression gate and activation if accepted.
6. Test repeat requests, expired/old offers, payment failure and invalid roles. See `tests/test_workflows.py`, JUnit evidence and the use-case documentation for the tested alternatives.

For deterministic source replay, use the frozen texts embedded in `parts/part3/Machine_Learning_Models/train_models.py` (read by `app.pipeline.load_part3_documents`) with stable source URLs. Do not present edited test prose as newly observed CDC material. `public_sources.json` configures a bounded ten-minute refresh; `scripts/refresh_sources.py` runs an immediate real refresh. A normal `worker.py --once` drains queued work without scheduling new source polls.

## Repository contents

- `app/`: authenticated Flask interface, SQLAlchemy entities and reflected inherited insurance ORM, business transactions, pipeline.
- `parts/part1`, `parts/part2`, `parts/part3`: exactly the 3, 17 and 5 original files supplied in the three submitted ZIPs. Original bytes are unchanged; only the Part I/II ZIP wrapper folders are omitted.
- `migrations/`: standalone Part IV DDL and role/integrity migration; ORM remains the schema source.
- `scripts/`: initialization, startup, background worker, source refresh, performance verification, backup and recovery.
- `tests/`: PostgreSQL integration, HTTP permissions, source versioning and model lifecycle checks.
- `docs/`: Word final report with embedded workflow, data-model and architecture diagrams; detailed use cases are in README.md.
- `evidence/`: consolidated verification.json (plans/counts, live refresh, restore, source provenance), JUnit results and a file manifest; screenshots are embedded in the Word report.
- `demo_snapshot/`: one demo_backup.zip containing the frozen public/synthetic database and all referenced runtime files; session secrets excluded.

## Tests and measured evidence

Create a disposable database ending in `_test`, then initialize it with both connection variables pointing to that database:

```bash
docker compose exec db createdb -U postgres insurance_final_test
ADMIN_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55439/insurance_final_test \
DATABASE_URL=postgresql+psycopg://p4_app@127.0.0.1:55439/insurance_final_test \
.venv/bin/python scripts/bootstrap.py
DATABASE_URL=postgresql+psycopg://p4_app@127.0.0.1:55439/insurance_final_test \
.venv/bin/python -m pytest tests -q --junitxml=evidence/tests.xml
```

The test suite refuses a non-test database. It performs real PostgreSQL commits for concurrency/job tests; treat the entire test database as disposable. `scripts/verify_and_benchmark.py` measures the actual research-page query count and a separate 100,000-row synthetic queue in p4bench. Local timings are not cloud latency or measured business savings.

## Evidence interpretation

To restore the recorded demo to a new disposable local database, run `python scripts/restore_snapshot.py insurance_demo_restore --runtime-dir runtime_restored` after the PostgreSQL container is running. The command opens demo_snapshot/demo_backup.zip and verifies every packaged database/model/source hash, refuses existing destinations, creates required local roles, restores the dump and copies the referenced files. It prints the connection/runtime variables for launching that restored copy. Do not run bootstrap over a restored snapshot.

The model predicts **document topics**, not disease or insurance risk. Weak labels and the small frozen eleven-document holdout limit conclusions. Repeated holdout checks in Part IV are regression gates, not new independent accuracy claims. All product publications need human review. A new or zero-vocabulary text always requires review; methodology pages are not assigned a valid medical topic. Prices do not depend on classifier probabilities.

## GitHub and final submission

Public software repository: [zhanghr914/insurance-database-final-project](https://github.com/zhanghr914/insurance-database-final-project). The repository includes final Parts I–IV, the Word report, trained models, source data and verification evidence. Original Parts I–III are verified against the user-supplied ZIPs in the `original_parts` section of `evidence/verification.json`. Publication details are in the same record.

The final Word report contains the real repository URL. The local submission ZIP remains named `zhang_wang_final-project_fa26.zip`. Review the report and submit the ZIP through Brightspace; no Brightspace submission has been made automatically.

## Direct reuse of the original Part III SQL and model inputs

The original 25 submission files are unchanged. `scripts/bootstrap.py` reads the seven required named installation sections directly from `parts/part3/Physical_Model/physical_model.sql`. It validates section presence and uniqueness before executing SQL. It does not execute the original cloud-verification or research-query sections, and it does not write another SQL copy.

The application reads the original `parts/part3/Machine_Learning_Models/machine_learning_models.joblib` bundle for its deployment classifier and evaluation results. It reads `FROZEN_DOCUMENTS_JSON` and `SEED` as AST literals from the original `train_models.py`, without importing or executing the training script. The original near-duplicate grouping and seeded grouped split are reconstructed in memory. Their 11 holdout document IDs match the previously retained split exactly. No model, text, metric or split input copies are shipped. Versioned model files generated during initialization/retraining remain runtime outputs, required by the registry and backup workflow. Verification is recorded under `direct_part3_model_reuse` in `evidence/verification.json`.

# Part IV requirement coverage

| Specification | Status | Concrete deliverable |
|---|---|---|
| Background: end-to-end program updates OLTP/ODS using unstructured-data ML results | Implemented and exercised | Topic → analyst proposal → approval → inherited ProductGuideline → immutable quote → policy. Model suggestions do not directly change personal prices. |
| Background: ongoing source updates / minimal technical intervention | Implemented and exercised | Continuous worker, bounded ten-minute CDC refresh, content versioning, durable jobs, retries, lease recovery and automatic eligible-snapshot checks. |
| 2.1 Select/design/implement workflow business use cases | Implemented | Research review/publication, quotation/revision/acceptance, underwriting, simulated payment, atomic issuance. |
| 2.2 Document use cases, processes and application design | Complete | README.md (business use cases); activity graph, data model and reference architecture embedded in Word; Word sections 1–3. |
| 2.3 Reuse trained model; data module and seamless retraining | Implemented and tested | Original Part III trained artifact, immutable model registry, supervised labels separated from suggestions, candidate gate, activation/rollback. A real source refresh succeeded. |
| 2.4 Database connectivity and end-to-end application | Implemented and browser-verified | Flask + SQLAlchemy ORM + psycopg + PostgreSQL; five authenticated roles; original insurance tables written transactionally. |
| ORM extra credit | Implemented | Fourteen declarative ORM classes plus reflected inherited business classes, transaction boundaries and bounded explicit queries. |
| 2.5 Documentation, screenshots, query/ORM optimization | Complete | Word report, actual screenshots, 29 integration tests, two-SELECT research request, seven-plan synthetic benchmark, immutable snapshots with explained redundancy. |
| 2.6 Final reference architecture across business/application/DIKW/infrastructure | Complete | Four-domain diagram, foundational principles, planning/delivery/operating methods, governance responsibilities and mechanisms. |
| 2.6 Quality, leakage/loss prevention, lifecycle and bias/accountability | Implemented/documented to course scope | RLS and service role, role/owner checks, hash provenance, immutable audit/model/offer history, human approval, model scope limits and verified backup/restore. |
| Deliverable: Microsoft Word report | Complete | docs/Insurance_Final_Project_Report.docx; rendered and visually reviewed. |
| Deliverable: final Parts I–IV software via GitHub link in report | Published and verified | Public repository https://github.com/zhanghr914/insurance-database-final-project ; 25 original Parts I–III files match the supplied ZIP members byte for byte; Part IV support is separately documented. Actual URL is included in the final Word report. |
| Deliverable: correctly named ZIP | Prepared locally | zhang_wang_final-project_fa26.zip, containing Word report and runtime source, compact backup and consolidated evidence. |
| Brightspace upload | Not performed | No course submission was made on the user’s behalf. |

Part IV is verified locally. Existing Part II/III Supabase materials are retained, and no Part IV cloud redeployment is claimed. Real insurance issuance, real payment, clinical inference and full insurer production compliance are outside the synthetic demonstration.


# Implemented business use cases

All parties, prices, payment results and issued policies in this application are synthetic course fixtures. The retained public CDC/SVI material is external research evidence.

| Use case | Actor and preconditions | Normal result | Alternatives |
|---|---|---|---|
| UC-01 Refresh source | Operator or periodic worker; direct allowlisted HTTPS CDC HTML | Preserve raw bytes, add a changed text version, classify and create a review task | Unchanged text is skipped; source reversion creates a new version; network/format/size errors produce a durable failed job |
| UC-02 Review research | Analyst; open article task | Verify topic, associate a ProductPlan, write an educational proposal, submit; eligible-label refresh is queued | Out-of-domain SVI methodology cannot be forced into a topic proposal; rejected tasks may be revised |
| UC-03 Publish guidance | Approver distinct from analyst; submitted task | One transaction inserts inherited ProductGuideline, GuidelineRelease and audit; a retry returns the same release | Rejection returns the task to the analyst; invalid state/role cannot publish |
| UC-04 Request/revise quote | Customer; effective employer membership and AccountPlan; available ProductPlan | Immutable itemized offer records synthetic ratebook, optional rider, effective date, expiry and current guidance release | Invalid dates/plan/rider rejected; revision creates another offer version; accepted quote cannot be revised |
| UC-05 Accept quote | Owner of current, offered, unexpired version | Exact version retained in one Application; stable idempotency key prevents duplicates | Old/expired versions and cross-customer access rejected |
| UC-06 Review application | Underwriter; pending/needs-information application | Approve, decline or request information with reason | Decline cannot proceed to payment or issuance |
| UC-07 Simulate payment | Operator; approved application | Record confirmed or failed result and synthetic provider reference | Failed result blocks issuance; no real payment is made |
| UC-08 Issue policy | Underwriter; approved + simulated payment confirmed; eligibility rechecked | Row-locked transaction writes inherited Contract, Owner/Payer, benefits, insured roles, premiums and status event; unique application link | Retry returns same contract; concurrent calls serialize; any failure rolls back all writes |
| UC-09 Refresh/restore model | Worker or operator; trusted hash-verified artifacts | Candidate uses current eligible versions; frozen holdout regression gate precedes activation; operator can restore a previously accepted model | Low-quality or failed candidate leaves prior model active; pending research tasks may rescore, published evidence remains frozen |

Figure 2 in the Word report is an actor-labeled activity graph. It is not claimed to be a formally validated BPMN 2.0 document. Part IV permits a modeling notation of choice.

## State transitions

- Research: pending → submitted → published; submitted → rejected → submitted.
- Quote: offered → accepted. Creating a revision leaves historical QuoteVersion rows unchanged.
- Application: pending → approved / declined / needs_information; needs_information → approved / declined / needs_information; approved + payment confirmed → issued.
- Job: queued → running → succeeded / failed; failed → queued on operator retry. Interrupted running jobs are reclaimed after a 15-minute lease.
- Model: candidate evaluation → active or rejected; active → retired; accepted retired → active on explicit rollback.

## Scope of business correctness

The application enforces the selected demonstration workflow, not every possible rule of a production insurer. It retains the richer inherited enterprise model. Real actuarial pricing, clinical prediction, producer-license adjudication across jurisdictions, real payments, legal policy documents and production insurance authorization are outside this course demonstrator.

## Compact delivery layout

The Word report contains all three design diagrams and four actual application screenshots. Standalone diagram files and duplicated SQL extracts are excluded. The report uses an ordinary References section without footnotes or superscript note markers. `demo_snapshot/demo_backup.zip` retains the full recoverable demonstration snapshot.

Original source bytes are preserved during recovery. A source HTML file containing multilingual navigation is stored in the backup using reversible Base64 ASCII encoding, identified by `archive_encoding` in the artifact manifest. The restore command decodes it before checking its original SHA-256 and writing runtime files. This changes storage representation only; source data, database provenance and model inputs are unchanged.
