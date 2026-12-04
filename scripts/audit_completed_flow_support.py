#!/usr/bin/env python3
"""Read-only chunked Phase 5 support audit for Protocol A binary folds.

Reads only Timestamp, Flow Duration, and Label from the seven November 3 CSVs.
It emits aggregate counts and never persists source rows.
"""
from __future__ import annotations

import argparse
import csv
import json
import platform
import sys
import time
import traceback
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ddos_detection_v2.data.support_audit import (  # noqa: E402
    Interval, RoutingIntervals, assign_timestamp, evaluate_two_scenario_containment,
)
from ddos_detection_v2.data.schema import normalize_headers  # noqa: E402
from ddos_detection_v2.data.timestamps import parse_timestamp_values  # noqa: E402

SOURCE_DIR = Path("CSV-03-11/03-11")
EXPECTED_FILES = {"LDAP.csv", "MSSQL.csv", "NetBIOS.csv", "Portmap.csv", "Syn.csv", "UDP.csv", "UDPLag.csv"}
COLS = ["Timestamp", "Flow Duration", "Label"]
PARTS = ["inner_fit", "embargo", "inner_validation", "outer_validation", "excluded", "invalid_timestamp"]
EXPECTED_FOLDS = {
    "coverage_priority_3fold-fold-1": ("09:15:00", "09:55:00", "09:55:00", "10:00:00", "10:00:00", "10:30:00"),
    "coverage_priority_3fold-fold-2": ("09:15:00", "10:35:00", "10:35:00", "10:40:00", "10:40:00", "11:00:00"),
    "coverage_priority_3fold-fold-3": ("09:15:00", "11:00:00", "11:00:00", "11:05:00", "11:05:00", "11:40:00"),
}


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
    for doc in docs:
        if doc.get("status") != "owner_approved_pending_row_boundary_audit":
            raise ValueError(f"expected pending row-boundary state for {doc.get('fold_id')}; audit must not run against an activated/frozen manifest")
        checks = doc.get("approval_checks", {})
        if any(checks.get(name) is not False for name in ("completed_flow_row_boundary_reviewed", "temporal_sequence_implementation_reviewed", "deployment_feature_availability_verified")):
            raise ValueError(f"all three independent activation flags must remain false in {doc.get('fold_id')}")
        expected = EXPECTED_FOLDS.get(doc.get("fold_id"))
        if expected is None:
            raise ValueError(f"unexpected fold ID: {doc.get('fold_id')}")
        if any(len(doc[key]) != 1 for key in ("inner_fit_intervals", "embargo_intervals", "inner_validation_intervals")):
            raise ValueError(f"expected exactly one fit, embargo, and validation interval in {doc['fold_id']}")
        actual = tuple(
            utc(doc[key][0][bound]).strftime("%Y-%m-%dT%H:%M:%S")
            for key, bound in (("inner_fit_intervals", "start_utc"), ("inner_fit_intervals", "end_utc"),
                               ("embargo_intervals", "start_utc"), ("embargo_intervals", "end_utc"),
                               ("inner_validation_intervals", "start_utc"), ("inner_validation_intervals", "end_utc"))
        )
        expected_full = tuple(f"2018-11-03T{value}" for value in expected)
        if actual != expected_full or utc(doc["outer_cutoff_utc"]).strftime("%Y-%m-%dT%H:%M:%S") != "2018-11-03T15:55:00":
            raise ValueError(f"approved fold interval or outer cutoff changed for {doc['fold_id']}")
    if {d["fold_id"] for d in docs} != set(EXPECTED_FOLDS):
        raise ValueError("manifest collection must contain exactly the three approved folds")
    if len({d["outer_cutoff_utc"] for d in docs}) != 1:
        raise ValueError("folds must preserve the same outer cutoff")
    return sorted(docs, key=lambda d: d["fold_id"])


