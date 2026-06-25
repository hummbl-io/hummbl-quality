# CLI Reference

hummbl-quality ships with an `argparse`-based CLI defined in `hummbl_quality/cli.py`. The entry point is `main()` (`cli.py`, line 344), registered as the `hummbl-quality` console script in `pyproject.toml` (line 15). The CLI can also be invoked as a module: `python -m hummbl_quality.cli`.

## Synopsis

```
hummbl-quality [--storage-dir DIR] [--json] <command> [command options]
```

The top-level parser (`cli.py`, line 346) accepts two global options that apply to all subcommands, then requires one of seven subcommands (`subparsers` with `required=True`, line 361).

## Global Options

| Flag | Default | Description | Source |
|------|---------|-------------|--------|
| `--storage-dir DIR` | `.quality` | Directory for quality data storage (used by `check` and `improve`). | `cli.py`, line 351 |
| `--json` | off | Output results as formatted JSON instead of human-readable text. | `cli.py`, line 356 |

> **Note:** The `assess` and `improve` subcommands declare their own `--json` flag with `default=argparse.SUPPRESS` (`cli.py`, lines 405 and 414). This prevents the global flag from shadowing the subcommand flag for those two commands. For all other commands, use the global `--json` before the subcommand name.

## Commands

### `check` — Run comprehensive quality check

Runs the full `FeedbackLoop.run_quality_check` pipeline (`feedback.py`, line 597): automated checks, self-assessment, quality report generation, monitoring, and improvement-action tracking.

```
hummbl-quality check <target> [--type TYPE]
```

**Arguments**

| Argument | Required | Description | Source |
|----------|----------|-------------|--------|
| `target` | yes | File or directory to check. | `cli.py`, line 365 |
| `--type TYPE` | no | Work product type. Must be a value from `WorkProductType` (`models.py`, line 39): `code_implementation`, `documentation`, `analysis_report`, `configuration`, `test_suite`, `refactoring`, `bug_fix`, `feature_implementation`. Defaults to `code_implementation`; unknown values fall back to the default with a warning. | `cli.py`, line 366 |

**Exit code** — `0` unless `summary.status == "failed"`, then `1` (`cli.py`, line 108).

**Examples**

```bash
hummbl-quality check ./src
hummbl-quality --json check ./src --type feature_implementation
hummbl-quality --storage-dir .quality-data check ./src
```

**Output** — When not `--json`, prints a summary (overall score, grade, status, pass rate, critical issues), code quality metrics (test coverage, documentation, maintainability, complexity), and up to 5 recommendations (`cli.py`, lines 92–106).

### `analyze` — Analyze code quality

Runs `CodeQualityAnalyzer` directly and prints raw `CodeQualityMetrics` without scoring.

```
hummbl-quality analyze <target> [--exclude PATTERNS]
```

**Arguments**

| Argument | Required | Description | Source |
|----------|----------|-------------|--------|
| `target` | yes | File or directory to analyze. | `cli.py`, line 371 |
| `--exclude PATTERNS` | no | Comma-separated glob patterns to exclude. `*` is converted to `.*` for regex matching (`analyzer.py`, line 216). | `cli.py`, line 372 |

**Exit code** — `1` if target does not exist (`cli.py`, line 116), else `0`.

**Examples**

```bash
hummbl-quality analyze ./src
hummbl-quality analyze src/app.py
hummbl-quality --json analyze ./src --exclude "test_*.py,*_test.py"
```

**Output** — Lines of code (total/code/comments), test coverage, documentation, maintainability index, complexity score (with max), type coverage, and any syntax/security warnings plus up to 5 issues (`cli.py`, lines 129–155).

### `benchmark` — Compare against benchmarks

Compares directory metrics against a benchmark profile using `BenchmarkManager` (`benchmarks.py`, line 74).

```
hummbl-quality benchmark <target> [--benchmark NAME]
```

**Arguments**

| Argument | Required | Description | Source |
|----------|----------|-------------|--------|
| `target` | yes | Directory to benchmark (must be a directory). | `cli.py`, line 377 |
| `--benchmark NAME` | no | Benchmark set. Choices: `kimi_baseline`, `codex_level`, `industry_standard`. Default: `kimi_baseline`. | `cli.py`, lines 378–383 |

**Exit code** — `1` if target is not a directory (`cli.py`, line 164), else `0`.

**Examples**

```bash
hummbl-quality benchmark ./src
hummbl-quality --json benchmark ./src --benchmark codex_level
hummbl-quality benchmark ./src --benchmark industry_standard
```

