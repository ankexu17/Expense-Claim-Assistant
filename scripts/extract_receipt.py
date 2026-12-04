"""Try extraction on one receipt from the command line.

Usage:
    python scripts/extract_receipt.py path/to/receipt.jpg
    python scripts/extract_receipt.py path/to/receipt.pdf --prompt v2
"""

import argparse
import sys
from pathlib import Path

# Let this script import modules from the project root (extractor.py, llm_client.py).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from extractor import extract_receipt  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract fields from one receipt.")
    parser.add_argument("file", type=Path, help="JPG, PNG or PDF receipt")
    parser.add_argument("--prompt", default="v1", help="prompt version, e.g. v1 or v2")
    args = parser.parse_args()

    result = extract_receipt(args.file.read_bytes(), args.file.name, args.prompt)
    print(result.model_dump_json(indent=2, exclude={"raw_response"}))
    if result.error:
        print("\nRaw reply from the model:\n" + result.raw_response, file=sys.stderr)


if __name__ == "__main__":
    main()
