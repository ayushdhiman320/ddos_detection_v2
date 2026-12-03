"""One-pass, read-only November fold-boundary and flow-duration audit.

Reads only Timestamp, Flow Duration, Flow ID and Label from the seven expected
November-group CSV files. It scans all rows once so durations longer than the
existing 120-second reference are measured and cannot silently escape crossing
checks. Flow-ID recurrence uses a temporary SQLite index only for bounded
boundary neighborhoods; recurrence is never interpreted as event identity.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import re
import shutil
import sqlite3
import sys
import tempfile
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path


REQUIRED = {"Flow ID", "Timestamp", "Flow Duration", "Label"}
REFERENCE_DURATION_US = 120_000_000  # previous November EDA max 119,997,515 us
BLOCK_US = 5 * 60 * 1_000_000
DEFAULT_CANDIDATE = "coverage_priority_3fold"


def canonical_header(value: str) -> str:
    return re.sub(r"\s+", " ", str(value).strip())


def parse_utc(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)


def datetime_to_ns(value: datetime) -> int:
    """Convert aware UTC timestamps without float epoch rounding."""
    value = value.astimezone(timezone.utc)
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    delta = value - epoch
    return ((delta.days * 86400 + delta.seconds) * 1_000_000 + delta.microseconds) * 1000


def crosses(ts_ns: int, duration_us: int, start_ns: int, end_ns: int, convention: str) -> bool:
    """Whether an event interval crosses a half-open partition gap's two edges."""
    duration_ns = int(duration_us) * 1000
    if convention == "timestamp_is_start":
        event_start, event_end = int(ts_ns), int(ts_ns) + duration_ns
    elif convention == "timestamp_is_completion":
        event_start, event_end = int(ts_ns) - duration_ns, int(ts_ns)
    else:
        raise ValueError(f"unknown timestamp convention: {convention}")
    return event_start < int(start_ns) and event_end > int(end_ns)


def load_candidate(candidate_path: Path, candidate_id: str) -> tuple[dict, list[dict], list[dict]]:
    document = json.loads(candidate_path.read_text(encoding="utf-8"))
    candidate = next((item for item in document["candidates"] if item["candidate_id"] == candidate_id), None)
    if candidate is None:
        raise ValueError(f"candidate not found: {candidate_id}")
    boundaries: dict[str, dict] = {}
    gaps = []
    for fold in candidate["folds"]:
        fit_end = fold["fit_interval_utc"]["end_exclusive"]
        val_start = fold["validation_interval_utc"]["start_inclusive"]
        val_end = fold["validation_interval_utc"]["end_exclusive"]
        for kind, stamp in (("fit_end", fit_end), ("validation_start", val_start), ("validation_end", val_end)):
            key = parse_utc(stamp).isoformat()
            boundaries.setdefault(key, {"boundary_utc": key, "roles": []})["roles"].append(f"{fold['fold_id']}:{kind}")
        gaps.append({"gap_id": f"{fold['fold_id']}:fit_to_validation", "gap_type": "fit_to_validation", "fold_id": fold["fold_id"], "start_utc": fit_end, "end_utc": val_start})
    ordered_folds = sorted(candidate["folds"], key=lambda f: f["validation_interval_utc"]["start_inclusive"])
    for previous, following in zip(ordered_folds, ordered_folds[1:]):
        gaps.append({
            "gap_id": f"{previous['fold_id']}:validation_to:{following['fold_id']}",
            "gap_type": "between_validation_intervals",
            "fold_id": f"{previous['fold_id']}->{following['fold_id']}",
            "start_utc": previous["validation_interval_utc"]["end_exclusive"],
            "end_utc": following["validation_interval_utc"]["start_inclusive"],
        })
    return candidate, sorted(boundaries.values(), key=lambda item: item["boundary_utc"]), gaps


