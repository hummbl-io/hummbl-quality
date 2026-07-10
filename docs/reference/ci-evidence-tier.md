# CI Evidence Tier Vocabulary

Status: candidate (for harmonized issue routing across quality and governance repos)
Owner: hummbl-quality

This document defines a shared vocabulary for CI evidence quality used in issue
disposition and promotion logic.

## Purpose

Avoid mixed confidence language by mapping raw CI outcomes into a small, explicit
`ci_evidence_tier` set that can be parsed by agents, reviewers, and scripts.

## `ci_evidence_tier` Schema

```json
{
  "title": "CiEvidenceTier",
  "type": "string",
  "enum": [
    "MISSING",
    "NOISE",
    "PARTIAL",
    "CONFIRMED",
    "BLOCKED"
  ],
  "description": "Classification of CI evidence confidence for gate admission."
}
```

## Source Mapping

Map raw CI data to one of these canonical tiers.

| Raw signal | Inputs observed | Mapped `ci_evidence_tier` | Gate disposition |
|---|---|---|---|
| No CI run found | no run IDs, no artifacts | `MISSING` | `warn` until evidence is collected |
| Run has infra/tooling failure only | setup, infra, flake retries, or infra timeout | `NOISE` | `warn`, then retry run under same conditions |
| Run passes but lacks required checks | pass summary with missing required job, report, or matrix | `PARTIAL` | `warn` and require missing check before promotion |
| Required checks pass with artifacts | all required checks + logs + reports present | `CONFIRMED` | `pass` for evidence-bearing checks |
| Any high-severity fail or policy block | required check fail, policy hard-stop, security/high-severity break-glass gate | `BLOCKED` | `fail` until remediated |

## Field-level Mapping

- `raw_status`: suite name, workflow name, run id, run URL
- `required_evidence`: list of required command outputs, reports, and artifacts
- `missing_items`: required checks absent from the run
- `noise_vector`: root cause label when `NOISE` (timeouts, infra instability, artifact lag)
- `block_reason`: explicit reason when `BLOCKED`

## Example Cases

### Missing evidence

```json
{
  "ci_evidence_tier": "MISSING",
  "raw_status": "run_not_present",
  "required_evidence": ["pytest", "bandit", "coverage_report"]
}
```

### Partial evidence

```json
{
  "ci_evidence_tier": "PARTIAL",
  "raw_status": "pass_with_missing_artifact",
  "required_evidence": ["pytest", "coverage_report"],
  "missing_items": ["lint_report"]
}
```

### Noise signal

```json
{
  "ci_evidence_tier": "NOISE",
  "raw_status": "infra_timeout",
  "noise_vector": "runner_unavailable"
}
```

### Blocked evidence

```json
{
  "ci_evidence_tier": "BLOCKED",
  "raw_status": "security_check_fail",
  "block_reason": "Critical dependency vulnerability detected"
}
```

## Migration Notes

Existing issue and queue references that currently use local ad-hoc labels should
map to the shared vocabulary on their next refresh:

- `high-confidence`, `full` -> `CONFIRMED`
- `low-confidence`, `uncertain` -> `NOISE`
- `partial`, `partial-ok` -> `PARTIAL`
- `missing`, `no-ci`, `not-run` -> `MISSING`
- `blocked`, `failed` -> `BLOCKED` when fail is policy or high-severity; otherwise `PARTIAL` with explicit cause

## Guidance for Cross-repo Use

- Use `CONFIRMED` only when evidence is reproducible and auditable.
- Use `NOISE` only when noise dominates evidence and remediating steps are logged.
- Use `BLOCKED` only with a documented remediation path.
- Keep the raw CI signal alongside the tier for auditability.
