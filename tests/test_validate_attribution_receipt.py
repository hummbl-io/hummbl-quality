"""Tests for the agent attribution receipt validator.

Runs each shipped fixture through the validator and asserts the expected
valid/invalid outcome plus the gate IDs the PR body documents.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import validate_attribution_receipt as v

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "attribution"


def _validate_fixture(name: str) -> dict[str, Any]:
    payload = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
    return v.validate_attribution(payload)


def test_valid_declared_attribution() -> None:
    result = _validate_fixture("valid_declared_attribution.json")
    assert result["valid"] is True
    assert result["error_count"] == 0


def test_valid_inferred_moderate() -> None:
    result = _validate_fixture("valid_inferred_moderate.json")
    assert result["valid"] is True
    assert result["error_count"] == 0


def test_invalid_missing_uncertainty() -> None:
    result = _validate_fixture("invalid_missing_uncertainty.json")
    assert result["valid"] is False
    gates = {viol["gate"] for viol in result["violations"]}
    assert "G-UNCERTAINTY-REQUIRED" in gates
    assert "G-DO-NOT-INFER-FOR-INFERRED-ATTRIBUTION" in gates


def test_invalid_inferred_without_do_not_infer() -> None:
    result = _validate_fixture("invalid_inferred_without_do_not_infer.json")
    assert result["valid"] is False
    gates = {viol["gate"] for viol in result["violations"]}
    assert "G-DO-NOT-INFER-FOR-INFERRED-ATTRIBUTION" in gates
