#!/usr/bin/env python3
"""Read-only chunked Phase 5 support audit for Protocol A binary folds.

Reads only Timestamp, Flow Duration, and Label from the seven November 3 CSVs.
It emits aggregate counts and never persists source rows.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import traceback
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ddos_detection_v2.data.support_audit import (  # noqa: E402
    Interval, RoutingIntervals, assign_timestamp, evaluate_two_scenario_containment,
)

SOURCE_DIR = Path("CSV-03-11/03-11")
EXPECTED_FILES = {"LDAP.csv", "MSSQL.csv", "NetBIOS.csv", "Portmap.csv", "Syn.csv", "UDP.csv", "UDPLag.csv"}
COLS = ["Timestamp", "Flow Duration", "Label"]
PARTS = ["inner_fit", "embargo", "inner_validation", "outer_validation", "excluded", "invalid_timestamp"]


def utc(value: str) -> datetime:
    t = pd.Timestamp(value)
    if t.tzinfo is None:
        t = t.tz_localize("UTC")
    return t.tz_convert("UTC").to_pydatetime()


def interval_list(items: list[dict]) -> tuple[Interval, ...]:
    return tuple(Interval(utc(x["start_utc"]), utc(x["end_utc"])) for x in items)


def make_routing(manifest: dict, outer_end: datetime) -> RoutingIntervals:
    return RoutingIntervals(
        fit=interval_list(manifest["inner_fit_intervals"]),
        embargo=interval_list(manifest["embargo_intervals"]),
        validation=interval_list(manifest["inner_validation_intervals"]),
        outer_cutoff=utc(manifest["outer_cutoff_utc"]), outer_end=outer_end,
    )


def load_manifests(directory: Path) -> list[dict]:
    paths = sorted(directory.glob("coverage_priority_3fold-fold-*.json"))
    if len(paths) != 3:
        raise ValueError(f"expected exactly 3 approved-candidate manifests, found {len(paths)}")
    docs = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
    if any(d.get("protocol_id") != "protocol_a_binary" for d in docs):
        raise ValueError("only Protocol A binary manifests are allowed")
    if any(d.get("approval_checks", {}).get("owner_approved") is not True for d in docs):
        raise ValueError("each candidate must retain owner_approved=true provenance")
    if len({d["outer_cutoff_utc"] for d in docs}) != 1:
        raise ValueError("folds must preserve the same outer cutoff")
    return sorted(docs, key=lambda d: d["fold_id"])


def frame_records(frame: pd.DataFrame, routing: RoutingIntervals, benign: str, attacks: set[str]) -> tuple[Counter, Counter, Counter, Counter, int, int, int]:
    """Return aggregate partition/disposition/support/boundary counters for one chunk."""
    counts: Counter = Counter()
    support: Counter = Counter()  # (partition, phase, support_type, label)
    boundaries: Counter = Counter()  # (partition, boundary, reason, metric)
    raw_unknown: Counter = Counter()  # (partition, raw_label)
    malformed = invalid_duration = unexpected_date = 0
    for ts_raw, duration_raw, label_raw in frame[COLS].itertuples(index=False, name=None):
        raw = "" if pd.isna(label_raw) else str(label_raw)
        label = raw.strip()
        benign_row = label == benign
        attack_row = label in attacks
        known = benign_row or attack_row
        ts = pd.to_datetime(ts_raw, utc=True, errors="coerce")
        if pd.isna(ts):
            partition, interval = "invalid_timestamp", None
            malformed += 1
        else:
            when = ts.to_pydatetime()
            if ts.strftime("%Y-%m-%d") != "2018-11-03":
                unexpected_date += 1
            partition, interval = assign_timestamp(when, routing)
        try:
            duration = float(duration_raw)
            valid = math.isfinite(duration) and duration >= 0
        except (TypeError, ValueError):
            duration, valid = math.nan, False
        result = None
        if not valid:
            invalid_duration += 1
        elif interval is not None and partition in {"inner_fit", "inner_validation", "outer_validation"}:
            result = evaluate_two_scenario_containment(when, duration, interval)

        counts[(partition, "assigned")] += 1
        if benign_row:
            support[(partition, "before", "binary", "BENIGN")] += 1
        elif attack_row:
            support[(partition, "before", "binary", "ATTACK")] += 1
            support[(partition, "before", "raw_attack", raw)] += 1
        else:
            counts[(partition, "unknown_label")] += 1
            raw_unknown[(partition, raw)] += 1

        if partition in {"inner_fit", "inner_validation"}:
            if not valid:
                disposition = "excluded_invalid_duration"
            elif not known:
                disposition = "excluded_unknown_label"
            elif result is not None and result.eligible:
                disposition = "retained"
                target = "BENIGN" if benign_row else "ATTACK"
                support[(partition, "after", "binary", target)] += 1
                if attack_row:
                    support[(partition, "after", "raw_attack", raw)] += 1
            else:
                disposition = "excluded_boundary_containment"
            counts[(partition, disposition)] += 1
        elif partition == "outer_validation":
            counts[(partition, "diagnostic_assessed")] += 1
            if valid and result is not None and result.eligible:
                counts[(partition, "diagnostic_contained")] += 1
            elif valid and result is not None:
                counts[(partition, "diagnostic_boundary_excluded")] += 1
        else:
            counts[(partition, "excluded_by_design")] += 1

        if result is not None and not result.eligible:
            key = (partition, result.primary_boundary, result.primary_reason)
            boundaries[(key, "unique_crossing")] += 1
            if known and partition in {"inner_fit", "inner_validation"}:
                boundaries[(key, "known_model_excluded")] += 1
            if not known:
                boundaries[(key, "unknown_label_crossing")] += 1
            if not result.start_scenario_contained:
                boundaries[(key, "start_failed_nonexclusive")] += 1
            if not result.completion_scenario_contained:
                boundaries[(key, "completion_failed_nonexclusive")] += 1
    return counts, support, boundaries, raw_unknown, malformed, invalid_duration, unexpected_date


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def run(args: argparse.Namespace) -> int:
    dataset = Path(args.dataset_root).resolve()
    source_dir = dataset / SOURCE_DIR
    files = sorted(source_dir.glob("*.csv"))
    if {p.name for p in files} != EXPECTED_FILES:
        raise ValueError("November 3 source allowlist mismatch; expected exactly LDAP, MSSQL, NetBIOS, Portmap, Syn, UDP, UDPLag CSVs")
    out = Path(args.output_dir).resolve()
    if out == dataset or dataset in out.parents:
        raise ValueError("output directory must be outside dataset root")
    out.mkdir(parents=True, exist_ok=False)
    manifests = load_manifests(Path(args.manifest_dir))
    outer_end = utc("2018-11-04T00:00:00Z")
    route = {d["fold_id"]: make_routing(d, outer_end) for d in manifests}
    config = json.loads(Path(args.feature_config).read_text(encoding="utf-8"))
    benign = config["labels"]["benign_raw_label"]
    attacks = set(config["labels"]["known_attack_labels"])
    all_counts: dict[str, Counter] = {fold: Counter() for fold in route}
    all_support: Counter = Counter()
    all_boundaries: Counter = Counter()
    all_unknown: Counter = Counter()
    file_rows = []
    source_rows = 0
    started = datetime.now(timezone.utc).isoformat()
    partial_error = None
    try:
        for path in files:
            before = path.stat()
            totals = Counter()
            for chunk in pd.read_csv(path, usecols=COLS, chunksize=args.chunksize, keep_default_na=False, low_memory=False):
                source_rows += len(chunk)
                totals["rows"] += len(chunk)
                for fold_id, routing in route.items():
                    c, s, b, u, malformed, invalid, unexpected = frame_records(chunk, routing, benign, attacks)
                    all_counts[fold_id].update(c)
                    all_support.update({(fold_id, *key): n for key, n in s.items()})
                    all_boundaries.update({(fold_id, *key): n for key, n in b.items()})
                    all_unknown.update({(fold_id, *key): n for key, n in u.items()})
                    # These are source-level data-quality counts, so count once
                    # despite routing each chunk through all three folds.
                    if fold_id == sorted(route)[0]:
                        totals["malformed"] += malformed
                        totals["invalid_duration"] += invalid
                        totals["unexpected_date"] += unexpected
            after = path.stat()
            file_rows.append({"relative_path": path.relative_to(dataset).as_posix(), "bytes_before": before.st_size, "mtime_ns_before": before.st_mtime_ns,
                              "rows": totals["rows"], "malformed_timestamps": totals["malformed"],
                              "invalid_durations": totals["invalid_duration"],
                              "unexpected_timestamp_dates": totals["unexpected_date"],
                              "bytes_after": after.st_size, "mtime_ns_after": after.st_mtime_ns,
                              "source_stat_unchanged": before.st_size == after.st_size and before.st_mtime_ns == after.st_mtime_ns})
    except Exception as exc:
        partial_error = f"{type(exc).__name__}: {exc}"
        (out / "partial_error.log").write_text(traceback.format_exc(), encoding="utf-8")

    part_rows = []
    dispositions = []
    conservation = {}
    for fold_id, c in all_counts.items():
        assigned = sum(c[(part, "assigned")] for part in PARTS)
        model_dispositions = sum(c[(part, disp)] for part in ("inner_fit", "inner_validation") for disp in ("retained", "excluded_invalid_duration", "excluded_unknown_label", "excluded_boundary_containment"))
        conservation[fold_id] = {"source_rows": source_rows, "timestamp_partition_rows": assigned, "model_fit_validation_dispositions": model_dispositions,
                                 "conserved": assigned == source_rows and model_dispositions == c[("inner_fit", "assigned")] + c[("inner_validation", "assigned")]}
        for part in PARTS:
            row = {"fold_id": fold_id, "partition": part, "assigned_rows": c[(part, "assigned")],
                   "benign_before": all_support[(fold_id, part, "before", "binary", "BENIGN")],
                   "attack_before": all_support[(fold_id, part, "before", "binary", "ATTACK")],
                   "unknown_label_before": c[(part, "unknown_label")],
                   "retained_model_rows": c[(part, "retained")],
                   "excluded_boundary_containment_rows": c[(part, "excluded_boundary_containment")],
                   "excluded_invalid_duration_rows": c[(part, "excluded_invalid_duration")],
                   "excluded_unknown_label_rows": c[(part, "excluded_unknown_label")],
                   "excluded_by_design_rows": c[(part, "excluded_by_design")],
                   "diagnostic_contained_rows": c[(part, "diagnostic_contained")],
                   "diagnostic_boundary_excluded_rows": c[(part, "diagnostic_boundary_excluded")],
                   "row_disposition_conservation": "exclusive dispositions sum to assigned model rows"}
            part_rows.append(row)
        for (part, disposition), n in c.items():
            if disposition not in {"assigned", "unknown_label", "diagnostic_assessed"}:
                dispositions.append({"fold_id": fold_id, "partition": part, "disposition": disposition, "rows": n})

    support_rows = []
    support_keys = set(all_support)
    for fold, part, phase, support_type, label in sorted(support_keys):
        before = all_support[(fold, part, "before", support_type, label)]
        after = all_support[(fold, part, "after", support_type, label)]
        support_rows.append({"fold_id": fold, "partition": part, "support_type": support_type, "label": label,
                             "before_rows": before, "after_rows": after,
                             "containment_applied": part in {"inner_fit", "inner_validation", "outer_validation"},
                             "population_role": "model_fit_validation" if part in {"inner_fit", "inner_validation"} else "outer_diagnostic_only" if part == "outer_validation" else "not_model_population"})
    boundary_rows = []
    for (fold, (part, boundary, reason), metric), n in sorted(all_boundaries.items()):
        target = next((r for r in boundary_rows if (r["fold_id"], r["partition"], r["primary_boundary"], r["primary_reason"]) == (fold, part, boundary, reason)), None)
        if target is None:
            target = {"fold_id": fold, "partition": part, "primary_boundary": boundary, "primary_reason": reason}
            boundary_rows.append(target)
        target[metric] = n
    unknown_rows = [{"fold_id": f, "partition": p, "raw_label": label, "rows": n} for (f, p, label), n in sorted(all_unknown.items())]
    write_csv(out / "partition_counts.csv", list(part_rows[0]) if part_rows else [], part_rows)
    write_csv(out / "support_before_after.csv", list(support_rows[0]) if support_rows else ["fold_id", "partition", "support_type", "label", "before_rows", "after_rows", "containment_applied", "population_role"], support_rows)
    write_csv(out / "exclusion_by_boundary.csv", ["fold_id", "partition", "primary_boundary", "primary_reason", "unique_crossing", "known_model_excluded", "unknown_label_crossing", "start_failed_nonexclusive", "completion_failed_nonexclusive"], boundary_rows)
    write_csv(out / "row_dispositions.csv", ["fold_id", "partition", "disposition", "rows"], dispositions)
    write_csv(out / "unknown_labels.csv", ["fold_id", "partition", "raw_label", "rows"], unknown_rows)
    write_csv(out / "file_scan_summary.csv", list(file_rows[0]) if file_rows else [], file_rows)
    summary = {"schema_version": "1.0.0", "run_id": args.run_id,
               "status": "complete" if partial_error is None and len(file_rows) == 7 and all(r["source_stat_unchanged"] for r in file_rows) and all(v["conserved"] for v in conservation.values()) else "partial_failed",
               "started_utc": started, "finished_utc": datetime.now(timezone.utc).isoformat(), "chunk_rows": args.chunksize,
               "scope": "Protocol A binary only; completed-flow two-scenario containment; no fitting or training",
               "source_files_expected": sorted(EXPECTED_FILES), "source_files_scanned": len(file_rows), "source_rows": source_rows,
               "source_csvs_modified": any(not r["source_stat_unchanged"] for r in file_rows),
               "row_conservation_by_fold": conservation, "partial_error": partial_error,
               "folds": [{"fold_id": d["fold_id"], "manifest_id": d["manifest_id"], "fit": d["inner_fit_intervals"], "embargo": d["embargo_intervals"], "validation": d["inner_validation_intervals"]} for d in manifests],
               "policy": {"start_scenario": "[Timestamp, Timestamp + Flow Duration]", "completion_scenario": "[Timestamp - Flow Duration, Timestamp]", "partition_bounds": "half-open; timestamp routed first; flow endpoints must remain strictly before exclusive end", "zero_duration": "eligible at inclusive partition start after timestamp routing", "boundary_counts": "primary crossing reason is unique per row; scenario failure columns are nonexclusive", "raw_labels": "preserved as exact source strings in aggregate support"},
               "limitations": ["event-time semantics and timezone interpretation remain unresolved", "audit does not establish feature availability time, statistical independence, or Flow ID disjointness", "fold counts overlap because rolling fit intervals reuse rows", "no source rows or identifiers are written"],
               "outputs": ["audit_summary.json", "partition_counts.csv", "support_before_after.csv", "exclusion_by_boundary.csv", "row_dispositions.csv", "unknown_labels.csv", "file_scan_summary.csv", "audit_output_schema_v1.json"]}
    schema_path = Path(args.schema_file)
    (out / "audit_output_schema_v1.json").write_text(schema_path.read_text(encoding="utf-8"), encoding="utf-8")
    (out / "audit_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"Audit status: {summary['status']}; rows={source_rows}; files={len(file_rows)}; output={out}")
    return 0 if summary["status"] == "complete" else 1


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset-root", required=True)
    p.add_argument("--manifest-dir", default="configs/splits/approved_candidates")
    p.add_argument("--feature-config", default="configs/data/protocol_a_binary.json")
    p.add_argument("--schema-file", default="reports/dataset/phase5/completed_flow_support_schema_v1.json")
    p.add_argument("--output-dir", required=True)
    p.add_argument("--run-id", required=True)
    p.add_argument("--chunksize", type=int, default=20_000)
    args = p.parse_args()
    if args.chunksize < 1:
        p.error("--chunksize must be positive")
    try:
        return run(args)
    except Exception:
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
