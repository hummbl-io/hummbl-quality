# Implementation Receipt: developer_device_install_receipt admission control

**Receipt ID:** impl-dir-v0.1-0001
**Date:** 2026-07-04
**Implementer:** Devin (delegated software agent)
**Approving human:** Reuben Bowlby
**Issue:** #17
**Branch:** feat/devin/device-install-receipt

## Change summary

Implements issue #17 by defining `developer_device_install_receipt` as a required
admission-control artifact before enabling broad agent tooling on local
execution devices.

## Artifacts added

| Path | Purpose |
|------|---------|
| `docs/reference/developer-device-install-receipt-v0.1.md` | Receipt specification: required fields, validation checklist, fallback path, examples |
| `schemas/developer-device-install-receipt-v0.1.json` | JSON Schema (draft 2020-12) for the receipt |
| `fixtures/valid/developer-device-install-receipt.valid.json` | Valid fixture (approved, all required fields present) |
| `fixtures/invalid/developer-device-install-receipt.invalid.json` | Invalid fixture (missing required `review_outcome` field) |

## Required fields covered

- `platform` (darwin / linux / windows)
- `installer_source` (homebrew / scoop / winget / nix / manual)
- `installer_url`
- `verification_hashes` (sha256 mandatory; sha512 optional)
- `scope` (agent / device / user)
- `date` (ISO 8601)
- `review_outcome` (approved / rejected / pending)
- `reviewer` (human principal)
- `receipt_id` (unique)

## Validation checklist

Twelve-item checklist defined in §3 of the spec, covering: receipt presence,
schema validity, required-field completeness, platform match, installer source
recognition, installer URL resolvability, sha256 presence and match, scope
recognition, date validity/recency, review_outcome == approved, reviewer is a
human principal, and receipt_id uniqueness.

## Fallback path

Deny by default (§4). On missing/incomplete/failing receipt: deny broad
tooling, record the denial, escalate to the human operator, no silent bypass
(agents may not self-sign), retry after remediation. A waiver of the receipt
requirement is a KRINEIA receipt-triggering change per KRINEIA.md.

## Governance alignment

- CONSTITUTION.md §2 (human authority) — enforced by checklist item 11
  (reviewer must be a human, not an agent).
- CONSTITUTION.md §3 (no agent self-authorizes durable state changes) —
  agents may not auto-generate or auto-approve a receipt.
- KRINEIA.md — a waiver of this requirement triggers a KRINEIA receipt.
- AGENTS.md — Conventional Commits (`docs:`), branch naming
  `feat/devin/device-install-receipt`.

## Verification

- Valid fixture validates against the JSON schema.
- Invalid fixture (missing `review_outcome`) fails schema validation as
  expected (required field absent).
- No runtime code changes; stdlib-only invariant preserved.
- No secrets introduced.

## Status

Complete. Ready for human review and merge.
