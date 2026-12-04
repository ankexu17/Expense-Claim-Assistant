# Figma Prototype Spec — AI Spend & Split Assistant (mobile)

Screen-by-screen spec for a clickable **mobile** prototype in Figma. Story IDs (**C1**, **S3**, …) refer to [requirements.md](requirements.md). The screens match what the Streamlit app will build in Phase 4, so the prototype and the real app line up.

---

## 0. Setup and design system

### Frames
| Frame | Size | Notes |
|---|---|---|
| iPhone 14/15 | 390 × 844 | All screens. Safe areas: 47 px top, 34 px bottom. |

Layout: single column, 16 px side margins, 8 px spacing grid. Use **Auto Layout** everywhere. Minimum tap target **44 × 44 px** (used one-handed at a restaurant table).

### Navigation
**Bottom tab bar** (fixed, 4 tabs, icon + label): **Home** · **Scan** (centre, larger, filled primary circle) · **Balances** · **Spending**.

### Colour tokens (Figma colour styles)
| Token | Hex | Use |
|---|---|---|
| `primary` | `#0F766E` (teal) | Main buttons, active tab, links |
| `primary-soft` | `#CCFBF1` | Selected chips, highlights |
| `text` | `#111827` | Body text |
| `text-muted` | `#6B7280` | Labels, helper text |
| `surface` | `#FFFFFF` | Cards |
| `surface-alt` | `#F3F4F6` | Page background |
| `border` | `#E5E7EB` | Card / input borders |
| `owed-to-me` | `#16A34A` / bg `#DCFCE7` | Friends owe me (positive) |
| `i-owe` | `#DC2626` / bg `#FEE2E2` | I owe (negative) |
| `warning` | `#D97706` / bg `#FEF3C7` | Low confidence, doesn't add up, over budget |

> Never colour alone: "owes you" / "you owe" text and +/− signs always accompany green/red.

### Person colours
Each friend gets an avatar colour (initials in a circle) used on their item chips — e.g. You `#0F766E`, A `#7C3AED`, B `#DB2777`, C `#2563EB`, D `#EA580C`. Makes "who ate what" scannable.

### Type (Inter)
| Style | Size / weight | Use |
|---|---|---|
| `Title` | 24 / Semibold | Screen titles |
| `Amount-L` | 32 / Semibold, tabular figures | Big totals |
| `Heading` | 17 / Semibold | Card titles |
| `Body` | 15 / Regular | Default |
| `Caption` | 13 / Regular, `text-muted` | Labels, breakdowns |

Radius: 12 (cards), 10 (inputs/buttons), 999 (chips, avatars).

### Components (build with variants)
| Component | Variants / properties |
|---|---|
| **Tab bar** | `active`: home / scan / balances / spending |
| **Button** | `type`: primary / secondary / ghost / danger · `state`: default / pressed / disabled / loading · full-width by default |
| **Text field** | `state`: default / focused / error · `ai-filled`: true/false (✨ tag) |
| **Item row** | name, qty, price · `state`: default / editing / warning · optional assigned-avatars slot |
| **Avatar** | initials + colour · `size`: 24 / 32 / 40 · `selected`: true/false |
| **Person chip** | avatar + name · `selected`: true/false |
| **Share card** | person, items list, items subtotal, charges share, total, [Copy message] |
| **Balance row** | avatar, name, amount, "owes you" / "you owe" · `state`: open / settled |
| **Alert** | info / warning / success · icon, text, optional action |
| **Budget bar** | category, spent / budget, progress bar · `state`: ok / near (≥ 80%) / over |
| **Segmented control** | 2 options (e.g. Just me / Split) |
| **Toast** | success / error |

---

## 1. Home

**Stories:** B1, T2, T3 · **Purpose:** one glance at money owed and this month's spending; fastest route to Scan.

```
┌────────────────────────────┐
│ Hi there 👋         [⚙]    │
│                            │
│ ┌────────────────────────┐ │
│ │ Friends owe you        │ │
│ │ SGD 64.36       (green)│ │
│ │ You owe  SGD 12.00 (red)│ │
│ │ [ See balances → ]     │ │
│ └────────────────────────┘ │
│ ┌────────────────────────┐ │
│ │ December spending      │ │
│ │ SGD 412.80             │ │
│ │ ▓▓▓▓▓▓▓▓░░ Meals 92%   │ │ ← top 2 budget bars
│ │ ▓▓▓░░░░░░░ Transport   │ │
│ └────────────────────────┘ │
│ Recent                     │
│ 🍝 Pasta Bar · split · 14 Dec  17.39 │
│ 🚕 Grab · just me · 13 Dec    12.40 │
│                            │
│ [ Home ][ (Scan) ][ Bal ][ Spend ] │
└────────────────────────────┘
```
States: **first use** (empty cards → "Scan your first receipt" big button) · **normal** · **over budget** (budget bar `over`, warning text).

---

