#!/usr/bin/env python3
"""Exact audit of shared Flow ID values in deterministic per-file samples.

The script does not build a global exact index. It selects each file's bottom-k
unique Flow ID strings by the same deterministic 64-bit digest as
inspect_capture_overlap.py, intersects those samples by exact string equality,
then rereads the two files to count sampled IDs by raw label and timestamp.
Source CSVs are read-only; JSON output is written outside dataset-root.
"""

from __future__ import annotations

import argparse
import hashlib
import heapq
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import pandas as pd


FLOW_ID_COLUMNS = {"flow id", "flowid"}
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


def digest_flow_id(value: str) -> int:
    digest = hashlib.blake2b(
        value.encode("utf-8", errors="replace"), digest_size=8, person=b"ddosflow"
    ).digest()
    return int.from_bytes(digest, byteorder="big", signed=False)


def fingerprint(value: str) -> str:
    return hashlib.blake2b(
        value.encode("utf-8", errors="replace"), digest_size=8, person=b"ddos-audit"
    ).hexdigest()


class BottomKStrings:
    """Retain k unique values with the smallest deterministic 64-bit hashes."""

    def __init__(self, capacity: int) -> None:
        self.capacity = capacity
        self.heap: List[int] = []
        self.values: Dict[int, str] = {}

    def add(self, value: str) -> None:
        hashed = digest_flow_id(value)
        if hashed in self.values:
            if self.values[hashed] != value:
                raise RuntimeError("64-bit Flow ID hash collision in retained sample")
            return
        if len(self.values) < self.capacity:
            self.values[hashed] = value
            heapq.heappush(self.heap, -hashed)
            return
        largest_kept = -self.heap[0]
        if hashed < largest_kept:
            removed_hash = -heapq.heapreplace(self.heap, -hashed)
            del self.values[removed_hash]
            self.values[hashed] = value


def select_columns(path: Path) -> Tuple[str, str, str]:
    header = list(pd.read_csv(
        path, nrows=0, dtype=str, keep_default_na=False, na_filter=False,
        on_bad_lines="error", encoding_errors="replace",
    ).columns)
    flow = resolve_column(header, FLOW_ID_COLUMNS)
    label = resolve_column(header, LABEL_COLUMNS)
    timestamp = resolve_column(header, TIMESTAMP_COLUMNS)
    if not flow or not label or not timestamp:
        raise ValueError(f"{path}: expected Flow ID, Label, and Timestamp columns")
    return flow, label, timestamp


def collect_sample(path: Path, flow_column: str, chunksize: int, sketch_size: int) -> BottomKStrings:
    sample = BottomKStrings(sketch_size)
    reader = pd.read_csv(
        path, usecols=[flow_column], chunksize=chunksize, dtype=str,
        keep_default_na=False, na_filter=False, on_bad_lines="error",
        encoding_errors="replace",
    )
    for chunk in reader:
        flow_values = chunk[flow_column].astype("string").str.strip()
        missing = flow_values.isna() | flow_values.str.lower().isin(MISSING_TOKENS)
        for value in flow_values[~missing].unique():
            sample.add(str(value))
    return sample


def new_occurrence_summary() -> Dict[str, Any]:
    return {
        "rows": 0,
        "label_counts": Counter(),
        "timestamp_values_parsed": 0,
        "timestamp_parse_failures": 0,
        "timestamp_min_utc": None,
        "timestamp_max_utc": None,
    }


