# AI Expense Claim Assistant — Project Brief

Portfolio project by a Year 3 Computer Engineering student (comfortable with Python, SQL, Java) aiming for fintech product management / business analyst roles. The project is on their resume, so the finished work must genuinely match these bullets:

- Defined requirements and mapped the claim review process for an AI tool that automates receipt data entry and expense policy checks for finance teams; prototyped the interface in Figma
- Built the tool with Python, Streamlit and an LLM API to extract vendor, date, amount and category from receipts and flag policy breaches such as duplicate and over-limit claims
- Wrote test cases for 30 receipts and iterated on prompts, raising field-extraction accuracy from X% to Y%

## Decisions made

- **LLM provider:** Google Gemini (vision-capable). All LLM calls live in ONE module (`llm_client.py`) so the provider can be swapped later. Model name comes from `.env` (`GEMINI_MODEL`).
- **Version control:** git, pushed to GitHub. Commit at the end of each phase. Ask before pushing.

## Ground rules

- **Never fabricate results.** Accuracy numbers must come from real evaluation runs on the user's real receipts. The user updates the resume with whatever the actual numbers are.
- Keep code simple and readable. The user must explain every part in interviews, so briefly explain key design decisions as you go.
- Work in phases. Stop at the end of each phase so the user can test and ask questions before moving on.
- API keys go in `.env`, which is in `.gitignore`. Never commit keys or receipt images.

## Phases

### Phase 1 — Product docs (the PM part)
- `docs/requirements.md`: problem statement, users (employee submitting a claim, finance reviewer), user stories, functional and non-functional requirements, in/out of scope, success metrics.
- `docs/claim-review-process.md`: current-state vs future-state claim review flow as Mermaid diagrams, showing where the tool saves time and reduces errors.
- `docs/figma-spec.md`: screen-by-screen spec (upload, review/edit extracted fields, flagged claims, reviewer dashboard) with layout, components and states, detailed enough for the user to build the prototype in Figma themself.

### Phase 2 — Receipt extraction
- Accept receipt images (JPG/PNG) and PDFs.
- Send to a vision-capable LLM and return structured JSON: vendor, date (ISO format), total amount, currency, category (fixed list: meals, transport, accommodation, office supplies, entertainment, other), plus an "unreadable/low confidence" flag.
- Validate output with pydantic; handle malformed responses with a retry.
- Keep prompts in versioned files (`prompts/extract_v1.txt`, v2...) to iterate and compare.

### Phase 3 — Policy checks (deterministic Python rules, not the LLM)
- Rules in `policy.yaml`: per-category spending limits, duplicate claims (same vendor + date + amount, and identical image hash), dates in the future or outside the claim period, missing required fields, disallowed categories.
- Every flag carries a plain-English reason a finance reviewer can read.

### Phase 4 — Streamlit app
- Employee view: upload receipt, see extracted fields, correct them, submit claim.
- Reviewer view: table of claims with status and flags, filter by flag type, approve/reject, export to CSV.
- Store claims in SQLite.

### Phase 5 — Evaluation
- `tests/receipts/` for 30 receipt photos, plus `tests/ground_truth.csv` filled in by hand.
- `scripts/evaluate.py`: runs extraction on all receipts, compares each field to ground truth (normalising dates, amounts, vendor name variations), reports per-field and overall accuracy, and lists the failures.
- Save every run with its prompt version to `results/` for a real before/after history.
- pytest unit tests for the policy rules.

### Phase 6 — Polish
- README with screenshots, setup steps, an architecture diagram and the evaluation results table.
- A short list of interview talking points: trade-offs, limitations, what to build next.

## Progress
- [~] Phase 1 — Product docs (drafted 2026-12-04, committed; awaiting user review)
- [ ] Phase 2 — Receipt extraction
- [ ] Phase 3 — Policy checks
- [ ] Phase 4 — Streamlit app
- [ ] Phase 5 — Evaluation
- [ ] Phase 6 — Polish