def _aggregate_masks(
    times: pd.Series,
    durations: np.ndarray,
    labels_raw: np.ndarray,
    routing: RoutingIntervals,
    benign: str,
    attacks: set[str],
) -> tuple[Counter, Counter, Counter, Counter, int, int, int]:
    """Aggregate already-parsed chunk arrays; loops are over partitions/labels, never rows."""
    counts: Counter = Counter()
    support: Counter = Counter()  # (partition, phase, support_type, label)
    boundaries: Counter = Counter()  # (partition, boundary, reason, metric)
    raw_unknown: Counter = Counter()  # (partition, raw_label)
    labels = pd.Series(labels_raw).str.strip().to_numpy(dtype=object)
    benign_mask = labels == benign
    attack_mask = np.isin(labels, list(attacks))
    known_mask = benign_mask | attack_mask
    unknown_mask = ~known_mask
    finite_duration = np.isfinite(durations)
    duration_valid = finite_duration & (durations >= 0)
    ts_valid = times.notna().to_numpy()
    ns = times.dt.tz_localize(None).astype("datetime64[ns]").astype("int64").to_numpy(copy=False)
    safe = np.where(duration_valid, durations, 0.0)
    scaled_ns = safe * 1_000.0
    duration_valid &= np.isfinite(scaled_ns) & (scaled_ns < float(2**63))
    duration_ns = np.zeros(len(times), dtype=np.int64)
    duration_ns[duration_valid] = np.rint(scaled_ns[duration_valid]).astype(np.int64)
    # Prevent signed overflow in T +/- D before evaluating either interpretation.
    limits = np.iinfo(np.int64)
    timestamp_range_safe = (~ts_valid) | ((ns <= limits.max - duration_ns) & (ns >= limits.min + duration_ns))
    duration_valid &= timestamp_range_safe
    duration_ns[~duration_valid] = 0

    # Match PartitionPlan priority exactly: embargo, outer, validation, fit.
    part = np.full(len(times), "excluded", dtype=object)
    starts = np.zeros(len(times), dtype=np.int64)
    ends = np.zeros(len(times), dtype=np.int64)
    has_bounds = np.zeros(len(times), dtype=bool)

    def assign_interval(name: str, interval: Interval) -> None:
        left, right = pd.Timestamp(interval.start).value, pd.Timestamp(interval.end).value
        mask = ts_valid & (part == "excluded") & (ns >= left) & (ns < right)
        part[mask] = name
        starts[mask], ends[mask], has_bounds[mask] = left, right, True

    for interval in routing.embargo:
        assign_interval("embargo", interval)
    outer_mask = ts_valid & (part == "excluded") & (ns >= pd.Timestamp(routing.outer_cutoff).value)
    part[outer_mask] = "outer_validation"
    starts[outer_mask] = pd.Timestamp(routing.outer_cutoff).value
    ends[outer_mask] = pd.Timestamp(routing.outer_end).value
    has_bounds[outer_mask] = True
    for interval in routing.validation:
        assign_interval("inner_validation", interval)
    for interval in routing.fit:
        assign_interval("inner_fit", interval)
    part[~ts_valid] = "invalid_timestamp"

    forward_ns = ns + duration_ns
    backward_ns = ns - duration_ns
    start_ok = has_bounds & ts_valid & (ns >= starts) & (forward_ns < ends)
    completion_ok = has_bounds & ts_valid & (backward_ns >= starts) & (ns < ends)
    both_ok = start_ok & completion_ok & duration_valid
    model = np.isin(part, ["inner_fit", "inner_validation"])
    outer = part == "outer_validation"
    assess = model | outer
    crossing = assess & duration_valid & ~both_ok
    malformed = int((~ts_valid).sum())
    invalid_duration = int((~duration_valid).sum())
    unexpected_date = int((ts_valid & (times.dt.strftime("%Y-%m-%d").to_numpy() != "2018-11-03")).sum())

    def count(mask: np.ndarray) -> int:
        return int(np.count_nonzero(mask))

    for partition in PARTS:
        p_mask = part == partition
        counts[(partition, "assigned")] += count(p_mask)
        counts[(partition, "unknown_label")] += count(p_mask & unknown_mask)
        for raw_label in pd.Series(labels_raw[p_mask & unknown_mask]).value_counts().index:
            raw_unknown[(partition, str(raw_label))] += int(np.count_nonzero(p_mask & unknown_mask & (labels_raw == raw_label)))
        for phase, phase_mask in (("before", p_mask),):
            support[(partition, phase, "binary", "BENIGN")] += count(phase_mask & benign_mask)
            support[(partition, phase, "binary", "ATTACK")] += count(phase_mask & attack_mask)
            for raw_label in pd.Series(labels_raw[phase_mask & attack_mask]).value_counts().index:
                support[(partition, phase, "raw_attack", str(raw_label))] += int(np.count_nonzero(phase_mask & attack_mask & (labels_raw == raw_label)))

        if partition in {"inner_fit", "inner_validation"}:
            retained = p_mask & duration_valid & known_mask & both_ok
            counts[(partition, "retained")] += count(retained)
            counts[(partition, "excluded_invalid_duration")] += count(p_mask & ~duration_valid)
            counts[(partition, "excluded_unknown_label")] += count(p_mask & duration_valid & unknown_mask)
            counts[(partition, "excluded_boundary_containment")] += count(p_mask & duration_valid & known_mask & ~both_ok)
            support[(partition, "after", "binary", "BENIGN")] += count(retained & benign_mask)
            support[(partition, "after", "binary", "ATTACK")] += count(retained & attack_mask)
            for raw_label in pd.Series(labels_raw[retained & attack_mask]).value_counts().index:
                support[(partition, "after", "raw_attack", str(raw_label))] += int(np.count_nonzero(retained & attack_mask & (labels_raw == raw_label)))
        elif partition == "outer_validation":
            diagnostic = p_mask & duration_valid & both_ok
            known_diagnostic = diagnostic & known_mask
            counts[(partition, "diagnostic_assessed")] += count(p_mask & duration_valid)
            counts[(partition, "diagnostic_invalid_duration")] += count(p_mask & ~duration_valid)
            counts[(partition, "diagnostic_contained")] += count(diagnostic)
            counts[(partition, "diagnostic_boundary_excluded")] += count(p_mask & duration_valid & ~both_ok)
            counts[(partition, "diagnostic_contained_known_label_rows")] += count(known_diagnostic)
            support[(partition, "after", "diagnostic_binary", "BENIGN")] += count(known_diagnostic & benign_mask)
            support[(partition, "after", "diagnostic_binary", "ATTACK")] += count(known_diagnostic & attack_mask)
            for raw_label in pd.Series(labels_raw[known_diagnostic & attack_mask]).value_counts().index:
                support[(partition, "after", "diagnostic_raw_attack", str(raw_label))] += int(np.count_nonzero(known_diagnostic & attack_mask & (labels_raw == raw_label)))
        else:
            counts[(partition, "excluded_by_design")] += count(p_mask)

        for boundary, reason, mask in (
            ("partition_start_and_end", "both_timestamp_scenarios_cross_boundary", crossing & ~start_ok & ~completion_ok),
            ("partition_end", "flow_start_scenario_completion_at_or_after_exclusive_end", crossing & ~start_ok & completion_ok),
            ("partition_start", "flow_completion_scenario_start_before_inclusive_start", crossing & start_ok & ~completion_ok),
        ):
            selected = p_mask & mask
            n = count(selected)
            if n:
                key = (partition, boundary, reason)
                boundaries[(key, "unique_crossing")] += n
                boundaries[(key, "known_model_excluded")] += count(selected & known_mask & model)
                boundaries[(key, "unknown_label_crossing")] += count(selected & unknown_mask)
                boundaries[(key, "start_failed_nonexclusive")] += count(selected & ~start_ok)
                boundaries[(key, "completion_failed_nonexclusive")] += count(selected & ~completion_ok)
    return counts, support, boundaries, raw_unknown, malformed, invalid_duration, unexpected_date


