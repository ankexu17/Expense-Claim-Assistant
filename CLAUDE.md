# AI Spend & Split Assistant — Project Brief

(Working title. Repo/folder is still named `expense-claim-assistant`.)

Portfolio project by a Year 3 Computer Engineering student (comfortable with Python, SQL, Java) aiming for fintech product management / business analyst roles. The project is on their resume, so the finished work must genuinely match the resume bullets.

## Product (pivoted 2026-12-04)

A **personal** mobile-friendly app for one user (the owner) and their friends:
1. **Track spending** — snap a receipt, the app logs vendor, date, amount, category; see spending by category / vendor / month against personal monthly budgets.
2. **Split bills with friends** — one person pays, snaps the receipt, assigns each line item to whoever ate it (or splits shared items). Each person pays for their own items plus a proportional share of service charge and GST, rounded so the shares add up exactly to the total paid. The app tracks who owes whom until settled.

Originally this was a B2B expense-claim tool for finance teams (claim review, expense policy). The user dropped that framing; do not reintroduce finance-team / claim-approval features.

### Product decisions
- **Single user, no logins.** Friends are just names on a bill. The owner records bills they paid (friends owe them) and bills a friend paid (owner owes the friend), and marks debts settled.
- **Owner's spending = owner's share only.** If the owner pays SGD 59.36 but ate SGD 17.39 of it, spending is 17.39; the rest is money owed back, not spending.
- **Split rule:** charges (service charge, GST, other fees/discounts) are allocated in proportion to each person's item subtotal, using the amounts printed on the receipt (not recomputed from rates). Rounding uses the largest-remainder method so shares sum exactly to the total.
- **Mobile-first** for capture/split screens; deploy to Streamlit Community Cloud as a private app with the API key in Streamlit Secrets.
- **Home currency SGD.** Foreign-currency receipts are flagged, not converted (v1).

## Draft resume bullets (user to finalise — must match the finished work)

- Defined requirements and mapped the shared-bill workflow for an AI app that turns receipt photos into a personal spending log and itemised bill splits among friends; prototyped the mobile interface in Figma
- Built the app with Python, Streamlit and an LLM API to extract vendor, date, total, category and line items from receipts, split bills by who ate what with service charge and GST allocated to the cent, and track spending against monthly budgets
- Wrote test cases for 30 receipts and iterated on prompts, raising field-extraction accuracy from X% to Y% and line-item accuracy from A% to B%

## Technical decisions

