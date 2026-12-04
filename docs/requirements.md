# Requirements — AI Expense Claim Assistant

**Status:** Draft v1 · **Owner:** Product (portfolio project) · **Last updated:** 2026-12-04

---

## 1. Problem statement

When an employee claims an expense, someone has to type the receipt details into a form, and a finance reviewer then has to check that claim against the company's expense policy. Both steps are manual:

- **Employees** re-type vendor, date, amount and category from a paper or photographed receipt. This is slow and error-prone (typos in amounts, wrong dates, wrong category).
- **Finance reviewers** read every receipt and every claim line, compare them, and mentally apply the policy: *Is this over the meal limit? Have I seen this receipt before? Is the date inside this claim period?* Duplicate and over-limit claims slip through when reviewers are busy, and clean claims wait in the same queue as risky ones.

**Opportunity:** use an LLM to read the receipt and pre-fill the claim, and use deterministic rules to check every claim against policy automatically, so reviewers spend their time on the claims that actually need judgement.

> **Assumption to validate:** the size of the time saving. This project does not have access to a real finance team's data, so time-per-claim figures in this document are stated as hypotheses, not measurements.

---

## 2. Users

| Persona | Who they are | What they want | Current pain |
|---|---|---|---|
| **Employee (claimant)** | Any staff member who spends money on company business — travel, client meals, supplies. Submits a few claims a month, usually on a phone. | Get reimbursed quickly with minimal typing. | Manual data entry; claims bounced back for small mistakes. |
| **Finance reviewer** | Accounts-payable or finance operations staff who approve claims. Reviews many claims per week on a desktop. | Approve clean claims fast; catch policy breaches and fraud reliably; have an audit trail. | Reads every receipt by hand; easy to miss duplicates; no prioritisation of risky claims. |

Secondary stakeholder: **Finance manager / policy owner** — sets spending limits and the allowed categories (edits `policy.yaml`). Not a direct user of the UI in this version.

---

## 3. User stories

### Employee
| ID | Story | Acceptance criteria |
|---|---|---|
| E1 | As an employee, I want to upload a photo or PDF of my receipt so that I don't have to type the details. | Accepts JPG, PNG, PDF. Rejects other file types with a clear message. |
| E2 | As an employee, I want the vendor, date, amount, currency and category filled in automatically so that submitting takes seconds. | Fields are pre-filled after upload; date shown in ISO format (YYYY-MM-DD); category is one of the fixed list. |
| E3 | As an employee, I want to correct any field the AI got wrong before I submit so that my claim is accurate. | Every extracted field is editable; my corrected value is what gets saved. |
| E4 | As an employee, I want to be told if the receipt was hard to read so that I double-check the fields. | A visible warning appears when the model marks the extraction as low-confidence/unreadable. |
| E5 | As an employee, I want to see policy warnings before I submit so that I can fix mistakes or add a justification. | Policy flags (e.g. over limit) are shown with a plain-English reason before submission. |

### Finance reviewer
| ID | Story | Acceptance criteria |
|---|---|---|
| R1 | As a reviewer, I want to see all claims in one table with their status and flags so that I know what needs attention. | Table shows claim ID, employee, vendor, date, amount, category, status, flags. |
| R2 | As a reviewer, I want to filter claims by flag type so that I can work through risky claims first. | Filter by: duplicate, over limit, date issue, missing field, disallowed category, low confidence, no flags. |
| R3 | As a reviewer, I want each flag to explain *why* it was raised in plain English so that I can decide quickly without re-checking the policy. | e.g. "Meals limit is SGD 50.00; this claim is SGD 72.40 (SGD 22.40 over)." |
| R4 | As a reviewer, I want to be warned about duplicate claims, including the same receipt uploaded twice, so that the company doesn't pay twice. | Flags same vendor + date + amount, and identical file hash; names the earlier matching claim. |
| R5 | As a reviewer, I want to approve or reject a claim so that the decision is recorded. | Status changes to Approved / Rejected; decision is saved in the database. |
| R6 | As a reviewer, I want to export claims to CSV so that I can load them into the payment or accounting system. | CSV includes all table columns and respects the current filter. |

---

## 4. Functional requirements

