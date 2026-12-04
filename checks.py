"""Receipt and budget checks: deterministic Python rules, NOT the LLM.

Each check returns a list of Flags (empty = fine). Every flag has a type
(so the app can show an icon or filter) and a plain-English message built
from real numbers, so it can't be made up.

Why rules instead of asking the LLM "is anything wrong with this receipt?":
  - Same input, same result, every time.
  - Each rule is a small function a unit test can pin down.
"""

import datetime
import hashlib
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Optional

import yaml
from pydantic import BaseModel

from extractor import ReceiptData

SETTINGS_PATH = Path(__file__).parent / "budgets.yaml"

# Flag types
MISSING_FIELD = "missing_field"
FUTURE_DATE = "future_date"
FOREIGN_CURRENCY = "foreign_currency"
DOES_NOT_ADD_UP = "does_not_add_up"
DUPLICATE = "duplicate"
LOW_CONFIDENCE = "low_confidence"
OVER_BUDGET = "over_budget"

REQUIRED_FIELDS = ["vendor", "date", "total_amount", "currency"]
ADD_UP_TOLERANCE = Decimal("0.01")  # receipts sometimes round by a cent


class Settings(BaseModel):
    """budgets.yaml, validated — a typo like `meals: lots` fails loudly at load time."""

    currency: str
    monthly_budgets: dict[str, Decimal]


@dataclass
class SavedReceipt:
    """The few fields of an already-logged receipt that duplicate checks need."""

    receipt_id: int
    vendor: Optional[str]
    date: Optional[datetime.date]
    total_amount: Optional[Decimal]
    file_hash: Optional[str]


@dataclass
class Flag:
    type: str
    message: str


def load_settings(path: Path = SETTINGS_PATH) -> Settings:
    with open(path, encoding="utf-8") as f:
        return Settings.model_validate(yaml.safe_load(f))


def file_hash(file_bytes: bytes) -> str:
    """SHA-256 fingerprint of the file: identical files -> identical hash."""
    return hashlib.sha256(file_bytes).hexdigest()


def money(amount: Decimal, currency: Optional[str] = None) -> str:
    return f"{currency or ''} {amount:.2f}".strip()


# ---------- receipt checks ----------


def check_missing_fields(receipt: ReceiptData) -> list[Flag]:
    return [
        Flag(MISSING_FIELD, f"{field.replace('_', ' ').capitalize()} is missing.")
        for field in REQUIRED_FIELDS
        if getattr(receipt, field) is None
    ]


def check_future_date(receipt: ReceiptData, today: datetime.date) -> list[Flag]:
    if receipt.date and receipt.date > today:
        return [Flag(FUTURE_DATE, f"Receipt date {receipt.date} is in the future — check the date.")]
    return []


def check_currency(receipt: ReceiptData, settings: Settings) -> list[Flag]:
    if receipt.currency and receipt.currency != settings.currency:
        return [Flag(
            FOREIGN_CURRENCY,
            f"This receipt is in {receipt.currency}. It won't count toward your {settings.currency} budgets.",
        )]
    return []


def items_plus_charges(receipt: ReceiptData) -> Decimal:
    return (
        sum((item.price for item in receipt.line_items), Decimal(0))
        + (receipt.service_charge or 0)
        + (receipt.tax or 0)
        + sum((charge.amount for charge in receipt.other_charges), Decimal(0))
    )


def check_adds_up(receipt: ReceiptData) -> list[Flag]:
    """Items + charges should equal the total. If not, something was misread or missed."""
    if not receipt.line_items or receipt.total_amount is None:
        return []  # nothing itemised to check
    parts = items_plus_charges(receipt)
    gap = receipt.total_amount - parts
    if abs(gap) > ADD_UP_TOLERANCE:
        direction = "missing" if gap > 0 else "too much"
        return [Flag(
            DOES_NOT_ADD_UP,
            f"Items + charges = {money(parts)}, but the total is {money(receipt.total_amount)} "
            f"({money(abs(gap))} {direction}). Check the items before splitting.",
        )]
    return []


def _normalise_vendor(vendor: Optional[str]) -> str:
    # "Starbucks " and "STARBUCKS" are the same shop.
    return " ".join((vendor or "").lower().split())


def check_duplicates(receipt: ReceiptData, this_hash: Optional[str], saved: list[SavedReceipt]) -> list[Flag]:
    flags = []
    for other in saved:
        if this_hash and this_hash == other.file_hash:
            flags.append(Flag(DUPLICATE, f"This exact file was already logged (receipt #{other.receipt_id})."))
            continue  # one warning per earlier receipt is enough
        same_details = (
            receipt.vendor and receipt.date and receipt.total_amount is not None
            and _normalise_vendor(receipt.vendor) == _normalise_vendor(other.vendor)
            and receipt.date == other.date
            and receipt.total_amount == other.total_amount
        )
        if same_details:
            flags.append(Flag(
                DUPLICATE,
                f"Same shop, date and total as receipt #{other.receipt_id} — already logged?",
            ))
    return flags


def check_low_confidence(receipt: ReceiptData) -> list[Flag]:
    if receipt.low_confidence:
        return [Flag(LOW_CONFIDENCE, "The AI found this receipt hard to read — check every field.")]
    return []


def check_receipt(
    receipt: ReceiptData,
    this_hash: Optional[str],
    saved: list[SavedReceipt],
    settings: Settings,
    today: Optional[datetime.date] = None,
) -> list[Flag]:
    """Run every receipt check. `today` is a parameter so tests can fix the date."""
    today = today or datetime.date.today()
    return (
        check_missing_fields(receipt)
        + check_future_date(receipt, today)
        + check_currency(receipt, settings)
        + check_adds_up(receipt)
        + check_duplicates(receipt, this_hash, saved)
        + check_low_confidence(receipt)
    )


# ---------- budget check ----------


def check_budget(category: str, spent_this_month: Decimal, settings: Settings) -> list[Flag]:
    """Warn if this month's spending in a category is over its budget.

    `spent_this_month` must already include the new expense and count only the
    user's own share of split bills (the app works this out from the database).
    """
    budget = settings.monthly_budgets.get(category)
    if budget is None or spent_this_month <= budget:
        return []
    over = spent_this_month - budget
    return [Flag(
        OVER_BUDGET,
        f"{category.capitalize()}: {money(spent_this_month, settings.currency)} spent of "
        f"{money(budget, settings.currency)} budget this month ({money(over, settings.currency)} over).",
    )]
