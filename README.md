# Insurance Workbench — Final Database Systems Project

Hengrui Zhang and Boyu Wang · CSCI-GA.2433-001 · Part IV, Fall 2026

The application connects public-document topic routing to reviewed insurance product guidance, then carries the approved guidance into versioned quotes and a transactional policy-issuance workflow. It reuses the Part I–III insurance model, lake, frozen text corpus and trained classifier. All insurance records and prices are synthetic demonstrations.

## Current prepared computer

The verified app is available at http://127.0.0.1:5084 while its server is running. The companion `启动Part4.command` in the output directory starts the local database, installer, WSGI server and worker using the prepared environment. Stop an existing app on port 5084 before starting another copy. The script preserves the database.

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
6. Test repeat requests, expired/old offers, payment failure and invalid roles. See `tests/test_workflows.py`, JUnit evidence and the runbook for the tested alternatives.

For deterministic source replay, use the frozen `part4_support/model/documents.json` texts with stable source URLs. Do not present edited test prose as newly observed CDC material. `public_sources.json` configures a bounded ten-minute refresh; `scripts/refresh_sources.py` runs an immediate real refresh. A normal `worker.py --once` drains queued work without scheduling new source polls.

## Repository contents

- `app/`: authenticated Flask interface, SQLAlchemy entities and reflected inherited insurance ORM, business transactions, pipeline.
- `parts/part1`, `parts/part2`, `parts/part3`: exactly the 3, 17 and 5 original files supplied in the three submitted ZIPs. Original bytes are unchanged; only the Part I/II ZIP wrapper folders are omitted.
- `part4_support/`: 11 extracted runtime inputs used by Part IV, with provenance explained in its README. These are integration support files, not extra original Part II/III submissions.
- `migrations/`: standalone Part IV DDL and role/integrity migration; ORM remains the schema source.
- `scripts/`: setup, WSGI server, worker, live refresh, verification, report generation and backup demonstration.
- `tests/`: PostgreSQL integration, HTTP permissions, source versioning and model lifecycle checks.
- `docs/`: Word final report, actor-labeled workflows, schema and reference architecture diagrams, detailed use cases.
- `evidence/`: actual UI captures, JUnit results, measured plans/counts, source refresh and restore evidence.
- `demo_snapshot/`: frozen public/synthetic database and referenced runtime files, excluding session secrets.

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

To restore the recorded demo to a new disposable local database, run `python scripts/restore_snapshot.py insurance_demo_restore --runtime-dir runtime_restored` after the PostgreSQL container is running. The command verifies the packaged database/model/source hashes, refuses existing destinations, creates required local roles, restores the dump and copies the referenced files. It prints the connection/runtime variables for launching that restored copy. Do not run bootstrap over a restored snapshot.

The model predicts **document topics**, not disease or insurance risk. Weak labels and the small frozen eleven-document holdout limit conclusions. Repeated holdout checks in Part IV are regression gates, not new independent accuracy claims. All product publications need human review. A new or zero-vocabulary text always requires review; methodology pages are not assigned a valid medical topic. Prices do not depend on classifier probabilities.

## GitHub and final submission

Public software repository: [zhanghr914/insurance-database-final-project](https://github.com/zhanghr914/insurance-database-final-project). The repository includes final Parts I–IV, the Word/PDF report, trained models, source data and verification evidence. Original Parts I–III are verified against the user-supplied ZIPs in `evidence/original_parts_verification.json`. See `evidence/github_publication.json` for publication verification.

The final Word report contains the real repository URL. The local submission ZIP remains named `zhang_wang_final-project_fa26.zip`. Review the report and submit the ZIP through Brightspace; no Brightspace submission has been made automatically.