## 2. Scan

**Stories:** C1 · **Purpose:** get the receipt in.

```
┌────────────────────────────┐
│ Scan a receipt             │
│ ┌────────────────────────┐ │
│ │                        │ │
│ │      📷                │ │
│ │  [ Take photo ]        │ │ ← primary, opens camera
│ │  [ Upload file ]       │ │ ← secondary: JPG, PNG, PDF
│ │                        │ │
│ └────────────────────────┘ │
│ Tip: lay the receipt flat, │
│ include the whole thing.   │
└────────────────────────────┘
```
| State | What the user sees |
|---|---|
| **Empty** | As above. |
| **Photo taken** | Thumbnail, [Retake] [Use photo]. |
| **Reading** | Thumbnail dimmed, spinner, "Reading receipt… usually a few seconds." |
| **Wrong file type** | Alert: "Use a photo, JPG, PNG or PDF." |
| **Couldn't read** | Warning alert: "Couldn't read this receipt automatically." [Enter manually] |

Prototype: Take photo → Photo taken → Use photo → Reading (after delay 1500 ms) → Screen 3.

---

## 3. Review receipt

**Stories:** C2, C3, C4, S1 · **Purpose:** confirm what the AI read, fix mistakes, choose Just me or Split.

```
┌────────────────────────────┐
│ ← Review          [🖼 View]│ ← opens receipt image full-screen
│ [⚠ Hard to read — check every field]  (only if low confidence)
│ Vendor   [Pasta Bar      ✨]│
│ Date     [2025-12-14     ✨]│
│ Category [Meals ▾        ✨]│
│ ─ Items ─────────────────  │
│ Puttanesca        1  14.50 │
│ Pink Salmon       1  18.50 │
│ Creamy Chicken    1  16.50 │
│ [+ Add item]               │
│ ─ Charges ───────────────  │
│ Service charge       4.95  │
│ GST                  4.91  │
│ ─────────────────────────  │
│ Total  SGD          59.36  │
│ ✅ Items + charges = total │  ← or ⚠ "Items + charges = 57.86, total 59.36 (1.50 missing)"
│                            │
│ [ Just me | Split  ]       │ ← segmented control
│ [ Continue ]               │
└────────────────────────────┘
```
| State | What the user sees |
|---|---|
| **AI-filled** | ✨ on every field; caption "Filled in automatically — please check." |
| **Edited** | ✨ disappears on edited fields; tap an item row → inline edit (name, qty, price) or swipe left → Delete. |
| **Low confidence** | Warning banner at top. |
| **Doesn't add up** | Warning row with the gap; Continue still enabled (receipt may have unlisted items). |
| **Duplicate** | Warning: "Looks like Pasta Bar, 14 Dec, SGD 59.36 — already logged on 14 Dec." [View] [Log anyway] |
| **Foreign currency** | Info: "This receipt is in MYR. It won't count toward your SGD budgets." |
| **Just me → Continue** | Saves; toast "Logged SGD 59.36 to Meals"; → Home. |
| **Split → Continue** | → Screen 4. |

---

## 4. Who's at the table

**Stories:** S2, S6 · **Purpose:** pick people and who paid.

```
┌────────────────────────────┐
│ ← Who was there?           │
│ (Y) You  ✓                 │ ← always included
│ Recent                     │
│ (A) Alex ✓  (B) Bea ✓      │ ← person chips, tap to toggle
│ (C) Chen ✓  (D) Dan        │
│ [+ Add someone] [______]   │
│                            │
│ Who paid?                  │
│ ( • You )  ( Alex ) ( Bea ) ( Chen ) │ ← single select
│                            │
│ [ Assign items → ]         │ ← disabled until ≥ 2 people
└────────────────────────────┘
```
States: **no friends yet** (only the add field) · **name already exists** (error "Alex is already in your list") · **< 2 people** (button disabled, caption "Add at least one friend").

---

## 5. Assign items

**Stories:** S3 · **Purpose:** tap who ate each item. The core interaction — prototype it carefully.

```
┌────────────────────────────┐
│ ← Who had what?    2 of 3 assigned │
│ Tap a person, then tap their items │
│ [(Y)] [(A)•] [(B)] [(C)]   │ ← person selector (A selected)
│ ┌────────────────────────┐ │
│ │ Puttanesca      14.50  │ │
│ │                  (A)   │ │ ← assigned avatar(s)
│ ├────────────────────────┤ │
│ │ Pink Salmon     18.50  │ │
│ │                  (B)   │ │
│ ├────────────────────────┤ │
│ │ Creamy Chicken  16.50  │ │
│ │   ⚠ Not assigned       │ │
│ └────────────────────────┘ │
│ [ Split evenly among everyone ] │ ← shortcut
│ [ See shares → ]           │ ← disabled until all assigned
└────────────────────────────┘
```
**Interaction:** select a person, tap an item → their avatar is added to that item (tap again to remove). An item with 2+ avatars is **shared** and shows caption "Shared by 2 · 7.25 each".

