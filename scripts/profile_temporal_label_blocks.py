#!/usr/bin/env python3
"""Read-only time-bucket label profile for choosing temporal split boundaries."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Sequence, Set

import pandas as pd


TIMESTAMP_COLUMNS = {"timestamp", "flow start time", "flow start timestamp"}
LABEL_COLUMNS = {"label"}
MISSING_TOKENS = {"", "na", "n/a", "nan", "null", "none"}


def normalize_name(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value).strip().casefold())


def resolve_column(columns: Sequence[str], candidates: Set[str]) -> Optional[str]:
    normalized = {normalize_name(column): column for column in columns}
    for candidate in candidates:
        if candidate in normalized:
            return normalized[candidate]
    return None


def is_inside(child: Path, parent: Path) -> bool:
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        return False


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Count existing raw labels and binary targets in fixed timestamp buckets without changing source CSVs."
    )
    parser.add_argument("--dataset-root", required=True, type=Path, help="Read-only root containing CSVs for one date group")
    parser.add_argument("--output-dir", required=True, type=Path, help="Project-owned output directory outside dataset-root")
    parser.add_argument("--chunksize", type=int, default=50000, help="Rows per Pandas chunk (default: 50000)")
    parser.add_argument("--bucket-minutes", type=int, default=5, help="Time bucket width in minutes (default: 5)")
    args = parser.parse_args()

    root = args.dataset_root.expanduser().resolve()
    output_dir = args.output_dir.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"dataset root is not a directory: {root}")
    if args.chunksize < 1 or args.bucket_minutes < 1:
        parser.error("--chunksize and --bucket-minutes must be positive integers")
    if is_inside(output_dir, root):
        parser.error("output directory must be outside dataset-root to protect source files")

    files = sorted(path for path in root.rglob("*.csv") if path.is_file())
    if not files:
        parser.error(f"no CSV files found under {root}")
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "temporal_label_blocks.json"
    csv_path = output_dir / "temporal_label_blocks.csv"
    if json_path.exists() or csv_path.exists():
        parser.error("refusing to overwrite temporal_label_blocks.json or temporal_label_blocks.csv")

    # Each key is (source file or ALL, UTC bucket start); values retain original
    # labels plus the project-defined binary mapping, leaving empty labels unresolved.
    aggregates: Dict[tuple[str, str], Dict[str, Any]] = {}
    file_summaries = []
    total_parse_failures = 0
    total_rows = 0
    total_missing_timestamps = 0
    total_missing_labels = 0

    for index, path in enumerate(files, start=1):
        relative = str(path.relative_to(root))
        print(f"[{index}/{len(files)}] scanning {relative}", flush=True)
        header = list(pd.read_csv(
            path, nrows=0, dtype=str, keep_default_na=False, na_filter=False,
            on_bad_lines="error", encoding_errors="replace",
        ).columns)
        timestamp_column = resolve_column(header, TIMESTAMP_COLUMNS)
        label_column = resolve_column(header, LABEL_COLUMNS)
        if timestamp_column is None or label_column is None:
            file_summaries.append({
                "relative_path": relative,
                "status": "error",
                "error": "Required Timestamp or Label column was not found.",
            })
            continue

        file_rows = 0
        file_parse_failures = 0
        file_missing_timestamps = 0
        file_missing_labels = 0
        file_min = None
        file_max = None
        reader = pd.read_csv(
            path,
            usecols=[timestamp_column, label_column],
            chunksize=args.chunksize,
            dtype=str,
            keep_default_na=False,
            na_filter=False,
            on_bad_lines="error",
            encoding_errors="replace",
        )
        for chunk in reader:
            file_rows += int(len(chunk))
            raw_time = chunk[timestamp_column].astype("string").str.strip()
            raw_label = chunk[label_column].astype("string").str.strip()
            missing_time = raw_time.isna() | raw_time.str.lower().isin(MISSING_TOKENS)
            missing_label = raw_label.isna() | raw_label.str.lower().isin(MISSING_TOKENS)
            file_missing_timestamps += int(missing_time.sum())
            file_missing_labels += int(missing_label.sum())

            present_time = raw_time[~missing_time]
            numeric_looking = present_time.str.fullmatch(r"[+-]?\d+(?:\.\d+)?", na=False)
            candidates = present_time[~numeric_looking]
            parsed = pd.to_datetime(candidates, errors="coerce", utc=True, infer_datetime_format=True)
            valid_mask = parsed.notna()
            file_parse_failures += int(len(present_time) - int(valid_mask.sum()))
            if parsed.empty or not bool(valid_mask.any()):
                continue

            valid = parsed[valid_mask]
            file_min = valid.min() if file_min is None else min(file_min, valid.min())
            file_max = valid.max() if file_max is None else max(file_max, valid.max())
            bucket_by_row = pd.Series(pd.NaT, index=chunk.index, dtype="datetime64[ns, UTC]")
            bucket_by_row.loc[valid.index] = valid.dt.floor(f"{args.bucket_minutes}min")
            valid_rows = chunk.loc[bucket_by_row.notna(), [label_column]].copy()
            valid_rows["_bucket"] = bucket_by_row[bucket_by_row.notna()].astype("string")
            labels = raw_label.loc[valid_rows.index].fillna("")
            valid_rows["_label"] = labels.mask(labels.eq(""), "<EMPTY>")

            grouped = valid_rows.groupby(["_bucket", "_label"], sort=False).size()
            for (bucket, label), count in grouped.items():
                for scope in (relative, "ALL"):
                    key = (scope, str(bucket))
                    record = aggregates.setdefault(key, {
                        "rows_with_valid_timestamp": 0,
                        "benign_rows": 0,
                        "attack_rows": 0,
                        "unmapped_label_rows": 0,
                        "raw_label_counts": Counter(),
                    })
                    count = int(count)
                    record["rows_with_valid_timestamp"] += count
                    record["raw_label_counts"][str(label)] += count
                    if str(label) == "BENIGN":
                        record["benign_rows"] += count
                    elif str(label) == "<EMPTY>":
                        record["unmapped_label_rows"] += count
                    else:
                        record["attack_rows"] += count

        total_rows += file_rows
        total_parse_failures += file_parse_failures
        total_missing_timestamps += file_missing_timestamps
        total_missing_labels += file_missing_labels
        file_summaries.append({
            "relative_path": relative,
            "status": "ok",
            "rows": file_rows,
            "timestamp_values_parsed": file_rows - file_missing_timestamps - file_parse_failures,
            "timestamp_parse_failures": file_parse_failures,
            "missing_timestamp_rows": file_missing_timestamps,
            "missing_label_rows": file_missing_labels,
            "timestamp_min_utc": file_min.isoformat() if file_min is not None else None,
            "timestamp_max_utc": file_max.isoformat() if file_max is not None else None,
        })

    records = []
    for (scope, bucket), values in sorted(aggregates.items(), key=lambda item: (item[0][1], item[0][0])):
        records.append({
            "scope": scope,
            "bucket_start_utc": bucket,
            "rows_with_valid_timestamp": values["rows_with_valid_timestamp"],
            "benign_rows": values["benign_rows"],
            "attack_rows": values["attack_rows"],
            "unmapped_label_rows": values["unmapped_label_rows"],
            "raw_label_counts": dict(sorted(values["raw_label_counts"].items())),
        })

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_root": str(root),
        "files_discovered": len(files),
        "files_successfully_scanned": sum(1 for item in file_summaries if item["status"] == "ok"),
        "chunksize_rows": args.chunksize,
        "bucket_minutes": args.bucket_minutes,
        "binary_mapping": "trimmed BENIGN -> BENIGN; other non-empty raw labels -> ATTACK; empty labels -> unresolved",
        "total_rows_scanned": total_rows,
        "total_missing_timestamp_rows": total_missing_timestamps,
        "total_timestamp_parse_failures": total_parse_failures,
        "total_missing_label_rows": total_missing_labels,
        "files": file_summaries,
        "time_buckets": records,
        "limitations": [
            "Rows with missing or unparseable timestamps cannot be assigned to time buckets and are counted in the summary.",
            "Bucket counts are descriptive and do not themselves establish capture/session identity or a final split boundary.",
            "Source CSV files are opened read-only; output files are written only beneath output-dir.",
        ],
    }
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        fields = [
            "scope", "bucket_start_utc", "rows_with_valid_timestamp", "benign_rows",
            "attack_rows", "unmapped_label_rows", "raw_label_counts_json",
        ]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for record in records:
            writer.writerow({
                **{key: record[key] for key in fields if key != "raw_label_counts_json"},
                "raw_label_counts_json": json.dumps(record["raw_label_counts"], ensure_ascii=False, sort_keys=True),
            })

    print(f"Wrote {json_path}", flush=True)
    print(f"Wrote {csv_path}", flush=True)
    print(f"Rows scanned: {total_rows}; timestamp parse failures: {total_parse_failures}", flush=True)
    print("Source CSV files were not modified.", flush=True)
    return 0 if len(file_summaries) == len(files) and all(x["status"] == "ok" for x in file_summaries) else 2


if __name__ == "__main__":
    sys.exit(main())
