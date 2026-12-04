# Requirements — AI Spend & Split Assistant

**Status:** Draft v2 (pivoted from a B2B expense-claim tool to a personal app) · **Owner:** Product (portfolio project) · **Last updated:** 2026-12-04

---

## 1. Problem statement

Two everyday money chores take more effort than they should:

**Splitting a bill with friends.** When a group eats out, one person usually pays and everyone pays them back for *what they ate*. Working out each share is fiddly: you have to add up each person's dishes, then share out the service charge and GST fairly, then round to the cent. In practice people:
- do rough mental maths or split evenly, so someone who had a $9 noodle subsidises someone who had a $28 steak;
- forget who had what by the time they get home;
- lose track of who has paid back, and awkwardly chase friends days later.

**Knowing where your money goes.** Receipts pile up or get thrown away. Typing them into a budgeting app is tedious, so most people don't, and only notice overspending at the end of the month. When you pay for the whole table, your bank statement also overstates your own spending — you paid $59 but only ate $17 of it.

**Opportunity:** one photo of the receipt should be enough. An LLM reads the receipt (including each line item), the user taps who ate what, and deterministic rules calculate exact shares, track who owes whom, and log the user's own share as spending against their budgets.

> **Assumptions to validate:** how long manual splitting takes and how often shares are wrong. This project measures extraction accuracy and split correctness; time saved is stated as a hypothesis.

---

## 2. Users

| Persona | Who they are | What they want | Current pain |
|---|---|---|---|
| **Owner (primary user)** | A student or young professional who eats out with friends several times a week and wants to keep an eye on spending. Uses the app on their phone, often at the restaurant table. | Split bills fairly in seconds; get paid back without chasing; see where their money goes. | Mental maths; forgetting who ate what; no idea of real monthly spending. |
| **Friends (secondary)** | People the owner eats out with. They **don't use the app** — they appear as names on a bill and receive a "you owe me" message. | Know exactly what they owe and why, and trust that it's fair. | Vague "you owe me like 20 bucks" messages; being over-charged on even splits. |

Design consequence: the app is **single-user with no logins**. Everything a friend needs must fit in a message the owner can copy and send (e.g. on WhatsApp/Telegram, paid via PayNow).

---

## 3. User stories

### Capture
| ID | Story | Acceptance criteria |
|---|---|---|
| C1 | As the owner, I want to take a photo of a receipt (or upload one) so that I don't type anything. | Accepts camera photos, JPG, PNG, PDF; works on a phone browser. |
| C2 | As the owner, I want vendor, date, total, currency and category filled in automatically. | Fields pre-filled; ISO date; category from the fixed list. |
| C3 | As the owner, I want each line item, the service charge and GST read from the receipt so that I can split by item. | Items listed with name, quantity and price; service charge, tax and other charges/discounts shown separately. |
| C4 | As the owner, I want to correct anything the AI got wrong, and be warned when the receipt was hard to read or the numbers don't add up. | All fields and items editable; low-confidence warning; warning if items + charges ≠ total. |

### Split
| ID | Story | Acceptance criteria |
|---|---|---|
| S1 | As the owner, I want to choose whether a receipt is "just me" or "split with friends". | One clear choice after review. |
| S2 | As the owner, I want to add the friends at the table, picking from people I've split with before. | Remembered friend names; can add a new one in one step. |
| S3 | As the owner, I want to tap each item to assign it to whoever ate it, including shared items split between several people. | Every item must be assigned before the split is saved; shared items are divided equally among the people chosen. |
| S4 | As the owner, I want each person's share to include their fair part of the service charge and GST. | Charges allocated in proportion to each person's item subtotal; shares shown with a breakdown (items + charges). |
| S5 | As the owner, I want the shares to add up exactly to what was paid. | Sum of shares = receipt total, to the cent, every time. |
| S6 | As the owner, I want to record who paid — me or a friend. | If I paid, friends owe me; if a friend paid, I owe that friend my share. |
| S7 | As the owner, I want a ready-to-send message for each friend. | e.g. "Pasta Bar, 14 Dec: you had Pink Salmon (18.50) + service & GST (3.68) = SGD 22.18. PayNow me when you can!" — copy in one tap. |

