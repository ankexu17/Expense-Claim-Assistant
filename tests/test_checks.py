"""Unit tests for checks.py — receipt and budget checks.

Tests use their own Settings and a fixed 'today', so they keep passing when
budgets.yaml is edited or the calendar moves on.
"""

import datetime
from decimal import Decimal as D

import pytest

import checks
from checks import SavedReceipt, Settings, check_budget, check_receipt
from extractor import Charge, LineItem, ReceiptData

TODAY = datetime.date(2026, 12, 4)
SETTINGS = Settings(currency="SGD", monthly_budgets={"meals": D("300.00"), "transport": D("150.00")})


def make_receipt(**overrides) -> ReceiptData:
    """A clean itemised receipt that adds up; override fields to break one rule at a time."""
    fields = dict(
        vendor="Pasta Bar",
        date=datetime.date(2026, 11, 28),
        total_amount=D("59.36"),
        currency="SGD",
        category="meals",
        low_confidence=False,
        line_items=[
            LineItem(name="Puttanesca", price=D("14.50")),
            LineItem(name="Pink Salmon", price=D("18.50")),
            LineItem(name="Creamy Chicken", price=D("16.50")),
        ],
        subtotal=D("54.45"),
        service_charge=D("4.95"),
        tax=D("4.91"),
    )
    fields.update(overrides)
    return ReceiptData(**fields)


def types(flags):
    return [f.type for f in flags]


def run(receipt, this_hash="hash-new", saved=()):
    return check_receipt(receipt, this_hash, list(saved), SETTINGS, today=TODAY)


def saved(receipt_id=1, **overrides):
    fields = dict(vendor="Pasta Bar", date=datetime.date(2026, 11, 28), total_amount=D("59.36"), file_hash="hash-old")
    fields.update(overrides)
    return SavedReceipt(receipt_id=receipt_id, **fields)


# ---------- clean ----------

def test_clean_receipt_has_no_flags():
    assert run(make_receipt()) == []


def test_receipt_without_items_is_fine():
    assert run(make_receipt(line_items=[], subtotal=None, service_charge=None, tax=None, total_amount=D("12.40"))) == []


# ---------- adds up ----------

def test_missing_item_is_flagged_with_the_gap():
    receipt = make_receipt(line_items=make_receipt().line_items[:2])  # Creamy Chicken missed
    flags = run(receipt)
    assert types(flags) == [checks.DOES_NOT_ADD_UP]
    assert "16.50 missing" in flags[0].message


def test_misread_price_too_high_is_flagged():
    items = make_receipt().line_items
    items[0] = LineItem(name="Puttanesca", price=D("74.50"))
    assert "too much" in run(make_receipt(line_items=items))[0].message


def test_one_cent_rounding_difference_is_tolerated():
    assert run(make_receipt(total_amount=D("59.37"))) == []


def test_two_cent_difference_is_flagged():
    assert types(run(make_receipt(total_amount=D("59.38")))) == [checks.DOES_NOT_ADD_UP]


def test_discounts_in_other_charges_are_counted():
    receipt = make_receipt(other_charges=[Charge(name="Member discount", amount=D("-5.00"))], total_amount=D("54.36"))
    assert run(receipt) == []


# ---------- missing / date / currency / confidence ----------

def test_missing_vendor_is_flagged():
    flags = run(make_receipt(vendor=None))
    assert types(flags) == [checks.MISSING_FIELD]
    assert "Vendor" in flags[0].message


def test_missing_total_is_flagged_and_add_up_check_skipped():
    assert types(run(make_receipt(total_amount=None))) == [checks.MISSING_FIELD]


def test_future_date_is_flagged():
    assert types(run(make_receipt(date=TODAY + datetime.timedelta(days=1)))) == [checks.FUTURE_DATE]


def test_today_is_fine():
    assert run(make_receipt(date=TODAY)) == []


def test_foreign_currency_is_flagged():
    flags = run(make_receipt(currency="MYR"))
    assert types(flags) == [checks.FOREIGN_CURRENCY]
    assert "MYR" in flags[0].message


def test_low_confidence_is_flagged():
    assert types(run(make_receipt(low_confidence=True))) == [checks.LOW_CONFIDENCE]


# ---------- duplicates ----------

def test_same_shop_date_total_is_duplicate():
    flags = run(make_receipt(), saved=[saved(receipt_id=7)])
    assert types(flags) == [checks.DUPLICATE]
    assert "#7" in flags[0].message


def test_vendor_match_ignores_case_and_spaces():
    assert types(run(make_receipt(), saved=[saved(vendor="  PASTA   BAR ")])) == [checks.DUPLICATE]


def test_same_file_is_duplicate_even_if_details_differ():
    other = saved(file_hash="same", total_amount=D("1.00"))
    flags = run(make_receipt(), this_hash="same", saved=[other])
    assert types(flags) == [checks.DUPLICATE]
    assert "exact file" in flags[0].message


def test_different_total_is_not_duplicate():
    assert run(make_receipt(), saved=[saved(total_amount=D("59.35"))]) == []


def test_unreadable_receipts_are_not_duplicates_of_each_other():
    blank = dict(vendor=None, date=None, total_amount=None)
    flags = run(make_receipt(**blank), saved=[saved(**blank)])
    assert checks.DUPLICATE not in types(flags)


# ---------- budgets ----------

def test_under_budget_is_fine():
    assert check_budget("meals", D("120.00"), SETTINGS) == []


def test_exactly_at_budget_is_fine():
    assert check_budget("meals", D("300.00"), SETTINGS) == []


def test_over_budget_message_has_the_numbers():
    flags = check_budget("meals", D("342.10"), SETTINGS)
    assert types(flags) == [checks.OVER_BUDGET]
    assert flags[0].message == "Meals: SGD 342.10 spent of SGD 300.00 budget this month (SGD 42.10 over)."


def test_category_without_budget_is_never_over():
    assert check_budget("shopping", D("9999.00"), SETTINGS) == []


# ---------- helpers and config ----------

def test_file_hash_is_stable_and_distinguishes_files():
    assert checks.file_hash(b"abc") == checks.file_hash(b"abc")
    assert checks.file_hash(b"abc") != checks.file_hash(b"abd")


def test_real_budgets_yaml_loads():
    settings = checks.load_settings()
    assert settings.currency == "SGD"
    assert all(budget > 0 for budget in settings.monthly_budgets.values())


def test_invalid_settings_fail_loudly():
    with pytest.raises(Exception):
        Settings(currency="SGD", monthly_budgets={"meals": "lots"})
