"""Exercise receipt file parsing before decoded dictionaries reach the gates."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
COMMANDS = {
    "validate_attribution_receipt.py": "attribution/valid_declared_attribution.json",
    "validate_review_independence.py": "review_independence/valid_declared_independent.json",
}


def _run(script: str, path: Path, *, strict: bool, expected: int) -> dict[str, Any]:
    args = [sys.executable, "-E", "-S", "-B", str(ROOT / "scripts" / script)]
    if strict:
        args.append("--strict")
    result = subprocess.run(
        [*args, str(path)], capture_output=True, text=True, timeout=10, check=False
    )
    assert result.returncode == expected, result
    assert result.stderr == ""
    assert "PRIVATE" not in result.stdout
    report = json.loads(result.stdout)
    assert report["error_count"] == len(report["violations"])
    assert report["warning_count"] == 0
    return report


@pytest.mark.parametrize("script", COMMANDS)
def test_valid_receipt_and_repeated_names_in_separate_objects(script: str) -> None:
    # The review fixture uses actor and lane_type in each lane.
    path = ROOT / "fixtures" / COMMANDS[script]
    assert _run(script, path, strict=True, expected=0)["valid"] is True


@pytest.mark.parametrize("script", COMMANDS)
def test_duplicate_field_in_otherwise_valid_receipt(
    tmp_path: Path, script: str
) -> None:
    raw = (ROOT / "fixtures" / COMMANDS[script]).read_text(encoding="utf-8")
    path = tmp_path / "receipt.json"
    path.write_text(raw.replace("{", '{"receipt_id":"PRIVATE",', 1), encoding="utf-8")
    report = _run(script, path, strict=True, expected=2)
    assert report["violations"][0]["message"] == "Duplicate JSON field name."


@pytest.mark.parametrize("script", COMMANDS)
@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize(
    "data",
    [
        None,  # missing file
        b'{"PRIVATE":',
        b'{"PRIVATE":"\xff"}',
        b'{"PRIVATE":1,"PRIVATE":2}',
        rb'{"outer":[{"PRIVATE":1,"PRIV\u0041TE":1}]}',
        b'{"PRIVATE":NaN}',
        b'{"PRIVATE":Infinity}',
        b'{"PRIVATE":-Infinity}',
        b'{"PRIVATE":1e400}',
    ],
)
def test_input_errors_always_fail(
    tmp_path: Path, script: str, strict: bool, data: bytes | None
) -> None:
    path = tmp_path / "PRIVATE.json"
    if data is not None:
        path.write_bytes(data)
    report = _run(script, path, strict=strict, expected=2)
    assert report["valid"] is False
    assert report["error_count"] == 1
    violation = report["violations"][0]
    assert violation["gate"] == "G-RECEIPT-INPUT"
    assert violation["severity"] == "error"


@pytest.mark.parametrize("script", COMMANDS)
@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("data", ["[]", '{"confidence": [], "subject_type": {}}'])
def test_schema_errors_respect_strict_mode(
    tmp_path: Path, script: str, strict: bool, data: str
) -> None:
    path = tmp_path / "receipt.json"
    path.write_text(data, encoding="utf-8")
    report = _run(script, path, strict=strict, expected=int(strict))
    assert report["valid"] is False
    assert any(item["gate"].startswith("G-SCHEMA-") for item in report["violations"])
