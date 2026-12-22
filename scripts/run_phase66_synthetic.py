#!/usr/bin/env python3
"""Run the Representation B compatibility fixture. No imports from user datasets."""
from __future__ import annotations

import argparse
import csv
from datetime import timedelta
import json
from pathlib import Path
import platform
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
import pandas as pd

from ddos_detection_v2.data.partitions import PartitionPlan
from ddos_detection_v2.data.phase64_runtime import peak_memory
from ddos_detection_v2.data.phase66_representation import (
    CONFIG_SHA256, DECISION_SHA256, SCHEMA_SHA256, _fit_generated, _load_artifact, _save_new_artifact,
    _transform_generated, load_contract, refuse_real_execution, sha256,
)
from ddos_detection_v2.data.pipeline import iter_prepared_rows

FOLD2_PATH = "configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_2_v1_20261204.approved_frozen.json"
FOLD2_SHA256 = "23886cabcd1447ff1e0226fd09dd90e299d70436a350688e17674d63be985a02"
TARGET_VERSIONS = ("3.11.11", "1.5.3", "1.26.4")
SOURCE_NAMES = ("LDAP.csv", "Portmap.csv")


def load_fixture_plan():
    payload = (ROOT / FOLD2_PATH).read_bytes().replace(b"\r\n", b"\n")
    if sha256(payload) != FOLD2_SHA256:
        raise ValueError("frozen Fold 2 manifest identity differs")
    return PartitionPlan.from_dict(json.loads(payload))


