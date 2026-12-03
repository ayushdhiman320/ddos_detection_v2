"""Strict, reversible normalization for CIC-DDoS CSV column headers."""

from __future__ import annotations

import re
from collections.abc import Sequence


class SchemaError(ValueError):
    pass


def normalize_column_name(name: str) -> str:
    """Trim and collapse header whitespace; retain spelling/case otherwise."""
    return re.sub(r"\s+", " ", name.strip())


def normalize_headers(headers: Sequence[str]) -> tuple[list[str], dict[str, str]]:
    canonical: list[str] = []
    source_map: dict[str, str] = {}
    for original in headers:
        key = normalize_column_name(original)
        if not key:
            raise SchemaError("blank column name after whitespace normalization")
        if key in source_map:
            raise SchemaError(
                f"duplicate/colliding schema columns normalize to {key!r}: "
                f"{source_map[key]!r} and {original!r}"
            )
        canonical.append(key)
        source_map[key] = original
    return canonical, source_map


def validate_required_columns(headers: Sequence[str], required: Sequence[str]) -> None:
    missing = sorted(set(required) - set(headers))
    if missing:
        raise SchemaError(f"missing required columns: {missing}")


def validate_schema(headers: Sequence[str], expected: Sequence[str]) -> None:
    validate_required_columns(headers, expected)
    unexpected = sorted(set(headers) - set(expected))
    if unexpected:
        raise SchemaError(f"unexpected columns not in the configured schema: {unexpected}")
