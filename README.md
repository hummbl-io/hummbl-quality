# hummbl-quality

HUMMBL quality gates and validation tooling

## Overview

This repository is part of the HUMMBL governed AI agent infrastructure.

## Validate receipts

From the repository root, run the JSON receipt commands with Python 3.11 or
later. Both use only the standard library.

```sh
python scripts/validate_attribution_receipt.py --strict fixtures/attribution/valid_declared_attribution.json
python scripts/validate_review_independence.py --strict fixtures/review_independence/valid_declared_independent.json
```

Each command prints a JSON report with `valid`, `error_count`, `warning_count`
and `violations`. Use `--strict` in automation.

| Receipt input | Default exit | Exit with `--strict` |
| --- | --- | --- |
| Valid receipt | 0 | 0 |
| Parsed JSON with schema or policy errors | 0 | 1 |
| Unreadable file or JSON input error | 2 | 2 |

The commands require UTF-8 JSON with unique field names in each object and
finite numbers. Input errors produce a `G-RECEIPT-INPUT` violation without
copying the file path or input text. Schema and policy reports can include
field names and values. Keep those reports private when working with
sensitive data.

Validate the original file before converting it to a dictionary. A dictionary
cannot preserve repeated fields. These checks assess the submitted evidence
and do not authenticate its author or grant merge approval.

## Check governance and run tests

In a virtual environment, install the declared dependencies for the YAML
governance validator (`jsonschema`) and the test suite (`pytest`).

```sh
python -m pip install -e ".[test]"
python scripts/validate_governance_yml.py --strict hummbl.repo.yaml
python -m pytest tests/
```

[Report security concerns privately](SECURITY.md).

## Status

v0.1 - Initial governance artifact stack per HUMMBL Repo Standard v0.1.

## License

MIT. See [LICENSE](LICENSE).