def frame_records(frame: pd.DataFrame, routing: RoutingIntervals, benign: str, attacks: set[str]):
    """Vectorized per-chunk parsing and aggregate routing; never iterates source rows."""
    return _aggregate_masks(*parse_chunk(frame), routing, benign, attacks)


def parse_chunk(frame: pd.DataFrame):
    """Parse the three requested columns once and share them across folds."""
    times = pd.Series(parse_timestamp_values(frame["Timestamp"].tolist()), index=frame.index)
    durations = pd.to_numeric(frame["Flow Duration"], errors="coerce").to_numpy(dtype="float64", copy=False)
    raw_labels = frame["Label"].fillna("").astype(str).str.strip().to_numpy(dtype=object)
    return times, durations, raw_labels


def frame_records_scalar_reference(frame: pd.DataFrame, routing: RoutingIntervals, benign: str, attacks: set[str]):
    """Deliberately scalar reference retained for synthetic parity tests only."""
    counts: Counter = Counter(); support: Counter = Counter(); boundaries: Counter = Counter(); unknown: Counter = Counter()
    malformed = invalid = unexpected = 0
    parsed_times, parsed_durations, parsed_labels = parse_chunk(frame)
    for ts, duration, raw_value in zip(parsed_times, parsed_durations, parsed_labels):
        raw = "" if pd.isna(raw_value) else str(raw_value).strip()
        if pd.isna(ts):
            partition, interval, when = "invalid_timestamp", None, None
            malformed += 1
        else:
            # Keep pandas Timestamp nanoseconds so the scalar reference matches
            # the vectorized UTC-nanosecond policy at fractional duration edges.
            when = ts
            unexpected += int(ts.strftime("%Y-%m-%d") != "2018-11-03")
            partition, interval = assign_timestamp(when, routing)
        try:
            if not np.isfinite(duration) or duration < 0: raise ValueError
        except (TypeError, ValueError):
            invalid += 1; duration = None
        result = evaluate_two_scenario_containment(when, duration, interval) if duration is not None and interval is not None and partition in {"inner_fit", "inner_validation", "outer_validation"} else None
        label = raw.strip(); is_benign = label == benign; is_attack = label in attacks; is_known = is_benign or is_attack
        counts[(partition, "assigned")] += 1
        counts[(partition, "unknown_label")] += int(not is_known)
        if not is_known: unknown[(partition, raw)] += 1
        if is_benign: support[(partition, "before", "binary", "BENIGN")] += 1
        if is_attack:
            support[(partition, "before", "binary", "ATTACK")] += 1
            support[(partition, "before", "raw_attack", raw)] += 1
        if partition in {"inner_fit", "inner_validation"}:
            disposition = "excluded_invalid_duration" if duration is None else "excluded_unknown_label" if not is_known else "retained" if result and result.eligible else "excluded_boundary_containment"
            counts[(partition, disposition)] += 1
            if disposition == "retained":
                support[(partition, "after", "binary", "BENIGN" if is_benign else "ATTACK")] += 1
                if is_attack: support[(partition, "after", "raw_attack", raw)] += 1
        elif partition == "outer_validation":
            counts[(partition, "diagnostic_assessed")] += int(duration is not None)
            counts[(partition, "diagnostic_invalid_duration")] += int(duration is None)
            if duration is not None and result and result.eligible:
                counts[(partition, "diagnostic_contained")] += 1
                counts[(partition, "diagnostic_contained_known_label_rows")] += int(is_known)
                if is_known:
                    st = "diagnostic_binary"
                    support[(partition, "after", st, "BENIGN" if is_benign else "ATTACK")] += 1
                    if is_attack: support[(partition, "after", "diagnostic_raw_attack", raw)] += 1
            elif duration is not None: counts[(partition, "diagnostic_boundary_excluded")] += 1
        else:
            counts[(partition, "excluded_by_design")] += 1
        if result and not result.eligible:
            key=(partition,result.primary_boundary,result.primary_reason)
            boundaries[(key,"unique_crossing")] += 1
            boundaries[(key,"known_model_excluded")] += int(is_known and partition in {"inner_fit","inner_validation"})
            boundaries[(key,"unknown_label_crossing")] += int(not is_known)
            boundaries[(key,"start_failed_nonexclusive")] += int(not result.start_scenario_contained)
            boundaries[(key,"completion_failed_nonexclusive")] += int(not result.completion_scenario_contained)
    return counts,support,boundaries,unknown,malformed,invalid,unexpected


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def run(args: argparse.Namespace) -> int:
    dataset = Path(args.dataset_root).resolve()
    source_dir = (dataset / SOURCE_DIR).resolve(strict=True)
    try:
        source_dir.relative_to(dataset)
    except ValueError as exc:
        raise ValueError("resolved November source directory escapes dataset root") from exc
    files = sorted(source_dir.glob("*.csv"))
    if {p.name for p in files} != EXPECTED_FILES:
        raise ValueError("November 3 source allowlist mismatch; expected exactly LDAP, MSSQL, NetBIOS, Portmap, Syn, UDP, UDPLag CSVs")
    for path in files:
        try:
            path.resolve(strict=True).relative_to(source_dir)
        except ValueError as exc:
            raise ValueError(f"refusing source path/symlink outside November directory: {path.name}") from exc
        if not path.is_file():
            raise ValueError(f"source is not a regular CSV file: {path.name}")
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
    run_clock = time.perf_counter()
    total_chunks = 0
    try:
        for file_index, path in enumerate(files, 1):
            print(f"[{file_index}/{len(files)}] opening {path.name}", flush=True)
            before = path.stat()
            totals = Counter()
            header = list(pd.read_csv(path, nrows=0).columns)
            normalized, original_map = normalize_headers(header)
            required_missing = set(COLS) - set(normalized)
            if required_missing:
                raise ValueError(f"Missing required normalized columns in {path.name}: {sorted(required_missing)}")
            read_columns = [original_map[name] for name in COLS]
            with pd.read_csv(path, usecols=read_columns, chunksize=args.chunksize, keep_default_na=False, low_memory=False) as reader:
                for chunk_index, chunk in enumerate(reader, 1):
                    chunk = chunk.rename(columns={original: normalize_headers([original])[0][0] for original in chunk.columns})
                    parsed = parse_chunk(chunk)
                    source_rows += len(chunk)
                    totals["rows"] += len(chunk)
                    for fold_id, routing in route.items():
                        c, s, b, u, malformed, invalid, unexpected = _aggregate_masks(*parsed, routing, benign, attacks)
                        all_counts[fold_id].update(c)
                        all_support.update({(fold_id, *key): n for key, n in s.items()})
                        all_boundaries.update({(fold_id, *key): n for key, n in b.items()})
                        all_unknown.update({(fold_id, *key): n for key, n in u.items()})
                        # Source-level quality counts are shared by folds.
                        if fold_id == next(iter(route)):
                            totals["malformed"] += malformed
                            totals["invalid_duration"] += invalid
                            totals["unexpected_date"] += unexpected
                    total_chunks += 1
                    if chunk_index == 1 or chunk_index % 25 == 0:
                        elapsed = time.perf_counter() - run_clock
                        print(f"  {path.name}: chunks={chunk_index}, rows={totals['rows']}, elapsed_s={elapsed:.1f}", flush=True)
            after = path.stat()
            file_rows.append({"relative_path": path.relative_to(dataset).as_posix(), "bytes_before": before.st_size, "mtime_ns_before": before.st_mtime_ns,
                              "rows": totals["rows"], "malformed_timestamps": totals["malformed"],
                              "invalid_durations": totals["invalid_duration"],
                              "unexpected_timestamp_dates": totals["unexpected_date"],
                              "bytes_after": after.st_size, "mtime_ns_after": after.st_mtime_ns,
                              "source_stat_unchanged": before.st_size == after.st_size and before.st_mtime_ns == after.st_mtime_ns,
                              "header_normalization": "trim and collapse whitespace; duplicate normalized headers rejected"})
    except Exception as exc:
        partial_error = f"{type(exc).__name__}: {exc}"
        (out / "partial_error.log").write_text(traceback.format_exc(), encoding="utf-8")

    part_rows = []
    dispositions = []
    conservation = {}
    for fold_id, c in all_counts.items():
        assigned = sum(c[(part, "assigned")] for part in PARTS)
        model_dispositions = sum(c[(part, disp)] for part in ("inner_fit", "inner_validation") for disp in ("retained", "excluded_invalid_duration", "excluded_unknown_label", "excluded_boundary_containment"))
        checks = {
            "timestamp_partition_rows": assigned == source_rows,
            "fit_validation_dispositions": model_dispositions == c[("inner_fit", "assigned")] + c[("inner_validation", "assigned")],
        }
        for part in PARTS:
            n_assigned = c[(part, "assigned")]
            n_benign = all_support[(fold_id, part, "before", "binary", "BENIGN")]
            n_attack = all_support[(fold_id, part, "before", "binary", "ATTACK")]
            n_unknown = c[(part, "unknown_label")]
            n_raw_attack = sum(all_support[(fold_id, part, "before", "raw_attack", label)] for label in attacks)
            checks[f"{part}_before_class_conservation"] = n_benign + n_attack + n_unknown == n_assigned
            checks[f"{part}_before_raw_attack_conservation"] = n_raw_attack == n_attack
            if part in {"inner_fit", "inner_validation"}:
                n_benign_after = all_support[(fold_id, part, "after", "binary", "BENIGN")]
                n_attack_after = all_support[(fold_id, part, "after", "binary", "ATTACK")]
                n_raw_after = sum(all_support[(fold_id, part, "after", "raw_attack", label)] for label in attacks)
                checks[f"{part}_after_class_conservation"] = n_benign_after + n_attack_after == c[(part, "retained")]
                checks[f"{part}_after_raw_attack_conservation"] = n_raw_after == n_attack_after
            if part == "outer_validation":
                diag_benign = all_support[(fold_id, part, "after", "diagnostic_binary", "BENIGN")]
                diag_attack = all_support[(fold_id, part, "after", "diagnostic_binary", "ATTACK")]
                diag_raw = sum(all_support[(fold_id, part, "after", "diagnostic_raw_attack", label)] for label in attacks)
                checks["outer_diagnostic_known_class_conservation"] = diag_benign + diag_attack == c[(part, "diagnostic_contained_known_label_rows")]
                checks["outer_diagnostic_raw_attack_conservation"] = diag_raw == diag_attack
        conservation[fold_id] = {"source_rows": source_rows, "timestamp_partition_rows": assigned,
                                 "model_fit_validation_dispositions": model_dispositions,
                                 "checks": checks, "conserved": all(checks.values())}
        for part in PARTS:
            if part in {"inner_fit", "inner_validation"}:
                exclusive_dispositions = sum(c[(part, d)] for d in ("retained", "excluded_invalid_duration", "excluded_unknown_label", "excluded_boundary_containment"))
                disposition_ok = exclusive_dispositions == c[(part, "assigned")]
            elif part == "outer_validation":
                disposition_ok = c[(part, "diagnostic_assessed")] + c[(part, "diagnostic_invalid_duration")] == c[(part, "assigned")]
            else:
                disposition_ok = c[(part, "excluded_by_design")] == c[(part, "assigned")]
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
                   "diagnostic_contained_known_label_rows": c[(part, "diagnostic_contained_known_label_rows")],
                   "diagnostic_boundary_excluded_rows": c[(part, "diagnostic_boundary_excluded")],
                   "row_disposition_conservation": disposition_ok}
            part_rows.append(row)
        for (part, disposition), n in c.items():
            if disposition not in {"assigned", "unknown_label", "diagnostic_assessed"}:
                dispositions.append({"fold_id": fold_id, "partition": part, "disposition": disposition, "rows": n})

    support_rows = []
    for fold_id in route:
        for part in PARTS:
            if part in {"inner_fit", "inner_validation"}:
                role, after_prefix, applicable = "model_fit_validation", "", True
            elif part == "outer_validation":
                role, after_prefix, applicable = "outer_diagnostic_only", "diagnostic_", True
            else:
                role, after_prefix, applicable = "not_model_population", "", False
            for support_type, labels in (("binary", ("BENIGN", "ATTACK")), ("raw_attack", sorted(attacks))):
                for label in labels:
                    before = all_support[(fold_id, part, "before", support_type, label)]
                    after = all_support[(fold_id, part, "after", after_prefix + support_type, label)] if applicable else "NA"
                    support_rows.append({"fold_id": fold_id, "partition": part, "support_type": support_type,
                                         "label": label, "before_rows": before, "after_rows": after,
                                         "containment_applied": role, "population_role": role})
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
    files_stable = len(file_rows) == 7 and all(r["source_stat_unchanged"] for r in file_rows)
    schema_path = Path(args.schema_file)
    (out / "audit_output_schema_v1.json").write_text(schema_path.read_text(encoding="utf-8"), encoding="utf-8")
    required_reports = ["partition_counts.csv", "support_before_after.csv", "exclusion_by_boundary.csv",
                        "row_dispositions.csv", "unknown_labels.csv", "file_scan_summary.csv",
                        "audit_output_schema_v1.json"]
    required_reports_present = all((out / name).is_file() for name in required_reports)
    quality_totals = {"malformed_timestamps": sum(r["malformed_timestamps"] for r in file_rows),
                      "unexpected_timestamp_dates": sum(r["unexpected_timestamp_dates"] for r in file_rows),
                      "invalid_durations": sum(r["invalid_durations"] for r in file_rows),
                      "unknown_labels_by_fold": {fold: sum(c[(part, "unknown_label")] for part in PARTS) for fold, c in all_counts.items()}}
    checks_pass = (source_rows > 0 and len(file_rows) == 7 and all(v["conserved"] for v in conservation.values())
                   and files_stable and required_reports_present and partial_error is None)
    summary = {"schema_version": "1.1.0", "run_id": args.run_id,
               "status": "complete" if checks_pass else "partial_failed",
               "execution_status": "successful" if checks_pass else "failed_or_incomplete",
               "gate_evidence_status": "audit_complete_owner_review_required_not_gate_approved" if checks_pass else "not_suitable_for_gate_review",
               "explicit_gate_warning": "Successful audit execution is evidence for owner review only; it does not activate or freeze a manifest.",
               "started_utc": started, "finished_utc": datetime.now(timezone.utc).isoformat(), "elapsed_seconds": round(time.perf_counter() - run_clock, 3), "chunk_rows": args.chunksize, "chunks_processed": total_chunks,
               "runtime_environment": {"python": sys.version.split()[0], "platform": platform.platform(), "pandas": pd.__version__, "numpy": np.__version__},
               "scope": "Protocol A binary only; completed-flow two-scenario containment; no fitting or training",
               "source_files_expected": sorted(EXPECTED_FILES), "source_files_scanned": len(file_rows), "source_rows": source_rows,
               "source_csvs_modified": any(not r["source_stat_unchanged"] for r in file_rows),
               "source_file_stability": {"all_unchanged_by_size_and_mtime": files_stable,
                                         "per_file_checks_present": len(file_rows) == 7,
                                         "checks": [{"relative_path": r["relative_path"], "unchanged": r["source_stat_unchanged"], "bytes_before": r["bytes_before"], "bytes_after": r["bytes_after"], "mtime_ns_before": r["mtime_ns_before"], "mtime_ns_after": r["mtime_ns_after"]} for r in file_rows]},
               "required_report_files_present": required_reports_present,
               "data_quality_totals": quality_totals,
               "unknown_label_raw_support": [{"fold_id": f, "partition": p, "raw_label": label, "rows": n} for (f,p,label),n in sorted(all_unknown.items())],
               "row_conservation_by_fold": conservation, "partial_error": partial_error,
               "folds": [{"fold_id": d["fold_id"], "manifest_id": d["manifest_id"], "fit": d["inner_fit_intervals"], "embargo": d["embargo_intervals"], "validation": d["inner_validation_intervals"]} for d in manifests],
               "parser_conventions": {"timestamp": "vectorized pandas.to_datetime(errors='coerce', utc=True), then explicit datetime64[ns, UTC] normalization, matching the prior November boundary audit", "duration": "pandas.to_numeric(errors='coerce'); finite nonnegative microseconds accepted", "headers": "trim and collapse whitespace, reject normalized collisions, map normalized required names to source headers; matching the prior November boundary audit"},
               "policy": {"start_scenario": "[Timestamp, Timestamp + Flow Duration]", "completion_scenario": "[Timestamp - Flow Duration, Timestamp]", "partition_bounds": "half-open; timestamp routed first; flow endpoints must remain strictly before exclusive end", "zero_duration": "eligible at inclusive partition start after timestamp routing", "boundary_counts": "primary crossing reason is unique per row; scenario failure columns are nonexclusive", "raw_labels": "raw label tokens are whitespace-trimmed as in the prior November audit and preserved separately from binary targets"},
               "limitations": ["event-time semantics and timezone interpretation remain unresolved", "audit does not establish feature availability time, statistical independence, or Flow ID disjointness", "fold counts overlap because rolling fit intervals reuse rows", "source stability is checked by before/after size and mtime; this cannot detect a mutation that restores both values", "no source rows or identifiers are written"],
               "outputs": ["audit_summary.json", "partition_counts.csv", "support_before_after.csv", "exclusion_by_boundary.csv", "row_dispositions.csv", "unknown_labels.csv", "file_scan_summary.csv", "audit_output_schema_v1.json"]}
    (out / "audit_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"Audit status: {summary['status']}; rows={source_rows}; files={len(file_rows)}; chunks={total_chunks}; elapsed_s={time.perf_counter() - run_clock:.1f}; output={out}", flush=True)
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
