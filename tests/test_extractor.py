"""Offline tests for extractor.py.

These never call Gemini: we replace llm_client.generate_json with a fake that
returns canned replies, so we can test validation and the retry logic for free.
"""

import datetime
from decimal import Decimal

import pytest

import extractor
import llm_client

GOOD_REPLY = (
    '{"vendor": "Starbucks", "date": "2026-11-28", "total_amount": 12.80,'
    ' "currency": "sgd", "category": "Meals", "low_confidence": false}'
)


def fake_llm(replies):
    """Return a fake generate_json that hands out `replies` in order and records prompts."""
    calls = []

    def fake(prompt, file_bytes, mime_type):
        calls.append(prompt)
        return replies[len(calls) - 1]

    return fake, calls


def test_good_reply_is_parsed_and_normalised(monkeypatch):
    fake, calls = fake_llm([GOOD_REPLY])
    monkeypatch.setattr(llm_client, "generate_json", fake)

    result = extractor.extract_receipt(b"img", "receipt.jpg")

    assert result.attempts == 1
    assert result.error is None
    assert result.data.vendor == "Starbucks"
    assert result.data.date == datetime.date(2026, 11, 28)
    assert result.data.total_amount == Decimal("12.80")
    assert result.data.currency == "SGD"  # upper-cased
    assert result.data.category == "meals"  # lower-cased
    assert result.prompt_version == "v1"


def test_malformed_reply_is_retried_with_error_message(monkeypatch):
    fake, calls = fake_llm(["this is not json", GOOD_REPLY])
    monkeypatch.setattr(llm_client, "generate_json", fake)

    result = extractor.extract_receipt(b"img", "receipt.png")

    assert result.attempts == 2
    assert result.data.vendor == "Starbucks"
    assert "previous reply was invalid" in calls[1]


def test_non_iso_date_fails_validation_and_retries(monkeypatch):
    bad_date = GOOD_REPLY.replace("2026-11-28", "28/11/2026")
    fake, calls = fake_llm([bad_date, GOOD_REPLY])
    monkeypatch.setattr(llm_client, "generate_json", fake)

    result = extractor.extract_receipt(b"img", "receipt.jpg")

    assert result.attempts == 2
    assert result.data.date == datetime.date(2026, 11, 28)


def test_two_bad_replies_fall_back_to_manual_entry(monkeypatch):
    fake, calls = fake_llm(["nope", '{"category": "groceries"}'])
    monkeypatch.setattr(llm_client, "generate_json", fake)

    result = extractor.extract_receipt(b"img", "receipt.pdf")

    assert result.attempts == 2
    assert result.error is not None
    assert result.data.low_confidence is True
    assert result.data.vendor is None


def test_nulls_are_allowed_for_unreadable_fields(monkeypatch):
    reply = (
        '{"vendor": null, "date": null, "total_amount": null,'
        ' "currency": null, "category": "other", "low_confidence": true}'
    )
    fake, _ = fake_llm([reply])
    monkeypatch.setattr(llm_client, "generate_json", fake)

    result = extractor.extract_receipt(b"img", "receipt.jpg")

    assert result.attempts == 1
    assert result.data.low_confidence is True


def test_unsupported_file_type_is_rejected():
    with pytest.raises(ValueError, match="Unsupported file type"):
        extractor.extract_receipt(b"x", "receipt.gif")
