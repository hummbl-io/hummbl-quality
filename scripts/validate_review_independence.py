#!/usr/bin/env python3
"""Validate PR review independence gate receipts.

Ensures author/reviewer lane independence, CI state, human approval boundary,
and merge decision are consistent. Blocks self-review patterns.

Default mode is warning-only. Use --strict to fail on violations.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

VALID_AGENTIC_STATES = {"declared", "inferred", "unknown", "not_agentic"}
VALID_LANE_TYPES = {"human", "agent", "bot", "unknown"}
VALID_CI_STATES = {"passed", "failed", "pending", "skipped", "none"}
VALID_MERGE_DECISIONS = {"allow", "block", "warn", "hold", "escalate"}


def _v(gate: str, msg: str, severity: str = "error") -> dict[str, str]:
    return {"gate": gate, "message": msg, "severity": severity}


def validate_review_independence(payload: dict[str, Any]) -> dict[str, Any]:
    violations: list[dict[str, str]] = []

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
