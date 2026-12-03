"""Plan provisional rolling-origin folds from the existing 5-minute report only.

This script never opens dataset CSVs. All intervals are half-open and aligned to
the report's 5-minute UTC buckets. It writes aggregate fold candidates only.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPORT = ROOT / "reports/dataset/phase1/temporal_labels_nov03_20261128_001/temporal_label_blocks.csv"
DEFAULT_OUT = ROOT / "reports/dataset/phase5/rolling_origin_candidates_20261202"
OUTER_START = "2018-11-03T09:15:00+00:00"
OUTER_END = "2018-11-03T15:55:00+00:00"
ATTACK_LABELS = ("Portmap", "NetBIOS", "LDAP", "MSSQL", "UDP", "UDPLag", "Syn")


def dt(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError(f"Timestamp must include an offset: {value}")
    return parsed.astimezone(timezone.utc)


def hhmm(value: str) -> str:
    return f"2018-11-03T{value}:00+00:00"


def load_buckets(path: Path) -> list[dict]:
    buckets = []
    with path.open("r", newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        required = {"scope", "bucket_start_utc", "rows_with_valid_timestamp", "benign_rows", "attack_rows", "raw_label_counts_json"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f"Temporal report is missing columns: {sorted(required - set(reader.fieldnames or []))}")
        for row in reader:
            if row["scope"] != "ALL":
                continue
            start = dt(row["bucket_start_utc"])
            if start < dt(OUTER_START) or start >= dt(OUTER_END):
                continue
            raw = json.loads(row["raw_label_counts_json"])
            buckets.append({
                "start": start,
                "rows": int(row["rows_with_valid_timestamp"]),
                "benign": int(row["benign_rows"]),
                "attack": int(row["attack_rows"]),
                "raw": {str(k).strip(): int(v) for k, v in raw.items()},
            })
    buckets.sort(key=lambda item: item["start"])
    if not buckets:
        raise ValueError("No ALL-scope November training buckets found")
    return buckets


def aggregate(buckets: list[dict], start: str, end: str) -> dict:
    a, b = dt(start), dt(end)
    if a >= b:
        raise ValueError(f"Invalid half-open interval [{start}, {end})")
    selected = [row for row in buckets if a <= row["start"] < b]
    counts: Counter[str] = Counter()
    for row in selected:
        counts.update(row["raw"])
    return {
        "rows": sum(row["rows"] for row in selected),
        "benign": sum(row["benign"] for row in selected),
        "attack": sum(row["attack"] for row in selected),
        "raw_label_counts": dict(sorted(counts.items())),
    }


def build_candidate(name: str, description: str, fold_edges: list[tuple[str, str, str]], buckets: list[dict], total_rows: int) -> dict:
    folds = []
    union_counts: Counter[str] = Counter()
    previous_validation_end: datetime | None = None
    for index, (fit_end_hm, val_start_hm, val_end_hm) in enumerate(fold_edges, 1):
        fit_start, fit_end = OUTER_START, hhmm(fit_end_hm)
        val_start, val_end = hhmm(val_start_hm), hhmm(val_end_hm)
        if dt(fit_end) >= dt(val_start):
            raise ValueError(f"Fold {index}: fit and validation overlap or leave no embargo")
        embargo_minutes = int((dt(val_start) - dt(fit_end)).total_seconds() / 60)
        if embargo_minutes < 5 or embargo_minutes % 5:
            raise ValueError(f"Fold {index}: embargo must be at least one 5-minute block")
        if previous_validation_end and dt(val_start) < previous_validation_end:
            raise ValueError("Validation intervals must be chronologically ordered and non-overlapping")
        previous_validation_end = dt(val_end)
        fit = aggregate(buckets, fit_start, fit_end)
        embargo = aggregate(buckets, fit_end, val_start)
        validation = aggregate(buckets, val_start, val_end)
        if not fit["benign"] or not fit["attack"] or not validation["benign"] or not validation["attack"]:
            raise ValueError(f"Fold {index} does not contain both binary classes in fit and validation")
        fit_labels = set(fit["raw_label_counts"])
        val_labels = set(validation["raw_label_counts"])
        val_only = sorted((val_labels - fit_labels) - {"BENIGN"})
        union_counts.update(validation["raw_label_counts"])
        folds.append({
            "fold_id": f"{name}-fold-{index}",
            "fit_interval_utc": {"start_inclusive": fit_start, "end_exclusive": fit_end},
            "embargo_interval_utc": {"start_inclusive": fit_end, "end_exclusive": val_start},
            "validation_interval_utc": {"start_inclusive": val_start, "end_exclusive": val_end},
            "embargo_minutes": embargo_minutes,
            "fit": {**fit, "pct_of_original_november_train": round(100 * fit["rows"] / total_rows, 6)},
            "embargo": embargo,
            "validation": {**validation, "pct_of_original_november_train": round(100 * validation["rows"] / total_rows, 6)},
            "validation_only_attack_types": val_only,
            "attack_types_absent_from_validation": sorted(set(ATTACK_LABELS) - val_labels),
        })
    union_rows = sum(fold["validation"]["rows"] for fold in folds)
    return {
        "candidate_id": name,
        "status": "provisional_not_frozen",
        "description": description,
        "source": "reports/dataset/phase1/temporal_labels_nov03_20261128_001/temporal_label_blocks.csv; scope=ALL only",
        "outer_protocol_a_training_window_utc": {"start_inclusive": OUTER_START, "end_exclusive": OUTER_END},
        "original_november_training_rows": total_rows,
        "fold_count": len(folds),
        "all_intervals_half_open": True,
        "embargo_note": "At least one complete 5-minute block; not an independence guarantee.",
        "folds": folds,
        "validation_union": {
            "rows": union_rows,
            "pct_of_original_november_train": round(100 * union_rows / total_rows, 6),
            "raw_label_counts": dict(sorted(union_counts.items())),
            "attack_types_covered": sorted((set(union_counts) - {"BENIGN"})),
            "attack_types_absent": sorted(set(ATTACK_LABELS) - set(union_counts)),
            "validation_intervals_non_overlapping": True,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--temporal-report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    buckets = load_buckets(args.temporal_report)
    total = sum(row["rows"] for row in buckets)
    candidates = [
        build_candidate(
            "coverage_priority_3fold",
            "Three rolling-origin folds maximize validation raw-label coverage; fold 1 has only 5,167 fit rows, so it is a deliberate low-data, early-event generalization check.",
            [("09:55", "10:00", "10:30"), ("10:35", "10:40", "11:00"), ("11:00", "11:05", "11:40")],
            buckets, total,
        ),
        build_candidate(
            "larger_initial_fit_3fold",
            "Three later-starting folds increase initial fitting support but omit Portmap from the validation union and provide only 96 NetBIOS validation rows.",
            [("10:05", "10:10", "10:40"), ("10:45", "10:50", "11:15"), ("11:25", "11:30", "12:00")],
            buckets, total,
        ),
    ]
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=False)
    report = {
        "generated_at_local_date": "2026-12-02",
        "planning_only": True,
        "source_csvs_opened": False,
        "december_source_accessed": False,
        "all_counts_are_aggregates_from_existing_report": True,
        "timestamp_convention": "naive source times were interpreted as UTC by existing reports; confirm metadata",
        "outer_validation_tail_preserved": "2018-11-03T15:55:00+00:00 onward remains a separate Syn-focused diagnostic",
        "bucket_minutes": 5,
        "candidates": candidates,
        "selection_recommendation": "coverage_priority_3fold, subject to boundary audit; it covers all seven raw November attack labels in validation while each fold retains BENIGN and ATTACK. Fold 1 is intentionally small and should be pilot-screened as a low-data fold, not treated as representative of full-scale model training.",
        "not_frozen_reasons": ["no boundary Flow ID/flow-duration audit", "capture timestamp semantics need confirmation", "sequence-window and completed-flow causality review pending", "owner approval of exact intervals pending"],
    }
    (out / "fold_candidates.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with (out / "fold_summary.csv").open("w", newline="", encoding="utf-8") as stream:
        fields = ["candidate_id", "fold_id", "fit_start_utc", "fit_end_utc", "fit_rows", "fit_benign", "fit_attack", "fit_pct_original_train", "embargo_start_utc", "embargo_end_utc", "embargo_rows", "validation_start_utc", "validation_end_utc", "validation_rows", "validation_benign", "validation_attack", "validation_pct_original_train", "validation_only_attack_types", "attack_types_absent_from_validation"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for candidate in candidates:
            for fold in candidate["folds"]:
                writer.writerow({
                    "candidate_id": candidate["candidate_id"], "fold_id": fold["fold_id"],
                    "fit_start_utc": fold["fit_interval_utc"]["start_inclusive"], "fit_end_utc": fold["fit_interval_utc"]["end_exclusive"],
                    "fit_rows": fold["fit"]["rows"], "fit_benign": fold["fit"]["benign"], "fit_attack": fold["fit"]["attack"], "fit_pct_original_train": fold["fit"]["pct_of_original_november_train"],
                    "embargo_start_utc": fold["embargo_interval_utc"]["start_inclusive"], "embargo_end_utc": fold["embargo_interval_utc"]["end_exclusive"], "embargo_rows": fold["embargo"]["rows"],
                    "validation_start_utc": fold["validation_interval_utc"]["start_inclusive"], "validation_end_utc": fold["validation_interval_utc"]["end_exclusive"],
                    "validation_rows": fold["validation"]["rows"], "validation_benign": fold["validation"]["benign"], "validation_attack": fold["validation"]["attack"], "validation_pct_original_train": fold["validation"]["pct_of_original_november_train"],
                    "validation_only_attack_types": ";".join(fold["validation_only_attack_types"]), "attack_types_absent_from_validation": ";".join(fold["attack_types_absent_from_validation"]),
                })
    print(f"Wrote aggregate-only candidates to {out}")
    for candidate in candidates:
        union = candidate["validation_union"]
        print(candidate["candidate_id"], "folds=", candidate["fold_count"], "union_rows=", union["rows"], "attack_types=", len(union["attack_types_covered"]), "/ 7", "absent=", ",".join(union["attack_types_absent"]) or "none")
        for fold in candidate["folds"]:
            print(f"  {fold['fold_id']}: fit={fold['fit']['rows']} ({fold['fit']['pct_of_original_november_train']:.3f}%), validation={fold['validation']['rows']}, fit attack={fold['fit']['attack']}, validation attack={fold['validation']['attack']}, embargo rows={fold['embargo']['rows']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
