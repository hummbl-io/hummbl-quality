# Metrics Reference

This page documents every quality dimension measured by hummbl-quality, how each raw metric is computed, how the rubrics turn metrics into 0–100 scores, and the thresholds used for alerting and grading. All references cite specific files, functions, and line numbers in the source.

## Quality Dimensions

The eight dimensions defined in `QualityDimension` (`models.py`, line 16) and their measurement sources:

| Dimension | Enum value | Primary measurement source | Scoring entry point |
|-----------|------------|------------------------------|---------------------|
| Code Quality | `code_quality` | `CodeQualityAnalyzer` (`analyzer.py`) | `QualityScorer.calculate_code_score` (`scoring.py`, line 667) |
| Process Quality | `process_quality` | `ProcessQualityMetrics` dataclass (external input) | Tracked by monitor, not rubric-scored |
| Output Quality | `output_quality` | Aggregated from dimension scores | `OutputQualityMetrics` (`models.py`, line 356) |
| Documentation | `documentation` | `docstring_coverage_percent` from analyzer | `QualityScorer.calculate_documentation_score` (`scoring.py`, line 681) |
| Testing | `testing` | `test_coverage_percent` from analyzer | `QualityScorer.calculate_testing_score` (`scoring.py`, line 724) |
| Analysis | `analysis` | External indicators (sources, alternatives) | `QualityScorer.calculate_analysis_score` (`scoring.py`, line 700) |
| Security | `security` | `security_issues_count` / `security_issues_by_severity` | Folded into `CodeQualityRubric` correctness subscore |
| Performance | `performance` | `max_complexity` from analyzer | Folded into `CodeQualityRubric` performance subscore |

## Raw Metrics (CodeQualityMetrics)

All fields live on the `CodeQualityMetrics` dataclass (`models.py`, line 90). The analyzer populates the following during `analyze_file` (`analyzer.py`, line 108):

### Syntax & Correctness

| Metric | Field | Calculation | Source |
|--------|-------|-------------|--------|
| Syntax error count | `syntax_error_count` | 1 if `ast.parse` raises `SyntaxError`, else 0 | `analyzer.py`, line 156 |
| Syntax error rate | `syntax_error_rate` | `(syntax_error_count / total_lines) * 1000` | `analyzer.py`, line 182 |

### Lines of Code

| Metric | Field | Calculation | Source |
|--------|-------|-------------|--------|
| Total lines | `total_lines` | `len(content.split("\n"))` | `analyzer.py`, line 147 |
| Code lines | `code_lines` | Non-blank, non-comment lines | `analyzer.py`, line 148 |
| Comment lines | `comment_lines` | Lines whose stripped form starts with `#` | `analyzer.py`, line 149 |
| Blank lines | `blank_lines` | Lines whose stripped form is empty | `analyzer.py`, line 150 |
| Code-to-comment ratio | `code_to_comment_ratio` | `code_lines / comment_lines` (inf if 0) | `models.py`, line 171 |

### Complexity

Cyclomatic complexity is computed by `ComplexityVisitor` (`analyzer.py`, line 30). Base complexity per function is 1; each `If`, `While`, `For`, `ExceptHandler`, `With`, `Assert`, and `Comprehension` adds 1; `BoolOp` adds `len(values) - 1` (lines 63–93).

| Metric | Field | Calculation | Source |
|--------|-------|-------------|--------|
| Average complexity | `complexity_score` | Mean of per-function complexities | `analyzer.py`, line 272 |
| Max complexity | `max_complexity` | Max of per-function complexities | `analyzer.py`, line 275 |
| Complex functions | `complex_functions_count` | Count of functions with complexity > 10 | `analyzer.py`, line 276 |

### Functions & Types

| Metric | Field | Calculation | Source |
|--------|-------|-------------|--------|
| Avg function length | `function_length_avg` | Mean of `end_lineno - lineno + 1` | `analyzer.py`, line 282 |
| Max function length | `max_function_length` | Max function length | `analyzer.py`, line 283 |
| Fully typed functions % | `fully_typed_functions_percent` | `(typed_functions / total_functions) * 100` | `analyzer.py`, line 287 |
| Docstring coverage % | `docstring_coverage_percent` | `(docstring_count / total_functions) * 100` | `analyzer.py`, line 291 |

### Error Handling

