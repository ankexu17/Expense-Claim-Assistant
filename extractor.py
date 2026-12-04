"""Receipt extraction: file in -> validated ReceiptData out.

Flow:
  1. Check the file type (JPG / PNG / PDF only).
  2. Load the prompt for the requested version from prompts/.
  3. Ask the LLM (via llm_client) for JSON.
  4. Validate the JSON with pydantic.
  5. If the reply is malformed, retry ONCE, telling the model what was wrong.
  6. If it is still malformed, return empty fields with low_confidence=True
     so the user can type the details in by hand.
"""

import datetime
import json
from decimal import Decimal
from pathlib import Path
from typing import Literal, Optional

from pydantic import BaseModel, Field, ValidationError, field_validator

import llm_client

PROMPTS_DIR = Path(__file__).parent / "prompts"

CATEGORIES = ["meals", "transport", "groceries", "shopping", "entertainment", "accommodation", "other"]
Category = Literal["meals", "transport", "groceries", "shopping", "entertainment", "accommodation", "other"]

MIME_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".pdf": "application/pdf",
}

MAX_ATTEMPTS = 2  # first try + one retry


class LineItem(BaseModel):
    """One priced line on the receipt, e.g. 'Pink Salmon  18.50'."""

    name: str
    quantity: int = Field(default=1, ge=1)
    # The amount printed on the line (already multiplied by quantity), not a unit price.
    price: Decimal


class Charge(BaseModel):
    """An extra amount added on top of the items, e.g. a delivery fee. Discounts are negative."""

    name: str
    amount: Decimal


class ReceiptData(BaseModel):
    """The fields we want from every receipt. None means 'could not read it'."""

    vendor: Optional[str] = None
    # datetime.date (not a bare `date`) so the type isn't shadowed by this field's name.
    date: Optional[datetime.date] = None  # pydantic only accepts ISO dates like 2026-11-28
    # Decimal, not float: money must not pick up float rounding errors (0.1 + 0.2 != 0.3).
    total_amount: Optional[Decimal] = Field(default=None, ge=0)
    currency: Optional[str] = Field(default=None, pattern=r"^[A-Z]{3}$")  # ISO 4217, e.g. SGD
    category: Category = "other"
    low_confidence: bool = False

    # Itemised part — used for bill splitting. Non-itemised receipts (e.g. a taxi
    # ride) just have an empty list and null charges.
    line_items: list[LineItem] = []
    subtotal: Optional[Decimal] = None
    # Only charges ADDED ON TOP of the items. If a receipt says "prices include GST",
    # tax stays null — otherwise the split would charge GST twice.
    service_charge: Optional[Decimal] = None
    tax: Optional[Decimal] = None
    other_charges: list[Charge] = []  # delivery fees, discounts (negative), rounding

    # Small, safe clean-ups so trivial formatting differences ("Meals", " sgd")
    # don't count as a malformed reply. Anything bigger fails validation.
    @field_validator("category", mode="before")
    @classmethod
    def normalise_category(cls, value):
        if isinstance(value, str):
            return value.strip().lower().replace("_", " ")
        return value

    @field_validator("currency", mode="before")
    @classmethod
    def normalise_currency(cls, value):
        if isinstance(value, str):
            return value.strip().upper() or None
        return value

    @field_validator("vendor", mode="before")
    @classmethod
    def blank_vendor_is_none(cls, value):
        if isinstance(value, str):
            return value.strip() or None
        return value


class ExtractionResult(BaseModel):
    """ReceiptData plus the bookkeeping we need for evaluation and debugging."""

    data: ReceiptData
    prompt_version: str
    model: str
    attempts: int
    error: Optional[str] = None  # set only if every attempt failed validation
    raw_response: str = ""  # the last raw LLM reply, kept for debugging


def mime_type_for(filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix not in MIME_TYPES:
        raise ValueError(f"Unsupported file type '{suffix}'. Please upload a JPG, PNG or PDF.")
    return MIME_TYPES[suffix]


def load_prompt(version: str) -> str:
    path = PROMPTS_DIR / f"extract_{version}.txt"
    if not path.exists():
        raise FileNotFoundError(f"No prompt file for version '{version}' at {path}")
    return path.read_text(encoding="utf-8")


def parse_response(raw: str) -> ReceiptData:
    """Turn the raw LLM text into ReceiptData. Raises ValueError if malformed."""
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"Reply was not valid JSON: {e}") from e
    if not isinstance(payload, dict):
        raise ValueError("Reply was JSON but not a single object.")
    try:
        return ReceiptData.model_validate(payload)
    except ValidationError as e:
        raise ValueError(f"Reply did not match the schema: {e}") from e


def extract_receipt(file_bytes: bytes, filename: str, prompt_version: str = "v1") -> ExtractionResult:
    mime_type = mime_type_for(filename)
    base_prompt = load_prompt(prompt_version)

    prompt = base_prompt
    raw = ""
    last_error = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        raw = llm_client.generate_json(prompt, file_bytes, mime_type)
        try:
            data = parse_response(raw)
            return ExtractionResult(
                data=data,
                prompt_version=prompt_version,
                model=llm_client.model_name(),
                attempts=attempt,
                raw_response=raw,
            )
        except ValueError as e:
            last_error = str(e)
            # Retry with the original prompt plus what went wrong, so the model can fix it.
            prompt = (
                base_prompt
                + "\n\nYour previous reply was invalid:\n"
                + last_error
                + "\nReply again with ONLY the corrected JSON object."
            )

    # Every attempt failed: fall back to manual entry instead of crashing.
    return ExtractionResult(
        data=ReceiptData(low_confidence=True),
        prompt_version=prompt_version,
        model=llm_client.model_name(),
        attempts=MAX_ATTEMPTS,
        error=last_error,
        raw_response=raw,
    )
