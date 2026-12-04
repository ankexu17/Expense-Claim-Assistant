# Figma Prototype Spec — AI Expense Claim Assistant

A screen-by-screen spec for building the clickable prototype in Figma. It maps to the user stories in [requirements.md](requirements.md) (IDs like **E2**, **R3**) and to what the Streamlit app will actually build in Phase 4, so the prototype and the real tool match.

---

## 0. Setup and design system

### Frames
| Frame | Size | Used for |
|---|---|---|
| Desktop | 1440 × 1024 | All screens (primary) |
| Mobile (optional) | 390 × 844 | Screens 1–3 only — employees often submit from a phone |

Layout grid (desktop): 12 columns, 80 px margins, 24 px gutters. Use **Auto Layout** on every card, row and form so components resize cleanly.

### Colour tokens
Create these as Figma **colour styles** so you can change them in one place.

| Token | Hex | Use |
|---|---|---|
| `primary` | `#2563EB` | Primary buttons, links, active tab |
| `text` | `#111827` | Body text |
| `text-muted` | `#6B7280` | Labels, helper text |
| `surface` | `#FFFFFF` | Cards, page |
| `surface-alt` | `#F3F4F6` | Page background, table header |
| `border` | `#E5E7EB` | Card and input borders |
| `success` | `#16A34A` / bg `#DCFCE7` | Approved status, "no flags" |
| `warning` | `#D97706` / bg `#FEF3C7` | Low-confidence, soft policy warnings |
| `danger` | `#DC2626` / bg `#FEE2E2` | Rejected status, policy breaches, errors |
| `info` | `#2563EB` / bg `#DBEAFE` | Submitted status, AI-filled marker |

> Status is never shown by colour alone — every badge also has a text label and an icon (accessibility).

### Type styles (font: Inter)
| Style | Size / weight | Use |
|---|---|---|
| `H1` | 28 / Semibold | Page titles |
| `H2` | 20 / Semibold | Card titles |
| `Body` | 14 / Regular | Default text, table cells |
| `Label` | 12 / Medium, `text-muted` | Field labels, column headers |
| `Mono` | 14 / Regular (JetBrains Mono) | Amounts, claim IDs |

Spacing scale: 4, 8, 12, 16, 24, 32. Corner radius: 8 (cards, inputs), 999 (badges).

### Components to build first
Build each as a Figma **component with variants**, then reuse them on every screen.

| Component | Variants / properties |
|---|---|
| **Top bar** | Logo text "Expense Claim Assistant" · tab switcher `Employee` / `Reviewer` (property: active tab) |
| **Button** | `type`: primary / secondary / danger / ghost · `state`: default / hover / disabled / loading |
| **Text input** | `state`: default / focused / filled / error / disabled · `ai-filled`: true / false (shows small ✨ "AI" tag at right) |
| **Select (dropdown)** | Same states as input; used for category and currency |
| **Date input** | Same states; placeholder `YYYY-MM-DD` |
| **Badge (status)** | Submitted (info) · Approved (success) · Rejected (danger) |
| **Flag chip** | `type`: Duplicate · Over limit · Date issue · Missing field · Disallowed category · Low confidence · No flags — each with icon + label; danger colours except Low confidence (warning) and No flags (success) |
| **Alert banner** | `type`: info / warning / danger / success · has icon, title, body text, optional action link |
| **Flag reason row** | Flag chip + one line of plain-English reason text |
| **File drop zone** | `state`: empty / drag-over / uploading / uploaded / error |
| **Table row** | `state`: default / hover / selected · `flagged`: true / false |
| **Toast** | success / error |

---

## 1. Screen: Upload receipt (Employee)

**Stories:** E1 · **Purpose:** get the receipt in with as little effort as possible.

