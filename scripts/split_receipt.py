"""Terminal demo of the whole flow before the app exists:
read a receipt -> run checks -> ask who ate each item -> print shares and messages.

Usage:
    python scripts/split_receipt.py tests/receipts/receipt.jpg
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from checks import check_receipt, file_hash, load_settings  # noqa: E402
from extractor import extract_receipt  # noqa: E402
from splitter import AssignedItem, debts_from_split, split_bill  # noqa: E402


def ask_people(item_name: str, price) -> list[str]:
    while True:
        answer = input(f"  Who had {item_name} ({price:.2f})? Names, comma-separated: ")
        people = [name.strip() for name in answer.split(",") if name.strip()]
        if people:
            return people
        print("  Please enter at least one name.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Read a receipt and split it.")
    parser.add_argument("file", type=Path, help="JPG, PNG or PDF receipt")
    args = parser.parse_args()

    file_bytes = args.file.read_bytes()
    receipt = extract_receipt(file_bytes, args.file.name).data
    settings = load_settings()

    print(f"\n{receipt.vendor or '(vendor unreadable)'} · {receipt.date} · {receipt.currency} {receipt.total_amount}")
    for flag in check_receipt(receipt, file_hash(file_bytes), saved=[], settings=settings):
        print(f"  ⚠️  {flag.message}")

    if not receipt.line_items or receipt.total_amount is None:
        print("\nNo line items (or no total) — nothing to split.")
        return

    print("\nItems:")
    assigned = [AssignedItem(item.name, item.price, ask_people(item.name, item.price)) for item in receipt.line_items]
    payer = input("  Who paid? ").strip()

    shares = split_bill(assigned, receipt.total_amount)
    print(f"\nShares (total {receipt.total_amount}):")
    for share in shares:
        print(f"  {share.person:<10} {share.total:>8}   = items {share.items_total} + service & GST {share.charges}")
    print(f"  {'Sum':<10} {sum(s.total for s in shares):>8}")

    print("\nMessages:")
    for debt in debts_from_split(shares, payer):
        share = next(s for s in shares if s.person == debt.debtor)
        items = ", ".join(name for name, _ in share.items)
        print(f"  To {debt.debtor}: {receipt.vendor or 'Dinner'}, {receipt.date}: you had {items} "
              f"({share.items_total}) + service & GST ({share.charges}) = {receipt.currency} {debt.amount}. "
              f"Please pay {debt.creditor} back when you can!")


if __name__ == "__main__":
    main()