| ID | Requirement | Story |
|---|---|---|
| **Extraction** | | |
| F1 | Accept receipt uploads in JPG, PNG and PDF format. | E1 |
| F2 | Send the receipt to a vision-capable LLM and return structured JSON with: `vendor`, `date` (ISO 8601), `total_amount`, `currency` (ISO 4217 code), `category`, `low_confidence` (boolean). | E2, E4 |
| F3 | `category` must be one of: meals, transport, accommodation, office supplies, entertainment, other. | E2 |
| F4 | Validate the LLM output against a schema (pydantic). If it is malformed, retry once; if it still fails, return empty fields with `low_confidence = true` so the employee can enter them manually. | E2, E4 |
| F5 | Prompts are stored as versioned files (`prompts/extract_v1.txt`, `v2`, …) and the version used is recorded with each extraction. | — (evaluation) |
| **Policy checks** | | |
| F6 | Policy rules are defined in `policy.yaml`, not hard-coded, so finance can change limits without touching code. | — |
| F7 | Check per-category spending limits. | R3 |
| F8 | Detect duplicates: (a) same vendor + date + amount as an existing claim; (b) identical file hash (same image/PDF uploaded twice). | R4 |
| F9 | Flag dates in the future or outside the configured claim period. | R3 |
| F10 | Flag missing required fields. | R3 |
| F11 | Flag disallowed categories. | R3 |
| F12 | Policy checks are deterministic Python rules — **not** the LLM — so the same claim always gets the same result. | R3 |
| F13 | Every flag has a type and a plain-English reason. | R3 |
| **Claim workflow** | | |
| F14 | Employee can edit extracted fields and submit a claim; both the AI-extracted values and the final submitted values are stored. | E3 |
| F15 | Claims are stored in SQLite with status: Submitted → Approved / Rejected. | R5 |
| F16 | Reviewer table with filter by flag type, approve/reject actions, and CSV export. | R1, R2, R5, R6 |
| **Evaluation** | | |
| F17 | An evaluation script runs extraction on a labelled test set (30 receipts), compares each field to hand-written ground truth, and reports per-field and overall accuracy plus a list of failures. | — |
| F18 | Every evaluation run is saved with its prompt version and timestamp. | — |

> **Why store both AI and final values (F14)?** The difference between what the model extracted and what the employee submitted is a free, ongoing accuracy signal from real use — useful beyond the fixed 30-receipt test set.

---

## 5. Non-functional requirements

| Area | Requirement |
|---|---|
| **Accuracy** | Field-extraction accuracy is measured on a fixed labelled test set; results are never estimated or fabricated. |
| **Latency** | Extraction should return within ~10 seconds per receipt so the employee waits on the upload screen, not in a queue. (Target; to be measured.) |
| **Reliability** | A malformed or failed LLM response never crashes the app; the user can always fall back to manual entry. |
| **Explainability** | Every flag states the rule and the numbers behind it. |
| **Determinism** | Policy decisions are rule-based and reproducible; the LLM only does extraction. |
| **Security & privacy** | API keys live in `.env` (git-ignored). Receipt images are never committed to git. Receipts are sent only to the configured LLM provider. |
| **Maintainability** | All LLM calls live in one module so the provider can be swapped. Policy lives in a config file. Code stays simple enough to explain line by line. |
| **Cost** | One LLM call per receipt (plus at most one retry). |

---

## 6. Scope

### In scope (v1)
- Single-receipt upload and extraction (JPG/PNG/PDF)
- Editable extracted fields and claim submission
- Rule-based policy checks from `policy.yaml`
- Reviewer table: filter, approve/reject, CSV export
- Local SQLite storage
- Offline evaluation on 30 labelled receipts with prompt-version history

### Out of scope (v1)
- User accounts, login and role-based access (the two views are tabs in one app)
- Multi-currency conversion (currency is captured, but limits assume claim currency matches policy currency; mismatches are flagged, not converted)
- Line-item extraction (only the receipt total)
- Payment/reimbursement and integration with accounting systems (CSV export only)
- Multi-step approval chains, manager approval, delegation
- Mobile app (Streamlit works in a mobile browser, but no native app)
- Fraud detection beyond the duplicate rules (e.g. altered-image detection)

---

## 7. Success metrics

| Metric | How it's measured | Target (hypothesis) |
|---|---|---|
| **Field-extraction accuracy** (primary) | `scripts/evaluate.py` on 30 labelled receipts: % of fields matching ground truth, per field and overall | Improve from the v1 prompt baseline through prompt iteration; actual numbers recorded in `results/` |
| **Policy-check correctness** | pytest unit tests covering every rule, including edge cases (exactly at limit, boundary dates) | 100% of tests pass |
| **Duplicate catch rate** | Seeded duplicate claims in testing are flagged | All seeded duplicates flagged |
| **Employee correction rate** (in real use) | % of submitted claims where the employee changed at least one AI-extracted field | Tracked from stored AI vs final values; lower is better |
| **Reviewer time per claim** (in real use) | Would need a pilot with real reviewers | Not measured in this project — listed as a next step |

Targets are hypotheses. Only the first three are measurable within this project; the README will report the real numbers.

---

## 8. Risks and mitigations

| Risk | Mitigation |
|---|---|
| LLM misreads a field (e.g. subtotal vs total, wrong date format) | Employee confirms/edits every field; low-confidence flag; prompt iteration measured by evaluation. |
| LLM returns malformed JSON | Pydantic validation + one retry + manual-entry fallback. |
| Model "hallucinates" a value for an unreadable receipt | Prompt instructs the model to return null and set `low_confidence` rather than guess; evaluated on blurry receipts in the test set. |
| Sensitive data sent to a third-party API | Documented; in a real deployment would require a vendor data-processing agreement. |
| Small test set (30 receipts) gives noisy accuracy | Report per-field numbers and list failures, not just one headline figure; note the limitation. |