| Metric | Field | Calculation | Source |
|--------|-------|-------------|--------|
| Try/except blocks | `try_except_blocks` | Count of `ast.Try` nodes | `analyzer.py`, line 239 |
| Bare excepts | `bare_except_count` | Handlers with `type is None` | `analyzer.py`, line 242 |
| Specific exception ratio | `specific_exception_ratio` | `1 - (bare_except_count / try_except_blocks)` | `analyzer.py`, line 176 |
| Error handling score | `error_handling_score` | See formula below | `analyzer.py`, line 303 |

**Error handling score formula** (`analyzer.py`, `_calculate_error_handling_score`, line 303):

```
score = 100
score -= min(50, bare_except_count * 10)          # penalize bare excepts
score += specific_exception_ratio * 20             # reward specificity
if try_except_blocks == 0 and code_lines > 100:
    score -= 20                                    # penalize no handling in large files
score = clamp(score, 0, 100)
```

### Maintainability Index

Computed by `_calculate_maintainability_index` (`analyzer.py`, line 320), an adaptation of Microsoft's maintainability index:

```
score = 100
if avg_complexity > 5:
    score -= (avg_complexity - 5) * 3              # complexity penalty
if code_lines > 500:
    score -= (code_lines - 500) / 50               # size penalty
score += (comment_lines / total_lines) * 20        # comment bonus
score -= code_duplication_percent * 2              # duplication penalty
score = clamp(score, 0, 100)
```

### Other Tracked Fields

`test_coverage_percent`, `test_count`, `test_assertion_count`, `documentation_coverage_percent`, `inline_comment_density`, `cognitive_complexity_avg`, `type_coverage_percent`, `security_issues_count`, `security_issues_by_severity`, `static_analysis_issues` (dict with `critical`/`high`/`medium`/`low`/`info` keys, `models.py` line 149), `code_duplication_percent`, `file_length_avg`, `max_file_length`, `import_quality_score`, `circular_dependencies`, `unused_imports`, `code_smells_count`. Several of these are populated by external tools or future analyzers; the bundled analyzer fills the AST-derived subset.

## Scoring Rubrics

### CodeQualityRubric (scoring.py, line 91)

Produces a weighted sum of six subscores. Each subscore starts at 100 and is reduced by penalties. The final score is `sum(subscore[c.name] * c.weight for c in CRITERIA)` (`scoring.py`, line 308).

| Criterion | Weight | Subscore formula | Issue raised when |
|-----------|--------|------------------|-------------------|
| correctness | 0.25 | `100 - min(50, syntax_errors * 25) - min(40, critical_security * 20)` | `syntax_error_count > 0` (CRITICAL); critical security issues (CRITICAL) |
| readability | 0.20 | `100 - min(40, (complexity - 10) * 4) - min(30, (func_len - 30))` | `complexity_score > 10` (MEDIUM) |
| maintainability | 0.20 | `maintainability_index - min(30, duplication * 2)` | `code_duplication_percent > 5` (MEDIUM) |
| testing | 0.15 | `test_coverage_percent` | `< 80%` (HIGH if `< 50%`, else MEDIUM) |
| documentation | 0.10 | `documentation_coverage_percent` | `< 60%` (LOW) |
| performance | 0.10 | `100 - min(40, (max_complexity - 20) * 2)` | never (silent penalty) |

Weights sum to 1.00. The rubric's `score()` method (`scoring.py`, line 196) returns `(round(total, 1), issues)`.

### DocumentationRubric (scoring.py, line 315)

| Criterion | Weight | Formula |
|-----------|--------|---------|
| completeness | 0.30 | `doc_coverage` |
| clarity | 0.25 | `70 + 15*(has_readme) + 15*(has_api_docs)` |
| accuracy | 0.20 | `80 if has_readme and has_api_docs else 60` |
| organization | 0.15 | `70 + 20*(has_api_docs) + 10*(has_readme)` |
| examples | 0.10 | `100 if has_examples else 40` |

Issues: completeness < 80% (HIGH if < 50%, else MEDIUM); no examples (LOW).

### AnalysisDepthRubric (scoring.py, line 483)

| Criterion | Weight | Formula |
|-----------|--------|---------|
| thoroughness | 0.30 | `min(100, 30 + research_sources * 10)` |
| insight_quality | 0.25 | `50 + 25*(has_tradeoff_analysis) + 25*(has_risk_assessment)` |
| evidence_usage | 0.20 | `min(100, 20 + research_sources * 15)` |
| consideration_of_alternatives | 0.15 | `min(100, alternatives_considered * 25)` |
| recommendation_quality | 0.10 | `min(100, recommendation_count * 20)` |

