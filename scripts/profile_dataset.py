#!/usr/bin/env python3
"""Read-only, chunked Phase 1 profiler for CIC-DDoS CSV sources.

The script reads source CSVs but never modifies them. It writes only compact
JSON/CSV reports beneath --output-dir. Duplicate figures are exact within
each parsed chunk and therefore lower bounds across a file; they do not detect
duplicates spanning chunks or different files.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd


MISSING_TOKENS = {"", "na", "n/a", "nan", "null", "none"}
TIMESTAMP_COLUMNS = {"timestamp", "flow start time", "flow start timestamp"}
FLOW_ID_COLUMNS = {"flow id", "flowid"}


def normalized_name(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value).strip().casefold())


def json_write(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")


def is_inside(child: Path, parent: Path) -> bool:
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        return False


def new_numeric_stat() -> Dict[str, Any]:
    return {
        "missing_count": 0,
        "numeric_count": 0,
        "integer_valued_count": 0,
        "non_numeric_count": 0,
        "infinite_count": 0,
        "negative_finite_count": 0,
        "finite_count": 0,
        "mean": None,
        "std_population": None,
        "min": None,
        "max": None,
        "_m2": 0.0,
    }


def merge_numeric_chunk(stat: Dict[str, Any], raw: pd.Series) -> None:
    cleaned = raw.astype("string").str.strip()
    missing_mask = cleaned.isna() | cleaned.str.lower().isin(MISSING_TOKENS)
    stat["missing_count"] += int(missing_mask.sum())

    numeric = pd.to_numeric(cleaned.mask(missing_mask), errors="coerce")
    arr = numeric.to_numpy(dtype=np.float64, na_value=np.nan)
    numeric_mask = ~np.isnan(arr)
    stat["numeric_count"] += int(numeric_mask.sum())
    stat["non_numeric_count"] += int((~missing_mask.to_numpy() & ~numeric_mask).sum())

    inf_mask = np.isinf(arr)
    stat["infinite_count"] += int(inf_mask.sum())
    finite = arr[np.isfinite(arr)]
    if finite.size == 0:
        return

    stat["negative_finite_count"] += int((finite < 0).sum())
    stat["integer_valued_count"] += int(np.equal(finite, np.trunc(finite)).sum())
    chunk_count = int(finite.size)
    chunk_mean = float(finite.mean())
    centered = finite - chunk_mean
    chunk_m2 = float(np.dot(centered, centered))

    old_count = int(stat["finite_count"])
    new_count = old_count + chunk_count
    if old_count == 0:
        stat["mean"] = chunk_mean
        stat["_m2"] = chunk_m2
        stat["min"] = float(finite.min())
        stat["max"] = float(finite.max())
    else:
        old_mean = float(stat["mean"])
        delta = chunk_mean - old_mean
        stat["mean"] = old_mean + delta * chunk_count / new_count
        stat["_m2"] += chunk_m2 + delta * delta * old_count * chunk_count / new_count
        stat["min"] = min(float(stat["min"]), float(finite.min()))
        stat["max"] = max(float(stat["max"]), float(finite.max()))
    stat["finite_count"] = new_count


def finalize_numeric_stats(stats: Dict[str, Dict[str, Any]]) -> None:
    for stat in stats.values():
        count = stat["finite_count"]
        stat["std_population"] = math.sqrt(stat["_m2"] / count) if count else None
        stat.pop("_m2", None)


def parse_timestamp_chunk(raw: pd.Series) -> Tuple[int, Optional[pd.Timestamp], Optional[pd.Timestamp]]:
    values = raw.astype("string").str.strip()
    present = values.notna() & ~values.str.lower().isin(MISSING_TOKENS)
    values = values[present]
    # Do not let numeric/Excel-serial-looking strings be silently interpreted
    # as calendar timestamps. Preserve those raw examples for later review.
    numeric_looking = values.str.fullmatch(r"[+-]?\d+(?:\.\d+)?", na=False)
    candidates = values[~numeric_looking]
    if candidates.empty:
        return 0, None, None
    parsed = pd.to_datetime(candidates, errors="coerce", utc=True, infer_datetime_format=True)
    valid = parsed.dropna()
    if valid.empty:
        return 0, None, None
    return int(valid.size), valid.min(), valid.max()


def profile_file(path: Path, root: Path, chunksize: int, timestamp_examples: int) -> Dict[str, Any]:
    stat = path.stat()
    try:
        relative_path = str(path.relative_to(root))
        source_root = str(root)
    except ValueError:
        relative_path = str(path)
        source_root = str(path.parent)
    result: Dict[str, Any] = {
        "source_path": str(path),
        "relative_path": relative_path,
        "source_root": source_root,
        "file_size_bytes": stat.st_size,
        "mtime_utc": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
        "status": "ok",
        "rows": 0,
        "columns": [],
        "column_count": None,
        "label_column": None,
        "label_counts": {},
        "rows_with_any_blank_cell": 0,
        "duplicate_rows_within_chunks_lower_bound": 0,
        "duplicate_flow_ids_within_chunks_lower_bound": 0,
        "flow_id_column": None,
        "timestamp_column": None,
        "timestamp_raw_examples": [],
        "timestamp_parsed_values": 0,
        "timestamp_parse_failures": 0,
        "timestamp_min_utc": None,
        "timestamp_max_utc": None,
        "capture_duration_seconds_from_parsed_values": None,
        "column_quality": {},
        "errors": [],
    }
    label_counts: Counter[str] = Counter()
    timestamp_min: Optional[pd.Timestamp] = None
    timestamp_max: Optional[pd.Timestamp] = None
    parsed_timestamp_count = 0
    timestamp_parse_failures = 0

    try:
        reader = pd.read_csv(
            path,
            chunksize=chunksize,
            dtype=str,
            keep_default_na=False,
            na_filter=False,
            on_bad_lines="error",
            encoding_errors="replace",
        )
        for chunk in reader:
            if not result["columns"]:
                result["columns"] = [str(c) for c in chunk.columns]
                result["column_count"] = len(result["columns"])
                normalized = {normalized_name(c): c for c in result["columns"]}
                result["label_column"] = normalized.get("label")
                result["flow_id_column"] = next(
                    (normalized[n] for n in FLOW_ID_COLUMNS if n in normalized), None
                )
                result["timestamp_column"] = next(
                    (normalized[n] for n in TIMESTAMP_COLUMNS if n in normalized), None
                )
                result["column_quality"] = {c: new_numeric_stat() for c in result["columns"]}

            # pandas pads short records and may create synthetic columns for
            # extra fields. Count rows with a blank/extra cell, and retain the
            # inferred schema so the inconsistency remains visible.
            result["rows"] += int(len(chunk))
            if result["label_column"] and result["label_column"] in chunk.columns:
                labels = chunk[result["label_column"]].astype("string").fillna("<MISSING_FIELD>")
                labels = labels.mask(labels.eq(""), "<EMPTY>")
                label_counts.update(labels.value_counts(dropna=False).to_dict())

            result["duplicate_rows_within_chunks_lower_bound"] += int(chunk.duplicated(keep="first").sum())
            flow_col = result["flow_id_column"]
            if flow_col and flow_col in chunk.columns:
                flow_values = chunk[flow_col].astype("string").str.strip()
                flow_missing = flow_values.isna() | flow_values.str.lower().isin(MISSING_TOKENS)
                flow_values = flow_values.mask(flow_missing)
                result["duplicate_flow_ids_within_chunks_lower_bound"] += int(
                    flow_values.duplicated(keep="first").sum()
                )

            for column in result["columns"]:
                if column in chunk.columns:
                    merge_numeric_chunk(result["column_quality"][column], chunk[column])

            ts_col = result["timestamp_column"]
            if ts_col and ts_col in chunk.columns:
                raw_ts_source = chunk[ts_col].astype("string")
                raw_ts = raw_ts_source.str.strip()
                existing = set(result["timestamp_raw_examples"])
                for value in raw_ts_source:
                    if pd.isna(value):
                        continue
                    raw_value = str(value)
                    if raw_value.strip() and raw_value.strip().lower() not in MISSING_TOKENS and raw_value not in existing:
                        result["timestamp_raw_examples"].append(raw_value)
                        existing.add(raw_value)
                        if len(result["timestamp_raw_examples"]) >= timestamp_examples:
                            break
                valid_count, chunk_min, chunk_max = parse_timestamp_chunk(raw_ts)
                parsed_timestamp_count += valid_count
                timestamp_missing = raw_ts.isna() | raw_ts.str.lower().isin(MISSING_TOKENS)
                nonempty = int((~timestamp_missing).sum())
                timestamp_parse_failures += max(0, nonempty - valid_count)
                if chunk_min is not None:
                    timestamp_min = chunk_min if timestamp_min is None else min(timestamp_min, chunk_min)
                    timestamp_max = chunk_max if timestamp_max is None else max(timestamp_max, chunk_max)

            # Rows with any empty cell are counted separately as a coarse
            # record-quality signal. Per-column missing counts are in stats.
            blank_cells = chunk.astype("string").apply(lambda col: col.str.strip().eq(""))
            result["rows_with_any_blank_cell"] += int(blank_cells.any(axis=1).sum())

        finalize_numeric_stats(result["column_quality"])
        result["label_counts"] = dict(sorted(label_counts.items()))
        result["timestamp_parsed_values"] = parsed_timestamp_count
        result["timestamp_parse_failures"] = timestamp_parse_failures
        if timestamp_min is not None:
            result["timestamp_min_utc"] = timestamp_min.isoformat()
            result["timestamp_max_utc"] = timestamp_max.isoformat() if timestamp_max is not None else None
            result["capture_duration_seconds_from_parsed_values"] = float(
                (timestamp_max - timestamp_min).total_seconds()
            ) if timestamp_max is not None else None
        if result["label_column"] is None:
            result["errors"].append("No column named Label (case/whitespace-insensitive) was found.")
        if result["timestamp_column"] is None:
            result["errors"].append("No recognized Timestamp column was found; capture duration unavailable.")
    except Exception as exc:  # preserve partial results and move to next source
        result["status"] = "error"
        result["errors"].append(f"{type(exc).__name__}: {exc}")
        if result["column_quality"]:
            finalize_numeric_stats(result["column_quality"])
        result["label_counts"] = dict(sorted(label_counts.items()))
        result["timestamp_parsed_values"] = parsed_timestamp_count
        result["timestamp_parse_failures"] = timestamp_parse_failures
    return result


def inventory_csvs(root: Path) -> List[Path]:
    return sorted(
        (p for p in root.rglob("*") if p.is_file() and p.suffix.casefold() == ".csv"),
        key=lambda p: str(p).casefold(),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", required=True, type=Path, help="Read-only root containing source CSVs")
    parser.add_argument(
        "--additional-csv", action="append", default=[], type=Path,
        help="Explicitly profile an additional CSV candidate outside dataset-root (repeatable)",
    )
    parser.add_argument("--output-dir", required=True, type=Path, help="Project-owned report directory outside dataset-root")
    parser.add_argument("--chunksize", type=int, default=50000, help="Rows per Pandas chunk (default: 50000)")
    parser.add_argument("--timestamp-examples", type=int, default=10)
    args = parser.parse_args()

    root = args.dataset_root.expanduser().resolve()
    output = args.output_dir.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"Dataset root does not exist or is not a directory: {root}")
    if is_inside(output, root) or output == root:
        parser.error("Output directory must be outside the source dataset tree.")
    if args.chunksize < 1 or args.timestamp_examples < 1:
        parser.error("chunksize and timestamp-examples must be positive")

    sources = inventory_csvs(root)
    for extra_arg in args.additional_csv:
        extra = extra_arg.expanduser().resolve()
        if not extra.is_file() or extra.suffix.casefold() != ".csv":
            parser.error(f"Additional source is not an existing CSV file: {extra}")
        if extra not in sources:
            sources.append(extra)
    sources.sort(key=lambda p: str(p).casefold())
    if not sources:
        parser.error(f"No CSV files found recursively under {root}")
    report_names = {"dataset_manifest.json", "schema_comparison.json", "source_file_report.csv"}
    existing_reports = [name for name in report_names if (output / name).exists()]
    if existing_reports:
        parser.error(
            "Refusing to overwrite existing report files: " + ", ".join(sorted(existing_reports))
        )
    output.mkdir(parents=True, exist_ok=True)

    inventory: List[Dict[str, Any]] = []
    profiles: List[Dict[str, Any]] = []
    for source in sources:
        st = source.stat()
        try:
            relative = str(source.relative_to(root))
        except ValueError:
            relative = str(source)
        inventory.append({
            "source_path": str(source),
            "relative_path": relative,
            "file_size_bytes": st.st_size,
            "mtime_utc": datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat(),
        })
        print(f"Profiling {relative} ({st.st_size:,} bytes)", flush=True)
        profiles.append(profile_file(source, root, args.chunksize, args.timestamp_examples))

    reference = profiles[0]
    ref_columns = reference.get("columns", [])
    schema_comparison = {
        "reference_file": reference.get("relative_path"),
        "reference_columns_in_order": ref_columns,
        "files": [
            {
                "relative_path": item.get("relative_path"),
                "status": item.get("status"),
                "column_count": item.get("column_count"),
                "columns_in_order": item.get("columns", []),
                "same_columns_same_order_as_reference": item.get("columns", []) == ref_columns,
                "missing_from_reference": [c for c in ref_columns if c not in item.get("columns", [])],
                "extra_vs_reference": [c for c in item.get("columns", []) if c not in ref_columns],
            }
            for item in profiles
        ],
    }

    labels_present = sorted({
        label for item in profiles for label in item.get("label_counts", {})
        if label not in {"<EMPTY>"}
    })
    manifest = {
        "report_generated_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_root": str(root),
        "output_dir": str(output),
        "source_file_count": len(inventory),
        "total_source_bytes": sum(item["file_size_bytes"] for item in inventory),
        "chunksize_rows": args.chunksize,
        "read_only_source": True,
        "inventory": inventory,
        "observed_raw_labels": labels_present,
        "files": profiles,
        "interpretation_limits": [
            "No source file was modified.",
            "Duplicate counts are exact only within each pandas chunk and are lower bounds across chunks/files.",
            "Feature summaries are finite numeric count, min, max, mean, and population standard deviation; no feature selection was performed.",
            "Timestamp parsing excludes numeric-looking strings to avoid silently treating Excel serials as timestamps; inspect raw examples before choosing a parser.",
            "Only CSV files under dataset-root were content-profiled. Search the broader authorized dataset area separately for benign traffic candidates.",
            "No labels were normalized or mapped to attack families; observed values are raw source labels.",
        ],
    }
    json_write(output / "dataset_manifest.json", manifest)
    json_write(output / "schema_comparison.json", schema_comparison)

    flat_rows = []
    for item in profiles:
        flat_rows.append({
            "relative_path": item.get("relative_path"),
            "status": item.get("status"),
            "file_size_bytes": item.get("file_size_bytes"),
            "rows": item.get("rows"),
            "column_count": item.get("column_count"),
            "label_column": item.get("label_column"),
            "timestamp_column": item.get("timestamp_column"),
            "duplicate_rows_within_chunks_lower_bound": item.get("duplicate_rows_within_chunks_lower_bound"),
            "duplicate_flow_ids_within_chunks_lower_bound": item.get("duplicate_flow_ids_within_chunks_lower_bound"),
            "timestamp_min_utc": item.get("timestamp_min_utc"),
            "timestamp_max_utc": item.get("timestamp_max_utc"),
            "errors": " | ".join(item.get("errors", [])),
        })
    pd.DataFrame(flat_rows).to_csv(output / "source_file_report.csv", index=False, quoting=csv.QUOTE_MINIMAL)
    print(f"Wrote Phase 1 reports to {output}", flush=True)
    print(f"CSV files: {len(inventory)}; total bytes: {manifest['total_source_bytes']:,}", flush=True)
    return 0 if all(item.get("status") == "ok" for item in profiles) else 2


if __name__ == "__main__":
    sys.exit(main())
