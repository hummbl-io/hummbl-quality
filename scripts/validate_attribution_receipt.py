#!/usr/bin/env python3
"""Validate agent attribution evidence receipts.

Ensures multi-signal attribution receipts have required fields, valid
confidence levels, uncertainty text, and do_not_infer boundaries.

Default mode is warning-only. Use --strict to fail on violations.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from _schema_shape import check_schema_shape

SCHEMA_PATH = (
    Path(__file__).resolve().parent.parent
    / "schemas"
    / "agent_attribution_evidence.schema.json"
)

REQUIRED_TOP_FIELDS = (
    "schema_version",
    "receipt_id",
    "subject_type",
    "subject_ref",
    "evaluated_at",
    "confidence",
    "uncertainty",
    "signals",
)

REQUIRED_SIGNAL_FIELDS = (
    "declared_agent",
    "author_account",
    "commit_message_marker",
    "branch_marker",
    "generated_file_marker",
    "pr_template_marker",
    "tool_receipt_pointer",
)

VALID_CONFIDENCE = {"declared", "strong", "moderate", "weak", "unknown", "none"}
VALID_SUBJECT_TYPES = {"pull_request", "commit", "issue", "review", "workflow_run"}


def _violation(gate: str, message: str, severity: str = "error") -> dict[str, str]:
    return {"gate": gate, "message": message, "severity": severity}


def validate_attribution(payload: dict[str, Any]) -> dict[str, Any]:
    violations: list[dict[str, str]] = []

    # G-SCHEMA-VALID: schema/implementation parity (unknown top-level or
    # nested signal properties, wrong types, malformed evaluated_at) —
    # additive to the hand-written checks below, which continue to own
    # required-field and enum-membership violations.
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    for message in check_schema_shape(payload, schema):
        violations.append(_violation("G-SCHEMA-VALID", message))

    for field in REQUIRED_TOP_FIELDS:
        if field not in payload:
            violations.append(
                _violation("G-SCHEMA-VALID", f"missing required field: {field}")
            )

    # G-CONFIDENCE-VALID
    confidence = payload.get("confidence")
    if confidence not in VALID_CONFIDENCE:
        violations.append(
            _violation("G-CONFIDENCE-VALID", f"invalid confidence: {confidence}")
        )

    # G-UNCERTAINTY-REQUIRED
    uncertainty = payload.get("uncertainty")
    if not uncertainty or not isinstance(uncertainty, str) or not uncertainty.strip():
        violations.append(
            _violation(
                "G-UNCERTAINTY-REQUIRED", "uncertainty must be a non-empty string"
            )
        )

    # G-SUBJECT-TYPE-VALID
    subject_type = payload.get("subject_type")
    if subject_type not in VALID_SUBJECT_TYPES:
        violations.append(
            _violation("G-SUBJECT-TYPE-VALID", f"invalid subject_type: {subject_type}")
        )

    # G-SIGNALS-PRESENT
    signals = payload.get("signals")
    if not isinstance(signals, dict):
        violations.append(_violation("G-SIGNALS-PRESENT", "signals must be an object"))
        signals = {}

    for field in REQUIRED_SIGNAL_FIELDS:
        if field not in signals:
            violations.append(
                _violation("G-SIGNALS-PRESENT", f"signals missing field: {field}")
            )

    # G-DO-NOT-INFER-FOR-INFERRED-ATTRIBUTION
    do_not_infer = payload.get("do_not_infer", [])
    if confidence in {"strong", "moderate", "weak"}:
        if not isinstance(do_not_infer, list) or len(do_not_infer) == 0:
            violations.append(
                _violation(
                    "G-DO-NOT-INFER-FOR-INFERRED-ATTRIBUTION",
                    f"confidence '{confidence}' (inferred) requires at least one do_not_infer boundary",
                )
            )

    # G-DECLARED-ATTRIBUTION-CONSISTENCY
    declared_agent = signals.get("declared_agent")
    if declared_agent and confidence == "none":
        violations.append(
            _violation(
                "G-DECLARED-ATTRIBUTION-CONSISTENCY",
                "declared_agent is set but confidence is 'none' — inconsistent",
            )
        )

    # G-REVIEW-LANE-INDEPENDENCE
    review_lane = payload.get("review_lane")
    if isinstance(review_lane, dict):
        if review_lane.get("author_lane") and review_lane.get("reviewer_lane"):
            if review_lane.get("author_lane") == review_lane.get("reviewer_lane"):
                violations.append(
                    _violation(
                        "G-REVIEW-LANE-INDEPENDENCE",
                        "author_lane and reviewer_lane are the same — not independent",
                    )
                )

    errors = [v for v in violations if v["severity"] == "error"]
    warnings = [v for v in violations if v["severity"] == "warning"]
    return {
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "violations": violations,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "receipt_path", help="Path to an agent attribution evidence JSON file"
    )
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on errors")
    args = parser.parse_args(argv)

    with Path(args.receipt_path).open("r", encoding="utf-8") as f:
        payload = json.load(f)

    result = validate_attribution(payload)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 1 if args.strict and not result["valid"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
