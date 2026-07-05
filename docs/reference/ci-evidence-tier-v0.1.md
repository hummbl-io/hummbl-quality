# CI Evidence Tier Vocabulary (v0.1)

**Status:** v0.1
**Steward:** HUMMBL Research Institute
**Scope:** Canonical `ci_evidence_tier` vocabulary shared by scan, CI, and quality decisions across HUMMBL repos.
**Related:** hummbl-quality#5, hummbl-quality#18

## 1. Purpose

This document defines a single, canonical set of evidence tiers used to describe the certainty and completeness of CI signal attached to an issue, PR, or quality decision. Prior to v0.1, scan-to-gate work referenced inconsistent CI certainty language across repos (e.g. "green", "passing", "unknown", "no signal", "blocked"). The `ci_evidence_tier` vocabulary normalizes that language so that scan, CI, and quality gates can compare evidence on the same scale.

This is a vocabulary and mapping artifact only. It does **not** rewrite CI logic or implement a blocking gate (see Non-goals).

## 2. Canonical evidence tiers

`ci_evidence_tier` is a string label drawn from the closed set below. Tiers are ordered from strongest, most-complete evidence (T0) to weakest / indeterminate evidence (T5). Lower tier numbers indicate stronger evidence; higher numbers indicate weaker or noisier evidence.

| Tier | Label | Meaning |
|------|-------|---------|
| `T0` | `verified-pass` | CI passed and the result has been independently corroborated (e.g. re-run, reproduction, or signed/verified artifact). Strongest evidence of a clean state. |
| `T1` | `pass` | CI completed with a `success`/passing outcome on the relevant ref. Single-source pass; not yet independently verified. |
| `T2` | `partial` / `conditional` | Some required checks passed but the evidence set is incomplete (e.g. required job skipped, partial matrix, conditional gate satisfied on a subset). Evidence supports a conditional pass only. |
| `T3` | `missing` / `blocked` | No usable CI evidence is available for the relevant ref — either because no run exists (`missing`) or because a run could not complete due to an external blocker (`blocked`, e.g. dependency wait, quota, infra failure). |
| `T4` | `failed` | CI completed and reported a failure (`failure`/`error`) on the relevant ref. Negative evidence. |
| `T5` | `noise` / `unknown` | CI signal exists but is uninterpretable — flaky, stale beyond the confidence window, or from an unrecognized status. Treat as no evidence rather than as pass/fail. |

Notes:
- The tier is a label about **evidence quality**, not a pass/fail verdict in itself. `T4` (failed) is strong evidence — it is just strong evidence *against*.
- `T0` is reserved for corroborated/verified signal. Most single-run CI results should be classified `T1` at best.
- `T3` collapses two sub-cases (`missing`, `blocked`) that share the same decision weight (no usable evidence) but differ in cause. Consumers that need the distinction SHOULD record the sub-label.

## 3. Mapping from raw CI statuses to tiers

Raw CI statuses are the wire-level outcomes reported by a CI provider (GitHub Checks, workflow runs, external CI). The table below is the canonical mapping. Where a provider emits a status not listed here, it maps to `T5` (`noise`/`unknown`) by default.

| Raw CI status | Tier | Label | Rationale |
|---------------|------|-------|-----------|
| `success` | `T1` | `pass` | Completed with a passing outcome. Promote to `T0` only with independent corroboration. |
| `failure` | `T4` | `failed` | Completed with a failing outcome. |
| `error` | `T4` | `failed` | Completed but errored; treated as a failure for evidence purposes. |
| `neutral` | `T2` | `partial` | Ran but neither passed nor failed; evidence is conditional/incomplete. |
| `skipped` | `T2` | `partial` | A required check did not run; the evidence set is incomplete. |
| `pending` | `T3` | `missing` | No completed result yet; no usable evidence at decision time. |
| `stale` | `T5` | `noise` | Result exists but is outside the confidence window; not interpretable as current evidence. |
| *(any other / unrecognized)* | `T5` | `unknown` | Unrecognized signal; treat as no evidence. |

### 3.1 Status-to-tier resolution rules

When multiple raw statuses are present for a ref (e.g. a matrix or multiple required checks), resolve the aggregate tier as follows:

1. If **any** required check is `failure` or `error` → aggregate tier is `T4`.
2. Else if **any** required check is `pending` (no completed result) → aggregate tier is `T3`.
3. Else if **any** required check is `skipped` or `neutral` → aggregate tier is `T2`.
4. Else if **any** check is `stale` or unrecognized → aggregate tier is `T5`.
5. Else if **all** required checks are `success` → aggregate tier is `T1` (or `T0` if corroborated).
6. If no checks exist for the ref → aggregate tier is `T3` (`missing`).

Rules are evaluated in order; the first matching rule wins. This intentionally makes a single failure dominate, because negative evidence is decisive for quality decisions.

## 4. Examples

Each example shows the observed raw status(es), the resolved tier, and the reasoning. Sub-labels for `T3` are shown explicitly.

### 4.1 Missing evidence (`T3` / `missing`)

