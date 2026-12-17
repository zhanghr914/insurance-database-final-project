# Insurance Workbench — Final Database Systems Project

Hengrui Zhang and Boyu Wang · CSCI-GA.2433-001 · Part IV, Fall 2026

## Launcher locations

After extracting the submission ZIP, keep this layout:

```text
StartPart4.command
StartPart4.bat
insurance-final-project/
    README.md
    app/
    scripts/
    parts/
    ...
```

Double-click the launcher for your operating system. Both scripts locate the adjacent project folder automatically. For a GitHub clone or downloaded GitHub ZIP, both launchers are in the repository root alongside this README; they also support that layout. On macOS in a GitHub checkout, use `zsh ./StartPart4.command` so no executable-permission change is required. Run the manual commands below from the folder containing this README and `requirements.txt`.

## Supported Python versions

Use ordinary CPython **3.11, 3.12, 3.13, 3.14 or 3.15**. Each version was tested in an isolated macOS environment with a fresh PostgreSQL database, all 29 integration tests, the actual outer Mac launcher and all five authenticated roles.

| Python tested | Integration tests | Original and backup models | Mac startup / five roles |
|---|---|---|---|
| 3.11.18 | 29 passed | 6 pipelines; predictions match the 3.12 baseline | Passed |
| 3.12.16 | 29 passed | 6 pipelines; baseline | Passed |
| 3.13.15 | 29 passed | 6 pipelines; predictions match the 3.12 baseline | Passed |
| 3.14.11 | 29 passed | 6 pipelines; predictions match the 3.12 baseline | Passed |
| 3.15.3 | 29 passed | 6 pipelines; predictions match the 3.12 baseline | Passed |

All six pipelines were checked on the 53 original frozen texts; prediction labels and numerical outputs matched the 3.12 baseline. The five test runs total 145 passing executions of the same 29 tests. The launchers accept patch releases in these minor-version families; the full local workflow was verified at the versions shown above. CI may exercise additional patch releases. Python 3.10 and older, Python 3.16 and newer, PyPy and free-threaded builds are outside the verified support range.

`requirements.txt` selects SciPy 1.16.3 on Python 3.11 and SciPy 1.18.1 on 3.12-3.15. It selects pandas 2.2.3 on 3.11-3.13, pandas 2.3.3 on 3.14 and pandas 3.0.6 on 3.15. NumPy remains 2.3.5 on 3.11-3.14; 3.15 uses NumPy 2.5.5 because the older pin has no 3.15 binary wheel. The original scikit-learn 1.9.1 pin and all supplied trained artifacts are retained. Do not upgrade the model dependencies independently of this tested profile. Original Part I-III files and trained artifacts remain unchanged.

Both launchers first reuse a supported `.venv` and check that its dependencies match the active requirements profile. Otherwise they can create an environment using an installed supported interpreter, preferring 3.15, then 3.14, 3.13, 3.12 and 3.11. The prepared Mac can also reuse its existing work environment. Set `P4_PYTHON` to the full path of a supported Python executable to choose a version before creating a new `.venv`. To change an existing environment's Python version, rename that `.venv` first; the scripts do not delete it.