def rounded_embargo_minutes(max_spanning_duration_us: int, minimum_minutes: int) -> int:
    if max_spanning_duration_us <= 0:
        return max(5, minimum_minutes)
    return max(minimum_minutes, int(math.ceil(max_spanning_duration_us / BLOCK_US) * 5))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", type=Path, required=True, help="Dataset root containing CSV-03-11/03-11")
    parser.add_argument("--candidate-report", type=Path, required=True, help="Aggregate-only fold_candidates.json")
    parser.add_argument("--candidate-id", default=DEFAULT_CANDIDATE)
    parser.add_argument("--output-dir", type=Path, required=True, help="New project-owned output directory outside dataset root")
    parser.add_argument("--chunksize", type=int, default=20000)
    parser.add_argument("--id-neighborhood-us", type=int, default=REFERENCE_DURATION_US, help="Bounded window used only for Flow ID recurrence screening")
    parser.add_argument("--max-examples-per-boundary", type=int, default=50)
    args = parser.parse_args()
    if args.chunksize <= 0 or args.id_neighborhood_us <= 0 or args.max_examples_per_boundary < 0:
        parser.error("chunksize and id-neighborhood-us must be positive; example limit cannot be negative")

    dataset_root = args.dataset_root.expanduser().resolve(strict=True)
    source_group = (dataset_root / "CSV-03-11" / "03-11").resolve(strict=True)
    try:
        source_group.relative_to(dataset_root)
    except ValueError:
        parser.error("resolved November source directory is outside --dataset-root")
    files = sorted(source_group.glob("*.csv"))
    if len(files) != 7:
        parser.error(f"Expected exactly 7 November CSVs from prior inventory; found {len(files)}")
    for path in files:
        try:
            path.resolve(strict=True).relative_to(source_group)
        except ValueError:
            parser.error(f"Refusing source symlink/path outside November group: {path}")
        if not path.is_file():
            parser.error(f"Not a regular November source CSV: {path}")

    output_dir = args.output_dir.expanduser().resolve()
    if output_dir == dataset_root or dataset_root in output_dir.parents:
        parser.error("output directory must be outside the source dataset root")
    if output_dir.exists():
        parser.error(f"Refusing to overwrite existing output directory: {output_dir}")
    candidate, boundaries, gaps = load_candidate(args.candidate_report, args.candidate_id)
    boundary_dt = {item["boundary_utc"]: parse_utc(item["boundary_utc"]) for item in boundaries}
    boundary_ns = {key: datetime_to_ns(value) for key, value in boundary_dt.items()}
    id_window_ns = int(args.id_neighborhood_us * 1000)

    boundary_counts = {item["boundary_utc"]: {
        **item,
        "rows_in_id_neighborhood": 0,
        "benign_rows_in_id_neighborhood": 0,
        "attack_rows_in_id_neighborhood": 0,
        "invalid_duration_rows_in_id_neighborhood": 0,
        "negative_duration_rows_in_id_neighborhood": 0,
        "duration_crossing_timestamp_is_start_rows": 0,
        "duration_crossing_timestamp_is_completion_rows": 0,
        "long_duration_crossing_start_rows": 0,
        "long_duration_crossing_completion_rows": 0,
        "max_crossing_duration_us": 0,
        "crossing_start_raw_label_counts": {},
        "crossing_completion_raw_label_counts": {},
    } for item in boundaries}
    gap_counts = {item["gap_id"]: {
        **item,
        "gap_minutes": (parse_utc(item["end_utc"]) - parse_utc(item["start_utc"])).total_seconds() / 60,
        "rows_spanning_gap_timestamp_is_start": 0,
        "rows_spanning_gap_timestamp_is_completion": 0,
        "long_rows_spanning_gap_start": 0,
        "long_rows_spanning_gap_completion": 0,
        "max_spanning_duration_us": 0,
        "suggested_minimum_embargo_minutes": 5,
        "recommendation": "five minutes remains provisional; no observed event spans both gap edges" if (parse_utc(item["end_utc"]) - parse_utc(item["start_utc"])).total_seconds() >= 300 else "gap shorter than one 5-minute block; review fold plan",
    } for item in gaps}
    gap_ns = {item["gap_id"]: (datetime_to_ns(parse_utc(item["start_utc"])), datetime_to_ns(parse_utc(item["end_utc"]))) for item in gaps}

    output_dir.mkdir(parents=True, exist_ok=False)
    started_at = datetime.now(timezone.utc)
    start_clock = time.perf_counter()
    global_counts = Counter()
    max_duration_us = 0
    max_duration_above_window_us = 0
    file_summaries = []
    scratch = tempfile.TemporaryDirectory(prefix="ddos_v2_boundary_")
    scratch_root = Path(scratch.name)
    scratch_free_bytes = shutil.disk_usage(scratch_root).free
    db_path = scratch_root / "boundary_flow_ids.sqlite3"
    db = sqlite3.connect(str(db_path))
    db.execute("PRAGMA journal_mode=OFF")
    db.execute("PRAGMA synchronous=OFF")
    db.execute("CREATE TABLE near_rows (boundary TEXT NOT NULL, flow_hash TEXT NOT NULL, timestamp_us INTEGER NOT NULL, crosses_start INTEGER NOT NULL, crosses_completion INTEGER NOT NULL)")
    db.execute("CREATE TABLE boundary_cutoffs (boundary TEXT PRIMARY KEY, cutoff_us INTEGER NOT NULL)")
    db.executemany("INSERT INTO boundary_cutoffs VALUES (?,?)", [(key, datetime_to_ns(dt) // 1000) for key, dt in boundary_dt.items()])
    pending = []

    try:
        import numpy as np
        import pandas as pd
    except ImportError as exc:
        db.close()
        scratch.cleanup()
        raise SystemExit("The boundary audit requires pandas and NumPy in the selected HPC Python environment") from exc

    for file_index, path in enumerate(files, 1):
        header = list(pd.read_csv(path, nrows=0).columns)
        normalized = [canonical_header(name) for name in header]
        if len(normalized) != len(set(normalized)):
            raise ValueError(f"Duplicate normalized columns in {path.name}")
        missing = REQUIRED - set(normalized)
        if missing:
            raise ValueError(f"Missing required columns in {path.name}: {sorted(missing)}")
        original = {canonical_header(name): name for name in header}
        usecols = [original[name] for name in ("Flow ID", "Timestamp", "Flow Duration", "Label")]
        file_rows = 0
        file_bad_timestamps = 0
        file_bad_durations = 0
        print(f"[{file_index}/{len(files)}] scanning all rows, four columns only: {path.name}", flush=True)
        for chunk in pd.read_csv(path, usecols=usecols, chunksize=args.chunksize, low_memory=False):
            file_rows += len(chunk)
            global_counts["rows_scanned"] += len(chunk)
            chunk = chunk.rename(columns={name: canonical_header(name) for name in chunk.columns})
            times = pd.to_datetime(chunk["Timestamp"], errors="coerce", utc=True)
            valid_time = times.notna().to_numpy()
            # pandas 2+ may preserve microsecond resolution from parsed input;
            # explicitly normalize to nanoseconds before integer arithmetic.
            time_ns = times.astype("datetime64[ns, UTC]").astype("int64").to_numpy(dtype="int64", copy=False)
            durations = pd.to_numeric(chunk["Flow Duration"], errors="coerce").to_numpy(dtype="float64", copy=False)
            finite_duration = np.isfinite(durations)
            valid_duration = finite_duration & (durations >= 0)
            invalid_duration = ~finite_duration
            negative_duration = finite_duration & (durations < 0)
            file_bad_timestamps += int((~valid_time).sum())
            file_bad_durations += int(invalid_duration.sum())
            global_counts["timestamp_parse_failures"] += int((~valid_time).sum())
            global_counts["missing_or_nonfinite_duration_rows"] += int(invalid_duration.sum())
            global_counts["negative_duration_rows"] += int(negative_duration.sum())
            if bool(valid_duration.any()):
                rounded_us = np.rint(durations[valid_duration]).astype("float64")
                local_max = int(rounded_us.max())
                max_duration_us = max(max_duration_us, local_max)
                long_values = rounded_us > args.id_neighborhood_us
                global_counts["duration_rows_above_120_second_reference"] += int(long_values.sum())
                if bool(long_values.any()):
                    max_duration_above_window_us = max(max_duration_above_window_us, int(rounded_us[long_values].max()))
            labels = chunk["Label"].fillna("").astype(str).str.strip().to_numpy()
            ids = chunk["Flow ID"].fillna("").astype(str).str.strip().to_numpy()

            for boundary_key, b_ns in boundary_ns.items():
                b_stat = boundary_counts[boundary_key]
                near = valid_time & (time_ns >= b_ns - id_window_ns) & (time_ns <= b_ns + id_window_ns)
                near_positions = np.flatnonzero(near)
                b_stat["rows_in_id_neighborhood"] += int(len(near_positions))
                near_durations = durations[near_positions]
                near_valid = valid_duration[near_positions]
                b_stat["invalid_duration_rows_in_id_neighborhood"] += int((~np.isfinite(near_durations)).sum())
                b_stat["negative_duration_rows_in_id_neighborhood"] += int((np.isfinite(near_durations) & (near_durations < 0)).sum())
                if len(near_positions):
                    near_labels = labels[near_positions]
                    b_stat["benign_rows_in_id_neighborhood"] += int((near_labels == "BENIGN").sum())
                    b_stat["attack_rows_in_id_neighborhood"] += int(((near_labels != "BENIGN") & (near_labels != "")).sum())

                valid_positions = np.flatnonzero(valid_time & valid_duration)
                if len(valid_positions):
                    t = time_ns[valid_positions]
                    d_us = np.rint(durations[valid_positions]).astype("float64")
                    short = d_us <= args.id_neighborhood_us
                    crosses_start = np.zeros(len(valid_positions), dtype=bool)
                    crosses_completion = np.zeros(len(valid_positions), dtype=bool)
                    if bool(short.any()):
                        short_t = t[short]
                        short_d_ns = (d_us[short] * 1000).astype("int64")
                        crosses_start[short] = (short_t < b_ns) & (short_t + short_d_ns > b_ns)
                        crosses_completion[short] = (short_t - short_d_ns < b_ns) & (short_t > b_ns)
                    long_positions_in_valid = np.flatnonzero(~short)
                    for loc in long_positions_in_valid:
                        stamp_ns = int(t[loc])
                        dur_us = int(d_us[loc])
                        dur_ns = dur_us * 1000  # Python integer arithmetic avoids overflow.
                        crosses_start[loc] = stamp_ns < b_ns and stamp_ns + dur_ns > b_ns
                        crosses_completion[loc] = stamp_ns - dur_ns < b_ns and stamp_ns > b_ns

                    start_hits = valid_positions[crosses_start]
                    completion_hits = valid_positions[crosses_completion]
                    b_stat["duration_crossing_timestamp_is_start_rows"] += int(len(start_hits))
                    b_stat["duration_crossing_timestamp_is_completion_rows"] += int(len(completion_hits))
                    b_stat["long_duration_crossing_start_rows"] += int(sum(durations[i] > args.id_neighborhood_us for i in start_hits))
                    b_stat["long_duration_crossing_completion_rows"] += int(sum(durations[i] > args.id_neighborhood_us for i in completion_hits))
                    crossing_positions = np.unique(np.concatenate((start_hits, completion_hits))) if len(start_hits) or len(completion_hits) else np.array([], dtype=int)
                    if len(crossing_positions):
                        b_stat["max_crossing_duration_us"] = max(b_stat["max_crossing_duration_us"], int(np.rint(durations[crossing_positions]).max()))
                    for positions, counter_name in ((start_hits, "crossing_start_raw_label_counts"), (completion_hits, "crossing_completion_raw_label_counts")):
                        counts = Counter(str(labels[i]) for i in positions if str(labels[i]))
                        current = Counter(b_stat[counter_name]); current.update(counts); b_stat[counter_name] = dict(sorted(current.items()))

                    # Store only bounded-neighborhood IDs, plus exceptionally long events
                    # that actually cross a boundary. The index lives in compute scratch.
                    selected = set(near_positions.tolist()) | set(start_hits.tolist()) | set(completion_hits.tolist())
                    start_hit_set = set(start_hits.tolist())
                    completion_hit_set = set(completion_hits.tolist())
                    for row_i in selected:
                        flow_id = str(ids[row_i]).strip()
                        if not flow_id:
                            continue
                        flow_hash = hashlib.sha256(flow_id.encode("utf-8", errors="replace")).hexdigest()
                        pending.append((boundary_key, flow_hash, int(time_ns[row_i] // 1000), int(row_i in start_hit_set), int(row_i in completion_hit_set)))
                        if len(pending) >= 10000:
                            db.executemany("INSERT INTO near_rows VALUES (?,?,?,?,?)", pending)
                            db.commit(); pending.clear()

            # Exact event intervals spanning both edges of each fit/validation or
            # validation/validation gap. All durations, including >120 sec, count.
            valid_locs = np.flatnonzero(valid_time & valid_duration)
            if len(valid_locs):
                stamps = time_ns[valid_locs]
                d_us_values = np.rint(durations[valid_locs]).astype("float64")
                short_gap_rows = d_us_values <= args.id_neighborhood_us
                for gap in gaps:
                    start_ns, end_ns = gap_ns[gap["gap_id"]]
                    if end_ns <= start_ns:
                        continue
                    gap_stat = gap_counts[gap["gap_id"]]
                    start_gap = np.zeros(len(valid_locs), dtype=bool)
                    completion_gap = np.zeros(len(valid_locs), dtype=bool)
                    if bool(short_gap_rows.any()):
                        st = stamps[short_gap_rows]
                        dn = (d_us_values[short_gap_rows] * 1000).astype("int64")
                        start_gap[short_gap_rows] = (st < start_ns) & (st + dn > end_ns)
                        completion_gap[short_gap_rows] = (st - dn < start_ns) & (st > end_ns)
                    for loc in np.flatnonzero(~short_gap_rows):
                        stamp_ns = int(stamps[loc]); duration_us = int(d_us_values[loc]); duration_ns = duration_us * 1000
                        start_gap[loc] = stamp_ns < start_ns and stamp_ns + duration_ns > end_ns
                        completion_gap[loc] = stamp_ns - duration_ns < start_ns and stamp_ns > end_ns
                    start_rows = valid_locs[start_gap]
                    completion_rows = valid_locs[completion_gap]
                    gap_stat["rows_spanning_gap_timestamp_is_start"] += int(len(start_rows))
                    gap_stat["rows_spanning_gap_timestamp_is_completion"] += int(len(completion_rows))
                    gap_stat["long_rows_spanning_gap_start"] += int(sum(durations[i] > args.id_neighborhood_us for i in start_rows))
                    gap_stat["long_rows_spanning_gap_completion"] += int(sum(durations[i] > args.id_neighborhood_us for i in completion_rows))
                    all_gap_rows = np.unique(np.concatenate((start_rows, completion_rows))) if len(start_rows) or len(completion_rows) else np.array([], dtype=int)
                    if len(all_gap_rows):
                        max_here = int(np.rint(durations[all_gap_rows]).max())
                        gap_stat["max_spanning_duration_us"] = max(gap_stat["max_spanning_duration_us"], max_here)

        file_summaries.append({"file": path.name, "rows_scanned": file_rows, "timestamp_parse_failures": file_bad_timestamps, "missing_or_nonfinite_duration_rows": file_bad_durations})

    if pending:
        db.executemany("INSERT INTO near_rows VALUES (?,?,?,?,?)", pending); db.commit(); pending.clear()
    db.execute("CREATE INDEX near_rows_id_idx ON near_rows(boundary, flow_hash)")
    recurrence_rows = db.execute("""
        SELECT boundary, flow_hash, COUNT(*) AS occurrences,
               SUM(CASE WHEN timestamp_us < cutoff_us THEN 1 ELSE 0 END) AS before_count,
               SUM(CASE WHEN timestamp_us >= cutoff_us THEN 1 ELSE 0 END) AS after_count,
               SUM(crosses_start) AS crossing_start_occurrences,
               SUM(crosses_completion) AS crossing_completion_occurrences
        FROM near_rows JOIN boundary_cutoffs USING(boundary)
        GROUP BY boundary, flow_hash
        HAVING before_count > 0 AND after_count > 0
        ORDER BY boundary, flow_hash
    """)
    recurrence_totals = Counter()
    recurrence_examples = []
    examples_per_boundary = Counter()
    for key, flow_hash, occurrences, before_count, after_count, crossing_start_count, crossing_completion_count in recurrence_rows:
        recurrence_totals[key] += 1
        if crossing_start_count or crossing_completion_count:
            recurrence_totals[key + "|same_id_with_duration_crossing"] += 1
        if examples_per_boundary[key] < args.max_examples_per_boundary:
            recurrence_examples.append({
                "boundary_utc": key, "flow_id_sha256": flow_hash, "occurrences_in_bounded_neighborhood": occurrences,
                "occurrences_before": before_count, "occurrences_at_or_after": after_count,
                "duration_crossing_timestamp_is_start_occurrences": crossing_start_count,
                "duration_crossing_timestamp_is_completion_occurrences": crossing_completion_count,
                "interpretation": "sampled bounded-window identifier recurrence; not proof of duplicate event or same-flow identity",
            })
            examples_per_boundary[key] += 1

    for item in boundary_counts.values():
        key = item["boundary_utc"]
        item["flow_id_groups_seen_on_both_sides"] = recurrence_totals[key]
        item["flow_id_groups_with_duration_crossing_rows"] = recurrence_totals[key + "|same_id_with_duration_crossing"]
    for item in gap_counts.values():
        observed = item["rows_spanning_gap_timestamp_is_start"] + item["rows_spanning_gap_timestamp_is_completion"]
        if observed:
            item["suggested_minimum_embargo_minutes"] = rounded_embargo_minutes(item["max_spanning_duration_us"], 5)
            item["recommendation"] = f"review widening beyond {item['gap_minutes']:.1f} minutes; {observed} convention-specific row crossings span the complete gap, max duration {item['max_spanning_duration_us']} us"
        elif item["gap_minutes"] >= 5:
            item["recommendation"] = "no measured event spans both edges under either timestamp interpretation; retain only as a provisional 5-minute gap, not an independence guarantee"
        item["duration_evidence_exceeds_120s_reference"] = bool(item["max_spanning_duration_us"] > args.id_neighborhood_us)

    scratch_bytes = db_path.stat().st_size if db_path.exists() else 0
    db.close(); scratch.cleanup()
    elapsed = time.perf_counter() - start_clock
    finished_at = datetime.now(timezone.utc)
    report = {
        "audit_id": f"boundary_{started_at.strftime('%Y%m%dT%H%M%SZ')}",
        "status": "boundary_evidence_only_not_split_approval",
        "candidate_id": args.candidate_id,
        "candidate_status": candidate.get("status", "unknown"),
        "source_group": "CSV-03-11/03-11/*.csv",
        "files_scanned": file_summaries,
        "rows_scanned": int(global_counts["rows_scanned"]),
        "columns_read": ["Flow ID", "Timestamp", "Flow Duration", "Label"],
        "chunksize": args.chunksize,
        "duration_units": "microseconds (existing CICFlowMeter report convention)",
        "id_neighborhood_reference_us": args.id_neighborhood_us,
        "id_neighborhood_reference_provenance": "prior Phase 3 EDA training max 119,997,515 us, rounded up to 120,000,000; used only for bounded identifier-recurrence screening",
        "duration_evidence": {
            "maximum_observed_valid_duration_us": max_duration_us,
            "valid_rows_above_id_neighborhood_reference": int(global_counts["duration_rows_above_120_second_reference"]),
            "maximum_duration_above_reference_us": max_duration_above_window_us,
            "missing_or_nonfinite_duration_rows": int(global_counts["missing_or_nonfinite_duration_rows"]),
            "negative_duration_rows": int(global_counts["negative_duration_rows"]),
            "timestamp_parse_failures_all_scanned_rows": int(global_counts["timestamp_parse_failures"]),
            "longer_durations_are_still_checked_for_boundary_crossing": True,
        },
        "timestamp_semantics": "Exact duration-span checks use both [Timestamp, Timestamp+Duration] and [Timestamp-Duration, Timestamp]. Neither convention is assumed correct.",
        "source_timezone_note": "Existing reports parse naive source timestamps as UTC; source timezone metadata remains unconfirmed.",
        "boundary_counts": list(boundary_counts.values()),
        "gap_overlap_findings": list(gap_counts.values()),
        "flow_id_recurrence_examples": recurrence_examples,
        "flow_id_recurrence_note": "Flow ID is treated as a reusable identifier/tuple. Recurrence, including recurrence with a duration-crossing row, is not proof of duplicate event or leakage.",
        "scope_guarantees": {
            "only_resolved_csv_03_11_03_11_files": True,
            "expected_november_file_count": 7,
            "symlinks_outside_november_group_rejected": True,
            "december_source_accessed": False,
            "only_four_named_columns_loaded": True,
            "source_modified": False,
            "output_inside_dataset_rejected": True,
            "source_scan_passes": 1,
            "source_csvs_are_never_write_targets": True,
        },
        "temporary_index": {"storage": "system temporary/scratch directory", "free_bytes_before_scan": scratch_free_bytes, "bytes_before_cleanup": scratch_bytes, "deleted_after_summary": True},
        "runtime": {"started_utc": started_at.isoformat(), "finished_utc": finished_at.isoformat(), "seconds": round(elapsed, 3), "python": sys.version, "host": platform.node(), "pbs_job_id": os.environ.get("PBS_JOBID")},
        "limitations": [
            "Rows with invalid timestamps cannot be assigned to a particular boundary; total parse failures are reported.",
            "Boundary duration-span counts are row occurrences, not deduplicated events; repeated Flow IDs may represent tuple reuse.",
            "An event spanning a gap under either timestamp convention is a potential overlap finding until capture timestamp semantics are verified.",
            "A five-minute gap does not establish statistical independence or eliminate capture-specific correlation.",
            "Causal sequence-window construction is not present in this audit and must be partitioned before windows are formed; no window may cross fit, embargo or validation boundaries.",
        ],
    }
    with (output_dir / "boundary_audit.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False); stream.write("\n")
    write_rows(output_dir / "boundary_counts.csv", boundary_counts.values())
    write_rows(output_dir / "gap_overlap_findings.csv", gap_counts.values())
    write_rows(output_dir / "flow_id_recurrence_examples.csv", recurrence_examples)
    write_rows(output_dir / "file_scan_summary.csv", file_summaries)
    print(f"Rows scanned: {global_counts['rows_scanned']}; max duration: {max_duration_us} us; runtime: {elapsed:.3f} s", flush=True)
    print(f"Wrote versioned boundary evidence under: {output_dir}", flush=True)
    return 0


def write_rows(path: Path, rows) -> None:
    materialized = list(rows)
    if not materialized:
        path.write_text("\n", encoding="utf-8")
        return
    fields = list(materialized[0].keys())
    with path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in materialized:
            writer.writerow({key: json.dumps(value, sort_keys=True) if isinstance(value, (dict, list)) else value for key, value in row.items()})


if __name__ == "__main__":
    raise SystemExit(main())
