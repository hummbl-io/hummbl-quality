# Troubleshooting

Common issues encountered when using hummbl-quality, their root causes, and fixes. Each entry references the specific source code that produces the behavior.

## Test Coverage and Documentation Always Report 0%

**Symptom:** `analyze` and `score` report `Test Coverage: 0.0%` and `Documentation: 0.0%` even for well-tested, well-documented code.

**Cause:** The bundled `CodeQualityAnalyzer` (`analyzer.py`, line 101) does not invoke a coverage tool. `test_coverage_percent` defaults to `0.0` on `CodeQualityMetrics` (`models.py`, line 115) and is never set by `analyze_file` or `_analyze_ast`. Likewise `documentation_coverage_percent` (line 120) is not populated by the analyzer — only `docstring_coverage_percent` (line 121) is computed from the AST at `analyzer.py`, line 291. The `CodeQualityRubric` uses `documentation_coverage_percent` for its documentation subscore (`scoring.py`, line 288), not `docstring_coverage_percent`.

**Fix:** Populate `test_coverage_percent` and `documentation_coverage_percent` yourself before scoring:

```python
from hummbl_quality import CodeQualityAnalyzer, QualityScorer

analyzer = CodeQualityAnalyzer()
metrics = analyzer.analyze_directory("src")
metrics.test_coverage_percent = 82.0  # from coverage.py / pytest-cov
metrics.documentation_coverage_percent = metrics.docstring_coverage_percent
scorer = QualityScorer()
print(scorer.calculate_code_score(metrics).score)
```

## Overall Score Seems Too Low

**Symptom:** `score` reports an overall score lower than expected given decent code and documentation scores.

**Cause:** The `score` command (`cli.py`, line 297) combines three dimensions: code (weight 0.35), documentation (0.20), and testing (0.20). When `test_coverage_percent` is 0 (see above), the testing subscore is 0, dragging down the weighted average. The overall formula is `sum(weighted_score) / sum(weight)` (`scoring.py`, line 751), so a zero in any dimension with non-zero weight has a large effect.

**Fix:** Either supply real coverage data (see previous fix) or compute a custom overall score using only the dimensions you have data for:

```python
overall = scorer.calculate_overall_score([code_score, doc_score])  # omit test_score
```

## High Complexity Flagged Despite Readable Code

**Symptom:** `CodeQualityRubric` raises a MEDIUM readability issue for "High average complexity" even though the code feels readable.

**Cause:** `CodeQualityRubric.score` penalizes readability when `complexity_score > 10`, subtracting `(complexity_score - 10) * 4` up to a cap of 40 (`scoring.py`, lines 243–253). The `ComplexityVisitor` (`analyzer.py`, line 30) counts every `If`, `While`, `For`, `ExceptHandler`, `With`, `Assert`, `Comprehension`, and `BoolOp` branch, so data-heavy code with many comprehensions or boolean expressions can score high even when each function is simple.

**Fix:** Review the per-function complexity stored in `ComplexityVisitor.complexity` (not exposed via metrics — only the average and max are stored). Refactor the few highest-complexity functions, or accept the warning if the complexity is genuinely justified. You cannot tune the threshold without subclassing `CodeQualityRubric`.

## `check` Exits With Code 1 Unexpectedly

**Symptom:** `hummbl-quality check ./src` returns exit code 1 even though the code looks fine.

**Cause:** `cmd_check` returns `1` when `results["summary"]["status"] == "failed"` (`cli.py`, line 108). The summary status comes from `AutomatedQualityChecker.check_directory`, which sets `status` to `"failed"` when `total_failed > 0` (`feedback.py`, line 391). The only check that increments `failed` (rather than `warning`) is the syntax check (`feedback.py`, lines 224–241) — a single `SyntaxError` in any scanned file fails the whole run.

**Fix:** Run `hummbl-quality analyze ./src` to locate the syntax error (it is printed with file path and line number, `analyzer.py`, line 162). Fix the syntax error and re-run. Note that `check_directory` skips files whose name contains `test` or whose path includes `__pycache__` or dot-directories (`feedback.py`, lines 367–369), so those will not cause failures.

## `benchmark` Requires a Directory

**Symptom:** `hummbl-quality benchmark src/app.py` fails with `Error: Target must be a directory`.

**Cause:** `cmd_benchmark` explicitly checks `target.is_dir()` and errors otherwise (`cli.py`, lines 163–165). It then calls `analyzer.analyze_directory` which uses `rglob("*.py")`.

**Fix:** Point `benchmark` at a directory containing Python files, not an individual file.

## `score` Requires a Directory

**Symptom:** `hummbl-quality score src/app.py` fails with `Error: Target must be a directory`.

**Cause:** `cmd_score` checks `target.is_dir()` and errors otherwise (`cli.py`, lines 301–303), then calls `analyzer.analyze_directory`.

**Fix:** Use `hummbl-quality analyze src/app.py` for single-file analysis, or score the parent directory.

## Import Errors on `python -m hummbl_quality.cli`

