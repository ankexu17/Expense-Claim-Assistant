"""Unit tests for splitter.py — the bill-splitting maths."""

from decimal import Decimal as D

import pytest

from splitter import AssignedItem, debts_from_split, largest_remainder_round, split_bill


def totals(shares):
    return {s.person: s.total for s in shares}


# ---------- the worked example from docs/process-map.md ----------

PASTA_ITEMS = [
    AssignedItem("Puttanesca", D("14.50"), ["A"]),
    AssignedItem("Pink Salmon", D("18.50"), ["B"]),
    AssignedItem("Creamy Chicken", D("16.50"), ["C"]),
]


def test_worked_example_matches_the_docs():
    shares = split_bill(PASTA_ITEMS, D("59.36"))
    # Naive per-person rounding gives 17.39 + 22.19 + 19.79 = 59.37 (1 cent too much).
    assert totals(shares) == {"A": D("17.39"), "B": D("22.18"), "C": D("19.79")}


def test_shares_always_sum_to_the_total():
    shares = split_bill(PASTA_ITEMS, D("59.36"))
    assert sum(s.total for s in shares) == D("59.36")


def test_each_breakdown_adds_up():
    for share in split_bill(PASTA_ITEMS, D("59.36")):
        assert share.items_total + share.charges == share.total


def test_breakdown_shows_items_and_charges():
    a = split_bill(PASTA_ITEMS, D("59.36"))[0]
    assert a.items == [("Puttanesca", D("14.50"))]
    assert a.items_total == D("14.50")
    assert a.charges == D("2.89")


# ---------- charges are proportional ----------

def test_no_charges_means_everyone_pays_their_items():
    items = [AssignedItem("Noodles", D("9.00"), ["A"]), AssignedItem("Steak", D("28.00"), ["B"])]
    assert totals(split_bill(items, D("37.00"))) == {"A": D("9.00"), "B": D("28.00")}


def test_bigger_order_pays_bigger_share_of_charges():
    items = [AssignedItem("Noodles", D("10.00"), ["A"]), AssignedItem("Steak", D("30.00"), ["B"])]
    shares = {s.person: s for s in split_bill(items, D("44.00"))}  # 4.00 of charges
    assert shares["A"].charges == D("1.00")
    assert shares["B"].charges == D("3.00")


def test_discount_reduces_shares_proportionally():
    # 20% off: total paid is less than the items.
    items = [AssignedItem("X", D("10.00"), ["A"]), AssignedItem("Y", D("30.00"), ["B"])]
    assert totals(split_bill(items, D("32.00"))) == {"A": D("8.00"), "B": D("24.00")}


# ---------- shared items ----------

def test_shared_item_is_split_equally():
    items = [AssignedItem("Pizza", D("20.00"), ["A", "B"])]
    assert totals(split_bill(items, D("20.00"))) == {"A": D("10.00"), "B": D("10.00")}


def test_uneven_three_way_split_still_sums_exactly():
    # 10.00 / 3 = 3.333... — someone has to pay the extra cent.
    items = [AssignedItem("Fries", D("10.00"), ["A", "B", "C"])]
    shares = totals(split_bill(items, D("10.00")))
    assert sum(shares.values()) == D("10.00")
    assert sorted(shares.values()) == [D("3.33"), D("3.33"), D("3.34")]


def test_tie_goes_to_first_listed_person():
    items = [AssignedItem("Fries", D("10.00"), ["A", "B", "C"])]
    assert totals(split_bill(items, D("10.00")))["A"] == D("3.34")


def test_person_with_own_and_shared_items():
    items = [
        AssignedItem("Pizza", D("20.00"), ["A", "B"]),
        AssignedItem("Beer", D("8.00"), ["A"]),
    ]
    shares = {s.person: s for s in split_bill(items, D("28.00"))}
    assert shares["A"].total == D("18.00")
    assert [name for name, _ in shares["A"].items] == ["Pizza", "Beer"]


def test_messy_bill_with_shared_items_and_charges_sums_exactly():
    items = [
        AssignedItem("Platter", D("23.90"), ["A", "B", "C"]),
        AssignedItem("Laksa", D("12.80"), ["A"]),
        AssignedItem("Kopi", D("3.40"), ["B"]),
        AssignedItem("Dessert", D("7.70"), ["B", "C"]),
    ]
    total = D("57.31")  # items 47.80 + service 4.78 + GST 4.73, as printed
    shares = split_bill(items, total)
    assert sum(s.total for s in shares) == total
    for s in shares:
        assert s.items_total + s.charges == s.total


# ---------- invalid input ----------

def test_unassigned_item_is_rejected():
    with pytest.raises(ValueError, match="Nobody is assigned"):
        split_bill([AssignedItem("Mystery", D("5.00"), [])], D("5.00"))


def test_person_listed_twice_on_one_item_is_rejected():
    with pytest.raises(ValueError, match="listed twice"):
        split_bill([AssignedItem("Tea", D("2.00"), ["A", "A"])], D("2.00"))


def test_total_with_fractions_of_a_cent_is_rejected():
    with pytest.raises(ValueError, match="2 decimal places"):
        split_bill(PASTA_ITEMS, D("59.365"))


def test_items_adding_to_zero_are_rejected():
    with pytest.raises(ValueError, match="zero"):
        split_bill([AssignedItem("Free water", D("0.00"), ["A"])], D("1.00"))


# ---------- rounding helper ----------

def test_largest_remainder_gives_leftover_cents_to_biggest_losses():
    exact = {"A": D("2.8885"), "B": D("3.6851"), "C": D("3.2867")}
    assert largest_remainder_round(exact, D("9.86")) == {"A": D("2.89"), "B": D("3.68"), "C": D("3.29")}


# ---------- debts ----------

def test_everyone_but_the_payer_owes_the_payer():
    debts = debts_from_split(split_bill(PASTA_ITEMS, D("59.36")), payer="C")
    assert [(d.debtor, d.creditor, d.amount) for d in debts] == [
        ("A", "C", D("17.39")),
        ("B", "C", D("22.18")),
    ]
