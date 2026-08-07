#!/usr/bin/env python3
"""Reusable JSON Schema (Draft 2020-12) conformance helper.

Governance validators should call :func:`conformance_errors` with their
declared ``*.schema.json`` instead of hand-maintaining a parallel set of
field lists in Python. Enforcing the schema directly closes two gaps that
recur across the HUMMBL validators:

- ``additionalProperties: false`` (unknown or typo'd keys) going unchecked,
  so extra keys silently pass and a misspelled key reads as an absent one.
- Hand-rolled checks drifting out of parity with the schema over time, since
  the schema and the code are two independent sources of truth.

Fail-closed by design: ``jsonschema`` is a hard dependency, so if it is not
installed the import raises rather than letting a document pass unvalidated.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


def load_schema(schema_path: Path | str) -> dict[str, Any]:
    """Load and return a JSON Schema document from disk."""
    with Path(schema_path).open("r", encoding="utf-8") as f:
        return json.load(f)


def _location(path: Any) -> str:
    parts = [str(part) for part in path]
    return "/".join(parts) if parts else "(root)"


def conformance_errors(document: Any, schema: dict[str, Any]) -> list[str]:
    """Return human-readable schema-conformance errors for ``document``.

    Each entry is ``"<location>: <message>"``. An empty list means the
    document conforms to ``schema`` (including ``additionalProperties``,
    ``required``, ``enum`` and type constraints). Errors are sorted by
    location for stable, diffable output.
    """
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(document), key=lambda error: list(error.path))
    return [f"{_location(error.path)}: {error.message}" for error in errors]
