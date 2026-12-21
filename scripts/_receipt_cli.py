"""Shared input and exit status contract for the two JSON receipt commands."""

from __future__ import annotations

import argparse
import json
import math
from collections.abc import Callable
from pathlib import Path
from typing import Any


class _ReceiptFormatError(ValueError):
    """A fixed diagnostic safe to include in the input report."""


def invalid_receipt(gate: str, message: str) -> dict[str, Any]:
    return {
        "valid": False,
        "error_count": 1,
        "warning_count": 0,
        "violations": [{"gate": gate, "message": message, "severity": "error"}],
    }


def _unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    # The decoder calls this for every object, after resolving JSON escapes.
    fields: dict[str, Any] = {}
    for name, value in pairs:
        if name in fields:
            raise _ReceiptFormatError("Duplicate JSON field name.")
        fields[name] = value
    return fields


def _finite_float(token: str) -> float:
    value = float(token)
    if not math.isfinite(value):
        raise _ReceiptFormatError("JSON numbers must be finite.")
    return value


def run_receipt_cli(
    validate: Callable[[Any], dict[str, Any]],
    argv: list[str] | None,
    *,
    description: str | None,
    path_help: str,
) -> int:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("receipt_path", type=Path, help=path_help)
    parser.add_argument(
        "--strict", action="store_true", help="Exit non-zero on violations"
    )
    args = parser.parse_args(argv)

    # Only handle errors reading the submitted file. Validator and schema
    # errors must remain distinguishable from malformed input.
    status = 2
    try:
        with args.receipt_path.open(encoding="utf-8") as stream:
            payload = json.load(
                stream,
                object_pairs_hook=_unique_fields,
                parse_constant=_finite_float,
                parse_float=_finite_float,
            )
    except OSError:
        result = invalid_receipt("G-RECEIPT-INPUT", "Could not read the receipt file.")
    except _ReceiptFormatError as exc:
        result = invalid_receipt("G-RECEIPT-INPUT", str(exc))
    except (ValueError, RecursionError):
        result = invalid_receipt(
            "G-RECEIPT-INPUT",
            "Could not decode the receipt as UTF-8 JSON.",
        )
    else:
        result = validate(payload)
        status = 1 if args.strict and not result["valid"] else 0

    print(json.dumps(result, indent=2, sort_keys=True))
    return status
