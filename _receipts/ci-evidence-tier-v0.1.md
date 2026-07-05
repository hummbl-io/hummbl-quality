# Receipt — ci_evidence_tier vocabulary (v0.1)

**Issue:** hummbl-dev/hummbl-quality#18
**Branch:** feat/devin/ci-evidence-tier
**Steward:** HUMMBL Research Institute
**Status:** Implemented

## Summary

Normalized the `ci_evidence_tier` vocabulary into a single canonical artifact set so that scan, CI, and quality decisions share one evidence-tier language. This is a documentation and schema artifact only — no CI logic was rewritten and no blocking gate was implemented (per issue non-goals).

## Changes

- `docs/reference/ci-evidence-tier-v0.1.md` — canonical vocabulary defining tiers T0 (verified-pass), T1 (pass), T2 (partial/conditional), T3 (missing/blocked), T4 (failed), T5 (noise/unknown); explicit mapping from raw CI statuses (success, failure, neutral, skipped, stale, pending, error) to tiers; aggregate resolution rules; examples for missing/blocked/partial/noise/verified-pass/failed cases; migration guidance for existing ad-hoc issue references.
- `schemas/ci-evidence-tier-v0.1.json` — JSON Schema (draft 2020-12) for the `ci_evidence_tier` field. Requires `tier`, `label`, `raw_status`, `resolved_at`; optional `sub_label`, `corroborated`, `notes`. Embeds the tier→label and raw-status→tier mappings as `$defs` for reference.
- `fixtures/valid/ci-evidence-tier.valid.json` — valid fixture: a `T2` (partial) record from a skipped required matrix job.
- `fixtures/invalid/ci-evidence-tier.invalid.json` — invalid fixture: missing the required `resolved_at` field.

## Acceptance criteria

- [x] Create/update one issue-facing schema definition for `ci_evidence_tier`. → `schemas/ci-evidence-tier-v0.1.json`
- [x] Publish explicit mapping from raw CI statuses to tier labels. → Section 3 of `docs/reference/ci-evidence-tier-v0.1.md`, plus `$defs.raw_status_mapping` in the schema.
- [x] Add examples for missing/partial/noise/blocked evidence cases. → Section 4 (covers missing, blocked, partial, noise, verified-pass, failed).
- [x] Add migration guidance for existing issue references. → Section 6.

## Non-goals honored

- No CI logic rewrite.
- No blocking gate implementation or gate behavior changes.

## Validation

- JSON schema and fixtures are well-formed JSON (validated on creation).
- No Python source touched; no test run required.
- Commit message follows Conventional Commits (`docs: ...`).
