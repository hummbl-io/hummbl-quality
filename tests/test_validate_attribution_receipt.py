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


# --- Schema/implementation parity (closes the gap flagged in PR #8 review:
# unknown properties, wrong-typed required fields, and malformed
# evaluated_at all passed the hand-written checks even though the published
# agent_attribution_evidence.schema.json rejects them). ---


def _base_payload() -> dict[str, Any]:
    return {
        "schema_version": "0.1",
        "receipt_id": "attr-003",
        "subject_type": "commit",
        "subject_ref": "hummbl-dev/hummbl-quality@deadbeef",
        "evaluated_at": "2026-07-01T00:00:00Z",
        "confidence": "declared",
        "uncertainty": "Declared via explicit trailer.",
        "signals": {
            "declared_agent": "test-agent",
            "author_account": "hummbl-dev",
            "commit_message_marker": None,
            "branch_marker": None,
            "generated_file_marker": None,
            "pr_template_marker": None,
            "tool_receipt_pointer": None,
        },
    }


def test_unknown_top_level_property_rejected() -> None:
    payload = _base_payload()
    payload["not_a_real_field"] = "should be rejected"
    result = v.validate_attribution(payload)
    assert result["valid"] is False
    gates = {viol["gate"] for viol in result["violations"]}
    assert "G-SCHEMA-VALID" in gates
    assert any(
        "not_a_real_field" in viol["message"] and "unknown property" in viol["message"]
        for viol in result["violations"]
    )


def test_unknown_signal_property_rejected() -> None:
    payload = _base_payload()
    payload["signals"]["extra_signal"] = "should be rejected"
    result = v.validate_attribution(payload)
    assert result["valid"] is False
    assert any(
        "signals.extra_signal" in viol["message"]
        and "unknown property" in viol["message"]
        for viol in result["violations"]
    )


def test_non_string_author_account_rejected_by_type() -> None:
    payload = _base_payload()
    payload["signals"]["author_account"] = 42
    result = v.validate_attribution(payload)
    assert result["valid"] is False
    assert any(
        "signals.author_account" in viol["message"]
        and "expected type string" in viol["message"]
        for viol in result["violations"]
    )


def test_malformed_evaluated_at_rejected() -> None:
    payload = _base_payload()
    payload["evaluated_at"] = "not-a-timestamp"
    result = v.validate_attribution(payload)
    assert result["valid"] is False
    assert any(
        "evaluated_at" in viol["message"] and "not a valid date-time" in viol["message"]
        for viol in result["violations"]
    )