The GitHub workflow runs the five-version PostgreSQL suite on Linux and separate Windows model/environment and batch-dispatch smoke checks. All ten jobs passed in the [recorded five-version compatibility run](https://github.com/zhanghr914/insurance-database-final-project/actions/runs/50164145283). The Windows dispatch check uses a harmless Docker stand-in and checks both folder layouts; it does not claim a full Windows Docker/PostgreSQL deployment. Detailed execution evidence is in `evidence/verification.json`.

## Current prepared computer

The verified app is available at http://127.0.0.1:5084 while its server is running. The companion `StartPart4.command` in the output directory starts the local database, installer, WSGI server and worker using the prepared environment. Stop an existing app on port 5084 before starting another copy. The script preserves the database. On this prepared computer it also selects `work/live_runtime`, keeping generated runtime files outside the delivery directory; when running commands manually here, set `RUNTIME_DIR` to that directory. On a new computer, runtime files are generated locally in `runtime/`.

## macOS and Linux setup (CPython 3.11-3.15 and Docker Desktop)

Run from this repository directory. The example uses Python 3.13; substitute `python3.11`, `python3.12`, `python3.14` or `python3.15` if that is your installed supported version. Ports bind to loopback. The Compose database uses local demonstration trust authentication; do not expose it to a shared network or use it for real customer data.

```bash
docker compose up -d --wait db
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/bootstrap.py
.venv/bin/python scripts/serve.py
```

The `--wait` option waits for the database health check before initialization. On macOS, after installing the virtual environment and requirements above, you can also run `../StartPart4.command` in the submission ZIP layout, run `zsh ./StartPart4.command` in a GitHub checkout, or double-click the launcher beside the project folder in the submission ZIP to start both the web server and worker.

In a second terminal:

```bash
.venv/bin/python scripts/worker.py
```

## Windows setup and one-click startup

Install ordinary CPython 3.11, 3.12, 3.13, 3.14 or 3.15 with the Python launcher, and install Docker Desktop. Start Docker Desktop in Linux containers mode before launching the project. Extract the entire submission ZIP to a writable local folder; do not run files from inside the ZIP. Use a Windows-created virtual environment; do not copy a macOS `.venv` folder.

For one-click startup, double-click `StartPart4.bat` beside the `insurance-final-project` folder. The script locates and enters the project folder, checks Docker and the supported Python range, creates `.venv` when needed, installs the active requirements profile on first setup or when the environment check detects missing or mismatched dependencies, then starts the existing database installer, web server and background worker through `scripts/start_local.py`. First setup requires Internet access for dependencies and the PostgreSQL image. Later runs reuse the virtual environment and database. Keep the console open and browse to http://127.0.0.1:5084. Press Ctrl+C to stop the app and worker; the database is retained. Stop another app instance on port 5084 before starting a new one.

Alternatively, open PowerShell in `insurance-final-project` and run:

```powershell
docker compose up -d --wait db
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/bootstrap.py
.\.venv\Scripts\python.exe scripts/serve.py
```

In a second PowerShell window in the same project folder:

```powershell
.\.venv\Scripts\python.exe scripts/worker.py
```

These commands call the virtual-environment executable directly, so PowerShell activation is unnecessary. The example uses 3.13; substitute `py -3.11`, `py -3.12`, `py -3.14` or `py -3.15` for another supported version. If `py` is unavailable but `python --version` reports a supported version, use `python -m venv .venv` instead. If an existing `.venv` uses an unsupported version, rename it and create a supported environment. If the script reports missing Docker or a stopped engine, install/start Docker Desktop, reopen the terminal, and retry.

The full database workflow and Mac launcher were tested locally on all five Python versions. The GitHub Windows job separately checks the original models, dependency profile and actual batch dispatch; its Docker stand-in is limited to launcher testing. `StartPart4.command` remains beside the project folder in the submission ZIP.

## Local demonstration accounts and database setup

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

- The submission ZIP places `StartPart4.bat` (Windows) and `StartPart4.command` (macOS) together beside `insurance-final-project/`. In a GitHub checkout, both launchers are together in the repository root and use the project files in that root.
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

On Windows, use PowerShell from the project folder:

```powershell
docker compose exec db createdb -U postgres insurance_final_test
$env:ADMIN_DATABASE_URL = "postgresql+psycopg://postgres@127.0.0.1:55439/insurance_final_test"
$env:DATABASE_URL = "postgresql+psycopg://p4_app@127.0.0.1:55439/insurance_final_test"
.\.venv\Scripts\python.exe scripts/bootstrap.py
.\.venv\Scripts\python.exe -m pytest tests -q --junitxml=evidence/tests.xml
Remove-Item Env:ADMIN_DATABASE_URL
Remove-Item Env:DATABASE_URL
```

The test suite refuses a non-test database. It performs real PostgreSQL commits for concurrency/job tests; treat the entire test database as disposable. `scripts/verify_and_benchmark.py` measures the actual research-page query count and a separate 100,000-row synthetic queue in p4bench. Local timings are not cloud latency or measured business savings.

## Restore the recorded demonstration and interpret results

To restore the recorded demo to a new disposable local database, run `python scripts/restore_snapshot.py insurance_demo_restore --runtime-dir runtime_restored` after the PostgreSQL container is running. The command opens demo_snapshot/demo_backup.zip and verifies every packaged database/model/source hash, refuses existing destinations, creates required local roles, restores the dump and copies the referenced files. It prints the connection/runtime variables for launching that restored copy. Do not run bootstrap over a restored snapshot. Where the backup manifest specifies `archive_encoding: base64`, the restore script decodes the archived bytes before verifying the original hash and restoring the source file.

On Windows, run the restore command from PowerShell in the project folder:

```powershell
.\.venv\Scripts\python.exe scripts/restore_snapshot.py insurance_demo_restore --runtime-dir runtime_restored
$env:DATABASE_URL = "postgresql+psycopg://p4_app@127.0.0.1:55439/insurance_demo_restore"
$env:RUNTIME_DIR = (Resolve-Path runtime_restored).Path
.\.venv\Scripts\python.exe scripts/serve.py
```

To run the worker against that restored copy, set the same two environment variables in a second PowerShell window and run `.\.venv\Scripts\python.exe scripts/worker.py`. Do not use the bootstrap installer or one-click launcher to start a restored snapshot. Use a dedicated terminal for recovery; closing it discards these environment-variable overrides.

The model predicts **document topics**, not disease or insurance risk. Weak labels and the small frozen eleven-document holdout limit conclusions. Repeated holdout checks in Part IV are regression gates, not new independent accuracy claims. All product publications need human review. A new or zero-vocabulary text always requires review; methodology pages are not assigned a valid medical topic. Prices do not depend on classifier probabilities.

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