- **LLM provider:** Google Gemini (vision-capable). All LLM calls live in ONE module (`llm_client.py`) so the provider can be swapped later. Model name comes from `.env` (`GEMINI_MODEL`); using `gemini-3.5-flash` (gemini-2.5-flash is closed to new users as of 2026-12).
- **Database:** SQLite, with all DB access in ONE module (`db.py`) so it can be swapped for hosted Postgres later (Streamlit Cloud's disk is not persistent).
- **Rules are deterministic Python, not the LLM:** splitting maths, budget checks, duplicate detection.
- **Version control:** git, pushed to GitHub (`origin` = github.com/ankexu17/Expense-Claim-Assistant). Commit at the end of each phase. Ask before pushing.

## Ground rules

- **Never fabricate results.** Accuracy numbers must come from real evaluation runs on the user's real receipts. The user updates the resume with whatever the actual numbers are.
- Keep code simple and readable. The user must explain every part in interviews, so briefly explain key design decisions as you go.
- Work in phases. Stop at the end of each phase so the user can test and ask questions before moving on.
- API keys go in `.env`, which is in `.gitignore`. Never commit keys or receipt images. Never use a token/key the user pastes in chat; tell them to revoke it.

## Phases

### Phase 1 — Product docs (the PM part) — redo for the personal app
- `docs/requirements.md`: problem, user (owner) and friends, user stories, functional / non-functional requirements, in/out of scope, success metrics.
- `docs/process-map.md`: current-state vs future-state flows (tracking spending; splitting a bill and getting paid back) as Mermaid diagrams, showing where the app saves time and reduces errors.
- `docs/figma-spec.md`: mobile screen-by-screen spec (capture, review fields + items, assign items to people, split summary, balances / settle up, spending dashboard) with layout, components and states.

### Phase 2 — Receipt extraction (done for main fields) → extend to line items
- Done: JPG/PNG/PDF in; vendor, date (ISO), total, currency, category, low-confidence flag; pydantic validation; one retry; versioned prompts.
- Extend schema: line items (name, quantity, price), subtotal, service charge, tax (GST), other charges/discounts. Update `prompts/extract_v1.txt` (no evaluation has been run yet, so v1 is redefined rather than versioned).

### Phase 3 — Rules (deterministic Python)
- `splitter.py`: assign items to people (incl. shared items), allocate charges proportionally, largest-remainder rounding, shares sum exactly to total.
- Checks with plain-English reasons: monthly category budgets (`budgets.yaml`), duplicate receipt (file hash; vendor + date + amount), future date, missing fields, items + charges don't add up to the total (catches extraction errors), foreign currency.
- Replaces the old claim-policy code (`policy.py` / `policy.yaml`, never committed).
- pytest unit tests for every rule and the splitter.

### Phase 4 — Streamlit app (mobile-first)
- Scan: upload/take photo → review and correct fields and items → choose "Just me" or "Split".
- Split: add friends, assign items, see each person's share, copyable "you owe me" message.
- Balances: who owes whom, mark settled.
- Spending: by category / vendor / month vs budgets; CSV export.
- SQLite via `db.py`.

### Phase 5 — Evaluation
- `tests/receipts/` (30 real receipts) + hand-filled ground truth: `tests/ground_truth.csv` (main fields) and line items for restaurant receipts.
- `scripts/evaluate.py`: per-field and overall accuracy, line-item accuracy, list of failures; normalise dates, amounts, vendor variants.
- Save every run with its prompt version to `results/` for a real before/after history.

### Phase 6 — Deploy
- Streamlit Community Cloud, private app, invited viewers only, key in Secrets; test on phone ("Add to Home Screen").

### Phase 7 — Polish
- README with screenshots, setup, architecture diagram, evaluation results table, live demo note.
- Interview talking points: trade-offs, limitations, what to build next.

## Progress
- [~] Phase 1 — Rewritten for the personal app and committed 2026-12-04 (requirements.md, process-map.md [renamed from claim-review-process.md], figma-spec.md mobile); pushed (950c982); awaiting user review.
  - Categories (confirmed 2026-12-04): meals, transport, groceries, shopping, entertainment, accommodation, other.
- [~] Phase 2 — Main-field extraction committed and pushed (d85ad5e). Line items, subtotal, service charge, tax and other_charges added 2026-12-04 (prompt v1 redefined); real receipt extracted correctly and items + charges reconcile to the total; committed 2026-12-04.
  - Extraction rules: every line with its own price is an item; unpriced modifier lines are skipped; tax/service only when added on top (null if 'GST incl.'); discounts/rounding/fees go in other_charges (discounts negative).
  - Observed: with the new prompt the model returned low_confidence=false even though the vendor was hidden (null). Don't rely on low_confidence alone; the missing-field check covers it.
  - Ground-truth convention: leave a field blank when it is unreadable on the receipt (e.g. vendor covered), so a `null` from the model counts as correct.
  - v2 prompt idea to test only if evaluation shows date errors: Singapore receipts are day-first (DD/MM/YY).
- [~] Phase 3 — Rules built 2026-12-04: splitter.py (charges = total − items, shared proportionally; largest-remainder rounding once at the end; ties to first-listed person; debts_from_split), checks.py + budgets.yaml (missing fields, future date, foreign currency, does-not-add-up with 1-cent tolerance, duplicates, low confidence, monthly budgets), scripts/split_receipt.py terminal demo; old claim-policy code removed. Real receipt splits to 17.39 / 22.18 / 19.79 = 59.36. Committed 2026-12-04; awaiting user review.
  - Dropped from the old claim rules: claim period / max receipt age, disallowed categories.
- [ ] Phase 4 — Streamlit app
- [ ] Phase 5 — Evaluation
- [ ] Phase 6 — Deploy
- [ ] Phase 7 — Polish
