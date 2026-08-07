# API Reference

Complete Python API documentation for the public classes exported by hummbl-quality. All classes below are re-exported from `hummbl_quality/__init__.py` (lines 7–43) and can be imported directly:

```python
from hummbl_quality import (
    CodeQualityAnalyzer,
    QualityScorer,
    QualityMonitor,
    CodeQualityMetrics,
    QualityReport,
    QualityScore,
    QualityIssue,
    QualityDimension,
    SeverityLevel,
)
```

## QualityScorer

`scoring.py`, line 659. The main scoring engine. Instantiates the three rubrics and produces weighted `QualityScore` objects.

### Constructor

```python
QualityScorer()
```

Initializes `code_rubric` (`CodeQualityRubric`), `documentation_rubric` (`DocumentationRubric`), and `analysis_rubric` (`AnalysisDepthRubric`) — `scoring.py`, lines 663–665.

### calculate_code_score

```python
calculate_code_score(metrics: CodeQualityMetrics) -> QualityScore
```

**Parameters**
- `metrics` — `CodeQualityMetrics` produced by `CodeQualityAnalyzer`.

**Returns** — `QualityScore` with `dimension=CODE_QUALITY`, `weight=0.35`, `confidence=0.9` when `metrics.total_lines > 0` else `0.5` (`scoring.py`, line 677).

**Example**

```python
from hummbl_quality import CodeQualityAnalyzer, QualityScorer

analyzer = CodeQualityAnalyzer()
metrics = analyzer.analyze_file("src/app.py")
scorer = QualityScorer()
score = scorer.calculate_code_score(metrics)
print(score.score, score.weighted_score, len(score.issues))
```

### calculate_documentation_score

```python
calculate_documentation_score(
    doc_coverage: float,
    has_examples: bool = False,
    has_api_docs: bool = False,
    has_readme: bool = False,
) -> QualityScore
```

**Parameters**
- `doc_coverage` — float, percentage of APIs documented (0–100).
- `has_examples` — bool, whether usage examples exist.
- `has_api_docs` — bool, whether API documentation exists.
- `has_readme` — bool, whether a README exists.

**Returns** — `QualityScore` with `dimension=DOCUMENTATION`, `weight=0.20`, `confidence=0.8` (`scoring.py`, line 696).

**Example**

```python
doc_score = scorer.calculate_documentation_score(
    doc_coverage=72.5,
    has_examples=True,
    has_api_docs=True,
    has_readme=True,
)
```

### calculate_analysis_score

```python
calculate_analysis_score(
    research_sources: int = 0,
    alternatives_considered: int = 0,
    has_tradeoff_analysis: bool = False,
    has_risk_assessment: bool = False,
    recommendation_count: int = 0,
) -> QualityScore
```

**Returns** — `QualityScore` with `dimension=ANALYSIS`, `weight=0.25`, `confidence=0.7` (`scoring.py`, line 719).

**Example**

```python
analysis_score = scorer.calculate_analysis_score(
    research_sources=4,
    alternatives_considered=3,
    has_tradeoff_analysis=True,
    has_risk_assessment=True,
    recommendation_count=5,
)
```

### calculate_testing_score

```python
calculate_testing_score(metrics: CodeQualityMetrics) -> QualityScore
```

**Returns** — `QualityScore` with `dimension=TESTING`, `weight=0.20`, `confidence=0.85` (`scoring.py`, line 747). The score equals `metrics.test_coverage_percent`; an issue is raised when coverage is below 80% (HIGH when below 50%, MEDIUM otherwise).

### calculate_overall_score

```python
calculate_overall_score(dimension_scores: list[QualityScore]) -> float
```

**Returns** — float, the weighted average: `sum(s.weighted_score) / sum(s.weight)` rounded to one decimal (`scoring.py`, lines 756–760). Returns `0.0` when total weight is zero.

**Example**

```python
overall = scorer.calculate_overall_score([code_score, doc_score, test_score])
```

## CodeQualityAnalyzer

`analyzer.py`, line 101. AST-based static analyzer for Python source.

### Constructor

```python
CodeQualityAnalyzer(project_root: str = ".")
```

Sets `self.project_root` to a `Path` and initializes an empty `self.issues` list (`analyzer.py`, lines 104–106).

### analyze_file

```python
analyze_file(file_path: str | Path) -> CodeQualityMetrics
```

**Parameters**
- `file_path` — path to a `.py` file (string or `Path`).

**Returns** — `CodeQualityMetrics`. On missing/unreadable files or syntax errors, a metrics object is still returned and a `QualityIssue` is appended to `self.issues` (`analyzer.py`, lines 120–168).

