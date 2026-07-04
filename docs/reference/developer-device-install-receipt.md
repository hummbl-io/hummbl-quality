# Developer Device Install Receipt

Status: candidate (for admission controls and local-device hardening)
Owner: hummbl-quality

This receipt schema captures local installation risk and readiness before enabling
broader agent tooling on a developer device.

## Purpose

Reduce local supply-chain ambiguity by requiring a required evidence packet before
non-admin run modes and advanced local tooling are enabled.

## Receipt Schema

```json
{
  "title": "DeveloperDeviceInstallReceipt",
  "type": "object",
  "required": [
    "receipt_id",
    "created_at",
    "platform",
    "installer_source",
    "verification_hashes",
    "installed_tools",
    "scope",
    "review_outcome",
    "reviewer"
  ],
  "properties": {
    "receipt_id": { "type": "string", "description": "Stable receipt identifier" },
    "created_at": { "type": "string", "format": "date-time" },
    "platform": {
      "type": "object",
      "required": ["os", "arch", "host_id"],
      "properties": {
        "os": { "type": "string" },
        "arch": { "type": "string" },
        "host_id": { "type": "string", "description": "Redacted host fingerprint" }
      }
    },
    "installer_source": {
      "type": "object",
      "required": ["source_type", "source_uri", "version", "supply_chain_notes"],
      "properties": {
        "source_type": { "type": "string", "description": "installer, package, container, bootstrap script" },
        "source_uri": { "type": "string" },
        "version": { "type": "string" },
        "supply_chain_notes": { "type": "string" }
      }
    },
    "verification_hashes": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["artifact", "hash_alg", "hash_value"],
        "properties": {
          "artifact": { "type": "string" },
          "hash_alg": { "type": "string" },
          "hash_value": { "type": "string" }
        }
      }
    },
    "installed_tools": {
      "type": "array",
      "description": "Tools enabled for agent workflows on the device"
    },
    "scope": {
      "type": "object",
      "required": ["approved", "readonly_required", "allowed_paths", "restricted_paths"],
      "properties": {
        "approved": {
          "type": "boolean",
          "description": "Whether local agent tooling is approved for this device"
        },
        "readonly_required": { "type": "boolean" },
        "allowed_paths": { "type": "array", "items": { "type": "string" } },
        "restricted_paths": { "type": "array", "items": { "type": "string" } }
      }
    },
    "review_outcome": {
      "type": "string",
      "enum": ["pass", "warn", "block"]
    },
    "reviewer": { "type": "string" },
    "residual_risk": { "type": "string" },
    "next_review_after": { "type": "string", "format": "date" }
  }
}
```

## Validation Checklist

- [ ] Platform is complete and redacted (no plain serial/network IDs)
- [ ] Installer source can be retrieved and pinned to a stable URI
- [ ] At least one artifact hash is recorded for install source and first run binaries
- [ ] `scope.approved` aligns with expected operational mode
- [ ] Residual risk is recorded for any warning/block decision

## Fallback Path

- `warn`: allow limited local reads, restrict outbound actions, and require
  explicit escalation before enabling write-capable tools.
- `block`: deny broad local tooling until missing fields and hashes are completed.

## Sample Receipt

```json
{
  "receipt_id": "dev-device-receipt-2026-07-03-001",
  "created_at": "2026-07-03T14:00:00Z",
  "platform": {
    "os": "windows-11",
    "arch": "x64",
    "host_id": "redacted-device-9f2c"
  },
  "installer_source": {
    "source_type": "installer",
    "source_uri": "https://example.com/installer-v1.2.0.exe",
    "version": "1.2.0",
    "supply_chain_notes": "official publisher, checksum checked against release page"
  },
  "verification_hashes": [
    {
      "artifact": "installer.exe",
      "hash_alg": "sha256",
      "hash_value": "af1b8c...deadbeef"
    }
  ],
  "installed_tools": ["git", "python", "node", "agent-runtime-wrapper"],
  "scope": {
    "approved": true,
    "readonly_required": true,
    "allowed_paths": ["C:/Users/Owner/Projects", "C:/Users/Owner/Downloads"],
    "restricted_paths": ["C:/Users/Owner/.credentials", "C:/Users/Owner/.ssh"]
  },
  "review_outcome": "warn",
  "reviewer": "codex",
  "residual_risk": "Installer hash source is single-sig; monitor update cadence.",
  "next_review_after": "2026-07-10"
}
```

## Retention Notes

- Keep completed receipts in repo-local audit locations; avoid embedding full raw
  device identifiers in public surfaces.
- Expire stale receipts after policy period unless retained by legal/compliance
  requirement.