**Output** — Baseline name, target name, overall progress percent, metrics above baseline, metrics at target, critical gaps, strengths, and up to 5 improvement recommendations (`cli.py`, lines 180–204).

### `dashboard` — Show quality dashboard

Displays the aggregated quality dashboard from `QualityMonitor.get_dashboard` (`monitor.py`, line 384).

```
hummbl-quality dashboard [--storage-file PATH] [--detailed]
```

**Arguments**

| Argument | Required | Description | Source |
|----------|----------|-------------|--------|
| `--storage-file PATH` | no | Path to history storage file. Default: `.quality/history.json`. | `cli.py`, line 389 |
| `--detailed` | no | Show per-metric trends with direction indicators. | `cli.py`, line 393 |

**Exit code** — `0`.

**Examples**

```bash
hummbl-quality dashboard
hummbl-quality --json dashboard --storage-file .quality/history.json
hummbl-quality dashboard --detailed
```

**Output** — Health status, overall health score, active critical alerts, warnings, metrics tracked, detected regressions, and (with `--detailed`) per-metric trend directions and current averages (`cli.py`, lines 217–240).

### `assess` — Run self-assessment

Runs `SelfAssessment.run_full_assessment` (`feedback.py`, line 181) across the four dimensions with checklist items: `CODE_QUALITY`, `DOCUMENTATION`, `TESTING`, `ANALYSIS`.

```
hummbl-quality assess [--json]
```

**Arguments**

| Argument | Required | Description | Source |
|----------|----------|-------------|--------|
| `--json` | no | Output JSON (declared on the subparser with `argparse.SUPPRESS`). | `cli.py`, line 402 |

**Exit code** — `0`.

**Examples**

```bash
hummbl-quality assess
hummbl-quality assess --json
```

**Output** — Total checklist item count, then per-dimension checklists with `✓`/`○` status icons and `[AUTO]` tags for auto-checkable items, plus a final recommendation (`cli.py`, lines 253–266). Auto-checkable keywords: `syntax`, `tests pass`, `coverage`, `security`, `style`, `docstrings` (`feedback.py`, line 171).

### `improve` — Show improvement plan

Shows the current improvement plan from `FeedbackLoop.get_improvement_plan` (`feedback.py`, line 706).

```
hummbl-quality improve [--json]
```

**Arguments**

| Argument | Required | Description | Source |
|----------|----------|-------------|--------|
| `--json` | no | Output JSON (declared on the subparser with `argparse.SUPPRESS`). | `cli.py`, line 412 |

**Exit code** — `0`.

**Examples**

```bash
hummbl-quality improve
hummbl-quality improve --json
hummbl-quality --storage-dir .quality-data improve
```

**Output** — Action completion stats (`completed/total`), learning application stats (`applied/total`), and up to 5 prioritized actions with priority icon, description, impact score, and estimated effort (`cli.py`, lines 283–293).

### `score` — Score code quality

Runs the analyzer then scores metrics with `QualityScorer`, producing per-dimension and overall scores.

```
hummbl-quality score <target>
```

**Arguments**

| Argument | Required | Description | Source |
|----------|----------|-------------|--------|
| `target` | yes | Directory to score (must be a directory). | `cli.py`, line 422 |

**Exit code** — `1` if target is not a directory (`cli.py`, line 302), else `0`.

**Examples**

```bash
hummbl-quality score ./src
hummbl-quality --json score ./src
```

**Output** — Overall score, then per-dimension blocks (`CODE_QUALITY`, `DOCUMENTATION`, `TESTING`) showing score, weight, weighted contribution, confidence, and issue count (`cli.py`, lines 327–340). The `score` command assumes `has_examples=True`, `has_api_docs=True`, `has_readme=True` for the documentation rubric (`cli.py`, lines 310–315).

## Exit Code Summary

| Command | Returns `1` when |
|---------|------------------|
| `check` | `summary.status == "failed"` (`cli.py`, line 108) |
| `analyze` | target does not exist (`cli.py`, line 116) |
| `benchmark` | target is not a directory (`cli.py`, line 164) |
| `dashboard` | never (always `0`) |
| `assess` | never (always `0`) |
| `improve` | never (always `0`) |
| `score` | target is not a directory (`cli.py`, line 302) |

## JSON Output

When `--json` is active, commands call `print_json` (`cli.py`, line 38), which emits `json.dumps(data, indent=2)`. The structure mirrors the dictionaries returned by the underlying Python methods — see the [API Reference](../reference/api-reference.md) for field details.