The method computes: line counts (total/code/comment/blank, line 146), syntax errors via `ast.parse` (line 153), AST-derived metrics via `_analyze_ast` (line 171), bare-except counts (line 174), `syntax_error_rate` per 1000 lines (line 182), `error_handling_score` (line 185), and `maintainability_index` (line 188).

**Example**

```python
analyzer = CodeQualityAnalyzer("./myproject")
metrics = analyzer.analyze_file("myproject/app.py")
print(metrics.complexity_score, metrics.maintainability_index)
for issue in analyzer.get_issues():
    print(issue.severity, issue.message)
```

### analyze_directory

```python
analyze_directory(
    directory: str | Path,
    exclude_patterns: Optional[list[str]] = None,
) -> CodeQualityMetrics
```

**Parameters**
- `directory` — directory to recursively scan for `.py` files.
- `exclude_patterns` — optional list of glob patterns; `*` is converted to `.*` for regex matching (`analyzer.py`, line 216).

**Returns** — aggregated `CodeQualityMetrics` via `_aggregate_metrics` (line 352), which sums counts and averages percentages/ratios across files, and takes the max of `max_complexity`, `max_function_length`, and `max_file_length`.

**Example**

```python
metrics = analyzer.analyze_directory("src", exclude_patterns=["test_*.py"])
```

### get_issues

```python
get_issues() -> list[QualityIssue]
```

**Returns** — a copy of all `QualityIssue` objects accumulated during `analyze_file`/`analyze_directory` calls (`analyzer.py`, line 415).

### Internal: ComplexityVisitor

`analyzer.py`, line 30. An `ast.NodeVisitor` that computes per-function cyclomatic complexity. Base complexity is 1; `If`, `While`, `For`, `ExceptHandler`, `With`, `Assert`, and `Comprehension` nodes each add 1 (`analyzer.py`, lines 63–89); `BoolOp` adds `len(node.values) - 1` (line 93). Functions with complexity > 10 are counted in `complex_functions_count` (line 276).

## QualityMonitor

`monitor.py`, line 218. Real-time monitoring with trend tracking, regression detection, and alerting.

### Constructor

```python
QualityMonitor(
    storage_path: Optional[str] = None,
    thresholds: Optional[list[AlertThreshold]] = None,
)
```

**Parameters**
- `storage_path` — path to `history.json`. When provided, history is loaded on construction (`monitor.py`, line 245) and saved after each `record_report` (line 264).
- `thresholds` — custom alert thresholds; defaults to `DEFAULT_THRESHOLDS` (`monitor.py`, lines 222–231).

### DEFAULT_THRESHOLDS

Eight thresholds defined at `monitor.py`, lines 222–231:

| Metric | Warning | Critical | Comparison |
|--------|---------|----------|------------|
| `test_coverage_percent` | 70 | 50 | `<` |
| `documentation_coverage_percent` | 60 | 40 | `<` |
| `maintainability_index` | 60 | 40 | `<` |
| `syntax_error_count` | 1 | 0 | `>` |
| `security_issues_count` | 1 | 0 | `>` |
| `complexity_score` | 15 | 20 | `>` |
| `overall_score` | 70 | 50 | `<` |
| `verification_completion_rate` | 80 | 60 | `<` |

### record_report

```python
record_report(report: QualityReport) -> list[QualityAlert]
```

**Parameters**
- `report` — a `QualityReport`.

**Returns** — list of newly triggered `QualityAlert` objects. Updates trends via `_update_trends` (line 269), checks thresholds via `_check_thresholds` (line 311), appends alerts, and persists history.

**Example**

```python
from hummbl_quality import QualityMonitor, QualityReport, WorkProductType

monitor = QualityMonitor(storage_path=".quality/history.json")
report = QualityReport.create(WorkProductType.CODE_IMPLEMENTATION, agent_id="ci")
# ... populate report ...
alerts = monitor.record_report(report)
for a in alerts:
    print(a.severity, a.metric_name, a.message)
```

### get_dashboard

```python
get_dashboard() -> dict[str, Any]
```

**Returns** — dashboard dictionary (`monitor.py`, lines 418–428) with keys: `timestamp`, `overall_health_score`, `health_status`, `active_alerts`, `warning_count`, `trends`, `recent_alerts`, `regressions_detected`, `metrics_tracked`. Health status thresholds: excellent ≥ 85, good ≥ 70, fair ≥ 50, else poor (line 430).

### get_trend_report

```python
get_trend_report(metric_name: str, days: int = 30) -> Optional[dict[str, Any]]
```

**Returns** — trend report for a metric over the last `days` days, or `None` if the metric is unknown or has no points in range (`monitor.py`, lines 441–476). Includes `current_value`, `average`, `min`, `max`, `trend`, `regression`, and `history`.

### clear_alerts

```python
clear_alerts() -> None
```

Empties `self.alerts` (`monitor.py`, line 537).