| State | What the user sees |
|---|---|
| **Unassigned items** | Warning caption on each; header counter; See shares disabled. |
| **Shared item** | Multiple avatars + "Shared by n · x each". |
| **All assigned** | Counter turns green "All assigned"; button enabled. |

---

## 6. Split summary

**Stories:** S4, S5, S7 · **Purpose:** show each share with its breakdown, send messages, save.

```
┌────────────────────────────┐
│ ← Shares       Total 59.36 │
│ ┌────────────────────────┐ │
│ │ (A) Alex      SGD 17.39│ │ ← Share card
│ │ Puttanesca      14.50  │ │
│ │ Service & GST    2.89  │ │
│ │ [ Copy message ]       │ │
│ └────────────────────────┘ │
│ ┌────────────────────────┐ │
│ │ (B) Bea       SGD 22.18│ │
│ │ Pink Salmon     18.50  │ │
│ │ Service & GST    3.68  │ │
│ │ [ Copy message ]       │ │
│ └────────────────────────┘ │
│ ┌────────────────────────┐ │
│ │ (Y) You       SGD 19.79│ │ ← logged as your spending
│ └────────────────────────┘ │
│ ✅ Shares add up to 59.36   │
│ ⓘ How is this calculated?  │ ← expands: proportional charges + rounding
│ [ Save split ]             │
└────────────────────────────┘
```
**Message preview (copied text):**
> Pasta Bar, 14 Dec 🍝 — you had Puttanesca (14.50) + service & GST (2.89) = **SGD 17.39**. PayNow me when you can, thanks!

If a friend paid: cards read "You owe Alex SGD 19.79" and the friend cards are greyed (no messages needed).

States: **copied** (button → "Copied ✓" for 2 s) · **saved** (toast "Split saved — Alex and Bea owe you SGD 39.57" → Balances).

---

## 7. Balances

**Stories:** B1, B2 · **Purpose:** who owes whom; mark as paid.

```
┌────────────────────────────┐
│ Balances                   │
│ Owed to you   SGD 64.36    │
│ You owe       SGD 12.00    │
│ ─────────────────────────  │
│ (A) Alex   owes you  17.39 >│
│ (B) Bea    owes you  46.97 >│
│ (C) Chen   you owe   12.00 >│
│ ▸ Settled (6)              │ ← collapsed history
└────────────────────────────┘
```
Tap a friend → **Friend detail**: list of bills (date, vendor, their items, amount), net total, [Copy reminder] and [Mark all as paid]. Swipe a single bill → Mark paid.

States: **all settled** ("You're all square 🎉") · **confirm settle** (bottom sheet "Mark SGD 46.97 from Bea as paid?" [Cancel] [Mark paid]) · **settled** (row moves to Settled with date).

---

## 8. Spending

**Stories:** T2, T3, T5 · **Purpose:** where your money goes (your share only).

```
┌────────────────────────────┐
│ Spending      [Dec 2026 ▾] │
│ SGD 412.80                 │
│ ┌──── donut by category ──┐│
│ └─────────────────────────┘│
│ Budgets                    │
│ Meals      342.10 / 300  ⚠ │ ← over: warning colour + "42.10 over"
│ Transport   88.40 / 150    │
│ Groceries   62.00 / 200    │
│ Top places                 │
│ Pasta Bar 3× ......  58.20 │
│ Grab 9× ...........  88.40 │
│ [ Export CSV ]             │
└────────────────────────────┘
```
States: **no data this month** ("Nothing logged in December yet") · **over budget** · **foreign-currency note** ("2 receipts in other currencies not included").

---

## 9. Prototype flows

1. **Just me:** Home → Scan → Reading → Review (clean) → Just me → Continue → toast → Home.
2. **Split at dinner (main demo):** Home → Scan → Review → Split → Who's there (pick 3, You paid) → Assign (incl. one shared item) → Shares → Copy message → Save → Balances.
3. **Get paid back:** Balances → Bea → Mark all as paid → confirm → Balances (Bea in Settled).
4. **Something's off:** Review with "doesn't add up" warning → edit an item price → warning clears.

Interactions: Smart Animate 250 ms ease-out; bottom sheets slide up with 40% black overlay; "Copied ✓" uses a 2 s After-delay.

---

## 10. Build checklist

- [ ] Colour, type and person-colour styles
- [ ] Components with variants (section 0)
- [ ] Screens 1–8 with their states
- [ ] 4 prototype flows wired
- [ ] Export key frames as PNG for the README

> **Note for the Streamlit build (Phase 4):** Streamlit can't do a native bottom tab bar, swipe gestures or bottom sheets. The app will use the closest equivalents (top tabs or a sidebar, buttons instead of swipes, expanders instead of sheets). Record these gaps in the README — "ideal design vs shipped constraint" is a good interview talking point.
