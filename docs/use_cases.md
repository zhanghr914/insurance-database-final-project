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

`workflows.png` is an actor-labeled activity graph. It is not claimed to be a formally validated BPMN 2.0 document. Part IV permits a modeling notation of choice.

## State transitions

- Research: pending → submitted → published; submitted → rejected → submitted.
- Quote: offered → accepted. Creating a revision leaves historical QuoteVersion rows unchanged.
- Application: pending → approved / declined / needs_information; needs_information → approved / declined / needs_information; approved + payment confirmed → issued.
- Job: queued → running → succeeded / failed; failed → queued on operator retry. Interrupted running jobs are reclaimed after a 15-minute lease.
- Model: candidate evaluation → active or rejected; active → retired; accepted retired → active on explicit rollback.

## Scope of business correctness

The application enforces the selected demonstration workflow, not every possible rule of a production insurer. It retains the richer inherited enterprise model. Real actuarial pricing, clinical prediction, producer-license adjudication across jurisdictions, real payments, legal policy documents and production insurance authorization are outside this course demonstrator.
