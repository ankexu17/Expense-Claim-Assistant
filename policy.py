"""Policy checks: deterministic Python rules, NOT the LLM.

Given one claim, the claims already in the system, and the policy from
policy.yaml, return a list of Flags. Each Flag has a type (for filtering in
the reviewer view) and a plain-English reason (for the reviewer to read).

Why rules instead of asking the LLM "does this break policy?":
  - Same claim in, same flags out, every time (an LLM can vary).
  - Every reason is built from real numbers, so it can't be made up.
  - Each rule is a small function that a unit test can pin down.
"""

import datetime
import hashlib
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Optional

import yaml
from pydantic import BaseModel

POLICY_PATH = Path(__file__).parent / "policy.yaml"

# Flag types — the reviewer view filters on these.
OVER_LIMIT = "over_limit"
DUPLICATE = "duplicate"
DATE_ISSUE = "date_issue"
MISSING_FIELD = "missing_field"
DISALLOWED_CATEGORY = "disallowed_category"
CURRENCY_MISMATCH = "currency_mismatch"
LOW_CONFIDENCE = "low_confidence"


class Policy(BaseModel):
    """policy.yaml, validated — a typo like a text limit fails loudly at load time."""

    currency: str
    limits: dict[str, Decimal]
    disallowed_categories: list[str]
    max_receipt_age_days: int
    required_fields: list[str]


@dataclass
class Claim:
    """The fields the rules need. Phase 4 builds these from the database."""

    vendor: Optional[str]
    date: Optional[datetime.date]
    total_amount: Optional[Decimal]
    currency: Optional[str]
    category: Optional[str]
    file_hash: Optional[str] = None
    low_confidence: bool = False
    claim_id: Optional[int] = None  # None for a claim not yet saved


@dataclass
class Flag:
    type: str
    reason: str


def load_policy(path: Path = POLICY_PATH) -> Policy:
    with open(path, encoding="utf-8") as f:
        return Policy.model_validate(yaml.safe_load(f))


def file_hash(file_bytes: bytes) -> str:
    """SHA-256 fingerprint of the uploaded file: identical files -> identical hash."""
    return hashlib.sha256(file_bytes).hexdigest()


def money(currency: Optional[str], amount: Decimal) -> str:
    return f"{currency or ''} {amount:.2f}".strip()


# ---------- individual rules (each returns a list of 0+ flags) ----------


def check_missing_fields(claim: Claim, policy: Policy) -> list[Flag]:
    flags = []
    for field in policy.required_fields:
        value = getattr(claim, field)
        if value is None or (isinstance(value, str) and not value.strip()):
            flags.append(Flag(MISSING_FIELD, f"Required field '{field.replace('_', ' ')}' is missing."))
    return flags


def check_disallowed_category(claim: Claim, policy: Policy) -> list[Flag]:
    if claim.category in policy.disallowed_categories:
        return [Flag(DISALLOWED_CATEGORY, f"Category '{claim.category}' is not claimable under the current policy.")]
    return []


def check_currency(claim: Claim, policy: Policy) -> list[Flag]:
    if claim.currency and claim.currency != policy.currency:
        return [Flag(
            CURRENCY_MISMATCH,
            f"Claim is in {claim.currency} but policy limits are in {policy.currency}; "
            "amount was not checked against the limit.",
        )]
    return []


def check_limit(claim: Claim, policy: Policy) -> list[Flag]:
    limit = policy.limits.get(claim.category or "")
    # Skip if: no limit for this category, no amount, or a different currency
    # (comparing SGD 50 with USD 50 would be wrong — check_currency flags that).
    if limit is None or claim.total_amount is None or claim.currency != policy.currency:
        return []
    if claim.total_amount > limit:
        over = claim.total_amount - limit
        return [Flag(
            OVER_LIMIT,
            f"{claim.category.capitalize()} limit is {money(policy.currency, limit)}; "
            f"this claim is {money(policy.currency, claim.total_amount)} "
            f"({money(policy.currency, over)} over).",
        )]
    return []


def check_dates(claim: Claim, policy: Policy, today: datetime.date) -> list[Flag]:
    if claim.date is None:
        return []  # reported by check_missing_fields
    if claim.date > today:
        return [Flag(DATE_ISSUE, f"Receipt date {claim.date} is in the future.")]
    earliest = today - datetime.timedelta(days=policy.max_receipt_age_days)
    if claim.date < earliest:
        return [Flag(
            DATE_ISSUE,
            f"Receipt date {claim.date} is outside the claim period ({earliest} to {today}); "
            f"receipts must be claimed within {policy.max_receipt_age_days} days.",
        )]
    return []


def _normalise_vendor(vendor: Optional[str]) -> str:
    # "Starbucks " and "STARBUCKS" are the same shop for duplicate purposes.
    return " ".join((vendor or "").lower().split())


def check_duplicates(claim: Claim, existing: list[Claim]) -> list[Flag]:
    flags = []
    for other in existing:
        if claim.claim_id is not None and other.claim_id == claim.claim_id:
            continue  # don't compare a claim with itself

        # (a) Exact same file uploaded again.
        if claim.file_hash and claim.file_hash == other.file_hash:
            flags.append(Flag(DUPLICATE, f"This exact receipt file was already uploaded in claim #{other.claim_id}."))
            continue  # one duplicate flag per earlier claim is enough

        # (b) Same vendor + date + amount (e.g. the same receipt photographed twice).
        same_fields = (
            claim.vendor and claim.date and claim.total_amount is not None
            and _normalise_vendor(claim.vendor) == _normalise_vendor(other.vendor)
            and claim.date == other.date
            and claim.total_amount == other.total_amount
        )
        if same_fields:
            flags.append(Flag(DUPLICATE, f"Same vendor, date and amount as claim #{other.claim_id}."))
    return flags


def check_low_confidence(claim: Claim) -> list[Flag]:
    if claim.low_confidence:
        return [Flag(LOW_CONFIDENCE, "The AI could not read this receipt clearly; check fields against the image.")]
    return []


# ---------- run everything ----------


def check_claim(
    claim: Claim,
    existing: list[Claim],
    policy: Policy,
    today: Optional[datetime.date] = None,
) -> list[Flag]:
    """Run every rule and return all flags (empty list = clean claim).

    `today` is a parameter so tests can fix the date; the app leaves it out.
    `existing` should hold the claims to compare against for duplicates —
    the app passes every claim that hasn't been rejected.
    """
    today = today or datetime.date.today()
    return (
        check_missing_fields(claim, policy)
        + check_disallowed_category(claim, policy)
        + check_currency(claim, policy)
        + check_limit(claim, policy)
        + check_dates(claim, policy, today)
        + check_duplicates(claim, existing)
        + check_low_confidence(claim)
    )