### Layout (desktop)
```
┌──────────────────────────────────────────────────────────────┐
│ Expense Claim Assistant        [ Employee ] [ Reviewer ]     │ ← Top bar
├──────────────────────────────────────────────────────────────┤
│  New expense claim                                     (H1)  │
│  Upload a receipt and we'll fill in the details.  (muted)    │
│                                                              │
│  Your name   [______________________]                        │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐  │
│  │                     ⬆ (icon)                           │  │
│  │      Drag a receipt here, or  [Browse files]           │  │ ← File drop zone
│  │           JPG, PNG or PDF · max 10 MB                  │  │   (centre column,
│  └────────────────────────────────────────────────────────┘  │    8 of 12 cols)
│                                                              │
│                                   [ Extract details → ]      │ ← Primary button
└──────────────────────────────────────────────────────────────┘
```

### Components
Top bar (Employee active) · H1 + muted subtitle · Text input "Your name" · File drop zone · Primary button "Extract details".

### States
| State | What the user sees |
|---|---|
| **Empty** (default) | Drop zone empty; "Extract details" button **disabled**. |
| **Drag-over** | Drop zone border turns `primary`, dashed → solid, background `info` bg. |
| **File selected** | Drop zone shows thumbnail (or PDF icon), file name, size, and an ✕ to remove. Button enabled. |
| **Extracting (loading)** | Button shows spinner + "Reading receipt…"; drop zone disabled. Add a muted line: "This usually takes a few seconds." |
| **Error — wrong file type** | Danger alert: "We can only read JPG, PNG or PDF files." Drop zone `error` state. |
| **Error — extraction failed** | Warning alert: "We couldn't read this receipt automatically. You can enter the details yourself." with link "Enter manually →" (goes to Screen 2 with empty fields). |

**Prototype links:** "Extract details" → (Smart Animate, 300 ms) → Loading state → (After delay 1500 ms) → Screen 2.

---

## 2. Screen: Review & edit extracted fields (Employee)

**Stories:** E2, E3, E4, E5 · **Purpose:** employee confirms the AI's work, fixes mistakes, sees policy warnings, submits.

### Layout (desktop) — two columns
```
┌──────────────────────────────────────────────────────────────┐
│ Top bar                                                      │
├──────────────────────────────────────────────────────────────┤
│ ← Back      Check your claim details                   (H1)  │
│ [⚠ Low confidence banner — only in that state]               │
│ ┌─────────────────────────┐  ┌────────────────────────────┐  │
│ │                         │  │ Extracted details    (H2)  │  │
│ │   Receipt preview       │  │ Vendor    [Starbucks   ✨] │  │
│ │   (image, zoomable)     │  │ Date      [2026-11-28  ✨] │  │
│ │                         │  │ Amount    [12.80       ✨] │  │
│ │   5 of 12 cols          │  │ Currency  [SGD ▾       ✨] │  │
│ │                         │  │ Category  [Meals ▾     ✨] │  │
│ │                         │  │ Note (optional) [_______]  │  │
│ │                         │  ├────────────────────────────┤  │
│ │                         │  │ Policy check         (H2)  │  │
│ │                         │  │ ✅ No issues found         │  │
│ │                         │  │   — or —                   │  │
│ │                         │  │ ⛔ Over limit: Meals limit │  │
│ │                         │  │   is 50.00; this is 72.40  │  │
│ │                         │  ├────────────────────────────┤  │
│ │                         │  │ [Cancel]   [Submit claim]  │  │
│ └─────────────────────────┘  └────────────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
```

Receipt preview on the left lets the employee compare the image to the fields side by side — this is the whole point of the screen.

### Components
Receipt preview card · Text inputs (vendor, amount) · Date input · Selects (currency, category) · Textarea "Note" · Policy check card containing Flag reason rows · Alert banner · Buttons.

### Field details
| Field | Control | Format / validation |
|---|---|---|
| Vendor | Text input | Required |
| Date | Date input | `YYYY-MM-DD`; required |
| Amount | Text input, right-aligned, Mono | Number, 2 decimals, > 0; required |
| Currency | Select | ISO code (SGD, USD, EUR, …) |
| Category | Select | Exactly: Meals, Transport, Accommodation, Office supplies, Entertainment, Other |
| Note | Textarea | Optional; placeholder "Add a reason if this claim is over the limit" |