### Balances
| ID | Story | Acceptance criteria |
|---|---|---|
| B1 | As the owner, I want to see who owes me and whom I owe, per friend, across all bills. | Net balance per friend, with the bills behind it. |
| B2 | As the owner, I want to mark a friend's debt as paid. | Settled debts disappear from the balance but stay in history. |

### Spending
| ID | Story | Acceptance criteria |
|---|---|---|
| T1 | As the owner, I want my spending to count only my own share of split bills. | A SGD 59.36 bill where I ate SGD 17.39 adds 17.39 to my spending. |
| T2 | As the owner, I want to see spending by category, vendor and month. | Totals and a simple chart; filter by month. |
| T3 | As the owner, I want monthly budgets per category and to be warned when I go over. | Plain-English warning, e.g. "Meals: SGD 342.10 spent of SGD 300.00 budget this month (SGD 42.10 over)." |
| T4 | As the owner, I want to be warned if I log the same receipt twice. | Flags identical file, or same vendor + date + total. |
| T5 | As the owner, I want to export my records to CSV. | One-tap CSV of expenses and splits. |

---

## 4. Functional requirements

| ID | Requirement | Stories |
|---|---|---|
| **Extraction** | | |
| F1 | Accept camera photos and JPG, PNG, PDF uploads. | C1 |
| F2 | LLM returns JSON: `vendor`, `date` (ISO 8601), `total_amount`, `currency` (ISO 4217), `category`, `low_confidence`, `line_items` (name, quantity, price), `subtotal`, `service_charge`, `tax`, `other_charges` (fees/discounts, may be negative). | C2, C3 |
| F3 | `category` ∈ {meals, transport, accommodation, office supplies, entertainment, groceries, shopping, other}. *(Final list confirmed in Phase 2.)* | C2 |
| F4 | Validate with pydantic; retry once with the error; on second failure fall back to manual entry. | C4 |
| F5 | Prompts are versioned files; the version is stored with each extraction. | — |
| **Splitting (deterministic Python)** | | |
| F6 | Each item is assigned to one or more people; a shared item's price is divided equally among them. | S3 |
| F7 | Charges (service, tax, other) are allocated in proportion to each person's item subtotal, using the amounts printed on the receipt. | S4 |
| F8 | Rounding uses the largest-remainder method so the shares sum exactly to the receipt total. | S5 |
| F9 | The payer is recorded; debts are created from every non-payer to the payer. | S6, B1 |
| F10 | A shareable message is generated per friend with their items and amount. | S7 |
| **Checks (deterministic Python, plain-English reasons)** | | |
| F11 | Reconciliation: warn if line items + charges ≠ total (tolerance 1 cent). | C4 |
| F12 | Duplicate: identical file hash, or same vendor + date + total as an existing record. | T4 |
| F13 | Date in the future; missing required fields. | C4 |
| F14 | Foreign currency: flagged; excluded from budget totals (no conversion in v1). | T3 |
| F15 | Monthly category budgets from `budgets.yaml`; warning when the month's spending in a category exceeds its budget. | T3 |
| **Data & views** | | |
| F16 | Store receipts, items, splits, friends, debts and settlements in SQLite, behind a single `db.py` module. | B1, B2, T2 |
| F17 | Store both the AI-extracted values and the user's corrected values. | — |
| F18 | Balances view (per friend, mark settled), spending view (category / vendor / month, budgets), CSV export. | B1, B2, T2, T5 |
| **Evaluation** | | |
| F19 | Evaluation script on 30 labelled receipts: per-field accuracy for main fields, line-item accuracy for itemised receipts, list of failures; every run saved with its prompt version. | — |

> **Why store AI and corrected values (F17)?** The difference is a free, ongoing accuracy signal from real use, beyond the fixed 30-receipt test set.

