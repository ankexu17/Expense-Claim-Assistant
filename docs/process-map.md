# Process Map — Splitting a Bill and Tracking Spending

How a shared meal and a personal expense are handled today (manually), and how they're handled with the AI Spend & Split Assistant. Red boxes are where time is lost or mistakes happen; green boxes are where the app helps.

> Diagrams are Mermaid. They render on GitHub; locally, paste them into <https://mermaid.live>.

---

## 1. Splitting a bill — current state

```mermaid
flowchart TD
    A([Group finishes eating]) --> B[One friend pays the whole bill]
    B --> C{How to split?}
    C -- "Split evenly" --> D["⚠️ Light eaters subsidise<br/>heavy eaters"]
    C -- "Pay for what you ate" --> E["⚠️ Someone reads out items;<br/>each person adds up their dishes<br/>in their head or on a calculator"]
    E --> F["⚠️ Service charge and GST:<br/>guessed, ignored, or added<br/>as a flat amount"]
    F --> G["⚠️ Rounded shares don't add<br/>up to the total — payer is<br/>short or over"]
    D --> H["Payer texts the group<br/>'you owe me ~$20'"]
    G --> H
    H --> I["⚠️ Payer tries to remember<br/>who has paid back"]
    I --> J["⚠️ Days later: awkward<br/>reminders, or payer gives up"]
    J --> K([Settled — eventually])

    classDef pain fill:#fde2e2,stroke:#c0392b,color:#000;
    class D,E,F,G,I,J pain;
```

| Step | Problem | Cost |
|---|---|---|
| **D** Even split | Unfair whenever people order differently | Fairness / friction |
| **E** Adding up dishes | Slow at the table; easy to forget an item or misread a price | Time + errors |
| **F** Service charge & GST | Usually miscalculated: e.g. adding 19% to items instead of using the printed amounts | Errors |
| **G** Rounding | Each person rounds their own share, so the shares don't sum to the total | Errors (payer loses or gains cents to dollars) |
| **I–J** Chasing | No record of who owes what; payer relies on memory | Time + awkwardness + lost money |

---

## 2. Splitting a bill — future state

```mermaid
flowchart TD
    A([Group finishes eating]) --> B[Someone pays the bill]
    B --> C["Owner snaps the receipt"]
    C --> D["✅ AI reads vendor, date, total,<br/>each line item, service charge, GST"]
    D --> E{"✅ Items + charges<br/>= total?"}
    E -- No --> E2["Warning: numbers don't add up —<br/>check the highlighted items"]
    E -- Yes --> F
    E2 --> F["Owner checks / edits items"]
    F --> G["Picks friends at the table<br/>(remembered from before)"]
    G --> H["Taps each item → who ate it<br/>(shared items: tap several people)"]
    H --> I["✅ Rules calculate each share:<br/>own items + proportional service & GST,<br/>rounded to sum exactly to the total"]
    I --> J["Records who paid"]
    J --> K["✅ One-tap message per friend<br/>with their items and amount"]
    K --> L[("✅ Debts saved:<br/>balances per friend")]
    L --> M["Friend pays (e.g. PayNow)<br/>→ owner marks settled"]
    M --> N([Settled, with a record])
    J --> T[("✅ Owner's own share<br/>logged as spending")]

    classDef gain fill:#dff5e1,stroke:#1e8449,color:#000;
    class D,E,I,K,L,T gain;
```

| Step | What changes | Saves time | Reduces errors |
|---|---|---|---|
| **D** AI extraction | Items and charges read from the photo | ✅ No reading out or typing | ✅ Prices come from the receipt |
| **E** Reconciliation check | App checks the extracted numbers add up before anyone pays | — | ✅ Catches misread prices early |
| **I** Rule-based split | Exact proportional allocation + largest-remainder rounding | ✅ No calculator | ✅ Fair and sums to the cent |
| **K** Message | Each friend gets their breakdown | ✅ No composing texts | ✅ Friends can see *why* they owe that amount |
| **L** Balances | Who owes whom is stored, not remembered | ✅ No chasing from memory | ✅ Nothing forgotten |
| **T** Spending log | Owner's share recorded automatically | ✅ Tracking for free | ✅ Spending isn't inflated by paying for others |