def _write_fixture(folder, contract, plan, rows):
    source = folder / "CSV-03-11" / "03-11"
    source.mkdir(parents=True)
    config = contract.baseline
    headers = list(dict.fromkeys(config["metadata_columns"] + config["feature_allowlist"] + config["excluded_features"]))
    fit, fit_end = plan.inner_fit_intervals[0]
    val, _ = plan.inner_validation_intervals[0]
    gap, _ = plan.embargo_intervals[0]
    cases = (
        (fit + timedelta(minutes=2), "positive"),
        (fit + timedelta(minutes=3), "positive"),
        (fit, "0"),
        (fit_end - timedelta(microseconds=1), "1"),
        (gap + timedelta(minutes=1), "1"),
        (val, "0"),
        (val + timedelta(minutes=1), "9000000"),
        (fit + timedelta(minutes=4), "-3"),
        (fit + timedelta(minutes=4), "inf"),
        (fit + timedelta(minutes=4), ""),
    )
    written = []
    for file_idx, name in enumerate(SOURCE_NAMES):
        path = source / name
        written.append(path)
        with path.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=headers)
            writer.writeheader()
            for i in range(file_idx, rows, len(SOURCE_NAMES)):
                stamp, duration = cases[i % len(cases)]
                if duration == "positive":
                    duration = str(i + 1)
                row = {k: str((i * 3 + j) % 1009 + 1) for j, k in enumerate(headers)}
                row.update({
                    "Timestamp": stamp.isoformat(), "Flow Duration": duration,
                    "Flow Bytes/s": "inf" if duration == "0" else str(i + 40),
                    "Flow Packets/s": "inf" if duration == "0" else str(i + 10),
                    "Label": "BENIGN" if (i // len(cases)) % 3 == 0 else name.removesuffix(".csv"),
                    "Init_Win_bytes_forward": "-1", "Init_Win_bytes_backward": "-1",
                })
                writer.writerow(row)
    return tuple(written)


def _inventory(folder, paths):
    records = {}
    for path in paths:
        if path.resolve(strict=True) != path or not path.is_relative_to(folder) or not path.is_file():
            raise ValueError("generated fixture path changed")
        raw = path.read_bytes()
        records[path.relative_to(folder).as_posix()] = {"bytes": len(raw), "sha256": sha256(raw)}
    return sha256(json.dumps(records, sort_keys=True, separators=(",", ":")).encode("ascii"))


def run_generated(output_dir, *, model="Logistic Regression", rows=3000, chunk_size=20000):
    """Fit and round-trip only a built-in, freshly generated fixture."""
    if not 510 <= rows <= 20000 or not 1 <= chunk_size <= 20000:
        raise ValueError("synthetic fixture requires 510–20000 rows and chunk size 1–20000")
    output_dir = Path(output_dir).resolve()
    if output_dir.exists():
        raise FileExistsError("synthetic output must be a new immutable directory")
    contract, plan = load_contract(ROOT), load_fixture_plan()
    contract.profile(model)
    start = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="phase66-generated-") as work:
        folder = Path(work).resolve()
        paths = _write_fixture(folder, contract, plan, rows)
        inventory = _inventory(folder, paths)

        def prepared():
            if _inventory(folder, paths) != inventory:
                raise ValueError("generated fixture changed before traversal")
            yield from iter_prepared_rows(folder, contract.baseline, plan, chunk_size=chunk_size,
                                          only_paths=sorted(paths))
            if _inventory(folder, paths) != inventory:
                raise ValueError("generated fixture changed during traversal")

        doc = _fit_generated(contract, plan, model, prepared, inventory)
        # Check the actual loader on a bounded held-out fixture prefix. No row is persisted.
        preview = []
        for row in prepared():
            if row.partition == "inner_validation" and row.eligible:
                preview.append(row)
                if len(preview) == 16:
                    break
        if len(preview) != 16:
            raise ValueError("generated fixture validation support missing")
        if _inventory(folder, paths) != inventory:
            raise ValueError("generated fixture changed before publication")
        artifact_path = _save_new_artifact(output_dir, doc)
        loaded, state, scale = _load_artifact(artifact_path, contract, plan, model, inventory)
        if loaded != doc:
            raise ValueError("artifact round-trip state differs")
        for row in preview:
            vector = _transform_generated(row, contract, plan, state, scale)
            if vector.dtype != np.float64 or vector.shape != (59,) or not np.isfinite(vector).all():
                raise ValueError("verified fixture transformation has invalid shape, dtype or values")
    peak, method = peak_memory()
    result = {
        "scope": "generated_synthetic_only", "real_execution_enabled": False, "target_hpc_verified": False,
        "decision_sha256": DECISION_SHA256, "config_sha256_lf": CONFIG_SHA256, "ordered_schema_sha256": SCHEMA_SHA256,
        "artifact_sha256": sha256(artifact_path.read_bytes()), "source_rows": rows, "fit_rows": state.fit_row_count,
        "eligible_fit_class_counts": state.fit_target_counts, "eligible_fit_raw_label_counts": state.fit_raw_label_counts,
        "reference_positive_count": scale.positive_n, "reference_scale": scale.value,
        "fit_traversals": 2, "held_out_fixture_prefix_rows_checked": len(preview), "chunk_size": chunk_size,
        "model": model, "scaler_kind": state.scaler_kind,
        "elapsed_seconds": time.perf_counter() - start, "process_peak_memory_bytes": peak, "memory_metric": method,
        "software": doc["software"],
    }
    with (output_dir / "verification.json").open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, indent=2, allow_nan=False) + "\n")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--assert-real-disabled", action="store_true")
    mode.add_argument("--synthetic", action="store_true")
    mode.add_argument("--real-data", action="store_true")
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--rows", type=int, default=3000)
    parser.add_argument("--chunk-size", type=int, default=20000)
    parser.add_argument("--require-target-versions", action="store_true")
    args = parser.parse_args(argv)
    if args.real_data:
        try:
            refuse_real_execution()
        except ValueError as exc:
            parser.error(str(exc))
    if args.assert_real_disabled:
        load_contract(ROOT)
        print("Phase 6.6 Representation B real-data gate CLOSED")
        return 0
    if args.output_dir is None:
        parser.error("--synthetic requires --output-dir")
    versions = (platform.python_version(), pd.__version__, np.__version__)
    if args.require_target_versions and versions != TARGET_VERSIONS:
        parser.error(f"target version mismatch: expected {TARGET_VERSIONS}, found {versions}")
    result = run_generated(args.output_dir, rows=args.rows, chunk_size=args.chunk_size)
    print(json.dumps(result))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
