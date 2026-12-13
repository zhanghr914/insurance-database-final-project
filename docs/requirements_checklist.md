# Part IV requirement coverage

| Specification | Status | Concrete deliverable |
|---|---|---|
| Background: end-to-end program updates OLTP/ODS using unstructured-data ML results | Implemented and exercised | Topic → analyst proposal → approval → inherited ProductGuideline → immutable quote → policy. Model suggestions do not directly change personal prices. |
| Background: ongoing source updates / minimal technical intervention | Implemented and exercised | Continuous worker, bounded ten-minute CDC refresh, content versioning, durable jobs, retries, lease recovery and automatic eligible-snapshot checks. |
| 2.1 Select/design/implement workflow business use cases | Implemented | Research review/publication, quotation/revision/acceptance, underwriting, simulated payment, atomic issuance. |
| 2.2 Document use cases, processes and application design | Complete | docs/use_cases.md; activity graph, data model and reference architecture as PNG diagrams embedded in Word; Word sections 1–3. |
| 2.3 Reuse trained model; data module and seamless retraining | Implemented and tested | Original Part III trained artifact, immutable model registry, supervised labels separated from suggestions, candidate gate, activation/rollback. A real source refresh succeeded. |
| 2.4 Database connectivity and end-to-end application | Implemented and browser-verified | Flask + SQLAlchemy ORM + psycopg + PostgreSQL; five authenticated roles; original insurance tables written transactionally. |
| ORM extra credit | Implemented | Fourteen declarative ORM classes plus reflected inherited business classes, transaction boundaries and bounded explicit queries. |
| 2.5 Documentation, screenshots, query/ORM optimization | Complete | Twelve-page Word report, actual screenshots, 23 integration tests, two-SELECT research request, seven-plan synthetic benchmark, immutable snapshots with explained redundancy. |
| 2.6 Final reference architecture across business/application/DIKW/infrastructure | Complete | Four-domain diagram, foundational principles, planning/delivery/operating methods, governance responsibilities and mechanisms. |
| 2.6 Quality, leakage/loss prevention, lifecycle and bias/accountability | Implemented/documented to course scope | RLS and service role, role/owner checks, hash provenance, immutable audit/model/offer history, human approval, model scope limits and verified backup/restore. |
| Deliverable: Microsoft Word report | Complete | docs/Insurance_Final_Project_Report.docx; rendered and visually reviewed. |
| Deliverable: final Parts I–IV software via GitHub link in report | Published and verified | Public repository https://github.com/zhanghr914/insurance-database-final-project ; 25 original Parts I–III files match the supplied ZIP members byte for byte; Part IV support is separately documented. Actual URL is included in the final Word report. |
| Deliverable: correctly named ZIP | Prepared locally | zhang_wang_final-project_fa26.zip, containing Word report and runtime source, compact backup and consolidated evidence. |
| Brightspace upload | Not performed | No course submission was made on the user’s behalf. |

Part IV is verified locally. Existing Part II/III Supabase materials are retained, and no Part IV cloud redeployment is claimed. Real insurance issuance, real payment, clinical inference and full insurer production compliance are outside the synthetic demonstration.

Delivery layout: original Parts I–III remain 25 unchanged files. The Part IV Word report contains actual screenshots. Three PNG design diagrams are retained; duplicated PDF/SVG/DOT, standalone screenshots and report/diagram authoring tools are excluded. `evidence/verification.json` consolidates the measurements and provenance; `demo_snapshot/demo_backup.zip` preserves the complete recoverable snapshot.
