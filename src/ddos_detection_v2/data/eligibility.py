"""Bounded aggregate row eligibility accounting for preprocessing runs."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from typing import Any

from .containment import CONTAINMENT_POLICY_SHA256, CONTAINMENT_POLICY_VERSION


class EligibilityAccumulator:
    """Count each routed row once without retaining row identifiers or features."""

    def __init__(self) -> None:
        self._counts: Counter[tuple[str, str, str, str, str, str]] = Counter()

    def record(self, row: Any) -> None:
        metadata = row.metadata
        part = str(metadata.get("assigned_partition", row.partition))
        binary = "BENIGN" if row.target == 0 else "ATTACK" if row.target == 1 else "UNKNOWN"
        raw = row.raw_label
        raw_attack = raw if row.target == 1 else ""
        disposition = "eligible" if row.eligible else "excluded"
        reason = "eligible" if row.eligible else (row.exclusion_reason or "excluded")
        key = (str(metadata.get("fold_id", "")), part, binary, raw, raw_attack, reason)
        self._counts[key] += 1

    def rows(self) -> list[dict[str, str | int]]:
        out = []
        for (fold, partition, binary, raw, raw_attack, reason), count in sorted(self._counts.items()):
            disposition = "eligible" if reason == "eligible" else "excluded"
            out.append({
                "fold_id": fold, "partition": partition, "binary_class": binary,
                "raw_label": raw, "raw_attack_label": raw_attack,
                "disposition": disposition, "exclusion_reason": reason, "rows": count,
            })
        self.assert_conserved()
        return out

    def assert_conserved(self) -> None:
        by_partition: Counter[tuple[str, str]] = Counter()
        for (fold, partition, _binary, _raw, _attack, _reason), count in self._counts.items():
            by_partition[(fold, partition)] += count
        if sum(by_partition.values()) != sum(self._counts.values()):
            raise AssertionError("eligibility report does not conserve input rows")
        by_class: Counter[tuple[str, str, str]] = Counter()
        by_raw: Counter[tuple[str, str, str]] = Counter()
        for (fold, partition, binary, raw, _attack, _reason), count in self._counts.items():
            by_class[(fold, partition, binary)] += count
            by_raw[(fold, partition, raw)] += count
        if sum(by_class.values()) != sum(self._counts.values()) or sum(by_raw.values()) != sum(self._counts.values()):
            raise AssertionError("eligibility binary/raw-label totals do not conserve input rows")

    def provenance(self) -> dict[str, Any]:
        rows = self.rows()
        canonical = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode("utf-8")
        total = sum(int(r["rows"]) for r in rows)
        partition_totals: Counter[tuple[str, str]] = Counter()
        class_totals: Counter[tuple[str, str, str]] = Counter()
        raw_totals: Counter[tuple[str, str, str]] = Counter()
        disposition_totals: Counter[tuple[str, str, str]] = Counter()
        reason_totals: Counter[tuple[str, str, str, str]] = Counter()
        for row in rows:
            n = int(row["rows"])
            fold, part = str(row["fold_id"]), str(row["partition"])
            partition_totals[(fold, part)] += n
            class_totals[(fold, part, str(row["binary_class"]))] += n
            raw_totals[(fold, part, str(row["raw_label"]))] += n
            disposition_totals[(fold, part, str(row["disposition"]))] += n
            reason_totals[(fold, part, str(row["exclusion_reason"]), str(row["disposition"]))] += n
        checks = {
            "partition_rows_conserved": sum(partition_totals.values()) == total,
            "binary_class_rows_conserved": sum(class_totals.values()) == total,
            "raw_label_rows_conserved": sum(raw_totals.values()) == total,
            "eligible_excluded_rows_conserved": sum(disposition_totals.values()) == total,
            "exclusive_reason_rows_conserved": sum(reason_totals.values()) == total,
        }
        if not all(checks.values()):
            raise AssertionError("eligibility aggregate row/class/raw-label conservation failed")
        return {
            "policy_version": CONTAINMENT_POLICY_VERSION,
            "policy_sha256": CONTAINMENT_POLICY_SHA256,
            "aggregate_rows": rows,
            "aggregate_sha256": hashlib.sha256(canonical).hexdigest(),
            "total_rows": total,
            "conservation_checks": checks,
            "contains_row_identifiers": False,
        }
