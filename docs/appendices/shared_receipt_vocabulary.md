# Shared Receipt Vocabulary Appendix

## Status

- **Concept status:** candidate
- **Canon status:** not canon
- **Issue:** #5
- **Purpose:** Advisory vocabulary for common receipt fields across HUMMBL repos, with SLSA v1.2 mapping.

## Advisory Notice

This appendix is advisory only. It is not a blocking policy, not a schema, and not a requirement. Repos may adopt these terms incrementally. Do not infer that using these terms implies compliance with SLSA or any other framework.

## Vocabulary

### HUMMBL-Local Terms

| Term | Description | Advisory Level |
|------|-------------|----------------|
| `subject` | The entity the receipt is about (PR, commit, issue, run, artifact) | advisory |
| `actor` | Who or what performed the action (human, agent, system) | advisory |
| `authority` | The scope of authority under which the action was taken | advisory |
| `evidence` | Pointer to supporting evidence (log, trace, test result) | advisory |
| `decision` | The outcome of a gate or review (allow, block, warn, escalate) | advisory |
| `residual_risk` | Known risk remaining after the decision | advisory |
| `reviewer` | Who or what reviewed the action | advisory |
| `receipt_id` | Unique identifier for the receipt | implementation-specific |
| `receipt_hash` | Content hash for integrity verification | implementation-specific |
| `receipt_type` | Category of receipt (validation, review, admission, attribution) | implementation-specific |
| `validated_at` | Timestamp of receipt creation | implementation-specific |

### SLSA v1.2 Aligned Terms

| HUMMBL Term | SLSA v1.2 Term | SLSA Definition | Advisory Level |
|-------------|----------------|-----------------|----------------|
| `actor` | `builder` | The entity that executed the build | candidate |
| `evidence` | `buildDefinition` | The inputs and steps that produced the artifact | candidate |
| `subject` | `subject` | The artifact or output being described | candidate |
| `receipt_hash` | `digest` | Cryptographic digest of the subject | candidate |
| `authority` | `buildType` | The type of build system used | advisory |
| `reviewer` | N/A | No direct SLSA equivalent — HUMMBL-specific | implementation-specific |
| `residual_risk` | N/A | No direct SLSA equivalent — HUMMBL-specific | implementation-specific |
| `decision` | N/A | No direct SLSA equivalent — HUMMBL-specific | implementation-specific |

### SLSA Build Provenance Fields (Reference)

These SLSA v1.2 fields are referenced for alignment but are not required in HUMMBL receipts:

| SLSA Field | Description | Used in HUMMBL? |
|------------|-------------|-----------------|
| `builder.id` | Identifier for the builder | Optional — maps to `actor` |
| `buildType` | Type of build system | Optional — maps to `authority` |
| `buildDefinition.externalParameters` | External inputs to the build | Optional |
| `buildDefinition.internalParameters` | Internal build config | Optional |
| `buildDefinition.resolvedDependencies` | Resolved dependency list | Optional — relates to SBOM |
| `runDetails.builder.id` | Builder that executed the run | Optional |
| `runDetails.metadata.startedOn` | Build start time | Optional — maps to `validated_at` |
| `runDetails.metadata.finishedOn` | Build end time | Optional |
| `subject` | Output artifact descriptor | Recommended — maps to `subject` |

## Do Not Infer

- Do not infer SLSA compliance from using these terms.
- Do not infer that a receipt is a SLSA provenance attestation.
- Do not infer that advisory terms are blocking gates.
- Do not infer that implementation-specific terms are standardized across repos.
- Do not infer that the absence of a term means the field is missing from the receipt.

## Example Receipt Row

```json
{
  "receipt_type": "governance_yml_validation",
  "receipt_id": "rcpt-001",
  "subject": "fixtures/governance/valid_governance.yml",
  "actor": "ci-runner",
  "authority": "ci",
  "evidence": "sha256:abc123...",
  "decision": "allow",
  "residual_risk": "none",
  "reviewer": "automated",
  "receipt_hash": "sha256:def456...",
  "validated_at": "2026-07-01T00:00:00Z"
}
```

## SLSA Mapping Example

```json
{
  "subject": [
    {
      "name": "hummbl-quality-v0.1.tar.gz",
      "digest": { "sha256": "abc123..." }
    }
  ],
  "buildType": "https://hummbl.dev/buildtypes/github-actions/v1",
  "builder": { "id": "github-actions" },
  "runDetails": {
    "metadata": {
      "startedOn": "2026-07-01T00:00:00Z",
      "finishedOn": "2026-07-01T00:00:05Z"
    }
  }
}
```

## Inventory of Current Receipt-Like Fields

Based on a scan of recent HUMMBL issues and schemas:

| Repo | Receipt Type | Key Fields |
|------|-------------|------------|
| hummbl-governance-kernel | trace validation | valid, violations, failed_gates |
| hummbl-governance-kernel | policy checkpoint | valid, violations, failed_gates |
| hummbl-governance-kernel | trace redaction | valid, violations, failed_gates |
| hummbl-governance-kernel | recovery trace | valid, violations, failed_gates |
| hummbl-governance-kernel | tool contract | valid, violations, failed_gates |
| hummbl-quality | governance yml | valid, error_count, warning_count, violations |
| hummbl-quality | attribution | valid, error_count, warning_count, violations |

Common patterns across repos:
- `valid`: boolean indicating pass/fail
- `violations`: list of gate violations with gate name and message
- `failed_gates`: sorted unique list of gate names that failed
- `receipt_hash`: SHA-256 hash of receipt content

## Non-goals

- Not a cross-repo enforcement mechanism.
- Not a replacement for repo-local schemas.
- Not a SLSA provenance attestation generator.
- Not a blocking gate for any workflow.