def update_occurrences(
    path: Path,
    flow_column: str,
    label_column: str,
    timestamp_column: str,
    chunksize: int,
    shared_ids: Set[str],
) -> Dict[str, Dict[str, Any]]:
    summaries: Dict[str, Dict[str, Any]] = {}
    reader = pd.read_csv(
        path, usecols=[flow_column, label_column, timestamp_column], chunksize=chunksize,
        dtype=str, keep_default_na=False, na_filter=False, on_bad_lines="error",
        encoding_errors="replace",
    )
    for chunk in reader:
        flow_values = chunk[flow_column].astype("string").str.strip()
        matches = flow_values.isin(shared_ids)
        if not bool(matches.any()):
            continue
        selected = chunk.loc[matches, [flow_column, label_column, timestamp_column]].copy()
        selected[flow_column] = selected[flow_column].astype("string").str.strip()
        selected[label_column] = selected[label_column].astype("string").str.strip()
        selected[label_column] = selected[label_column].mask(selected[label_column].eq(""), "<EMPTY>")

        for (flow_id, label), count in selected.groupby(
            [flow_column, label_column], dropna=False, sort=False
        ).size().items():
            key = str(flow_id)
            summary = summaries.setdefault(key, new_occurrence_summary())
            summary["label_counts"][str(label)] += int(count)
        for flow_id, count in selected.groupby(flow_column, sort=False).size().items():
            key = str(flow_id)
            summaries[key]["rows"] += int(count)

        raw_time = selected[timestamp_column].astype("string").str.strip()
        missing_time = raw_time.isna() | raw_time.str.lower().isin(MISSING_TOKENS)
        present_time = raw_time[~missing_time]
        numeric_looking = present_time.str.fullmatch(r"[+-]?\d+(?:\.\d+)?", na=False)
        candidates = present_time[~numeric_looking]
        parsed = pd.to_datetime(candidates, errors="coerce", utc=True, infer_datetime_format=True)
        parsed_aligned = pd.Series(pd.NaT, index=selected.index, dtype="datetime64[ns, UTC]")
        parsed_aligned.loc[parsed.index] = parsed
        for flow_id, idx in selected.groupby(flow_column, sort=False).groups.items():
            summary = summaries[str(flow_id)]
            group_time = raw_time.reindex(idx)
            group_missing = group_time.isna() | group_time.str.lower().isin(MISSING_TOKENS)
            valid = parsed_aligned.reindex(idx).dropna()
            summary["timestamp_values_parsed"] += int(valid.size)
            summary["timestamp_parse_failures"] += int((~group_missing).sum() - valid.size)
            if valid.empty:
                continue
            lo, hi = valid.min(), valid.max()
            current_lo = summary["timestamp_min_utc"]
            current_hi = summary["timestamp_max_utc"]
            if current_lo is None or lo < pd.Timestamp(current_lo):
                summary["timestamp_min_utc"] = lo.isoformat()
            if current_hi is None or hi > pd.Timestamp(current_hi):
                summary["timestamp_max_utc"] = hi.isoformat()

    result: Dict[str, Dict[str, Any]] = {}
    for flow_id, summary in summaries.items():
        summary["label_counts"] = dict(sorted(summary["label_counts"].items()))
        result[flow_id] = summary
    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify exact shared Flow ID strings in deterministic samples from two CSV files."
    )
    parser.add_argument("--dataset-root", required=True, type=Path, help="Read-only root containing source CSVs")
    parser.add_argument("--file-a", required=True, help="CSV path relative to dataset-root")
    parser.add_argument("--file-b", required=True, help="CSV path relative to dataset-root")
    parser.add_argument("--output-dir", required=True, type=Path, help="Project-owned output directory outside dataset-root")
    parser.add_argument("--chunksize", type=int, default=50000, help="Rows per Pandas chunk (default: 50000)")
    parser.add_argument("--sketch-size", type=int, default=20000, help="Sample capacity per file (default: 20000)")
    args = parser.parse_args()

    root = args.dataset_root.expanduser().resolve()
    output_dir = args.output_dir.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"dataset root is not a directory: {root}")
    if args.chunksize < 1 or args.sketch_size < 100:
        parser.error("--chunksize must be positive and --sketch-size must be at least 100")
    if is_inside(output_dir, root):
        parser.error("output directory must be outside dataset-root")

    paths: List[Path] = []
    for candidate in (args.file_a, args.file_b):
        path = (root / candidate).resolve()
        if not is_inside(path, root) or not path.is_file():
            parser.error(f"CSV must exist inside dataset-root: {candidate}")
        paths.append(path)
    if paths[0] == paths[1]:
        parser.error("--file-a and --file-b must be different CSV files")

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "flow_id_pair_audit.json"
    if output_path.exists():
        parser.error("refusing to overwrite flow_id_pair_audit.json")

    metadata = []
    samples: List[BottomKStrings] = []
    for index, path in enumerate(paths, start=1):
        print(f"[{index}/2] selecting unique Flow ID sample from {path.relative_to(root)}", flush=True)
        flow, label, timestamp = select_columns(path)
        metadata.append({"path": path, "flow": flow, "label": label, "timestamp": timestamp})
        samples.append(collect_sample(path, flow, args.chunksize, args.sketch_size))

    common_hashes = set(samples[0].values) & set(samples[1].values)
    shared_ids = {
        samples[0].values[value]
        for value in common_hashes
        if samples[0].values[value] == samples[1].values[value]
    }
    collision_candidates = len(common_hashes) - len(shared_ids)
    if not shared_ids:
        summaries = [{"file": str(path.relative_to(root)), "sample_size": len(sample.values)}
                     for path, sample in zip(paths, samples)]
        audit_rows: List[Dict[str, Any]] = []
    else:
        summaries = []
        audit_rows = []
        for meta, sample in zip(metadata, samples):
            print(f"[audit] counting sampled IDs in {meta['path'].relative_to(root)}", flush=True)
            occurrences = update_occurrences(
                meta["path"], meta["flow"], meta["label"], meta["timestamp"],
                args.chunksize, shared_ids,
            )
            summaries.append({
                "file": str(meta["path"].relative_to(root)),
                "sample_size": len(sample.values),
                "shared_sample_ids_present": len(occurrences),
                "shared_sample_ids_with_matching_label_sets": sum(
                    1 for row in occurrences.values() if len(row["label_counts"]) == 1
                ),
            })
            for flow_id in sorted(shared_ids, key=digest_flow_id):
                item = occurrences.get(flow_id, {
                    "rows": 0, "label_counts": {}, "timestamp_values_parsed": 0,
                    "timestamp_parse_failures": 0, "timestamp_min_utc": None,
                    "timestamp_max_utc": None,
                })
                audit_rows.append({
                    "file": str(meta["path"].relative_to(root)),
                    "flow_id_fingerprint": fingerprint(flow_id),
                    "rows_with_this_id": item["rows"],
                    "raw_label_counts": item["label_counts"],
                    "timestamp_values_parsed": item["timestamp_values_parsed"],
                    "timestamp_parse_failures": item["timestamp_parse_failures"],
                    "timestamp_min_utc": item["timestamp_min_utc"],
                    "timestamp_max_utc": item["timestamp_max_utc"],
                })

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_root": str(root),
        "file_a": str(paths[0].relative_to(root)),
        "file_b": str(paths[1].relative_to(root)),
        "chunksize_rows": args.chunksize,
        "sketch_size_per_file": args.sketch_size,
        "sampling_method": "Same deterministic BLAKE2b 64-bit bottom-k method as inspect_capture_overlap.py.",
        "exact_shared_id_strings_in_intersecting_samples": len(shared_ids),
        "hash_collision_candidates_rejected_by_exact_string_check": collision_candidates,
        "files": summaries,
        "sampled_shared_ids": audit_rows,
        "limitations": [
            "Exact string equality is verified only for IDs in both files' deterministic bottom-k samples; this is not an exact count of all shared IDs in the full files.",
            "Per-ID occurrence, label, and timestamp summaries cover sampled shared IDs only.",
            "A matching Flow ID string may identify a repeated 5-tuple rather than the same flow event.",
            "Flow ID strings are not included in the report; a deterministic opaque fingerprint is emitted instead.",
            "Source CSVs are read-only; only flow_id_pair_audit.json is written under output-dir.",
        ],
    }
    output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Exact shared strings in the two samples: {len(shared_ids)}", flush=True)
    print(f"Wrote {output_path}", flush=True)
    print("Source CSV files were not modified.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