### add_custom_threshold

```python
add_custom_threshold(threshold: AlertThreshold) -> None
```

Removes any existing threshold for the same metric and appends the new one (`monitor.py`, lines 541–545).

## Supporting Classes

### QualityScore

`models.py`, line 513. Dataclass with `dimension: QualityDimension`, `score: float`, `weight: float`, `confidence: float`, `issues: list[QualityIssue]`. Property `weighted_score` returns `score * weight` (line 523). `to_dict()` serializes all fields including nested issues (line 527).

### QualityReport

`models.py`, line 548. Aggregates `code_metrics`, `process_metrics`, `output_metrics`, `dimension_scores`, `benchmarks`, strengths/weaknesses/recommendations, and metadata.

Key members:
- `overall_score` property (line 577) — weighted average of `dimension_scores`.
- `critical_issue_count` property (line 587) — counts `CRITICAL` issues across dimensions.
- `total_issue_count` property (line 597) — counts all issues.
- `get_score_by_dimension(dimension)` (line 602) — returns the `QualityScore` for a dimension or `None`.
- `to_dict()` (line 609) — comprehensive serialization.
- `create(work_product_type, agent_id="")` classmethod (line 632) — factory generating a `qr-<uuid hex>` report ID and UTC timestamp.

### QualityIssue

`models.py`, line 52. Frozen dataclass with `issue_id`, `dimension`, `severity`, `category`, `message`, optional `file_path`/`line_number`/`suggestion`, and a `timestamp`. Factory `QualityIssue.create(...)` (line 66) generates an `qi-<uuid hex[:8]>` ID.

### CodeQualityMetrics

`models.py`, line 90. The primary metrics container with 30+ fields. Notable properties:
- `code_to_comment_ratio` (line 171) — `code_lines / comment_lines` (inf when no comments).
- `is_test_coverage_adequate` (line 178) — `test_coverage_percent >= 80.0`.
- `has_critical_issues` (line 183) — true when syntax errors, critical static-analysis issues, or critical security issues exist.
- `to_dict()` (line 192) — serializes all fields with rounding.

### AlertThreshold

`monitor.py`, line 35. Dataclass with `metric_name`, `warning_threshold`, `critical_threshold`, `comparison` (`"lt"` or `"gt"`). Method `check(value)` returns `SeverityLevel.CRITICAL` or `HIGH` when breached, else `None` (line 44).

### QualityAlert

`monitor.py`, line 63. Dataclass produced by threshold checks; `to_dict()` serializes all fields (line 76).

### QualityTrend

`monitor.py`, line 99. Tracks up to `max_points` (default 100) `TrendPoint` values for a metric. Methods:
- `add_point(value, metadata=None)` (line 107).
- `get_trend(window=10)` (line 120) — returns direction (`improving`/`declining`/`stable` at ±5% thresholds), `change_percent`, `volatility`, `current_average`.
- `detect_regression(baseline_window=10, current_window=3, threshold=10.0)` (line 174) — returns regression info when current average drops more than `threshold` percent below baseline; inverts sign for `complexity_score` and `syntax_error_count` where lower is better (line 202).

### BenchmarkManager

`benchmarks.py`, line 74. Constructor `BenchmarkManager(benchmark_name="kimi_baseline")` selects the baseline benchmark; `self.target` is always `codex_level` (line 182). Methods:
- `compare_code_metrics(metrics)` (line 184) — 7 `BenchmarkComparison` objects.
- `compare_process_metrics(metrics)` (line 273) — 4 comparisons.
- `compare_output_metrics(metrics)` (line 331) — 4 comparisons.
- `generate_gap_analysis(code_metrics, process_metrics, output_metrics)` (line 383) — comprehensive dict with `overall_progress_percent`, `critical_gaps`, `strengths`, and `summary`.
- `get_improvement_recommendations(gap_analysis)` (line 440) — maps critical gaps to human-readable recommendations.

### FeedbackLoop

`feedback.py`, line 579. The orchestration layer. Constructor `FeedbackLoop(project_root=".", storage_dir=None)` wires together `AutomatedQualityChecker`, `SelfAssessment`, `ImprovementTracker`, `QualityMonitor`, `QualityScorer`, and `BenchmarkManager` (lines 582–595).

Key methods:
- `run_quality_check(target, work_product_type=CODE_IMPLEMENTATION)` (line 597) — runs the full pipeline and returns a dict with `automated_checks`, `self_assessment`, `quality_report`, `improvement_actions`, and `summary`.
- `get_improvement_plan()` (line 706) — returns prioritized pending actions sorted by severity then impact, plus dashboard data.
- `record_learning(category, lesson, context)` (line 730) — delegates to `ImprovementTracker`.
- `get_dashboard()` (line 734) — merges monitor dashboard with improvement stats.
