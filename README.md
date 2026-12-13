# Insurance Workbench — Final Database Systems Project

Hengrui Zhang and Boyu Wang · CSCI-GA.2433-001 · Part IV, Fall 2026

The application connects public-document topic routing to reviewed insurance product guidance, then carries the approved guidance into versioned quotes and a transactional policy-issuance workflow. It reuses the Part I–III insurance model, lake, frozen text corpus and trained classifier. All insurance records and prices are synthetic demonstrations.

## Current prepared computer

The verified app is available at http://127.0.0.1:5084 while its server is running. The companion `启动Part4.command` in the output directory starts the local database, installer, WSGI server and worker using the prepared environment. Stop an existing app on port 5084 before starting another copy. The script preserves the database. On this prepared computer it also selects `work/live_runtime`, keeping generated runtime files outside the delivery directory; when running commands manually here, set `RUNTIME_DIR` to that directory. On a new computer, runtime files are generated locally in `runtime/`.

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

For deterministic source replay, use the frozen `part4_support/model/documents.json` texts with stable source URLs. Do not present edited test prose as newly observed CDC material. `public_sources.json` configures a bounded ten-minute refresh; `scripts/refresh_sources.py` runs an immediate real refresh. A normal `worker.py --once` drains queued work without scheduling new source polls.

## Repository contents

- `app/`: authenticated Flask interface, SQLAlchemy entities and reflected inherited insurance ORM, business transactions, pipeline.
- `parts/part1`, `parts/part2`, `parts/part3`: exactly the 3, 17 and 5 original files supplied in the three submitted ZIPs. Original bytes are unchanged; only the Part I/II ZIP wrapper folders are omitted.
- `part4_support/`: 11 extracted runtime inputs used by Part IV, with provenance explained below. These are integration support files, not extra original Part II/III submissions.
- `migrations/`: standalone Part IV DDL and role/integrity migration; ORM remains the schema source.
- `scripts/`: initialization, startup, background worker, source refresh, performance verification, backup and recovery.
- `tests/`: PostgreSQL integration, HTTP permissions, source versioning and model lifecycle checks.
- `docs/`: Word final report, actor-labeled workflows, schema and reference architecture diagrams, detailed use cases.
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

## Source provenance of the 11 Part IV support inputs

The original 25 submission files are unchanged. `part4_support/sql/` contains seven sections extracted unchanged from the complete original Part III SQL. `model/documents.json` is the 53-text JSON value embedded in the original training script. The deployment pipeline matches the original model bundle in vocabulary, IDF, class coefficients and intercepts; metrics match its evaluation results. The fixed training/holdout split was reproduced using the original grouping and seed. These checks are in `evidence/verification.json` under `model_extraction` and `original_parts`.

## 中文运行与演示

1. 新电脑需要 Python 3.12 和 Docker Desktop，按上面的 Quick start 安装依赖、初始化，再分别启动网页服务与 worker。当前电脑也可双击交付目录里的“启动Part4.command”。
2. 打开 http://127.0.0.1:5084，五个演示账号为 customer、analyst、approver、underwriter、operator；本地示例密码为 CourseDemo!2026。
3. analyst 在研究队列确认主题、选择产品并提交建议；approver 审批发布。customer 获取报价并接受；underwriter 审核；operator 确认模拟付款；underwriter 出单。
4. operator 在 Data & models 提交数据更新，worker 负责采集、版本管理、分类，以及符合条件时的重训练、评估和激活。没有运行 worker 时，新任务会保留在队列中。
5. 演示备份合并在 demo_snapshot/demo_backup.zip，恢复命令见上文。恢复后应使用脚本打印的 DATABASE_URL 和 RUNTIME_DIR 启动；不要对恢复的快照再运行 bootstrap。
6. 正式报告在 docs/Insurance_Final_Project_Report.docx；老师第二部分 1–6 的对应表在 docs/requirements_checklist.md。所有业务记录、价格与付款均为合成演示。
7. 最终 ZIP 与本地项目、GitHub 保持同一版本。前三部分分别保留 3、17、5 个原件。报告制作工具、重复图形格式及独立截图已移出交付目录；报告中仍保留实际运行截图。
8. 尚未提交 Brightspace；请阅读 Word 报告后上传最终 ZIP。
