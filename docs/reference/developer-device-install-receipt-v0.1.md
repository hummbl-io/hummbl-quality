# Developer Device Install Receipt v0.1

**Status:** v0.1
**Steward:** HUMMBL Research Institute
**Scope:** Admission control for broad agent tooling on local execution devices

## 1. Purpose

A `developer_device_install_receipt` is a required artifact that must be present
and valid **before** broad agent tooling is enabled on a local execution device
(developer workstation, laptop, or other local runtime). It records who installed
the agent toolchain, from where, with what verification, for what scope, and the
outcome of human review.

Without a valid receipt, the device is treated as **not ready** for broad agent
tooling. Broad rollout is denied by default and escalated to the operator.

## 2. Required fields

| Field | Type | Required | Allowed values / format |
|-------|------|----------|--------------------------|
| `receipt_id` | string | yes | Unique identifier, e.g. `dir-<uuid hex>` |
| `platform` | string | yes | `darwin` \| `linux` \| `windows` |
| `installer_source` | string | yes | `homebrew` \| `scoop` \| `winget` \| `nix` \| `manual` |
| `installer_url` | string | yes | Absolute URL the installer was fetched from |
| `verification_hashes` | object | yes | Must contain at least `sha256` (hex, lowercase, 64 chars) |
| `scope` | string | yes | `agent` \| `device` \| `user` |
| `date` | string | yes | ISO 8601 date (`YYYY-MM-DD`) of the install |
| `review_outcome` | string | yes | `approved` \| `rejected` \| `pending` |
| `reviewer` | string | yes | Human reviewer identity (name or handle) |

### 2.1 Field semantics

- **`platform`** — the operating system family the device runs. `darwin` covers
  macOS; `linux` covers any Linux distribution; `windows` covers Windows 10/11.
- **`installer_source`** — the package manager or distribution channel used.
  `manual` covers a direct download executed outside a package manager.
- **`installer_url`** — the canonical URL the installer artifact was retrieved
  from. Must be the exact URL used, not a landing page.
- **`verification_hashes`** — a map of algorithm name to hex digest. `sha256` is
  mandatory; additional algorithms (e.g. `sha512`) are optional but encouraged.
  The hash is computed over the installer artifact as fetched, before execution.
- **`scope`** — the blast radius of the install: `agent` (a single agent
  runtime), `device` (all agents on the device), `user` (all processes under a
  single OS user).
- **`date`** — the calendar date the install was performed, in the device's
  local timezone, ISO 8601 `YYYY-MM-DD`.
- **`review_outcome`** — the result of human review. Only `approved` admits the
  device to broad tooling; `pending` and `rejected` both block rollout.
- **`reviewer`** — the approving human per CONSTITUTION.md §2. A non-empty
  string identifying the human principal (e.g. `Reuben Bowlby`).
- **`receipt_id`** — a stable unique identifier for the receipt. Recommended
  format: `dir-` followed by a UUID hex string.

## 3. Validation checklist for local install readiness

A device is considered **ready for broad agent tooling** only when **every**
item below passes. Validation is performed by the admission gate before
enabling broad tooling.

1. **Receipt present** — a `developer_device_install_receipt` file exists for the
   device and is locatable via the configured receipts path.
2. **Schema valid** — the receipt validates against
   `schemas/developer-device-install-receipt-v0.1.json` with no errors.
3. **All required fields populated** — `platform`, `installer_source`,
   `installer_url`, `verification_hashes`, `scope`, `date`, `review_outcome`,
   `reviewer`, and `receipt_id` are all present and non-empty.
4. **`platform` matches device** — the `platform` value matches the actual OS
   family reported by the device.
5. **`installer_source` recognized** — the value is one of `homebrew`, `scoop`,
   `winget`, `nix`, or `manual`.
6. **`installer_url` resolvable** — the URL is well-formed (absolute, `https` or
   `file` scheme) and points at the installer artifact actually used.
7. **`verification_hashes.sha256` present and matches** — a `sha256` digest is
   present, is a 64-character lowercase hex string, and matches a digest
   recomputed over the installer artifact (when the artifact is available for
   re-verification).
8. **`scope` recognized** — the value is `agent`, `device`, or `user`, and is
   appropriate for the rollout being requested.
9. **`date` valid and recent** — the date parses as ISO 8601 and is not in the
   future relative to the validation time.
10. **`review_outcome` is `approved`** — the outcome is exactly `approved`.
    `pending` or `rejected` blocks admission.
11. **`reviewer` is a human principal** — the reviewer field names a human (not
    an agent self-approval), consistent with CONSTITUTION.md §2 and §3
    (human authority invariant).
12. **`receipt_id` unique** — the identifier is not shared by any other receipt
    in the receipts chain.

If all twelve checks pass, the device is **admitted** and broad agent tooling may
be enabled. If any check fails, the device is **denied** and the fallback path in
§4 applies.

