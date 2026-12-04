"""The only module that talks to the LLM provider.

Everything provider-specific (Google Gemini SDK, API key, model name) lives
here. The rest of the app calls `generate_json()` and never imports the SDK,
so switching to another provider means rewriting just this one file.
"""

import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()  # reads GEMINI_API_KEY and GEMINI_MODEL from .env

DEFAULT_MODEL = "gemini-3.5-flash"

_client = None  # created on first use, so importing this module needs no key


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY is not set. Copy .env.example to .env and add your key."
            )
        _client = genai.Client(api_key=api_key)
    return _client


def model_name() -> str:
    return os.getenv("GEMINI_MODEL", DEFAULT_MODEL)


def generate_json(prompt: str, file_bytes: bytes, mime_type: str) -> str:
    """Send a prompt plus one file (image or PDF) and return the raw text reply.

    We ask for JSON output, but this function does NOT trust or parse it —
    checking the reply is the caller's job (see extractor.py).
    """
    response = _get_client().models.generate_content(
        model=model_name(),
        contents=[
            types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
            prompt,
        ],
        config=types.GenerateContentConfig(
            temperature=0,  # same receipt -> same answer, as far as possible
            response_mime_type="application/json",  # ask for JSON, not prose
        ),
    )
    return response.text or ""
