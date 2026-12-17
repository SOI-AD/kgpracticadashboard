"""Check each submission file against KGPractica's own JSON schemas before we count it."""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path

from jsonschema import Draft202012Validator

SCHEMA_DIR = Path(__file__).parent / "schemas"


class InvalidSubmission(ValueError):
    """A submission file that isn't JSON or breaks its schema. Its message never holds student data."""


@cache
def _validator(kind: str) -> Draft202012Validator:
    schema = json.loads((SCHEMA_DIR / f"{kind}.schema.json").read_text(encoding="utf-8"))
    return Draft202012Validator(schema)


def parse_submission(kind: str, text: str) -> dict:
    """Parse one file ("outcome" or "snapshot") and validate it; raise InvalidSubmission if it fails."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        raise InvalidSubmission(f"{kind}: not valid JSON") from None
    if next(_validator(kind).iter_errors(data), None) is not None:
        # Only the file kind is reported: schema messages can quote values from the file.
        raise InvalidSubmission(f"{kind}: does not match the schema")
    return data