---

## 3. Tracking personal spending — current vs future

```mermaid
flowchart LR
    subgraph NOW["Current state"]
        direction TB
        A1([Buy something]) --> A2["⚠️ Receipt kept or thrown away"]
        A2 --> A3["⚠️ Maybe typed into a budgeting<br/>app or spreadsheet — usually not"]
        A3 --> A4["⚠️ Bank statement is the only record;<br/>includes money paid for friends"]
        A4 --> A5(["⚠️ Overspending noticed<br/>at month end, if at all"])
    end

    subgraph NEXT["Future state"]
        direction TB
        B1([Buy something]) --> B2["Snap receipt → 'Just me'"]
        B2 --> B3["✅ Vendor, date, amount,<br/>category filled in"]
        B3 --> B4["✅ Duplicate / date checks"]
        B4 --> B5[("✅ Logged — only the owner's<br/>share for split bills")]
        B5 --> B6(["✅ Budget warning as soon<br/>as a category goes over"])
    end

    classDef pain fill:#fde2e2,stroke:#c0392b,color:#000;
    classDef gain fill:#dff5e1,stroke:#1e8449,color:#000;
    class A2,A3,A4,A5 pain;
    class B3,B4,B5,B6 gain;
```

---

## 4. Worked example: the split rule

A real receipt from testing (vendor hidden):

| Line | Amount (SGD) |
|---|---|
| Puttanesca | 14.50 |
| Pink Salmon | 18.50 |
| Creamy Chicken | 16.50 |
| **Items** | **49.50** |
| Service charge | 4.95 |
| GST | 4.91 |
| **Total paid** | **59.36** |

Charges = 4.95 + 4.91 = 9.86, shared in proportion to what each person ate:

| Person | Items | Exact share of charges (9.86 × items ÷ 49.50) | Rounded each separately | Largest-remainder |
|---|---|---|---|---|
| A — Puttanesca | 14.50 | 2.8885 | 17.39 | 17.39 |
| B — Pink Salmon | 18.50 | 3.6851 | 22.19 | **22.18** |
| C — Creamy Chicken | 16.50 | 3.2867 | 19.79 | 19.79 |
| **Total** | 49.50 | 9.8603 | **59.37 ❌** | **59.36 ✅** |

**Largest remainder:** round every share *down* to the cent (2.88, 3.68, 3.28 = 9.84), then give the 2 leftover cents to the shares with the largest dropped fractions (A: 0.85¢, C: 0.67¢). The result always sums exactly to what was paid.

**Why use the printed charges instead of the rates?** Restaurants differ (service charge before or after GST, rounding on the receipt). Splitting the actual printed amounts is always consistent with what the payer was charged.

---

## 5. Design decision: where the AI stops and the rules start

```mermaid
flowchart LR
    R[Receipt photo] -->|LLM — probabilistic| X[Fields + line items]
    X -->|Owner checks / edits| F[Confirmed receipt]
    F -->|Owner assigns items| S[Who ate what]
    S -->|Python rules — deterministic| P["Shares, debts,<br/>budget & duplicate warnings"]
```

- **The LLM only reads the receipt** — messy photos are where it's strong.
- **All money maths is plain Python** (`Decimal`, unit-tested): the same inputs always give the same shares, and every number can be explained to a friend.
- **The owner stays in control:** they confirm what was read and decide who ate what. The app never guesses who had which dish.

---

## 6. Time-saving hypothesis (to validate)

| Activity | Current | Future | Depends on |
|---|---|---|---|
| Split a 4-person itemised bill | Several minutes of reading out and calculating | Photo + a few taps | Line-item accuracy (measured in Phase 5) |
| Work out service charge & GST share | Often skipped or wrong | Automatic | — |
| Track who has paid back | Memory | Balances screen | Owner marking debts settled |
| Log a personal expense | Usually not done | Photo + confirm | Main-field accuracy (measured in Phase 5) |

Measurable in this project: extraction accuracy, split correctness (unit tests), and a stopwatch test of time-to-split on real receipts.
