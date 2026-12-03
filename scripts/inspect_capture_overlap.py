#!/usr/bin/env python3
"""Read-only, chunked timestamp and flow-ID overlap inspection.

This helper scans CSV sources without modifying them. It writes a compact
per-file summary and pairwise approximate flow-ID overlap report beneath an
output directory outside the dataset root. Flow-ID overlap is estimated using
deterministic bottom-k (KMV) sketches; a zero sketch intersection is not proof
that two files have no shared IDs.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import heapq
import itertools
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

import pandas as pd


FLOW_ID_COLUMNS = {"flow id", "flowid"}
TIMESTAMP_COLUMNS = {"timestamp", "flow start time", "flow start timestamp"}
MISSING_TOKENS = {"", "na", "n/a", "nan", "null", "none"}
HASH_SPACE = 1 << 64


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


def json_write(path: Path, value: Any) -> None:
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )


def digest_flow_id(value: str) -> int:
    digest = hashlib.blake2b(
        value.encode("utf-8", errors="replace"), digest_size=8, person=b"ddosflow"
    ).digest()
    return int.from_bytes(digest, byteorder="big", signed=False)


class BottomK:
    """Keep the k smallest unique unsigned 64-bit hashes with bounded memory."""

    def __init__(self, capacity: int) -> None:
        self.capacity = capacity
        self.heap: List[int] = []  # Negated values make heapq a max-heap.
        self.values: Set[int] = set()

    def add(self, value: int) -> None:
        if value in self.values:
            return
        if len(self.values) < self.capacity:
            self.values.add(value)
            heapq.heappush(self.heap, -value)
            return
        largest_kept = -self.heap[0]
        if value < largest_kept:
            removed = -heapq.heapreplace(self.heap, -value)
            self.values.remove(removed)
            self.values.add(value)

    def sorted_values(self) -> List[int]:
        return sorted(self.values)


def parse_timestamp_values(raw: pd.Series) -> Tuple[int, int, Optional[pd.Timestamp], Optional[pd.Timestamp]]:
    values = raw.astype("string").str.strip()
    missing = values.isna() | values.str.lower().isin(MISSING_TOKENS)
    present_values = values[~missing]
    numeric_looking = present_values.str.fullmatch(r"[+-]?\d+(?:\.\d+)?", na=False)
    candidates = present_values[~numeric_looking]
    if candidates.empty:
        return 0, int(len(present_values)), None, None
    parsed = pd.to_datetime(candidates, errors="coerce", utc=True, infer_datetime_format=True)
    valid = parsed.dropna()
    invalid_count = int(len(present_values) - len(valid))
    if valid.empty:
        return 0, invalid_count, None, None
    return int(len(valid)), invalid_count, valid.min(), valid.max()


def inspect_file(path: Path, root: Path, chunksize: int, sketch_size: int) -> Dict[str, Any]:
    relative_path = str(path.relative_to(root))
    summary: Dict[str, Any] = {
        "relative_path": relative_path,
        "file_size_bytes": path.stat().st_size,
        "status": "ok",
        "rows_scanned": 0,
        "flow_id_column": None,
        "timestamp_column": None,
        "flow_id_rows_present": 0,
        "flow_id_rows_missing": 0,
        "timestamp_values_parsed": 0,
        "timestamp_parse_failures": 0,
        "timestamp_min_utc": None,
        "timestamp_max_utc": None,
        "errors": [],
    }
    sketch = BottomK(sketch_size)
    start: Optional[pd.Timestamp] = None
    end: Optional[pd.Timestamp] = None

    try:
        header = pd.read_csv(
            path, nrows=0, dtype=str, keep_default_na=False, na_filter=False,
            on_bad_lines="error", encoding_errors="replace",
        ).columns
        flow_column = resolve_column(list(header), FLOW_ID_COLUMNS)
        timestamp_column = resolve_column(list(header), TIMESTAMP_COLUMNS)
        summary["flow_id_column"] = flow_column
        summary["timestamp_column"] = timestamp_column
        if flow_column is None:
            raise ValueError("No Flow ID column (case/whitespace-insensitive) was found.")
        if timestamp_column is None:
            raise ValueError("No recognized Timestamp column was found.")

        reader = pd.read_csv(
            path,
            usecols=[flow_column, timestamp_column],
            chunksize=chunksize,
            dtype=str,
            keep_default_na=False,
            na_filter=False,
            on_bad_lines="error",
            encoding_errors="replace",
        )
        for chunk in reader:
            summary["rows_scanned"] += int(len(chunk))
            flow_values = chunk[flow_column].astype("string").str.strip()
            missing = flow_values.isna() | flow_values.str.lower().isin(MISSING_TOKENS)
            summary["flow_id_rows_missing"] += int(missing.sum())
            present = flow_values[~missing]
            summary["flow_id_rows_present"] += int(len(present))
            # Chunk-local unique values reduce Python hashing work when a flow ID
            # repeats within a chunk. The persistent sketch deduplicates across chunks.
            for value in present.unique():
                sketch.add(digest_flow_id(str(value)))

            parsed_count, failed_count, chunk_start, chunk_end = parse_timestamp_values(
                chunk[timestamp_column]
            )
            summary["timestamp_values_parsed"] += parsed_count
            summary["timestamp_parse_failures"] += failed_count
            if chunk_start is not None:
                start = chunk_start if start is None else min(start, chunk_start)
                end = chunk_end if end is None else max(end, chunk_end)

        if start is not None:
            summary["timestamp_min_utc"] = start.isoformat()
            summary["timestamp_max_utc"] = end.isoformat() if end is not None else None
        if summary["rows_scanned"] == 0:
            summary["errors"].append("CSV contains no data rows.")
        if summary["timestamp_parse_failures"]:
            summary["errors"].append(
                "Some non-empty timestamp values could not be parsed; inspect source data before temporal splitting."
            )
    except Exception as exc:
        summary["status"] = "error"
        summary["errors"].append(f"{type(exc).__name__}: {exc}")

    summary["flow_id_unique_count_estimate"] = estimate_cardinality(sketch)
    summary["flow_id_sketch_hashes"] = sketch.sorted_values()
    return summary


def estimate_cardinality(sketch: BottomK) -> Dict[str, Any]:
    values = sketch.sorted_values()
    if len(values) < sketch.capacity:
        return {"value": len(values), "method": "exact (fewer IDs than sketch capacity)"}
    theta = values[-1] / HASH_SPACE
    estimate = (sketch.capacity - 1) / theta if theta > 0 else None
    return {"value": int(round(estimate)) if estimate is not None else None, "method": "KMV estimate"}


def pair_overlap(left: Dict[str, Any], right: Dict[str, Any], sketch_size: int) -> Dict[str, Any]:
    left_values = set(left["flow_id_sketch_hashes"])
    right_values = set(right["flow_id_sketch_hashes"])
    union_sketch = sorted(left_values | right_values)[:sketch_size]
    shared_in_union_sketch = len(left_values & right_values & set(union_sketch))
    exact_union = len(left_values) < sketch_size and len(right_values) < sketch_size

    if exact_union:
        union_size = len(left_values | right_values)
        shared_count = len(left_values & right_values)
        jaccard = (shared_count / union_size) if union_size else 0.0
        method = "exact (both files contain fewer unique IDs than sketch capacity)"
        stderr = 0.0
    elif len(union_sketch) < sketch_size:
        # This is only reachable for a fully represented small union.
        union_size = len(left_values | right_values)
        shared_count = len(left_values & right_values)
        jaccard = (shared_count / union_size) if union_size else 0.0
        method = "exact (union contains fewer unique IDs than sketch capacity)"
        stderr = 0.0
    else:
        threshold = union_sketch[-1] / HASH_SPACE
        union_size = int(round((sketch_size - 1) / threshold)) if threshold > 0 else None
        jaccard = shared_in_union_sketch / sketch_size
        shared_count = int(round(jaccard * union_size)) if union_size is not None else None
        stderr = math.sqrt(max(0.0, jaccard * (1.0 - jaccard) / sketch_size))
        method = "approximate bottom-k/KMV; zero observed overlap is inconclusive"

    return {
        "file_a": left["relative_path"],
        "file_b": right["relative_path"],
        "method": method,
        "estimated_unique_ids_a": left["flow_id_unique_count_estimate"]["value"],
        "estimated_unique_ids_b": right["flow_id_unique_count_estimate"]["value"],
        "estimated_unique_ids_union": union_size,
        "estimated_shared_unique_ids": shared_count,
        "estimated_jaccard": round(jaccard, 8),
        "jaccard_standard_error_approx": round(stderr, 8),
        "shared_hashes_in_union_sketch": shared_in_union_sketch,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only chunked scan of CSV timestamps and approximate cross-file Flow ID overlap."
    )
    parser.add_argument("--dataset-root", required=True, type=Path, help="Read-only root containing source CSVs")
    parser.add_argument("--output-dir", required=True, type=Path, help="Project-owned output directory outside dataset-root")
    parser.add_argument("--chunksize", type=int, default=50000, help="Rows per Pandas chunk (default: 50000)")
    parser.add_argument("--sketch-size", type=int, default=20000, help="Unique hashes retained per file (default: 20000)")
    args = parser.parse_args()

    root = args.dataset_root.expanduser().resolve()
    output_dir = args.output_dir.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"dataset root is not a directory: {root}")
    if args.chunksize < 1:
        parser.error("--chunksize must be at least 1")
    if args.sketch_size < 100:
        parser.error("--sketch-size must be at least 100")
    if is_inside(output_dir, root):
        parser.error("output directory must be outside dataset-root to protect source files")

    files = sorted(path for path in root.rglob("*.csv") if path.is_file())
    if not files:
        parser.error(f"no CSV files found under {root}")
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "capture_overlap.json"
    csv_path = output_dir / "capture_overlap_pairs.csv"
    if json_path.exists() or csv_path.exists():
        parser.error("refusing to overwrite capture_overlap.json or capture_overlap_pairs.csv")

    summaries: List[Dict[str, Any]] = []
    for index, path in enumerate(files, start=1):
        print(f"[{index}/{len(files)}] scanning {path.relative_to(root)}", flush=True)
        summaries.append(inspect_file(path, root, args.chunksize, args.sketch_size))

    successful = [item for item in summaries if item["status"] == "ok"]
    pairs = [
        pair_overlap(left, right, args.sketch_size)
        for left, right in itertools.combinations(successful, 2)
    ]
    for item in summaries:
        item.pop("flow_id_sketch_hashes", None)

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_root": str(root),
        "files_discovered": len(files),
        "files_successfully_scanned": len(successful),
        "chunksize_rows": args.chunksize,
        "sketch_size": args.sketch_size,
        "method": "Deterministic BLAKE2b 64-bit bottom-k/KMV sketches over trimmed Flow ID strings.",
        "limitations": [
            "Pairwise overlap/cardinality figures are estimates unless the relevant unique-ID sets fit entirely within the sketch capacity.",
            "Zero shared hashes in the bottom-k sketch does not prove zero shared Flow IDs.",
            "Flow ID is treated as an opaque identifier after trimming; this does not validate whether it is a globally unique flow key.",
            "Timestamp ranges are per source file and do not independently establish capture/session identity.",
            "Source CSV files are opened read-only; reports are written only to output-dir.",
        ],
        "files": summaries,
        "pairwise_flow_id_overlap": pairs,
    }
    json_write(json_path, report)
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        fields = list(pairs[0].keys()) if pairs else [
            "file_a", "file_b", "method", "estimated_unique_ids_a", "estimated_unique_ids_b",
            "estimated_unique_ids_union", "estimated_shared_unique_ids", "estimated_jaccard",
            "jaccard_standard_error_approx", "shared_hashes_in_union_sketch",
        ]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(pairs)

    print(f"Wrote {json_path}", flush=True)
    print(f"Wrote {csv_path}", flush=True)
    print("Source CSV files were not modified.", flush=True)
    return 0 if len(successful) == len(files) else 2


if __name__ == "__main__":
    sys.exit(main())
