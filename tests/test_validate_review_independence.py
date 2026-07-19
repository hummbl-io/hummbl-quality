"""Tests for the PR review independence gate validator.

Runs each shipped fixture through the validator and asserts the expected
valid/invalid outcome plus the gate IDs the PR body documents.
"""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

import validate_review_independence as v

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "review_independence"


def _validate_fixture(name: str) -> dict[str, Any]:
    payload = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
    return v.validate_review_independence(payload)


def test_valid_declared_independent() -> None:
    result = _validate_fixture("valid_declared_independent.json")
    assert result["valid"] is True
    assert result["error_count"] == 0


def test_valid_self_review_blocked() -> None:
    result = _validate_fixture("valid_self_review_blocked.json")
    assert result["valid"] is True
    assert result["error_count"] == 0


def test_valid_human_authored() -> None:
    result = _validate_fixture("valid_human_authored.json")
    assert result["valid"] is True
    assert result["error_count"] == 0


def test_invalid_self_review_allow() -> None:
    result = _validate_fixture("invalid_self_review_allow.json")
    assert result["valid"] is False
    assert result["error_count"] == 3
    gates = {viol["gate"] for viol in result["violations"]}
    assert "G-SELF-REVIEW-DETECTED" in gates
    assert "G-SELF-REVIEW-BLOCKS-MERGE" in gates
    assert "G-HUMAN-APPROVAL-CONSISTENCY" in gates


@pytest.mark.parametrize(
    ("mutate", "description"),
    [
        (lambda receipt: receipt.update({"unexpected": True}), "unknown top-level key"),
        (lambda receipt: receipt.pop("author_lane"), "missing required field"),
        (lambda receipt: receipt.update({"pr_number": "11"}), "wrong integer type"),
        (lambda receipt: receipt["author_lane"].pop("actor"), "missing nested key"),
        (
            lambda receipt: receipt["author_lane"].update({"extra": "no"}),
            "unknown nested key",
        ),
        (
            lambda receipt: receipt.update({"evaluated_at": "not-a-date"}),
            "invalid date-time",
        ),
        (
            lambda receipt: receipt.update({"receipt_id": ""}),
            "empty constrained string",
        ),
        (
            lambda receipt: receipt.update({"evidence_pointers": [1]}),
            "invalid array item type",
        ),
    ],
)
def test_schema_contract_is_enforced(mutate: Any, description: str) -> None:
    """Every receipt accepted by the executable gate must satisfy its schema."""
    receipt = json.loads(
        (FIXTURES / "valid_declared_independent.json").read_text(encoding="utf-8")
    )
    receipt = deepcopy(receipt)
    mutate(receipt)

    result = v.validate_review_independence(receipt)

    assert result["valid"] is False, description
    assert any(item["gate"] == "G-SCHEMA-PARITY" for item in result["violations"])
