"""Validate runtime aggregate support against an independent audit reference."""

from __future__ import annotations

from collections import Counter
from typing import Any


class SupportReferenceError(ValueError):
    pass


def verify_support_reference(eligibility_report: dict[str, Any], reference: dict[str, Any], *, fold_id: str) -> dict[str, Any]:
    """Fail closed unless observed row/class/raw-label counts match audit expectations.

    The reference is an external, reviewed aggregate. Observed values are always
    computed from the current streaming pass and are returned separately.
    """
    if reference.get("fold_id") != fold_id:
        raise SupportReferenceError("support reference fold ID does not match the selected manifest")
    expected_parts = reference.get("partitions")
    if not isinstance(expected_parts, dict) or not expected_parts:
        raise SupportReferenceError("support reference has no partition expectations")
    aggregate_rows = eligibility_report.get("aggregate_rows")
    if not isinstance(aggregate_rows, list):
        raise SupportReferenceError("runtime eligibility report has no aggregate rows")

    observed: dict[str, dict[str, Any]] = {}
    for partition, expected in expected_parts.items():
        rows = [r for r in aggregate_rows if r.get("fold_id") == fold_id and r.get("partition") == partition]
        assigned = sum(int(r["rows"]) for r in rows)
        eligible = sum(int(r["rows"]) for r in rows if r.get("disposition") == "eligible")
        excluded = sum(int(r["rows"]) for r in rows if r.get("disposition") == "excluded")
        binary: Counter[str] = Counter()
        raw: Counter[str] = Counter()
        for row in rows:
            if row.get("disposition") != "eligible":
                continue
            n = int(row["rows"])
            binary[str(row["binary_class"])] += n
            raw_name = str(row.get("raw_attack_label", ""))
            if raw_name:
                raw[raw_name] += n
        actual = {
            "assigned_rows": assigned,
            "eligible_rows": eligible,
            "excluded_rows": excluded,
            "eligible_binary_class_rows": dict(sorted(binary.items())),
            "eligible_raw_attack_label_rows": dict(sorted(raw.items())),
        }
        for key, actual_value in actual.items():
            expected_value = expected.get(key)
            if key in {"eligible_binary_class_rows", "eligible_raw_attack_label_rows"}:
                expected_value = dict(sorted((expected_value or {}).items()))
            if actual_value != expected_value:
                raise SupportReferenceError(
                    f"support reference mismatch for {partition}.{key}: expected {expected_value!r}, observed {actual_value!r}"
                )
        observed[partition] = actual
    return {
        "reference_id": reference.get("reference_id", ""),
        "source_report": reference.get("source_report", ""),
        "fold_id": fold_id,
        "matched": True,
        "observed_partitions": observed,
    }