## 4. Fallback path when receipt is missing or incomplete

Admission is **deny by default**. When the receipt is missing, incomplete, or
fails any validation checklist item:

1. **Deny broad tooling** — do not enable broad agent tooling on the device. The
   device remains in a restricted state limited to read-only and self-diagnostic
   operations.
2. **Record the denial** — log the denial reason (which checklist item failed,
   or `receipt_missing`) with the device identifier and timestamp.
3. **Escalate to operator** — surface the denial to the human operator for
   remediation. The operator must either:
   - produce a complete, valid receipt (re-run the install and review), or
   - explicitly waive the requirement via a KRINEIA receipt documenting the
     exception and the approving human (per CONSTITUTION.md §3, no agent may
     self-authorize this waiver).
4. **No silent bypass** — agents must not auto-generate, auto-approve, or
   self-sign a receipt to satisfy the gate. A receipt with `reviewer` set to an
   agent identity is invalid by checklist item 11.
5. **Retry after remediation** — once a valid receipt is produced (or a
   documented waiver is recorded), re-run the validation checklist. Admission
   is granted only on a full pass.

## 5. Examples

### 5.1 Valid receipt (approved, macOS, homebrew)

```json
{
  "receipt_id": "dir-4f3a9c1b-7e2d-4a1f-bb88-2c9e1d7a3f04",
  "platform": "darwin",
  "installer_source": "homebrew",
  "installer_url": "https://github.com/hummbl-dev/hummbl-agent/releases/download/v0.1.0/hummbl-agent-darwin.tar.gz",
  "verification_hashes": {
    "sha256": "9e86d5b62e1a3c8f2b0c6a9e5f4d3c2b1a0987654321abcdef0123456789abcd"
  },
  "scope": "device",
  "date": "2026-07-04",
  "review_outcome": "approved",
  "reviewer": "Reuben Bowlby"
}
```

### 5.2 Valid receipt (approved, Linux, nix)

```json
{
  "receipt_id": "dir-1a2b3c4d-5e6f-7a8b-9c0d-e1f2a3b4c5d6",
  "platform": "linux",
  "installer_source": "nix",
  "installer_url": "https://github.com/hummbl-dev/hummbl-agent/releases/download/v0.1.0/hummbl-agent-linux.tar.gz",
  "verification_hashes": {
    "sha256": "abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789",
    "sha512": "cf83e1357eefb8bdf1542850d66d8007d620e4050b5715dc83f4a921d36ce9ce47d0d13c5d85f2b0ff8318d2877eec2f63b931bd47417a81a538327af927da3e"
  },
  "scope": "user",
  "date": "2026-07-03",
  "review_outcome": "approved",
  "reviewer": "Reuben Bowlby"
}
```

### 5.3 Invalid receipt (missing `review_outcome`)

This receipt is missing the required `review_outcome` field and fails checklist
item 3 and 10. It must be denied per the fallback path.

```json
{
  "receipt_id": "dir-bad-0001",
  "platform": "windows",
  "installer_source": "winget",
  "installer_url": "https://github.com/hummbl-dev/hummbl-agent/releases/download/v0.1.0/hummbl-agent-windows.zip",
  "verification_hashes": {
    "sha256": "1111222233334444555566667777888899990000aaaabbbbccccddddeeeeffff"
  },
  "scope": "agent",
  "date": "2026-07-04",
  "reviewer": "Reuben Bowlby"
}
```

### 5.4 Denied receipt (pending review)

A receipt with `review_outcome: "pending"` is schema-valid but fails checklist
item 10. Broad tooling is denied and the operator is escalated to.

```json
{
  "receipt_id": "dir-pending-0002",
  "platform": "darwin",
  "installer_source": "manual",
  "installer_url": "https://internal.hummbl.dev/agent/v0.1.0/hummbl-agent-darwin.tar.gz",
  "verification_hashes": {
    "sha256": "222233334444555566667777888899990000aaaabbbbccccddddeeeeffff0000"
  },
  "scope": "device",
  "date": "2026-07-04",
  "review_outcome": "pending",
  "reviewer": "Reuben Bowlby"
}
```

## 6. Relationship to governance

- This receipt is an admission-control artifact, not a KRINEIA chain receipt. It
  does not by itself mutate durable governance state.
- A waiver of the receipt requirement (fallback path §4.3) **is** a
  receipt-triggering change per KRINEIA.md and must be recorded as a KRINEIA
  receipt.
- Human authority over admission is protected by CONSTITUTION.md §3 (no agent
  may self-authorize durable state changes) and enforced by checklist item 11.

## 7. Versioning

This specification follows the HUMMBL Repo Standard versioning. The
`-v0.1` suffix on the filename and schema denotes the schema version. Breaking
changes require a new versioned file (e.g. `-v0.2`) and a KRINEIA receipt.
