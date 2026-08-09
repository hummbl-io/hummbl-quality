"""Tests for the governance.yml validator.

Runs each shipped fixture through the validator and asserts the expected
valid/invalid outcome and gate coverage, then exercises the visibility/class
enum checks and the comment-stripping fix for scalar values containing ``#``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import validate_governance_yml as v

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "governance"


def _validate_fixture(name: str) -> dict[str, Any]:
    text = (FIXTURES / name).read_text(encoding="utf-8")
    return v.validate_governance_yml(v._minimal_yaml_parse(text))


def test_valid_fixture_passes() -> None:
    result = _validate_fixture("valid_governance.yml")
    assert result["valid"] is True
    assert result["error_count"] == 0


def test_invalid_missing_required_fields() -> None:
    result = _validate_fixture("invalid_missing_required_fields.yml")
    assert result["valid"] is False
    # Both the domain gates and direct schema conformance flag the missing
    # fields, so exact counts are intentionally not asserted (they follow the
    # schema now). At least the five domain errors remain, and both layers fire.
    assert result["error_count"] >= 5
    assert result["warning_count"] == 3
    gates = {viol["gate"] for viol in result["violations"]}
    assert "G-SCHEMA-VALID" in gates
    assert "G-SCHEMA-CONFORMANCE" in gates


def test_adversarial_unsupported_framework() -> None:
    result = _validate_fixture("adversarial_unsupported_compliance.yml")
    assert result["valid"] is False
    assert result["error_count"] >= 1
    gates = {viol["gate"] for viol in result["violations"]}
    assert "G-COMPLIANCE-CLAIMS-SUPPORTED" in gates


def test_unknown_key_rejected_by_schema() -> None:
    # additionalProperties:false in the schema must reject unknown/typo'd keys.
    # The hand-rolled gates never checked this; schema conformance does.
    payload = _base_repo()
    payload["repo"]["rogue_backdoor_key"] = "schema forbids this"
    result = v.validate_governance_yml(payload)
    assert result["valid"] is False
    assert any(
        viol["gate"] == "G-SCHEMA-CONFORMANCE"
        and "Additional properties" in viol["message"]
        for viol in result["violations"]
    )


def _base_repo() -> dict[str, Any]:
    return {
        "repo": {
            "name": "x",
            "org": "hummbl-dev",
            "description": "d",
            "visibility": "public",
            "class": "code/library",
            "steward": "s",
            "approving_human": "Reuben Bowlby",
        },
        "governance": {"constitution": "CONSTITUTION.md", "agents": "AGENTS.md"},
    }


def test_invalid_visibility_enum_rejected() -> None:
    payload = _base_repo()
    payload["repo"]["visibility"] = "banana"
    result = v.validate_governance_yml(payload)
    assert result["valid"] is False
    assert any("repo.visibility" in viol["message"] for viol in result["violations"])


def test_invalid_class_enum_rejected() -> None:
    payload = _base_repo()
    payload["repo"]["class"] = "not-a-class"
    result = v.validate_governance_yml(payload)
    assert result["valid"] is False
    assert any("repo.class" in viol["message"] for viol in result["violations"])


def test_comment_stripping_preserves_hash_in_quoted_value() -> None:
    text = 'repo:\n  description: "tracks issue #2"  # trailing comment\n'
    parsed = v._minimal_yaml_parse(text)
    assert parsed["repo"]["description"] == "tracks issue #2"


# --- Schema/implementation parity (closes the gap flagged in this repo's
# #7 review: unknown properties and wrong types passed the hand-written
# checks even though the published governance.schema.json rejects them). ---


def test_unknown_top_level_property_rejected() -> None:
    payload = _base_repo()
    payload["not_a_real_field"] = "should be rejected"
    result = v.validate_governance_yml(payload)
    assert result["valid"] is False
    gates = {viol["gate"] for viol in result["violations"]}
    assert "G-SCHEMA-VALID" in gates
    assert any(
        "not_a_real_field" in viol["message"] and "unknown property" in viol["message"]
        for viol in result["violations"]
    )


def test_unknown_nested_repo_property_rejected() -> None:
    payload = _base_repo()
    payload["repo"]["extra_field"] = "should be rejected"
    result = v.validate_governance_yml(payload)
    assert result["valid"] is False
    assert any(
        "repo.extra_field" in viol["message"] and "unknown property" in viol["message"]
        for viol in result["violations"]
    )


def test_non_string_repo_name_rejected_by_type() -> None:
    payload = _base_repo()
    payload["repo"]["name"] = 12345
    result = v.validate_governance_yml(payload)
    assert result["valid"] is False
    assert any(
        "repo.name" in viol["message"] and "expected type string" in viol["message"]
        for viol in result["violations"]
    )


def test_docs_property_permits_arbitrary_additional_keys() -> None:
    # governance.schema.json declares `docs: {additionalProperties: true}` —
    # the parity checker must not reject arbitrary keys under it.
    payload = _base_repo()
    payload["docs"] = {"anything_goes_here": True, "another_key": "value"}
    result = v.validate_governance_yml(payload)
    assert not any("docs." in viol["message"] for viol in result["violations"])
