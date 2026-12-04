"""Extract one or more receipts and run the policy checks on each.

Each receipt is checked against the ones before it, so passing the same file
twice shows the duplicate rule working.

Usage:
    python scripts/check_receipts.py tests/receipts/a.jpg
    python scripts/check_receipts.py tests/receipts/a.jpg tests/receipts/a.jpg
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from extractor import extract_receipt  # noqa: E402
from policy import Claim, check_claim, file_hash, load_policy  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract receipts and run policy checks.")
    parser.add_argument("files", type=Path, nargs="+", help="JPG, PNG or PDF receipts")
    parser.add_argument("--prompt", default="v1", help="prompt version, e.g. v1 or v2")
    args = parser.parse_args()

    policy = load_policy()
    earlier: list[Claim] = []

    for number, path in enumerate(args.files, start=1):
        file_bytes = path.read_bytes()
        data = extract_receipt(file_bytes, path.name, args.prompt).data
        claim = Claim(
            vendor=data.vendor,
            date=data.date,
            total_amount=data.total_amount,
            currency=data.currency,
            category=data.category,
            file_hash=file_hash(file_bytes),
            low_confidence=data.low_confidence,
            claim_id=number,
        )
        flags = check_claim(claim, earlier, policy)

        print(f"\n#{number} {path.name}")
        print(f"  {claim.vendor} | {claim.date} | {claim.currency} {claim.total_amount} | {claim.category}")
        if not flags:
            print("  ✅ No policy flags")
        for flag in flags:
            print(f"  ⚠️  [{flag.type}] {flag.reason}")

        earlier.append(claim)


if __name__ == "__main__":
    main()