---

## 5. Non-functional requirements

| Area | Requirement |
|---|---|
| **Mobile** | Capture, review and split screens usable one-handed on a phone browser (single column, large tap targets). |
| **Speed** | Extraction returns within ~10 s so the user can split at the table. (Target; to be measured.) |
| **Correctness** | Split maths is exact to the cent and covered by unit tests; money uses `Decimal`, never `float`. |
| **Accuracy** | Extraction accuracy measured on a fixed labelled set; never estimated or fabricated. |
| **Reliability** | A failed or malformed LLM response never crashes the app; manual entry is always possible. |
| **Explainability** | Every share shows its breakdown; every warning states the numbers behind it. |
| **Privacy** | Single private deployment (invited viewers only). API key in `.env` / Streamlit Secrets, never in git. Receipt images never committed. Receipts are sent only to the configured LLM provider. |
| **Maintainability** | One module each for the LLM (`llm_client.py`) and the database (`db.py`), so either can be swapped. |
| **Cost** | One LLM call per receipt (plus at most one retry); runs on free hosting. |

---

## 6. Scope

### In scope (v1)
- Photo/upload capture, extraction of main fields and line items, editing
- "Just me" expenses and itemised splits, shared items, proportional charges, exact rounding
- Who paid (me or a friend), per-friend balances, mark as settled, copyable message
- Spending by category / vendor / month, monthly category budgets, duplicate and reconciliation checks
- SQLite storage, CSV export, private deployment on Streamlit Community Cloud
- Offline evaluation on 30 labelled receipts with prompt-version history

### Out of scope (v1)
- Friend accounts, logins, or friends editing bills themselves
- Sending payment requests or moving money (no PayNow/bank integration — the app only produces a message)
- Currency conversion (foreign receipts are flagged)
- Splitting by custom percentages or unequal shares of one item (shared items split equally)
- Bank-statement import, recurring expenses, income tracking
- Native iOS/Android app (it's a mobile web app; "Add to Home Screen")
- Persistent hosted database (SQLite resets on Streamlit Cloud restarts — see risks)

---

## 7. Success metrics

| Metric | How it's measured | Target (hypothesis) |
|---|---|---|
| **Field-extraction accuracy** (primary) | `scripts/evaluate.py` on 30 labelled receipts | Improve from the v1-prompt baseline; real numbers recorded in `results/` |
| **Line-item accuracy** (primary) | Same script, itemised receipts: % of items with correct name and price; % of receipts whose items reconcile to the total | Improve from baseline; real numbers in `results/` |
| **Split correctness** | Unit tests: shares always sum to the total; proportional charges; shared items; rounding edge cases | 100% of tests pass |
| **Time to split a bill** | Stopwatch: photo → messages ready, on real receipts | Hypothesis: under 1 minute for a 4-person meal; measure during testing |
| **Correction rate** (real use) | % of receipts where the user edited an AI-extracted value (from stored AI vs final values) | Lower is better; tracked, not targeted |

Targets are hypotheses. The README will report the real numbers only.

---

## 8. Risks and mitigations

| Risk | Mitigation |
|---|---|
| LLM misreads an item price or misses an item | Reconciliation check (items + charges vs total) warns the user before splitting; every item is editable. |
| LLM treats modifier lines ("Chilli Flakes", "Less ice") as items | Prompt instruction + evaluation on real restaurant receipts; user can delete a line. |
| Rounding makes shares add up to 1 cent more/less than the total | Largest-remainder rounding; unit-tested. |
| Charges printed differently across restaurants (service charge before/after GST, discounts) | Use the printed amounts and allocate them proportionally, rather than recomputing from rates. |
| Data loss: Streamlit Cloud's disk resets | Documented limitation; CSV export as backup; `db.py` isolates storage so it can move to hosted Postgres. |
| Public URL lets others use the API quota or see data | Deploy as a private app with invited viewers only. |
| Small test set (30 receipts) gives noisy accuracy | Report per-field numbers and list failures; note the limitation. |
