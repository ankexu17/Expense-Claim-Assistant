"""Unit tests for the policy rules in policy.py.

Tests use their own fixed Policy (not policy.yaml) and a fixed 'today', so they
keep passing when finance edits the real limits or when the calendar moves on.
"""

import datetime
from decimal import Decimal

import pytest

import policy
from policy import Claim, Policy, check_claim

TODAY = datetime.date(2026, 12, 4)

TEST_POLICY = Policy(
    currency="SGD",
    limits={"meals": Decimal("50.00"), "transport": Decimal("100.00")},
    disallowed_categories=["entertainment"],
    max_receipt_age_days=90,
    required_fields=["vendor", "date", "total_amount", "currency", "category"],
)


def make_claim(**overrides) -> Claim:
    """A clean, valid claim; override fields to break one rule at a time."""
    fields = dict(
        vendor="Starbucks",
        date=datetime.date(2026, 11, 28),
        total_amount=Decimal("12.80"),
        currency="SGD",
        category="meals",
        file_hash="hash-new",
        low_confidence=False,
        claim_id=None,
    )
    fields.update(overrides)
    return Claim(**fields)


def flag_types(flags):
    return [f.type for f in flags]


def run(claim, existing=()):
    return check_claim(claim, list(existing), TEST_POLICY, today=TODAY)


# ---------- clean claim ----------

def test_clean_claim_has_no_flags():
    assert run(make_claim()) == []


# ---------- spending limits ----------

def test_over_limit_is_flagged_with_amounts_in_reason():
    flags = run(make_claim(total_amount=Decimal("72.40")))
    assert flag_types(flags) == [policy.OVER_LIMIT]
    assert flags[0].reason == "Meals limit is SGD 50.00; this claim is SGD 72.40 (SGD 22.40 over)."


def test_exactly_at_limit_is_allowed():
    assert run(make_claim(total_amount=Decimal("50.00"))) == []


def test_one_cent_over_limit_is_flagged():
    assert flag_types(run(make_claim(total_amount=Decimal("50.01")))) == [policy.OVER_LIMIT]


def test_category_without_limit_is_not_limit_checked():
    claim = make_claim(category="accommodation", total_amount=Decimal("999.00"))
    assert run(claim) == []


# ---------- currency ----------

def test_foreign_currency_is_flagged_and_limit_skipped():
    # USD 72.40 would be "over" the SGD 50 limit if we compared blindly — we must not.
    flags = run(make_claim(currency="USD", total_amount=Decimal("72.40")))
    assert flag_types(flags) == [policy.CURRENCY_MISMATCH]


# ---------- disallowed category ----------

def test_disallowed_category_is_flagged():
    flags = run(make_claim(category="entertainment"))
    assert flag_types(flags) == [policy.DISALLOWED_CATEGORY]
    assert "entertainment" in flags[0].reason


# ---------- dates ----------

def test_future_date_is_flagged():
    flags = run(make_claim(date=TODAY + datetime.timedelta(days=1)))
    assert flag_types(flags) == [policy.DATE_ISSUE]
    assert "future" in flags[0].reason


def test_today_is_allowed():
    assert run(make_claim(date=TODAY)) == []


def test_receipt_exactly_90_days_old_is_allowed():
    assert run(make_claim(date=TODAY - datetime.timedelta(days=90))) == []


def test_receipt_91_days_old_is_outside_claim_period():
    flags = run(make_claim(date=TODAY - datetime.timedelta(days=91)))
    assert flag_types(flags) == [policy.DATE_ISSUE]
    assert "outside the claim period" in flags[0].reason


# ---------- missing fields ----------

def test_missing_vendor_is_flagged():
    flags = run(make_claim(vendor=None))
    assert flag_types(flags) == [policy.MISSING_FIELD]
    assert "vendor" in flags[0].reason


def test_blank_vendor_counts_as_missing():
    assert flag_types(run(make_claim(vendor="   "))) == [policy.MISSING_FIELD]


def test_each_missing_field_gets_its_own_flag():
    flags = run(make_claim(vendor=None, date=None, total_amount=None))
    assert flag_types(flags) == [policy.MISSING_FIELD] * 3


# ---------- duplicates ----------

def test_same_vendor_date_amount_is_duplicate():
    earlier = make_claim(claim_id=31, file_hash="hash-old")
    flags = run(make_claim(), existing=[earlier])
    assert flag_types(flags) == [policy.DUPLICATE]
    assert "#31" in flags[0].reason


def test_duplicate_vendor_match_ignores_case_and_spaces():
    earlier = make_claim(claim_id=31, file_hash="hash-old", vendor="  STARBUCKS ")
    assert flag_types(run(make_claim(), existing=[earlier])) == [policy.DUPLICATE]


def test_identical_file_hash_is_duplicate_even_if_fields_differ():
    # e.g. the employee edited the amount, but it's the same receipt file.
    earlier = make_claim(claim_id=7, file_hash="same", total_amount=Decimal("9.99"))
    flags = run(make_claim(file_hash="same"), existing=[earlier])
    assert flag_types(flags) == [policy.DUPLICATE]
    assert "exact receipt file" in flags[0].reason


def test_different_amount_is_not_duplicate():
    earlier = make_claim(claim_id=31, file_hash="hash-old", total_amount=Decimal("12.81"))
    assert run(make_claim(), existing=[earlier]) == []


def test_claim_is_not_a_duplicate_of_itself():
    saved = make_claim(claim_id=5)
    assert run(saved, existing=[saved]) == []


def test_missing_fields_never_match_as_duplicates():
    # Two unreadable receipts (vendor/date/amount all None) are not "the same claim".
    blank = dict(vendor=None, date=None, total_amount=None)
    earlier = make_claim(claim_id=1, file_hash="a", **blank)
    flags = run(make_claim(file_hash="b", **blank), existing=[earlier])
    assert policy.DUPLICATE not in flag_types(flags)


# ---------- low confidence ----------

def test_low_confidence_is_flagged():
    assert flag_types(run(make_claim(low_confidence=True))) == [policy.LOW_CONFIDENCE]


# ---------- several rules at once ----------

def test_multiple_breaches_all_reported():
    earlier = make_claim(claim_id=31, file_hash="hash-old", total_amount=Decimal("72.40"))
    flags = run(make_claim(total_amount=Decimal("72.40")), existing=[earlier])
    assert sorted(flag_types(flags)) == sorted([policy.OVER_LIMIT, policy.DUPLICATE])


# ---------- helpers and config ----------

def test_file_hash_is_stable_and_distinguishes_files():
    assert policy.file_hash(b"abc") == policy.file_hash(b"abc")
    assert policy.file_hash(b"abc") != policy.file_hash(b"abd")


def test_real_policy_yaml_loads():
    loaded = policy.load_policy()
    assert loaded.currency == "SGD"
    assert all(limit > 0 for limit in loaded.limits.values())


def test_invalid_policy_fails_loudly():
    with pytest.raises(Exception):
        Policy(currency="SGD", limits={"meals": "lots"}, disallowed_categories=[],
               max_receipt_age_days=90, required_fields=[])
