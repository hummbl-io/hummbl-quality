# Examples

This page provides sample invocations, representative output, and walkthroughs of how to interpret hummbl-quality reports. All examples are grounded in the actual CLI behavior defined in `hummbl_quality/cli.py` and the data structures in `models.py`.

## Sample: Analyzing a Single File

Command:

```bash
hummbl-quality analyze hummbl_quality/scoring.py
```

Human-readable output (produced by `cmd_analyze`, `cli.py` lines 129–155):

```
============================================================
CODE QUALITY ANALYSIS
============================================================

Target: hummbl_quality/scoring.py

Lines of Code:
  Total: 760
  Code: 580
  Comments: 120

Test Coverage: 0.0%
Documentation: 0.0%
Maintainability Index: 68.5
Complexity Score: 5.2 (max: 18)
Type Coverage: 92.0%
```

**Interpretation:**
- `Test Coverage` and `Documentation` show `0.0%` because the bundled `CodeQualityAnalyzer` does not run a coverage tool — those fields are populated by external integrations. `docstring_coverage_percent` (a separate field) would be populated by the AST walk.
- `Maintainability Index` of 68.5 falls in the `good` health band (≥ 70 is the monitor's warning threshold for `maintainability_index`, `monitor.py` line 225).
- `max: 18` complexity is below the `complexity_score` critical threshold of 20 (`monitor.py`, line 228) but above the `CodeQualityRubric` performance penalty trigger of 20 (`scoring.py`, line 303) — borderline.

## Sample: Scoring a Directory

Command:

```bash
hummbl-quality score ./hummbl_quality
```

Representative output (`cli.py`, lines 327–340):

```
============================================================
QUALITY SCORES
============================================================

Overall Score: 71.4/100

CODE_QUALITY:
  Score: 78.0/100 (weight: 35%)
  Weighted: 27.3
  Confidence: 90%
  Issues: 2

DOCUMENTATION:
  Score: 85.0/100 (weight: 20%)
  Weighted: 17.0
  Confidence: 80%
  Issues: 0

TESTING:
  Score: 0.0/100 (weight: 20%)
  Weighted: 0.0
  Confidence: 85%
  Issues: 1
```

**Interpretation:**
- The overall score is the weighted average of the three supplied dimensions: `(27.3 + 17.0 + 0.0) / (0.35 + 0.20 + 0.20) = 71.4` (`scoring.py`, line 751).
- `TESTING` is 0 because `test_coverage_percent` defaults to 0.0 when no coverage data is supplied. This drags the overall score down despite strong code and documentation scores.
- `Confidence: 90%` for code quality reflects `total_lines > 0` (`scoring.py`, line 677). Documentation confidence is fixed at 0.8; testing at 0.85.

## Sample: Full Quality Check (JSON)

Command:

```bash
hummbl-quality --json check ./hummbl_quality
```

The output is the dict returned by `FeedbackLoop.run_quality_check` (`feedback.py`, line 597). Abbreviated structure:

```json
{
  "target": "hummbl_quality",
  "timestamp": "2025-06-25T14:33:00.000000+00:00",
  "automated_checks": {
    "directory": "hummbl_quality",
    "files_checked": 8,
    "summary": {
      "total_passed": 22,
      "total_failed": 0,
      "total_warnings": 6,
      "pass_rate": 78.6
    },
    "status": "passed"
  },
  "self_assessment": {
    "total_checklist_items": 21,
    "dimensions": {
      "code_quality": { "total_items": 7, "items": [ "...", "..."] },
      "documentation": { "total_items": 5, "items": [ "..." ] },
      "testing": { "total_items": 5, "items": [ "..." ] },
      "analysis": { "total_items": 4, "items": [ "..." ] }
    },
    "recommendation": "Review pending items before submission"
  },
  "quality_report": {
    "report_id": "qr-a1b2c3d4e5f6",
    "work_product_type": "code_implementation",
    "overall_score": 71.4,
    "grade": "C",
    "critical_issue_count": 0,
    "code_metrics": { "test_coverage_percent": 0.0, "..." : "..." },
    "dimension_scores": [ "..." ],
    "recommendations": [ "Increase test coverage: ..." ]
  },
  "improvement_actions": [ "..." ],
  "summary": {
    "status": "passed",
    "pass_rate": 78.6,
    "overall_score": 71.4,
    "grade": "C",
    "critical_issues": 0
  }
}
```

**Interpretation:**
- `automated_checks.status` is `passed` when `total_failed == 0` (`feedback.py`, line 391). Warnings do not fail the gate.
- `summary.grade` comes from `OutputQualityMetrics.grade` (`models.py`, line 402) — 71.4 maps to `C`.
- `improvement_actions` lists pending `ImprovementAction` items generated from critical/high issues (`feedback.py`, line 407).

## Sample: Benchmark Comparison

Command:

```bash
hummbl-quality benchmark ./hummbl_quality --benchmark codex_level
```

Representative output (`cli.py`, lines 180–204):

```
============================================================
BENCHMARK COMPARISON
============================================================

Baseline: codex_level
Target: codex_level

Overall Progress: 42.3%

Metrics Above Baseline: 3
Metrics at Target: 1

⚠ Critical Gaps:
  • test_coverage_percent
  • documentation_coverage_percent
  • type_coverage_percent

✓ Strengths:
  • maintainability_index

Recommendations:
  • Increase test coverage: Add unit tests for untested code paths
  • Improve documentation: Add docstrings to all public APIs
  • Add type annotations: Increase type coverage for better code clarity
```

**Interpretation:**
- `Baseline` is the selected benchmark (`codex_level`); `Target` is always `codex_level` because `BenchmarkManager` sets `self.target = self.BENCHMARKS["codex_level"]` (`benchmarks.py`, line 182).
- A metric is a **critical gap** when `vs_target_gap > 30` or `target_progress_percent < 50` (`benchmarks.py`, line 406).
- A metric is a **strength** when `target_progress_percent >= 90` (`benchmarks.py`, line 413).
- Recommendations are generated by `get_improvement_recommendations` (`benchmarks.py`, line 440), which maps gap names to canned advice strings.

## Sample: Dashboard After Multiple Runs

After running `check` several times with `--storage-dir .quality`, view the accumulated dashboard:

```bash
hummbl-quality dashboard --storage-file .quality/history.json --detailed
```

Representative output (`cli.py`, lines 217–240):

```
============================================================
QUALITY DASHBOARD
============================================================

Health Status: GOOD
Overall Score: 74.2/100

🟡 Warnings: 3

Metrics Tracked: 10

Trends:
  ↑ test_coverage_percent: 65.0
  ↓ complexity_score: 8.4
  ↑ maintainability_index: 72.1
```

**Interpretation:**
- `Health Status` is `good` because the overall health score (74.2) is ≥ 70 (`monitor.py`, line 434).
- `↑` indicates `trend_direction == "improving"` (change > +5%); `↓` indicates `declining` (< -5%); otherwise `stable` (`monitor.py`, lines 158–163).
- `Metrics Tracked` is `len(self.trends)` — the monitor tracks 10 metrics from each report (`monitor.py`, lines 271–303).

## Sample: Self-Assessment

Command:

```bash
hummbl-quality assess
```

Output (`cli.py`, lines 253–266):

```
============================================================
SELF ASSESSMENT
============================================================

Total Checklist Items: 21

CODE_QUALITY:
  ○ Code compiles/runs without syntax errors [AUTO]
  ○ All tests pass [AUTO]
  ○ Test coverage meets minimum threshold (80%) [AUTO]
  ○ No security vulnerabilities [AUTO]
  ○ Code follows style guidelines [AUTO]
  ○ Complex functions are documented
  ○ Edge cases are handled

DOCUMENTATION:
  ○ All public APIs have docstrings [AUTO]
  ○ README is updated
  ...

Review pending items before submission
```

**Interpretation:**
- All items show `○` (pending review) because `run_checklist` marks every item `pending_review` (`feedback.py`, line 161) — the self-assessment is a prompt for manual verification, not an automated verdict.
- `[AUTO]` tags mark items whose keywords match `syntax`, `tests pass`, `coverage`, `security`, `style`, or `docstrings` (`feedback.py`, line 171), indicating they could be auto-checked by the `AutomatedQualityChecker`.

## Sample Configuration: Custom Alert Thresholds

hummbl-quality does not read a config file; configuration is done in Python via the API. This example tightens the test-coverage warning threshold from 70 to 80:

```python
from hummbl_quality import QualityMonitor
from hummbl_quality.monitor import AlertThreshold

monitor = QualityMonitor(storage_path=".quality/history.json")
monitor.add_custom_threshold(
    AlertThreshold("test_coverage_percent", 80, 60, "lt")
)
# Now coverage between 60 and 80 triggers HIGH; below 60 triggers CRITICAL.
```

`add_custom_threshold` (`monitor.py`, line 541) removes any existing threshold for the same metric before appending the new one, so there is no duplicate.

## Sample Configuration: Custom Benchmark

```python
from hummbl_quality.benchmarks import BenchmarkManager, QualityBenchmarks

custom = QualityBenchmarks(
    name="team_baseline",
    test_coverage_min=75.0,
    test_coverage_target=90.0,
    documentation_coverage_min=65.0,
    documentation_coverage_target=85.0,
)
BenchmarkManager.BENCHMARKS["team_baseline"] = custom
manager = BenchmarkManager("team_baseline")
```

Because `BenchmarkManager.BENCHMARKS` is a class-level dict (`benchmarks.py`, line 78), adding an entry makes it selectable via the constructor. Note that the CLI `benchmark --benchmark` choices are hardcoded to `kimi_baseline`, `codex_level`, `industry_standard` (`cli.py`, line 381), so custom benchmarks are API-only.
