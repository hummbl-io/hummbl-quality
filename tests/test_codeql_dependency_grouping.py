from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CODEQL_WORKFLOW = ROOT / ".github" / "workflows" / "codeql.yml"
DEPENDABOT_CONFIG = ROOT / ".github" / "dependabot.yml"


def test_codeql_steps_use_one_pinned_release() -> None:
    workflow = CODEQL_WORKFLOW.read_text(encoding="utf-8")
    refs = re.findall(
        r"github/codeql-action/(init|autobuild|analyze)@([0-9a-f]{40})",
        workflow,
    )

    assert {operation for operation, _ in refs} == {"init", "autobuild", "analyze"}
    assert len({sha for _, sha in refs}) == 1


def test_dependabot_groups_codeql_actions_atomically() -> None:
    config = DEPENDABOT_CONFIG.read_text(encoding="utf-8")

    assert re.search(r"(?m)^\s{6}codeql-actions:\s*$", config)
    assert re.search(
        r'(?m)^\s{10}-\s+["\']github/codeql-action/\*["\']\s*$',
        config,
    )
