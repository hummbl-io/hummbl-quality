#!/usr/bin/env python3
"""Validate package-level governance.yml files against the governance schema.

Checks structure, required fields, unsupported compliance claims, and emits
a machine-readable validation receipt suitable for CI preservation.

Uses a minimal YAML parser for the subset of YAML used in governance.yml
files (key: value, nested objects, lists, comments), then enforces
``schemas/governance.schema.json`` directly via ``schema_validate`` so the
schema is the single source of truth (this is what catches unknown keys under
``additionalProperties: false`` and prevents the hand-rolled gates below from
drifting out of parity with the schema).

Default mode is warning-only. Use --strict to fail on violations.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from _schema_shape import check_schema_shape

import schema_validate

REQUIRED_REPO_FIELDS = (
    "name",
    "org",
    "description",
    "visibility",
    "class",
    "steward",
    "approving_human",
)
REQUIRED_GOVERNANCE_FIELDS = ("constitution", "agents")

SCHEMA_PATH = (
    Path(__file__).resolve().parent.parent / "schemas" / "governance.schema.json"
)

VALID_FRAMEWORKS = {
    "NIST-AI-RMF",
    "ISO-27001",
    "ISO-42001",
    "SOC2",
    "GDPR",
    "CCPA",
    "HIPAA",
    "EU-AI-Act",
}
VALID_ATTESTATION = {"none", "self-assessed", "third-party-attested"}
VALID_VISIBILITY = {"public", "private", "internal"}
VALID_CLASS = {
    "code/library",
    "code/app",
    "code/service",
    "docs",
    "config",
    "data",
    "schema",
    "fixture",
}


def _strip_comment(line: str) -> str:
    """Strip a trailing ``#`` comment without cutting inside quoted scalars.

    A ``#`` begins a comment only when it is at the start of the line or
    preceded by whitespace and not inside a single- or double-quoted span.
    """
    in_single = in_double = False
    for i, ch in enumerate(line):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif (
            ch == "#"
            and not in_single
            and not in_double
            and (i == 0 or line[i - 1] in " \t")
        ):
            return line[:i]
    return line


def _parse_scalar(value: str) -> Any:
    """Parse a YAML scalar value into the appropriate Python type."""
    value = value.strip()
    if value.startswith('"') and value.endswith('"'):
        return value[1:-1]
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1]
    if value.lower() in ("true", "yes"):
        return True
    if value.lower() in ("false", "no"):
        return False
    if value.lower() in ("null", "~", ""):
        return None
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        pass
    return value


def _minimal_yaml_parse(text: str) -> dict[str, Any]:
    """Parse a minimal subset of YAML into a dict.

    Supports:
    - key: value (scalar)
    - key: (nested object on following indented lines)
    - - item (list items)
    - # comments
    - Quoted strings

    Does NOT support: anchors, aliases, multi-line strings, flow style.
    """
    lines: list[tuple[int, str]] = []
    for raw in text.splitlines():
        stripped = _strip_comment(raw).rstrip()
        if not stripped.strip():
            continue
        indent = len(stripped) - len(stripped.lstrip())
        lines.append((indent, stripped.strip()))

    def _parse_block(start: int, min_indent: int) -> tuple[Any, int]:
        if start >= len(lines):
            return {}, start

        # Check if this is a list block
        _first_indent, first_line = lines[start]
        if first_line.startswith("- "):
            items: list[Any] = []
            i = start
            while i < len(lines):
                indent, line = lines[i]
                if indent < min_indent:
                    break
                if indent == min_indent and line.startswith("- "):
                    item_value = line[2:].strip()
                    if ":" in item_value and not item_value.startswith('"'):
                        # key: value in list item (rare for our use case)
                        items.append(_parse_scalar(item_value))
                    else:
                        items.append(_parse_scalar(item_value))
                    i += 1
                elif indent > min_indent:
                    # Nested content under list item — parse as object
                    nested, ni = _parse_block(i, indent)
                    if items and isinstance(items[-1], str):
                        items[-1] = {items[-1]: nested}
                    else:
                        items.append(nested)
                    i = ni
                else:
                    break
            return items, i

        # Object block
        obj: dict[str, Any] = {}
        i = start
        while i < len(lines):
            indent, line = lines[i]
            if indent < min_indent:
                break
            if indent > min_indent:
                # Skip over-indented lines (shouldn't happen in well-formed YAML)
                i += 1
                continue
            if indent == min_indent:
                if ":" in line:
                    key, _, value = line.partition(":")
                    key = key.strip()
                    value = value.strip()
                    if value:
                        obj[key] = _parse_scalar(value)
                        i += 1
                    else:
                        # Nested object or list
                        if i + 1 < len(lines):
                            next_indent = lines[i + 1][0]
                            if next_indent > indent:
                                nested, ni = _parse_block(i + 1, next_indent)
                                obj[key] = nested
                                i = ni
                            else:
                                obj[key] = {}
                                i += 1
                        else:
                            obj[key] = {}
                            i += 1
                else:
                    i += 1
            else:
                i += 1
        return obj, i

    result, _ = _parse_block(0, lines[0][0] if lines else 0)
    return result if isinstance(result, dict) else {}


def _violation(gate: str, message: str, severity: str = "error") -> dict[str, str]:
    return {"gate": gate, "message": message, "severity": severity}


def validate_governance_yml(payload: dict[str, Any]) -> dict[str, Any]:
    violations: list[dict[str, str]] = []

    # G-SCHEMA-VALID: schema/implementation parity (unknown properties, wrong
    # types, malformed values) — additive to the hand-written checks below,
    # which continue to own required-field and enum-membership violations.
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    for message in check_schema_shape(payload, schema):
        violations.append(_violation("G-SCHEMA-VALID", message))

    # G-SCHEMA-VALID: top-level structure
    if "repo" not in payload:
        violations.append(
            _violation("G-SCHEMA-VALID", "missing required top-level field: repo")
        )
    if "governance" not in payload:
        violations.append(
            _violation("G-SCHEMA-VALID", "missing required top-level field: governance")
        )

    repo = payload.get("repo", {})
    if not isinstance(repo, dict):
        violations.append(_violation("G-SCHEMA-VALID", "repo must be an object"))
        repo = {}

    for field in REQUIRED_REPO_FIELDS:
        if field not in repo:
            violations.append(
                _violation("G-SCHEMA-VALID", f"repo missing required field: {field}")
            )

    # G-SCHEMA-VALID: enum-constrained repo fields (parity with governance.schema.json)
    visibility = repo.get("visibility")
    if visibility is not None and visibility not in VALID_VISIBILITY:
        violations.append(
            _violation("G-SCHEMA-VALID", f"invalid repo.visibility: {visibility}")
        )

    repo_class = repo.get("class")
    if repo_class is not None and repo_class not in VALID_CLASS:
        violations.append(
            _violation("G-SCHEMA-VALID", f"invalid repo.class: {repo_class}")
        )

    governance = payload.get("governance", {})
    if not isinstance(governance, dict):
        violations.append(_violation("G-SCHEMA-VALID", "governance must be an object"))
        governance = {}

    for field in REQUIRED_GOVERNANCE_FIELDS:
        if field not in governance:
            violations.append(
                _violation(
                    "G-SCHEMA-VALID", f"governance missing required field: {field}"
                )
            )

    # G-APPROVING-HUMAN-DECLARED
    if not repo.get("approving_human"):
        violations.append(
            _violation(
                "G-APPROVING-HUMAN-DECLARED",
                "repo.approving_human must be a non-empty string",
            )
        )

    # G-COMPLIANCE-CLAIMS-SUPPORTED
    compliance = payload.get("compliance_posture", {})
    if isinstance(compliance, dict):
        frameworks = compliance.get("frameworks", [])
        attestation = compliance.get("attestation_status", "none")
        if attestation not in VALID_ATTESTATION:
            violations.append(
                _violation(
                    "G-COMPLIANCE-CLAIMS-SUPPORTED",
                    f"invalid attestation_status: {attestation}",
                )
            )

        if isinstance(frameworks, list):
            for fw in frameworks:
                if fw not in VALID_FRAMEWORKS:
                    violations.append(
                        _violation(
                            "G-COMPLIANCE-CLAIMS-SUPPORTED",
                            f"unsupported framework: {fw}",
                        )
                    )

    # G-DO-NOT-INFER-PRESENT
    do_not_infer = payload.get("do_not_infer", [])
    if not isinstance(do_not_infer, list):
        violations.append(
            _violation("G-DO-NOT-INFER-PRESENT", "do_not_infer must be a list")
        )
    elif len(do_not_infer) == 0:
        violations.append(
            _violation(
                "G-DO-NOT-INFER-PRESENT",
                "do_not_infer should have at least one boundary",
                "warning",
            )
        )

    # G-SAFETY-CONTROLS-DECLARED
    safety = payload.get("safety_controls", {})
    if isinstance(safety, dict) and not safety:
        violations.append(
            _violation(
                "G-SAFETY-CONTROLS-DECLARED", "safety_controls is empty", "warning"
            )
        )

    # G-COST-LIMITS-DECLARED
    cost = payload.get("cost_limits", {})
    if isinstance(cost, dict) and not cost:
        violations.append(
            _violation("G-COST-LIMITS-DECLARED", "cost_limits is empty", "warning")
        )

    # G-SCHEMA-CONFORMANCE: enforce the declared JSON Schema as the source of
    # truth. The gates above add domain-specific messages and severities; this
    # catches everything the schema constrains -- notably unknown keys under
    # ``additionalProperties: false`` -- without hand-maintained parity.
    try:
        schema = schema_validate.load_schema(SCHEMA_PATH)
    except OSError as exc:
        violations.append(
            _violation(
                "G-SCHEMA-CONFORMANCE",
                f"could not load {SCHEMA_PATH.name}: {exc}",
            )
        )
    else:
        for message in schema_validate.conformance_errors(payload, schema):
            violations.append(_violation("G-SCHEMA-CONFORMANCE", message))

    errors = [v for v in violations if v["severity"] == "error"]
    warnings = [v for v in violations if v["severity"] == "warning"]

    return {
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "violations": violations,
    }


def emit_receipt(result: dict[str, Any], file_path: str) -> dict[str, Any]:
    """Emit a machine-readable validation receipt."""
    content = json.dumps(result, sort_keys=True)
    receipt_hash = hashlib.sha256(content.encode()).hexdigest()
    return {
        "receipt_type": "governance_yml_validation",
        "file_path": file_path,
        "validated_at": datetime.now(UTC).isoformat(),
        "valid": result["valid"],
        "error_count": result["error_count"],
        "warning_count": result["warning_count"],
        "receipt_hash": f"sha256:{receipt_hash}",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("governance_file", help="Path to a governance.yml file")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on errors")
    parser.add_argument(
        "--receipt", action="store_true", help="Emit validation receipt as JSON"
    )
    args = parser.parse_args(argv)

    file_path = Path(args.governance_file)
    with file_path.open("r", encoding="utf-8") as f:
        text = f.read()

    payload = _minimal_yaml_parse(text)

    if not isinstance(payload, dict):
        print(
            json.dumps(
                {
                    "valid": False,
                    "error_count": 1,
                    "warning_count": 0,
                    "violations": [
                        {
                            "gate": "G-SCHEMA-VALID",
                            "message": "governance file must parse to a YAML object",
                            "severity": "error",
                        }
                    ],
                },
                indent=2,
            )
        )
        return 1 if args.strict else 0

    result = validate_governance_yml(payload)
    print(json.dumps(result, indent=2, sort_keys=True))

    if args.receipt:
        receipt = emit_receipt(result, str(file_path))
        print("---RECEIPT---")
        print(json.dumps(receipt, indent=2, sort_keys=True))

    return 1 if args.strict and not result["valid"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