### States
| State | What the user sees |
|---|---|
| **AI-filled** (default) | Every field shows the ✨ AI tag. Helper text under the card: "Filled in automatically — please check each field." |
| **Edited field** | When the user changes a field, its ✨ tag disappears (shows it's now user-entered). |
| **Low confidence** | Warning banner at top: "⚠ This receipt was hard to read. Please check every field carefully." Uncertain/empty fields get `warning` border. |
| **Validation error** | Field in `error` state with message below, e.g. "Amount must be a number greater than 0." Submit disabled. |
| **No policy issues** | Policy card shows success row "✅ No issues found". |
| **Policy warnings** | One Flag reason row per flag (see Screen 3 for reason wording). Submit still **enabled** — employee can submit with a note; the reviewer decides. |
| **Submitting** | Submit button loading. |
| **Submitted** | Success toast "Claim #0042 submitted" → returns to Screen 1 empty. |

**Prototype links:** Make two copies of this frame — "clean" and "flagged" — so you can demo both paths. Submit → toast overlay → Screen 1.

---

## 3. Screen: Flagged claim detail (Reviewer)

**Stories:** R3, R4, R5 · **Purpose:** reviewer understands why a claim was flagged and decides.

Opens as a **side panel** (right-hand drawer, 560 px wide) over the Reviewer dashboard when a row is clicked, so the reviewer never loses their place in the list.

### Layout
```
                          ┌──────────────────────────────────┐
  (dashboard dimmed        │ Claim #0042            [✕]       │
   behind overlay)         │ Submitted · by Alex Tan          │
                          │ ┌──────────────────────────────┐ │
                          │ │ ⛔ 2 policy flags             │ │ ← Danger alert
                          │ │ ⛔ Over limit                 │ │
                          │ │  Meals limit is SGD 50.00;    │ │
                          │ │  this claim is SGD 72.40      │ │
                          │ │  (SGD 22.40 over).            │ │
                          │ │ ⛔ Possible duplicate          │ │
                          │ │  Same vendor, date and amount │ │
                          │ │  as claim #0031 (approved     │ │
                          │ │  2026-11-30). [View #0031]    │ │
                          │ └──────────────────────────────┘ │
                          │ Details                          │
                          │  Vendor   Din Tai Fung           │
                          │  Date     2026-11-28             │
                          │  Amount   SGD 72.40              │
                          │  Category Meals                  │
                          │  Note     "Client dinner, 2 pax" │
                          │  AI vs submitted: Amount edited  │
                          │   (AI read 72.40 → kept)         │
                          │ [Receipt thumbnail — click zoom] │
                          │                                  │
                          │ [ Reject ]          [ Approve ]  │
                          └──────────────────────────────────┘
```

### Example reason text (use these exact patterns in the prototype)
| Flag | Reason template |
|---|---|
| Over limit | "{Category} limit is {cur} {limit}; this claim is {cur} {amount} ({cur} {diff} over)." |
| Duplicate (fields) | "Same vendor, date and amount as claim #{id} (submitted {date})." |
| Duplicate (file) | "This exact receipt file was already uploaded in claim #{id}." |
| Date in future | "Receipt date {date} is in the future." |
| Outside claim period | "Receipt date {date} is outside the claim period ({start} to {end})." |
| Missing field | "Required field '{field}' is missing." |
| Disallowed category | "Category '{category}' is not claimable under the current policy." |
| Low confidence | "The AI could not read this receipt clearly; check fields against the image." |

### States
| State | What the user sees |
|---|---|
| **Flagged** | Danger alert listing every flag reason. |
| **Clean** | Success alert "✅ No policy flags." |
| **Reject clicked** | Inline textarea appears: "Reason for rejection (required)" + [Confirm reject]. |
| **Approved / Rejected** | Buttons replaced by status badge + "Decided {date}". Toast confirms. |

---

## 4. Screen: Reviewer dashboard

**Stories:** R1, R2, R5, R6 · **Purpose:** see everything, triage by flag, act, export.

### Layout (desktop)
```
┌──────────────────────────────────────────────────────────────┐
│ Top bar (Reviewer active)                                    │
├──────────────────────────────────────────────────────────────┤
│ Claims to review                                  (H1)       │
│ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐              │
│ │Submitted│ │ Flagged │ │Approved │ │Rejected │  ← Summary   │
│ │   12    │ │    5    │ │   30    │ │    3    │    cards     │
│ └─────────┘ └─────────┘ └─────────┘ └─────────┘              │
│                                                              │
│ Status [All ▾]  Flag type [All ▾]  🔍 Search vendor   [⬇ Export CSV] │
│ ┌──────────────────────────────────────────────────────────┐ │
│ │ ID  │Employee│Vendor     │Date      │Amount│Cat.  │Status│Flags          │
│ │0042 │Alex T. │Din Tai Fung│2026-11-28│72.40│Meals │Subm. │⛔Over ⛔Dup   │
│ │0041 │Sam L.  │Grab       │2026-11-27│18.50│Transp│Subm. │✅ None        │
│ │0040 │Alex T. │Unknown    │2026-11-26│  —  │Other │Subm. │⚠ Low conf ⛔Missing│
│ │ …                                                         │ │
│ └──────────────────────────────────────────────────────────┘ │
│ Showing 1–20 of 50                              ‹ 1 2 3 ›    │
└──────────────────────────────────────────────────────────────┘
```

### Components
Summary stat cards (4) · Filter selects (Status, Flag type) · Search input · Secondary button "Export CSV" · Table with Table rows, Status badges, Flag chips · Pagination.

### Table columns
| Column | Content | Notes |
|---|---|---|
| ID | `#0042` | Mono |
| Employee | Name | |
| Vendor | Text | Truncate with ellipsis |
| Date | `YYYY-MM-DD` | |
| Amount | `72.40` + currency | Mono, right-aligned |
| Category | Text | |
| Status | Status badge | |
| Flags | Flag chips (max 2 shown, then "+1") | |

Default sort: **flagged first, then newest** — so risky claims are at the top.

### Flag type filter options
All · Any flag · No flags · Duplicate · Over limit · Date issue · Missing field · Disallowed category · Low confidence

### States
| State | What the user sees |
|---|---|
| **Default** | Full table, flagged rows first. |
| **Filtered** | Filter select shows chosen value; "Clear filters" link appears; summary text "Showing 5 of 50". |
| **Row hover** | Row background `surface-alt`; cursor pointer. |
| **Row clicked** | Opens Screen 3 side panel. |
| **Empty (no claims)** | Illustration/icon + "No claims yet. Submitted claims will appear here." |
| **Empty (filter matches none)** | "No claims match these filters." + [Clear filters]. |
| **Exporting** | Toast "Exported 5 claims to CSV" (export respects current filter). |

---

## 5. Prototype flows to wire up

Create two **Flows** (Figma prototype starting points) so you can demo each user's journey:

1. **Employee — happy path:** Screen 1 (empty) → file selected → loading → Screen 2 (clean) → Submit → toast → Screen 1.
2. **Employee — flagged path:** Screen 1 → loading → Screen 2 (low confidence + over limit) → edit a field → Submit with note.
3. **Reviewer:** Screen 4 → filter "Over limit" → click row → Screen 3 (flagged) → Reject → enter reason → Confirm → back to Screen 4 with status updated.

Interaction defaults: Smart Animate, ease-out, 250–300 ms. Side panel: "Move in" from right, with an overlay (black 30%).

---

## 6. Build checklist

- [ ] Colour and text styles created
- [ ] Components built with variants (section 0)
- [ ] Screen 1 — all 6 states
- [ ] Screen 2 — clean, flagged, low-confidence, validation error
- [ ] Screen 3 — flagged, clean, reject-with-reason, decided
- [ ] Screen 4 — default, filtered, empty
- [ ] 3 prototype flows wired
- [ ] Export key frames as PNG for the README (Phase 6)

> **Note on the Streamlit build (Phase 4):** Streamlit has fewer layout options than Figma (e.g. no true side drawer). The real app will use the closest equivalent — an expander or a detail section below the table. Note these differences in the README: the gap between ideal design and the shipped constraint is a good interview talking point.
