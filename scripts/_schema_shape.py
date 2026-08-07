#!/usr/bin/env python3
"""Minimal, stdlib-only JSON Schema (draft 2020-12 subset) shape checker.

Enforces exactly two classes of constraint that hand-rolled field-by-field
validators tend to silently drop: ``additionalProperties: false`` rejection
and basic type/length/format correctness for fields that ARE present.

Deliberately does NOT enforce ``required`` or ``enum`` — those stay owned by
each validator's own domain-specific gates, so violation gates and counts
stay stable and this layer never double-reports something already caught.
This exists to close the schema/implementation-drift class of bug: a
hand-written validator silently accepting input its own published JSON
Schema would reject (unknown keys, wrong types, malformed timestamps),
which is invisible from reading either file in isolation.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

_JSON_TYPE_MAP: dict[str, type | tuple[type, ...]] = {
    "string": str,
    "object": dict,
    "array": list,
    "null": type(None),
}


def _matches_type(value: Any, json_type: str) -> bool:
    if json_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if json_type == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if json_type == "boolean":
        return isinstance(value, bool)
    expected = _JSON_TYPE_MAP.get(json_type)
    return expected is not None and isinstance(value, expected)


def _check_format(value: str, fmt: str, path: str) -> str | None:
    if fmt == "date-time":
        try:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return f"{path}: '{value}' is not a valid date-time"
    return None


def _check_value(value: Any, schema: dict[str, Any], path: str) -> list[str]:
    messages: list[str] = []
    schema_type = schema.get("type")
    allowed_types = schema_type if isinstance(schema_type, list) else (
        [schema_type] if schema_type else []
    )

    if allowed_types:
        if not any(_matches_type(value, t) for t in allowed_types):
            messages.append(
                f"{path}: expected type {'/'.join(allowed_types)}, got "
                f"{type(value).__name__}"
            )
            return messages  # further checks assume a correctly-typed value

    if isinstance(value, str):
        min_length = schema.get("minLength")
        if min_length is not None and len(value) < min_length:
            messages.append(
                f"{path}: length {len(value)} below minLength {min_length}"
            )
        fmt = schema.get("format")
        if fmt:
            fmt_msg = _check_format(value, fmt, path)
            if fmt_msg:
                messages.append(fmt_msg)

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        minimum = schema.get("minimum")
        if minimum is not None and value < minimum:
            messages.append(f"{path}: value {value} below minimum {minimum}")

    if isinstance(value, dict) and schema.get("type") == "object":
        messages.extend(check_schema_shape(value, schema, path))

    if isinstance(value, list) and schema.get("type") == "array":
        item_schema = schema.get("items")
        if item_schema:
            for i, item in enumerate(value):
                messages.extend(_check_value(item, item_schema, f"{path}[{i}]"))

    return messages


def check_schema_shape(
    payload: Any, schema: dict[str, Any], path: str = ""
) -> list[str]:
    """Return human-readable shape-violation messages for ``payload``.

    Recursively checks ``additionalProperties: false``, declared ``type``,
    ``minLength``, ``minimum``, and ``format: date-time`` for whatever keys
    are actually present. Presence/required-ness and enum membership are
    intentionally out of scope — see module docstring.
    """
    if not isinstance(payload, dict):
        return []

    messages: list[str] = []
    properties = schema.get("properties", {})

    if schema.get("additionalProperties") is False:
        unknown = set(payload) - set(properties)
        for key in sorted(unknown):
            label = f"{path}.{key}" if path else key
            messages.append(f"{label}: unknown property not permitted by schema")

    for key, subschema in properties.items():
        if key not in payload:
            continue
        label = f"{path}.{key}" if path else key
        messages.extend(_check_value(payload[key], subschema, label))

    return messages
