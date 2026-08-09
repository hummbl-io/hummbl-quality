# Getting Started

This guide walks you through installing hummbl-quality, running your first analysis, interpreting the scores, and wiring the tool into a CI/CD pipeline. All commands reference the CLI defined in `hummbl_quality/cli.py`.

## Installation

hummbl-quality requires Python 3.11 or newer (declared in `pyproject.toml`, line 10). Install from PyPI:

```bash
pip install hummbl-quality
```

The package registers a console script entry point (`pyproject.toml`, line 15):

```
hummbl-quality = "hummbl_quality.cli:main"
```

After installation both of these invocations work identically:

```bash
hummbl-quality check ./src
python -m hummbl_quality.cli check ./src
```

Verify the install:

```bash
hummbl-quality --help
```

You should see the top-level parser from `cli.py` (line 344) listing the seven subcommands: `check`, `analyze`, `benchmark`, `dashboard`, `assess`, `improve`, and `score`.

## Your First Analysis Run

The fastest way to inspect a codebase is the `analyze` command (`cli.py`, line 111). It runs `CodeQualityAnalyzer` directly and prints raw metrics without scoring:

```bash
hummbl-quality analyze ./src
```

Sample human-readable output (produced by `cmd_analyze`, `cli.py` lines 129–155):

```
============================================================
CODE QUALITY ANALYSIS
============================================================

Target: src

Lines of Code:
  Total: 1240
  Code: 980
  Comments: 130

Test Coverage: 0.0%
Documentation: 0.0%
Maintainability Index: 72.4
Complexity Score: 4.2 (max: 11)
Type Coverage: 0.0%
```

To get machine-readable output for piping into other tools, add the global `--json` flag (`cli.py`, line 356):

```bash
hummbl-quality --json analyze ./src
```

### Excluding Files

`analyze` accepts a comma-separated `--exclude` list of glob patterns (`cli.py`, line 372). Patterns are converted to regex via `pattern.replace("*", ".*")` in `analyzer.py` (line 216):

```bash
hummbl-quality analyze ./src --exclude "test_*.py,*_test.py"
```

## Interpreting Scores

The `score` command (`cli.py`, line 297) goes a step further than `analyze`: it runs the analyzer, then feeds the resulting `CodeQualityMetrics` through `QualityScorer` to produce weighted dimension scores and an overall 0–100 score.

```bash
hummbl-quality score ./src
```

Output (`cli.py`, lines 327–340):

```
============================================================
QUALITY SCORES
============================================================

Overall Score: 68.3/100

CODE_QUALITY:
  Score: 72.0/100 (weight: 35%)
  Weighted: 25.2
  Confidence: 90%
  Issues: 3

DOCUMENTATION:
  Score: 58.0/100 (weight: 20%)
  Weighted: 11.6
  Confidence: 80%
  Issues: 1

TESTING:
  Score: 0.0/100 (weight: 20%)
  Weighted: 0.0
  Confidence: 85%
  Issues: 1
```

### What the Numbers Mean

| Field | Range | Source |
|-------|-------|--------|
| `Score` | 0–100 | Computed by the rubric in `scoring.py` (e.g. `CodeQualityRubric.score`, line 196). |
| `weight` | 0–1 | Fixed per dimension in `QualityScorer` — code 0.35, documentation 0.20, testing 0.20, analysis 0.25 (`scoring.py` lines 676, 695, 746, 719). |
| `weighted_score` | 0–100 | `score * weight` (`models.py`, line 525). |
| `confidence` | 0–1 | Heuristic per dimension; e.g. code confidence is 0.9 when `total_lines > 0` else 0.5 (`scoring.py`, line 677). |
| `Issues` | count | Number of `QualityIssue` objects emitted by the rubric. |

The overall score is the weighted average of dimension scores (`scoring.py`, line 751):

```python
overall = sum(s.weighted_score for s in dimension_scores) / sum(
    s.weight for s in dimension_scores
)
```

Letter grades are derived in `OutputQualityMetrics.grade` (`models.py`, line 402): A ≥ 90, B ≥ 80, C ≥ 70, D ≥ 60, F otherwise.

### The Comprehensive `check` Command

For a full pipeline run — automated checks, self-assessment, quality report, monitoring, and improvement actions — use `check` (`cli.py`, line 70). It delegates to `FeedbackLoop.run_quality_check` (`feedback.py`, line 597):

```bash
hummbl-quality check ./src
```

The summary includes `status` (passed/failed), `pass_rate`, `overall_score`, `grade`, and `critical_issues` (`cli.py`, lines 49–66, `feedback.py`, lines 690–704). The command exits with code 1 when `status == "failed"` (`cli.py`, line 108), making it suitable for gating.

You can tag the work product type (`cli.py`, line 366) using any value from the `WorkProductType` enum (`models.py`, line 39):

```bash
hummbl-quality check ./src --type feature_implementation
```

## CI/CD Integration Basics

### Exit Codes

Every CLI command returns an `int` exit code from its `cmd_*` handler. `check` returns `1` on failure (`cli.py`, line 108); `analyze`, `benchmark`, and `score` return `1` when the target is missing or not a directory. Use this to gate merges:

```yaml
# GitHub Actions example
- name: Quality gate
  run: |
    hummbl-quality check ./src --storage-dir .quality
```

### JSON Output for Automation

Pass `--json` to any command to get structured output (`cli.py`, line 38). Parse it in your pipeline to extract scores and fail on thresholds:

```bash
hummbl-quality --json score ./src > score.json
overall=$(jq -r '.overall_score' score.json)
if (( $(echo "$overall < 70" | bc -l) )); then exit 1; fi
```

### Persistent Storage

`check` and `improve` accept `--storage-dir` (default `.quality`, `cli.py` line 352). `FeedbackLoop` writes two files there (`feedback.py`, lines 592–593): `improvements.json` (tracked actions and learnings) and `history.json` (monitor trends and alerts). Cache this directory between CI runs to track trends over time:

```yaml
- uses: actions/cache@v3
  with:
    path: .quality
    key: quality-${{ github.sha }}
```

### Dashboards Across Runs

After accumulating history, view the aggregated dashboard (`cli.py`, line 209):

```bash
hummbl-quality dashboard --storage-file .quality/history.json --detailed
```

The dashboard reports `health_status` (excellent/good/fair/poor, `monitor.py` line 430), active critical alerts, warnings, regressions, and per-metric trends.

## Next Steps

- [CLI Reference](../cli/index.md) — every flag and subcommand.
- [Metrics Reference](../reference/metrics.md) — how each score is calculated.
- [Examples](../examples/index.md) — sample reports and configurations.
