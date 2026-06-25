# DOCTRINE.md - hummbl-quality

**Status:** v0.1
**Steward:** HUMMBL Research Institute

## 1. Thesis
HUMMBL-quality is a code quality metrics and analysis framework built to measure, score, and monitor the quality of AI-generated code. The bet is that rubric-based scoring across multiple quality dimensions — with real-time trend monitoring, alerting, benchmark comparisons, and actionable improvement plans — produces better AI-generated code over time than ad-hoc review alone.

The framework provides both a Python API and an argparse-based CLI (`hummbl-quality`). It is implemented in 8 Python modules and requires Python 3.11+, distributed under Apache-2.0.

## 2. Conceptual vocabulary
- **QualityScorer** — core class that scores code against rubric dimensions.
- **CodeQualityAnalyzer** — class that analyzes code and produces quality metrics.
- **QualityMonitor** — class that tracks quality trends over time with alerting.
- **Rubric** — scoring definition across quality dimensions (e.g., readability, correctness, maintainability).
- **Baseline profile** — reference quality profile for benchmark comparison.
- **Improvement plan** — actionable recommendations generated from quality analysis.

## 3. Design principles
1. Rubric-based scoring — quality is measured against explicit rubrics, not vibes.
2. Trend monitoring is continuous — quality is tracked over time, not just per-commit.
3. Benchmarks provide context — scores are compared against baseline and target profiles.
4. Feedback is actionable — improvement plans recommend specific changes, not abstract goals.
5. Both API and CLI — the framework is usable programmatically and from the command line.

## 4. Boundaries
- Not a linter — it scores quality dimensions, it does not enforce style rules.
- Not a test runner — it evaluates code quality, not test coverage (though that may be a dimension).
- Not a replacement for human code review — it augments review with metrics.
- Not tied to a specific language — the framework is language-agnostic in principle.

## 5. Open questions
- Which quality dimensions should be in the default rubric vs. configurable?
- How to calibrate scoring rubrics across different project types and languages?
- Should quality alerts integrate with the HUMMBL coordination bus?
- How to handle the tension between AI-generated code scoring and AI-generated code improvement?
