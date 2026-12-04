"""Bill splitting: who ate what -> how much each person pays.

The rule (see docs/process-map.md, section 4):
  1. Each person pays for the items they ate. A shared item is divided
     equally among the people who shared it.
  2. Everything on the bill that isn't an item (service charge, GST, fees,
     discounts, rounding) is shared IN PROPORTION to each person's items.
     We get that amount as  total paid - sum of items,  so we use exactly what
     the payer was charged instead of recomputing 10% / 9% ourselves.
  3. Round to cents ONCE, at the very end, using the largest-remainder method,
     so the shares always add up exactly to the total paid.

All money is Decimal (never float), and this module never calls the LLM.
"""

from dataclasses import dataclass
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


@dataclass
class AssignedItem:
    """A receipt line plus the people who ate it."""

    name: str
    price: Decimal
    people: list[str]


@dataclass
class Share:
    """What one person owes, with a breakdown that adds up exactly."""

    person: str
    items: list[tuple[str, Decimal]]  # (item name, this person's portion of it)
    items_total: Decimal  # their items, rounded to cents
    charges: Decimal  # their part of service charge / GST / etc.
    total: Decimal  # items_total + charges


@dataclass
class Debt:
    debtor: str  # who owes
    creditor: str  # who paid the bill
    amount: Decimal


def largest_remainder_round(exact: dict[str, Decimal], total: Decimal) -> dict[str, Decimal]:
    """Round exact amounts to cents so they sum to `total` exactly.

    Round everyone DOWN to the cent, then hand out the leftover cents one at a
    time to whoever lost the most in rounding. Ties go to whoever is listed
    first, so the result is always the same for the same input.
    """
    floored = {p: amount.quantize(CENT, rounding=ROUND_FLOOR) for p, amount in exact.items()}
    leftover_cents = int((total - sum(floored.values())) / CENT)

    # Biggest rounding loss first; sorted() is stable, so ties keep the original order.
    by_loss = sorted(exact, key=lambda p: exact[p] - floored[p], reverse=True)
    for person in by_loss[:leftover_cents]:
        floored[person] += CENT
    return floored


def split_bill(items: list[AssignedItem], total: Decimal) -> list[Share]:
    """Split a bill. `total` is the amount actually paid (the receipt total)."""
    if total != total.quantize(CENT):
        raise ValueError(f"Total {total} has more than 2 decimal places.")
    for item in items:
        if not item.people:
            raise ValueError(f"Nobody is assigned to '{item.name}'.")
        if len(set(item.people)) != len(item.people):
            raise ValueError(f"Someone is listed twice on '{item.name}'.")

    # Step 1: each person's exact (unrounded) item amount.
    item_amounts: dict[str, Decimal] = {}  # dicts keep insertion order = order people appear
    item_lists: dict[str, list[tuple[str, Decimal]]] = {}
    for item in items:
        portion = item.price / len(item.people)
        for person in item.people:
            item_amounts[person] = item_amounts.get(person, Decimal(0)) + portion
            item_lists.setdefault(person, []).append((item.name, portion))

    items_sum = sum(item.price for item in items)
    if items_sum <= 0:
        raise ValueError("Items add up to zero or less, so charges can't be shared proportionally.")

    # Step 2: share the non-item part of the bill in proportion to items.
    charges = total - items_sum
    exact_totals = {
        person: amount + charges * amount / items_sum for person, amount in item_amounts.items()
    }

    # Step 3: round once, so the shares sum exactly to the total paid.
    final = largest_remainder_round(exact_totals, total)

    shares = []
    for person, share_total in final.items():
        items_total = item_amounts[person].quantize(CENT, rounding=ROUND_HALF_UP)
        shares.append(Share(
            person=person,
            items=item_lists[person],
            items_total=items_total,
            charges=share_total - items_total,  # so the breakdown always adds up
            total=share_total,
        ))
    return shares


def debts_from_split(shares: list[Share], payer: str) -> list[Debt]:
    """Everyone except the payer owes the payer their share."""
    return [Debt(s.person, payer, s.total) for s in shares if s.person != payer and s.total > 0]
