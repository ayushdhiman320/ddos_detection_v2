"""Split-plan and fitted-state diagnostics; does not access source CSVs."""

from __future__ import annotations

import csv
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .partitions import parse_timestamp


def candidate_inner_split_from_temporal_report(
    report_csv: str | Path, *, outer_cutoff_utc: str, fit_fraction: float = 0.85
) -> dict[str, Any]:
    if not 0 < fit_fraction < 1:
        raise ValueError("fit_fraction must be strictly between 0 and 1")
    cutoff = parse_timestamp(outer_cutoff_utc)
    blocks: list[dict[str, Any]] = []
    with Path(report_csv).open("r", encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row.get("scope") != "ALL":
                continue
            ts = parse_timestamp(row["bucket_start_utc"])
            if ts.date() != cutoff.date() or ts >= cutoff:
                continue
            labels = json.loads(row["raw_label_counts_json"])
            blocks.append({"timestamp": ts, "rows": int(row["rows_with_valid_timestamp"]), "labels": labels})
    if not blocks:
        raise ValueError("no eligible November temporal blocks found in report")
    total = sum(b["rows"] for b in blocks)
    target = total * fit_fraction
    # Select the closest legal 5-minute edge without splitting a block.
    cumulative = [0]
    for block in blocks:
        cumulative.append(cumulative[-1] + block["rows"])
    boundary_index = min(range(len(cumulative)), key=lambda i: (abs(cumulative[i] - target), i))
    boundary = blocks[boundary_index]["timestamp"] if boundary_index < len(blocks) else cutoff
    fit_counts: Counter[str] = Counter()
    val_counts: Counter[str] = Counter()
    fit_rows = val_rows = 0
    for block in blocks:
        dest = fit_counts if block["timestamp"] < boundary else val_counts
        row_count = 0
        for label, count in block["labels"].items():
            dest[label] += int(count)
            row_count += int(count)
        if dest is fit_counts:
            fit_rows += row_count
        else:
            val_rows += row_count
    fit_attack_types = {k for k, v in fit_counts.items() if k not in {"BENIGN", "ATTACK"} and v}
    val_attack_types = {k for k, v in val_counts.items() if k not in {"BENIGN", "ATTACK"} and v}
    all_attack_types = fit_attack_types | val_attack_types
    return {
        "report_source": str(Path(report_csv)),
        "status": "candidate_not_frozen",
        "strategy": "single_chronological_5min_block_boundary_closest_to_target",
        "fit_fraction_target": fit_fraction,
        "outer_cutoff_utc": cutoff.isoformat(),
        "candidate_inner_validation_start_utc": boundary.isoformat(),
        "total_rows_in_current_outer_training_interval": total,
        "target_fit_rows": target,
        "inner_fit_rows": fit_rows,
        "inner_validation_rows": val_rows,
        "actual_fit_fraction": fit_rows / total,
        "inner_fit_raw_label_counts": dict(fit_counts),
        "inner_validation_raw_label_counts": dict(val_counts),
        "attack_labels_in_fit": sorted(fit_attack_types),
        "attack_labels_in_validation": sorted(val_attack_types),
        "attack_labels_missing_from_validation": sorted(all_attack_types - val_attack_types),
        "attack_labels_missing_from_fit": sorted(all_attack_types - fit_attack_types),
        "assessment": "insufficient raw attack-type coverage for a single-cutoff model-selection partition; evaluate grouped temporal-block alternative before freezing",
        "near_boundary_flow_id_audit": "not performed; candidate boundary is not frozen",
        "sequence_note": "boundary aligns to a 5-minute block; causal windows must be built after split and must not cross partitions",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
    }
