# Architecture

hummbl-quality is organized as a layered quality measurement framework. Raw Python source is parsed into metrics, metrics are scored against rubrics, scores are monitored over time, and the whole pipeline is orchestrated by a feedback loop that drives continuous improvement. This page documents the design, the eight quality dimensions, the scoring rubrics, and how the modules interact.

## Module Map

The package lives in `hummbl_quality/` and contains eight modules:

| Module | Lines | Responsibility |
|--------|-------|----------------|
| `__init__.py` | 65 | Public API exports (`__all__`) and dual-path imports for `hummbl_governance.quality.*` or `quality.*`. |
| `models.py` | 644 | Typed dataclasses for all metrics, scores, issues, reports, and benchmark comparisons; enums for dimensions, severity, and work-product types. |
| `scoring.py` | 760 | Abstract `QualityRubric` base, three concrete rubrics, and the `QualityScorer` facade that produces weighted `QualityScore` objects. |
| `analyzer.py` | 415 | `CodeQualityAnalyzer` and `ComplexityVisitor` — AST-based static analysis that populates `CodeQualityMetrics`. |
| `monitor.py` | 545 | `QualityMonitor`, `QualityTrend`, `AlertThreshold`, and `QualityAlert` — trend tracking, regression detection, and alerting. |
| `benchmarks.py` | 489 | `QualityBenchmarks` dataclass and `BenchmarkManager` with three predefined benchmark sets and gap analysis. |
| `feedback.py` | 739 | `FeedbackLoop`, `AutomatedQualityChecker`, `SelfAssessment`, and `ImprovementTracker` — the orchestration layer. |
| `cli.py` | 430 | `argparse` CLI with seven subcommands wrapping the above modules. |

## Module Interaction Diagram

```mermaid
flowchart TD
    CLI["cli.py<br/>argparse CLI"]
    FL["feedback.py<br/>FeedbackLoop"]
    AQC["feedback.py<br/>AutomatedQualityChecker"]
    SA["feedback.py<br/>SelfAssessment"]
    IT["feedback.py<br/>ImprovementTracker"]
    AN["analyzer.py<br/>CodeQualityAnalyzer"]
    SC["scoring.py<br/>QualityScorer + Rubrics"]
    BM["benchmarks.py<br/>BenchmarkManager"]
    MON["monitor.py<br/>QualityMonitor"]
    M["models.py<br/>Dataclasses & Enums"]

    CLI --> FL
    CLI --> AN
    CLI --> SC
    CLI --> BM
    CLI --> MON
    CLI --> SA

    FL --> AQC
    FL --> SA
    FL --> IT
    FL --> MON
    FL --> SC
    FL --> BM

    AQC --> AN
    AN -->|"produces CodeQualityMetrics"| M
    SC -->|"reads CodeQualityMetrics"| M
    SC -->|"produces QualityScore"| M
    BM -->|"produces BenchmarkComparison"| M
    MON -->|"records QualityReport"| M
    MON --> SC
    IT -->|"reads QualityReport"| M

    style M fill:#e1f5ff,stroke:#0288d1
```

ASCII equivalent for environments without mermaid rendering:

```
              ┌──────────────────────────┐
              │          cli.py          │
              │  (argparse, 7 commands)  │
              └─────────────┬────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        ▼                   ▼                   ▼
   FeedbackLoop      CodeQualityAnalyzer    QualityScorer
        │                   │                   │
        ├──► AutomatedQualityChecker ──► models.py (CodeQualityMetrics)
        ├──► SelfAssessment
        ├──► ImprovementTracker ──────► models.py (QualityReport)
        ├──► QualityMonitor ─────────► models.py (QualityScore)
        └──► BenchmarkManager ───────► models.py (BenchmarkComparison)
```

## Data Flow

1. **Parse** — `CodeQualityAnalyzer.analyze_file` / `analyze_directory` (`analyzer.py`, lines 108, 192) read Python source, parse it with `ast.parse`, and walk the tree to populate a `CodeQualityMetrics` dataclass (`models.py`, line 90).
2. **Score** — `QualityScorer.calculate_*` methods (`scoring.py`, lines 667–749) feed metrics into rubrics, which return a 0–100 score plus a list of `QualityIssue` objects, wrapped in a `QualityScore` (`models.py`, line 513).
3. **Aggregate** — `QualityScorer.calculate_overall_score` (`scoring.py`, line 751) computes the weighted average of all dimension scores.
4. **Report** — `FeedbackLoop._generate_report` (`feedback.py`, line 640) assembles a `QualityReport` (`models.py`, line 548) bundling metrics, scores, benchmarks, and recommendations.
5. **Monitor** — `QualityMonitor.record_report` (`monitor.py`, line 247) updates per-metric `QualityTrend` objects, checks `AlertThreshold` values, and persists history to disk.
6. **Improve** — `ImprovementTracker.generate_actions` (`feedback.py`, line 407) converts critical/high issues and rubric gaps into prioritized `ImprovementAction` items.

