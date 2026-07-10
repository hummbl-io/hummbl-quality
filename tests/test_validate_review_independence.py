"""Tests for the PR review independence gate validator.

Runs each shipped fixture through the validator and asserts the expected
valid/invalid outcome plus the gate IDs the PR body documents.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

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