Issues: research_sources < 2 (MEDIUM); alternatives_considered < 2 (LOW); recommendation_count == 0 (HIGH).

### Testing Score (scoring.py, line 724)

Not a rubric subclass — computed directly in `QualityScorer.calculate_testing_score`. Score equals `test_coverage_percent`; issue raised when < 80% (HIGH if < 50%, else MEDIUM). Weight 0.20, confidence 0.85.

## Overall Score Calculation

`QualityScorer.calculate_overall_score` (`scoring.py`, line 751):

```
overall = sum(score.weighted_score for score in dimension_scores) / sum(score.weight for score in dimension_scores)
```

Where `weighted_score = score * weight` (`models.py`, line 525). The CLI `score` command (`cli.py`, line 297) combines code (0.35), documentation (0.20), and testing (0.20) — total weight 0.75 — so the overall is normalized across the supplied dimensions.

## Grading & Acceptance Thresholds

`OutputQualityMetrics` (`models.py`, line 356) defines letter grades from `overall_score` (line 402):

| Score range | Grade |
|-------------|-------|
| ≥ 90 | A |
| ≥ 80 | B |
| ≥ 70 | C |
| ≥ 60 | D |
| < 60 | F |

Acceptance properties:
- `is_excellent` (line 416) — `overall_score >= 90 and critical_issues == 0`.
- `is_acceptable` (line 421) — `overall_score >= 70 and critical_issues == 0`.
- `needs_review` (line 426) — `critical_issues > 0 or high_issues > 5 or overall_score < 70`.

`CodeQualityMetrics` properties:
- `is_test_coverage_adequate` (line 178) — `test_coverage_percent >= 80.0`.
- `has_critical_issues` (line 183) — syntax errors, critical static-analysis issues, or critical security issues.

## Alert Thresholds

`QualityMonitor.DEFAULT_THRESHOLDS` (`monitor.py`, lines 222–231). `AlertThreshold.check` (line 44) returns `CRITICAL` or `HIGH`:

| Metric | Warning | Critical | Comparison |
|--------|---------|----------|------------|
| `test_coverage_percent` | < 70 | < 50 | lt |
| `documentation_coverage_percent` | < 60 | < 40 | lt |
| `maintainability_index` | < 60 | < 40 | lt |
| `syntax_error_count` | > 1 | > 0 | gt |
| `security_issues_count` | > 1 | > 0 | gt |
| `complexity_score` | > 15 | > 20 | gt |
| `overall_score` | < 70 | < 50 | lt |
| `verification_completion_rate` | < 80 | < 60 | lt |

## Health Status

`QualityMonitor._get_health_status` (`monitor.py`, line 430) maps the overall health score (average of latest trend points) to a status:

| Score range | Status |
|-------------|--------|
| ≥ 85 | excellent |
| ≥ 70 | good |
| ≥ 50 | fair |
| < 50 | poor |

## Regression Detection

`QualityTrend.detect_regression` (`monitor.py`, line 174) compares a baseline window (default 10 points) against a recent window (default 3 points). A regression is flagged when the percentage change is below `-threshold` (default 10%). For `complexity_score` and `syntax_error_count` the sign is inverted because lower is better (line 202). Severity is `critical` when change < -20%, otherwise `warning` (line 212).

## Benchmark Profiles

`BenchmarkManager.BENCHMARKS` (`benchmarks.py`, line 78) defines three profiles. Each metric has a `min` (baseline) and `target` value:

| Metric | kimi_baseline min | codex_level target | industry_standard min |
|--------|-------------------|--------------------|-----------------------|
| `test_coverage_percent` | 60 | 95 | 70 |
| `documentation_coverage_percent` | 50 | 95 | 60 |
| `error_handling_score` | 60 | 90 | 70 |
| `complexity_score` (max) | 12 | 6 | 10 |
| `maintainability_index` | 60 | 85 | 65 |
| `type_coverage_percent` | 50 | 95 | 60 |
| `code_duplication_max` | 10 | 3 | 5 |
| `verification_completion_min` | 70 | 100 | 80 |
| `completion_rate_min` | 75 | 98 | 80 |
| `code_quality_rubric_min` | 6.0 | 9.5 | 7.0 |

`generate_gap_analysis` (`benchmarks.py`, line 383) flags a metric as a **critical gap** when `vs_target_gap > 30` or `target_progress_percent < 50` (line 406), and as a **strength** when `target_progress_percent >= 90` (line 413).