## Quality Dimensions

Eight dimensions are defined in `QualityDimension` (`models.py`, line 16):

| Dimension | Enum value | Measured by | Scored by |
|-----------|------------|-------------|-----------|
| Code Quality | `code_quality` | `CodeQualityAnalyzer` | `CodeQualityRubric` (weight 0.35) |
| Process Quality | `process_quality` | External input (`ProcessQualityMetrics`) | Not directly scored; tracked by monitor |
| Output Quality | `output_quality` | Aggregated from dimension scores | `OutputQualityMetrics.grade` |
| Documentation | `documentation` | `docstring_coverage_percent` in analyzer | `DocumentationRubric` (weight 0.20) |
| Testing | `testing` | `test_coverage_percent` in analyzer | `QualityScorer.calculate_testing_score` (weight 0.20) |
| Analysis | `analysis` | External indicators (research sources, alternatives) | `AnalysisDepthRubric` (weight 0.25) |
| Security | `security` | `security_issues_count` in metrics | Folded into `CodeQualityRubric` correctness subscore |
| Performance | `performance` | `max_complexity` in metrics | Folded into `CodeQualityRubric` performance subscore |

## Scoring Rubric Design

All rubrics extend the abstract `QualityRubric` base class (`scoring.py`, line 51), which requires a `dimension` property, a `criteria` list of `RubricCriterion` objects, and a `score()` method returning `tuple[float, list[QualityIssue]]`.

Each `RubricCriterion` (`scoring.py`, line 33) carries:

- `name` — short identifier (e.g. `correctness`).
- `description` — human-readable explanation.
- `weight` — 0–1 multiplier; weights within a rubric sum to 1.0.
- `score_thresholds` — mapping of integer score → description, used by `score_description()` to label a result.

### CodeQualityRubric (scoring.py, line 91)

Six criteria with weights summing to 1.00:

| Criterion | Weight | Penalty trigger (from `score()`, line 196) |
|-----------|--------|---------------------------------------------|
| correctness | 0.25 | `syntax_error_count > 0` → −25 each (cap 50); critical security issues → −20 each (cap 40) |
| readability | 0.20 | `complexity_score > 10` → −4 per point over 10 (cap 40); `function_length_avg > 30` → −1 per line over 30 (cap 30) |
| maintainability | 0.20 | Starts from `maintainability_index`; `code_duplication_percent > 5` → −2 per percent (cap 30) |
| testing | 0.15 | Equals `test_coverage_percent`; issue raised when < 80% |
| documentation | 0.10 | Equals `documentation_coverage_percent`; issue raised when < 60% |
| performance | 0.10 | `max_complexity > 20` → −2 per point over 20 (cap 40) |

### DocumentationRubric (scoring.py, line 315)

Five criteria: completeness (0.30), clarity (0.25), accuracy (0.20), organization (0.15), examples (0.10). Inputs are `doc_coverage`, `has_examples`, `has_api_docs`, and `has_readme` booleans (`scoring.py`, line 407).

### AnalysisDepthRubric (scoring.py, line 483)

Five criteria: thoroughness (0.30), insight_quality (0.25), evidence_usage (0.20), consideration_of_alternatives (0.15), recommendation_quality (0.10). Inputs are counts of research sources, alternatives, recommendations, and booleans for tradeoff/risk analysis (`scoring.py`, line 575).

## Severity Levels

`SeverityLevel` (`models.py`, line 29) defines five levels used by `QualityIssue`, `QualityAlert`, and `ImprovementAction`:

`CRITICAL` → `HIGH` → `MEDIUM` → `LOW` → `INFO`

The monitor's `AlertThreshold.check` (`monitor.py`, line 44) maps threshold breaches to `CRITICAL` or `HIGH` severities.

## Storage and Persistence

Three components persist JSON to a storage directory (default `.quality`):

- `QualityMonitor._save_history` (`monitor.py`, line 478) writes `history.json` with trend points and alerts.
- `ImprovementTracker._save_data` (`feedback.py`, line 524) writes `improvements.json` with actions and learnings.
- Both load on construction when the file exists (`monitor.py` line 499, `feedback.py` line 539) and fail silently on errors.

This design lets CI runs accumulate history across commits, enabling trend analysis and regression detection via `QualityTrend.detect_regression` (`monitor.py`, line 174).

## Extending the Framework

- **Add a rubric** — Subclass `QualityRubric`, implement `dimension`, `criteria`, and `score()`, then add a `calculate_*` method to `QualityScorer`.
- **Add a metric** — Extend the relevant dataclass in `models.py`, populate it in `CodeQualityAnalyzer._analyze_ast`, and reference it in a rubric.
- **Add a benchmark** — Add a new `QualityBenchmarks` instance to `BenchmarkManager.BENCHMARKS` (`benchmarks.py`, line 78).
- **Add an alert** — Construct an `AlertThreshold` and pass it to `QualityMonitor(thresholds=...)` or call `add_custom_threshold` (`monitor.py`, line 541).
