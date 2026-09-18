# hummbl-quality Documentation

**hummbl-quality** is a code quality metrics and analysis framework built to measure, score, and monitor the quality of AI-generated code. It provides rubric-based scoring across multiple quality dimensions, real-time trend monitoring with alerting, benchmark comparisons against baseline/target profiles, and a continuous feedback loop that generates actionable improvement plans.

The package is implemented in 8 Python modules (4,087 lines) and exposes both a Python API and an `argparse`-based CLI (`hummbl-quality`). It requires Python 3.11 or newer (see `pyproject.toml`, line 10) and is distributed under the Apache-2.0 license.

## Documentation Sections

| Section | Description |
|---------|-------------|
| [Getting Started](../getting-started/index.md) | Installation, your first analysis run, interpreting scores, and CI/CD integration basics. |
| [Architecture](../architecture/index.md) | Framework design, the eight quality dimensions, scoring rubrics, and a module interaction diagram. |
| [CLI Reference](../cli/index.md) | Full reference for every CLI command, subcommand, flag, and option with example invocations. |
| [API Reference](../reference/api-reference.md) | Complete Python API docs for `QualityScorer`, `CodeQualityAnalyzer`, `QualityMonitor`, and supporting classes. |
| [Metrics Reference](../reference/metrics.md) | Every quality dimension measured, score calculation formulas, rubric criteria, and threshold tables. |
| [CI Evidence Tier Vocabulary](../reference/ci-evidence-tier.md) | Shared `ci_evidence_tier` schema and mapping for issue and gate confidence. |
| [Developer Device Install Receipt](../reference/developer-device-install-receipt.md) | Admission requirements and sample schema for local device install review before enabling broader tooling. |
| [Examples](../examples/index.md) | Sample quality reports, configuration patterns, and walkthroughs of output interpretation. |
| [Troubleshooting](../troubleshooting/index.md) | Common issues — false positives, threshold tuning, large codebase performance, missing analyzers, and import errors — with causes and fixes. |

## Key Concepts

- **Quality Dimensions** — Eight dimensions defined in `models.py` (`QualityDimension`, line 16): `CODE_QUALITY`, `PROCESS_QUALITY`, `OUTPUT_QUALITY`, `DOCUMENTATION`, `TESTING`, `ANALYSIS`, `SECURITY`, and `PERFORMANCE`.
- **Rubric Scoring** — Three rubrics in `scoring.py` (`CodeQualityRubric`, `DocumentationRubric`, `AnalysisDepthRubric`) compute weighted 0–100 scores from raw metrics and emit `QualityIssue` objects.
- **Static Analysis** — `CodeQualityAnalyzer` (`analyzer.py`, line 101) walks the Python AST to compute cyclomatic complexity, type coverage, docstring coverage, error-handling score, and a maintainability index.
- **Monitoring & Alerts** — `QualityMonitor` (`monitor.py`, line 218) tracks per-metric trends, detects regressions, and fires `QualityAlert` objects when thresholds are breached.
- **Benchmarks** — `BenchmarkManager` (`benchmarks.py`, line 74) compares metrics against three predefined profiles: `kimi_baseline`, `codex_level`, and `industry_standard`.
- **Feedback Loop** — `FeedbackLoop` (`feedback.py`, line 579) orchestrates automated checks, self-assessment, report generation, monitoring, and improvement tracking into a single pipeline.

## Quick Start

```bash
pip install hummbl-quality
python -m hummbl_quality.cli check --path ./src
```

See [Getting Started](../getting-started/index.md) for a guided walkthrough.
