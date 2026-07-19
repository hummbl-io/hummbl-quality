#!/usr/bin/env python3
"""Validate PR review independence gate receipts.

Ensures author/reviewer lane independence, CI state, human approval boundary,
and merge decision are consistent. Blocks self-review patterns.

Default mode is warning-only. Use --strict to fail on violations.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any

VALID_AGENTIC_STATES = {"declared", "inferred", "unknown", "not_agentic"}
VALID_LANE_TYPES = {"human", "agent", "bot", "unknown"}
VALID_CI_STATES = {"passed", "failed", "pending", "skipped", "none"}
VALID_MERGE_DECISIONS = {"allow", "block", "warn", "hold", "escalate"}
SCHEMA_PATH = (
    Path(__file__).resolve().parent.parent
    / "schemas"
    / "pr_review_independence_receipt.schema.json"
)


def _v(gate: str, msg: str, severity: str = "error") -> dict[str, str]:
    return {"gate": gate, "message": msg, "severity": severity}


def _is_type(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    raise ValueError(f"unsupported schema type: {expected}")


def _is_date_time(value: str) -> bool:
    """Apply the JSON Schema date-time constraint without a runtime dependency."""
    if "T" not in value:
        return False
    candidate = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        return datetime.fromisoformat(candidate).tzinfo is not None
    except ValueError:
        return False


def _schema_errors(value: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
    """Validate the subset of JSON Schema used by this checked-in contract."""
    errors: list[str] = []
    expected_types = schema.get("type")
    if expected_types is not None:
        allowed = (
            [expected_types] if isinstance(expected_types, str) else expected_types
        )
        if not any(_is_type(value, expected) for expected in allowed):
            return [f"{path}: expected type {' or '.join(allowed)}"]

    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: value is not in the allowed enum")
    if (
        "minLength" in schema
        and isinstance(value, str)
        and len(value) < schema["minLength"]
    ):
        errors.append(f"{path}: string is shorter than minLength {schema['minLength']}")
    if (
        "minimum" in schema
        and isinstance(value, (int, float))
        and not isinstance(value, bool)
    ):
        if value < schema["minimum"]:
            errors.append(f"{path}: number is below minimum {schema['minimum']}")
    if (
        schema.get("format") == "date-time"
        and isinstance(value, str)
        and not _is_date_time(value)
    ):
        errors.append(f"{path}: invalid date-time")

    if isinstance(value, dict):
        properties = schema.get("properties", {})
        for field in schema.get("required", []):
            if field not in value:
                errors.append(f"{path}: missing required field {field}")
        if schema.get("additionalProperties") is False:
            for field in value:
                if field not in properties:
                    errors.append(f"{path}: unknown field {field}")
        for field, field_schema in properties.items():
            if field in value:
                errors.extend(
                    _schema_errors(value[field], field_schema, f"{path}.{field}")
                )

    if isinstance(value, list) and "items" in schema:
        for index, item in enumerate(value):
            errors.extend(_schema_errors(item, schema["items"], f"{path}[{index}]"))
    return errors


def _schema_violations(payload: Any) -> list[dict[str, str]]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    return [
        _v("G-SCHEMA-PARITY", message) for message in _schema_errors(payload, schema)
    ]


def validate_review_independence(payload: Any) -> dict[str, Any]:
    violations: list[dict[str, str]] = []

    # The checked-in JSON Schema is the structural contract. Validate it first
    # so this executable gate cannot accept receipts the published schema rejects.
    violations.extend(_schema_violations(payload))
    if violations:
        return {
            "valid": False,
            "error_count": len(violations),
            "warning_count": 0,
            "violations": violations,
        }

    assert isinstance(payload, dict)

    required = (
        "schema_version",
        "receipt_id",
        "pr_number",
        "repo",
        "agentic_state",
        "author_lane",
        "reviewer_lane",
        "independent",
        "ci_state",
        "human_approval_boundary",
        "merge_decision",
        "evaluated_at",
        "uncertainty",
    )
    for field in required:
        if field not in payload:
            violations.append(_v("G-SCHEMA-VALID", f"missing required field: {field}"))

    # G-AGENTIC-STATE-VALID
    agentic_state = payload.get("agentic_state")
    if agentic_state not in VALID_AGENTIC_STATES and "agentic_state" in payload:
        violations.append(
            _v("G-AGENTIC-STATE-VALID", f"invalid agentic_state: {agentic_state}")
        )

    # G-LANE-TYPES-VALID
    author_lane = payload.get("author_lane", {})
    reviewer_lane = payload.get("reviewer_lane", {})
    if (
        isinstance(author_lane, dict)
        and author_lane.get("lane_type") not in VALID_LANE_TYPES
        and "lane_type" in author_lane
    ):
        violations.append(
            _v(
                "G-LANE-TYPE-VALID",
                f"invalid author_lane.lane_type: {author_lane.get('lane_type')}",
            )
        )
    if (
        isinstance(reviewer_lane, dict)
        and reviewer_lane.get("lane_type") not in VALID_LANE_TYPES
        and "lane_type" in reviewer_lane
    ):
        violations.append(
            _v(
                "G-LANE-TYPE-VALID",
                f"invalid reviewer_lane.lane_type: {reviewer_lane.get('lane_type')}",
            )
        )

    # G-SELF-REVIEW-DETECTED
    author_actor = author_lane.get("actor", "") if isinstance(author_lane, dict) else ""
    reviewer_actor = (
        reviewer_lane.get("actor", "") if isinstance(reviewer_lane, dict) else ""
    )

    # Self-review is defined as the same account authoring and reviewing. Two
    # different accounts are treated as independent even if both are agent/bot
    # lanes, per the documented design decision.
    self_review = bool(author_actor) and author_actor == reviewer_actor

    if self_review and payload.get("independent") is True:
        violations.append(
            _v(
                "G-SELF-REVIEW-DETECTED",
                "independent=true but author and reviewer are the same account",
            )
        )

    # G-AGENTIC-PR-REQUIRES-INDEPENDENT-REVIEW
    if agentic_state in {"declared", "inferred"} and not self_review:
        if payload.get("independent") is False:
            violations.append(
                _v(
                    "G-AGENTIC-PR-REQUIRES-INDEPENDENT-REVIEW",
                    f"agentic_state '{agentic_state}' requires independent review but independent=false",
                )
            )

    # G-SELF-REVIEW-BLOCKS-MERGE (only for agentic PRs)
    if (
        self_review
        and agentic_state in {"declared", "inferred"}
        and payload.get("merge_decision") == "allow"
    ):
        violations.append(
            _v(
                "G-SELF-REVIEW-BLOCKS-MERGE",
                "agentic self-review detected but merge_decision is allow — must block, warn, or hold",
            )
        )

    # G-CI-STATE-VALID
    ci = payload.get("ci_state", {})
    if (
        isinstance(ci, dict)
        and ci.get("status") not in VALID_CI_STATES
        and "status" in ci
    ):
        violations.append(
            _v("G-CI-STATE-VALID", f"invalid ci_state.status: {ci.get('status')}")
        )

    # G-MERGE-DECISION-VALID
    decision = payload.get("merge_decision")
    if decision not in VALID_MERGE_DECISIONS and "merge_decision" in payload:
        violations.append(
            _v("G-MERGE-DECISION-VALID", f"invalid merge_decision: {decision}")
        )

    # G-HUMAN-APPROVAL-CONSISTENCY
    hab = payload.get("human_approval_boundary", {})
    if isinstance(hab, dict):
        if hab.get("required") and not hab.get("provided") and decision == "allow":
            violations.append(
                _v(
                    "G-HUMAN-APPROVAL-CONSISTENCY",
                    "human approval required but not provided, yet merge_decision is allow",
                )
            )

    # G-UNCERTAINTY-REQUIRED
    uncertainty = payload.get("uncertainty")
    if not uncertainty or not isinstance(uncertainty, str) or not uncertainty.strip():
        violations.append(
            _v("G-UNCERTAINTY-REQUIRED", "uncertainty must be a non-empty string")
        )

    # G-DO-NOT-INFER-FOR-INFERRED
    do_not_infer = payload.get("do_not_infer", [])
    if agentic_state == "inferred":
        if not isinstance(do_not_infer, list) or len(do_not_infer) == 0:
            violations.append(
                _v(
                    "G-DO-NOT-INFER-FOR-INFERRED",
                    "agentic_state 'inferred' requires at least one do_not_infer boundary",
                )
            )

    errors = [v for v in violations if v["severity"] == "error"]
    return {
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": 0,
        "violations": violations,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "receipt_path", help="Path to a PR review independence receipt JSON file"
    )
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on errors")
    args = parser.parse_args(argv)

    with Path(args.receipt_path).open("r", encoding="utf-8") as f:
        payload = json.load(f)

    result = validate_review_independence(payload)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 1 if args.strict and not result["valid"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