- Observed: PR #42 has no CI runs on the latest commit `abc123`.
- Resolved tier: `T3` (`missing`).
- Reasoning: No completed or pending run exists for the ref; rule 6 applies. There is no evidence to support a pass or a fail.

### 4.2 Blocked evidence (`T3` / `blocked`)

- Observed: Workflow run for `abc123` is `pending` because a required secret is unavailable and the run is queued behind a quota wait; it has not produced a result.
- Resolved tier: `T3` (`blocked`).
- Reasoning: A run exists but cannot complete due to an external blocker. Decision weight is identical to `missing` (no usable evidence), but the sub-label records the cause for triage.

### 4.3 Partial / conditional evidence (`T2`)

- Observed: Matrix build with 3 jobs. Two report `success`; the third (required) job reports `skipped` because its OS was excluded from the matrix.
- Resolved tier: `T2` (`partial`).
- Reasoning: Rule 3 applies — a required check did not run. The evidence supports only a conditional pass (the untested configuration is uncovered).

### 4.4 Noise / unknown evidence (`T5`)

- Observed: The only CI result for `abc123` is a workflow run from 14 days ago marked `success`, but the ref has since been force-pushed. The result is `stale` relative to the current ref.
- Resolved tier: `T5` (`noise`).
- Reasoning: Rule 4 applies — the result is outside the confidence window and cannot be attributed to the current ref. Treat as no evidence; do not infer a pass.

### 4.5 Verified pass (`T0`)

- Observed: CI reports `success` on `abc123`, and a second independent re-run on the same ref also reports `success`. The artifact is signed and reproducible.
- Resolved tier: `T0` (`verified-pass`).
- Reasoning: Rule 5 resolves the base tier to `T1`; independent corroboration promotes it to `T0`.

### 4.6 Failed evidence (`T4`)

- Observed: Of 4 required checks, 3 report `success` and 1 reports `failure`.
- Resolved tier: `T4` (`failed`).
- Reasoning: Rule 1 applies — a single failure dominates the aggregate. The negative evidence is decisive.

## 5. Schema

The `ci_evidence_tier` field is defined by `schemas/ci-evidence-tier-v0.1.json`. A conforming value is the tier label string (e.g. `"T2"`). When `ci_evidence_tier` is recorded as a structured object (e.g. on an issue or quality record), the schema requires `tier`, `label`, `raw_status`, and `resolved_at`, and optionally accepts `sub_label`, `corroborated`, and `notes`.

Valid and invalid fixtures live in `fixtures/valid/ci-evidence-tier.valid.json` and `fixtures/invalid/ci-evidence-tier.invalid.json`.

## 6. Migration guidance

Existing issue references and quality records that use ad-hoc CI certainty language should be migrated to `ci_evidence_tier` labels as follows. Migration is documentation-first: re-label references; do not rewrite CI logic (Non-goals).

| Existing ad-hoc language | Map to tier | Notes |
|--------------------------|-------------|-------|
| "green", "passing", "CI green", "all checks pass" | `T1` (`pass`) | Only promote to `T0` when an independent re-run or signed artifact is documented. |
| "verified", "reproduced", "corroborated pass" | `T0` (`verified-pass`) | Requires a second source of corroboration on the same ref. |
| "some checks skipped", "partial matrix", "conditional pass" | `T2` (`partial`) | Record which required check was skipped/neutral. |
| "no CI", "no signal", "not run", "pending" | `T3` (`missing`) | Use `blocked` sub-label when a run is queued but cannot complete. |
| "blocked", "waiting on quota/secret/dependency" | `T3` (`blocked`) | Same decision weight as `missing`; sub-label preserves cause. |
| "red", "failing", "CI failed", "broken" | `T4` (`failed`) | Negative evidence; decisive for quality decisions. |
| "flaky", "stale", "unknown", "inconclusive", "stale green" | `T5` (`noise`/`unknown`) | Treat as no evidence; do not infer pass or fail. |

Migration steps for existing references:

1. **Inventory.** Grep issue/PR bodies and quality records for ad-hoc CI certainty terms (see left column above).
2. **Re-label.** Replace each ad-hoc phrase with the corresponding `ci_evidence_tier` label, preserving the original wording in a `notes` field where useful for audit.
3. **Record sub-labels.** For `T3` references, record `missing` vs `blocked` based on whether a run was absent or merely unable to complete.
4. **Do not infer corroboration.** Do not upgrade `T1` references to `T0` unless a second source is documented in the same reference.
5. **Leave CI logic untouched.** This ticket normalizes vocabulary only; no gate behavior changes (Non-goals).

## 7. Non-goals

- No CI logic rewrite in this ticket.
- No blocking gate implementation or changes to gate behavior without explicit queue approval.
- No change to how raw CI statuses are produced by providers — this vocabulary only normalizes how they are interpreted.

## 8. Versioning

This is `v0.1`. The tier set is intended to be stable; additions (not redefinitions) of tiers require a new minor version. A redefinition or removal of an existing tier requires a new major version and a migration note.