**Symptom:** `ImportError: No module named 'quality'` or `No module named 'hummbl_governance'`.

**Cause:** Every module uses a dual-import pattern (`__init__.py`, lines 7–43; `scoring.py`, lines 13–30; etc.) that first tries `from hummbl_governance.quality.* import ...` and falls back to `from quality.* import ...` on `ImportError`. The fallback expects the package to be importable as `quality`, which only works if the `hummbl_quality` directory is on `sys.path` under the name `quality`. The CLI mitigates this by inserting the parent directory into `sys.path` (`cli.py`, line 16), but this does not rename the package.

**Fix:** Install the package with `pip install -e .` so that `hummbl_quality` is importable as a top-level package, then run `hummbl-quality <command>` (the console script) or `python -m hummbl_quality.cli <command>`. If you see `hummbl_governance` errors specifically, they are harmless — the `try/except ImportError` block falls through to the working import.

## Large Codebase Performance

**Symptom:** `analyze` or `check` is slow on a large repository.

**Cause:** `analyze_directory` (`analyzer.py`, line 192) calls `rglob("*.py")` and parses every file with `ast.parse`, then walks the full AST twice — once in `_analyze_ast` (line 227) via `ast.walk`, and once via `ComplexityVisitor.visit` (line 269). `check_directory` (`feedback.py`, line 357) additionally runs `check_file` on each file, which parses each file again with `ast.parse` (`feedback.py`, line 226) before calling `analyze_file` (which parses it a third time). There is no parallelism or caching.

**Fix:** Use `--exclude` to skip test files, generated code, and vendored dependencies:

```bash
hummbl-quality analyze ./src --exclude "test_*.py,*_test.py,*_generated.py,vendor/*"
```

For `check`, the `AutomatedQualityChecker` already skips dot-directories, `test`-named files, and `__pycache__` (`feedback.py`, lines 367–369), but you cannot pass excludes to `check` via the CLI. For very large repos, prefer `analyze` with excludes for routine checks and reserve `check` for CI gates on smaller scopes.

## Missing Analyzers (Security, Duplication, Imports)

**Symptom:** `security_issues_count`, `code_duplication_percent`, `circular_dependencies`, and `unused_imports` are always 0.

**Cause:** The bundled `CodeQualityAnalyzer` does not implement security scanning, duplication detection, or import-graph analysis. These fields default to 0 on `CodeQualityMetrics` (`models.py`, lines 145, 154, 162, 163) and are never set in `analyzer.py`. The `CodeQualityRubric` still references them — e.g. critical security issues would penalize correctness (`scoring.py`, lines 226–238) — but with 0 values no penalty is applied.

**Fix:** Populate these fields from external tools before scoring:

```python
metrics.security_issues_count = bandit_count
metrics.security_issues_by_severity = {
    "critical": 1,
    "high": 2,
    "medium": 0,
    "low": 0,
    "info": 0,
}
metrics.code_duplication_percent = pylint_duplication_percent
metrics.unused_imports = ruff_unused_count
```

## `assess` Shows All Items as Pending

**Symptom:** Every checklist item in `assess` output shows `○` (pending review), never `✓` (completed).

**Cause:** `SelfAssessment.run_checklist` (`feedback.py`, line 142) unconditionally sets every item's status to `"pending_review"` (line 161). The class is designed as a manual self-assessment prompt, not an automated checker. The `[AUTO]` tag only indicates that an item *could* be auto-checked (based on keyword matching, `feedback.py`, line 171), not that it has been.

**Fix:** Treat `assess` as a pre-submission checklist for humans. For automated pass/fail verdicts, use `check` or `score` instead, which run the `AutomatedQualityChecker` and `QualityScorer`.

## Dashboard Shows Health Status `poor` With No Alerts

**Symptom:** `dashboard` reports `Health Status: POOR` and a low `Overall Score` even though no alerts are active.

**Cause:** The overall health score is the average of the *latest* point value across all tracked trends (`monitor.py`, lines 409–414), not a weighted quality score. If the monitor tracks metrics like `syntax_error_count` (typically 0) alongside percentage metrics, the average is skewed by which metrics happen to have been recorded. Health status is `poor` when this average is < 50 (`monitor.py`, line 438).

**Fix:** Inspect the `trends` section of the dashboard (use `--detailed`) to see which metrics are dragging the average down. The health score is a coarse aggregate; rely on per-metric trends and the `overall_score` from `check`/`score` for actionable signal.

## `--json` Not Working for `assess` or `improve`

**Symptom:** Placing `--json` before the subcommand (`hummbl-quality --json assess`) does not produce JSON output for `assess` or `improve`.

**Cause:** The `assess` and `improve` subparsers declare their own `--json` flag with `default=argparse.SUPPRESS` (`cli.py`, lines 405 and 414), which overrides the global flag. For these two commands, `--json` must come *after* the subcommand name.

**Fix:**

```bash
hummbl-quality assess --json
hummbl-quality improve --json
```

For all other commands, the global `--json` goes before the subcommand: `hummbl-quality --json check ./src`.
