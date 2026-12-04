# Claim Review Process — Current State vs Future State

This document maps how an expense claim moves from receipt to reimbursement today (manual), and how it moves with the AI Expense Claim Assistant. It highlights where the tool removes manual work and where it reduces errors.

> Diagrams are written in Mermaid. They render automatically on GitHub; locally, use a Markdown preview with Mermaid support or paste into <https://mermaid.live>.

---

## 1. Current state (manual)

```mermaid
flowchart TD
    subgraph EMP["Employee"]
        A([Spends money on company business]) --> B[Keeps paper receipt / takes photo]
        B --> C["Opens claim form<br/>⚠️ Manually types vendor, date,<br/>amount, currency, category"]
        C --> D[Attaches receipt image]
        D --> E[Submits claim]
    end

    subgraph FIN["Finance reviewer"]
        E --> F[Claim lands in a single queue<br/>clean and risky claims mixed]
        F --> G["⚠️ Opens receipt and compares<br/>it to typed fields by eye"]
        G --> H["⚠️ Looks up policy limits<br/>for this category"]
        H --> I["⚠️ Tries to remember / search<br/>for duplicate claims"]
        I --> J["⚠️ Checks date is within<br/>claim period"]
        J --> K{Any issue?}
        K -- No --> L[Approve]
        K -- Yes --> M[Reject or send back<br/>with a written reason]
    end

    M -.-> C
    L --> N[Export / re-key into<br/>accounting system]
    N --> O([Employee reimbursed])

    classDef pain fill:#fde2e2,stroke:#c0392b,color:#000;
    class C,G,H,I,J pain;
```

### Pain points (red boxes)

| Step | Who | Problem | Type of cost |
|---|---|---|---|
| **C** Manual data entry | Employee | Re-typing every field; typos in amounts and dates; wrong category chosen | Time + errors |
| **G** Compare receipt to form | Reviewer | Every claim is read by eye, even the clean ones | Time |
| **H** Look up limits | Reviewer | Policy lives in a PDF or the reviewer's memory; limits applied inconsistently | Errors / inconsistency |
| **I** Duplicate check | Reviewer | Relies on memory or manual search; the same receipt can be claimed twice, especially across different months or by re-photographing it | Errors / financial loss |
| **J** Date check | Reviewer | Easy to miss an old receipt or a typo that puts the date in the future | Errors |
| **M → C** Send-back loop | Both | A small typo bounces the whole claim back, adding days to reimbursement | Time / frustration |

---

## 2. Future state (with the AI Expense Claim Assistant)

```mermaid
flowchart TD
    subgraph EMP["Employee — Streamlit employee view"]
        A([Spends money on company business]) --> B[Uploads receipt<br/>JPG / PNG / PDF]
        B --> C["✅ LLM extracts vendor, date,<br/>amount, currency, category"]
        C --> C2{Low confidence?}
        C2 -- Yes --> C3[Warning shown:<br/>please check fields]
        C2 -- No --> D
        C3 --> D["Employee reviews and<br/>corrects pre-filled fields"]
        D --> P1["✅ Policy rules run instantly<br/>warnings shown before submit"]
        P1 --> E[Submits claim]
    end

    subgraph SYS["System — deterministic rules on policy.yaml"]
        E --> R["✅ Re-run all policy checks:<br/>limits · duplicates (fields + file hash)<br/>· date range · missing fields · category"]
        R --> S[("SQLite: claim +<br/>AI values + final values + flags")]
    end

    subgraph FIN["Finance reviewer — Streamlit reviewer view"]
        S --> T["✅ Dashboard: claims sorted /<br/>filtered by flag type"]
        T --> U{Flagged?}
        U -- No flags --> V["✅ Fast approve<br/>(spot-check receipt)"]
        U -- Flagged --> W["Read plain-English reason<br/>e.g. 'Meals limit 50.00; claim 72.40'"]
        W --> X{Decision}
        X -- Approve --> V
        X -- Reject --> Y[Reject with reason]
    end

    V --> Z["✅ Export CSV for<br/>accounting system"]
    Z --> O([Employee reimbursed])

    classDef gain fill:#dff5e1,stroke:#1e8449,color:#000;
    class C,P1,R,T,V,Z gain;
```

### Where the tool helps (green boxes)

| Step | What changes | Saves time | Reduces errors |
|---|---|---|---|
| **C** AI extraction | Fields are pre-filled from the receipt; employee only confirms or corrects | ✅ No typing | ✅ Fewer typos — values come from the receipt itself |
| **P1** Early policy warnings | Employee sees "over limit" or "date outside period" *before* submitting | ✅ Fewer send-back loops | ✅ Mistakes fixed at the source |
| **R** Automated rule checks | Every claim is checked against every rule, every time | ✅ Reviewer no longer looks up limits | ✅ Consistent — same claim, same result; duplicates found by search, not memory |
| **R** File-hash duplicate check | Same image/PDF uploaded twice is caught exactly | — | ✅ Catches what humans miss across months |
| **T** Flag-based triage | Reviewer filters to flagged claims first | ✅ Attention goes where it's needed | ✅ Risky claims don't get lost in the queue |
| **V** Fast approve | Clean claims need only a spot-check | ✅ Biggest time saving | — |
| **Z** CSV export | Claims export in one click instead of re-keying | ✅ | ✅ No re-keying errors |

---

## 3. Design decision: where the AI stops and the rules start

```mermaid
flowchart LR
    R[Receipt image] -->|LLM — probabilistic| X[Extracted fields]
    X -->|Human confirms| F[Final claim fields]
    F -->|Python rules — deterministic| P[Policy flags]
    P -->|Human decides| D[Approve / Reject]
```

- **The LLM only reads the receipt.** Reading messy images is where an LLM is strong and where rules are weak.
- **Policy decisions are plain Python rules**, not the LLM, because finance needs the same claim to always produce the same answer, and needs to explain *why*. An LLM could be inconsistent or invent a reason.
- **A human stays in the loop twice:** the employee confirms extracted fields, and the reviewer makes the final approve/reject decision. The tool never approves or rejects on its own.

---

## 4. Time-saving hypothesis (to validate)

These are **assumptions**, not measurements. They describe what a pilot with a real finance team would measure.

| Activity | Current state | Future state | Assumption behind the change |
|---|---|---|---|
| Employee data entry per receipt | Type 5 fields | Confirm 5 pre-filled fields | Depends on extraction accuracy — measured in Phase 5 |
| Reviewer check on a clean claim | Full manual check | Spot-check | Depends on how often clean claims are truly clean |
| Reviewer check on a flagged claim | Full manual check | Read reason, decide | Reason text must be clear enough to act on |
| Duplicate detection | Memory / manual search | Automatic | Exact-match rules; near-duplicates are out of scope |

What this project *can* measure: field-extraction accuracy (Phase 5) and policy-rule correctness (unit tests). Reviewer time savings would need a pilot and is listed as a next step.
