#!/usr/bin/env python3
"""Benchmark 20,000-row Phase 6 pipeline chunks using generated fixtures only."""
from __future__ import annotations

import argparse
import ctypes
import csv
import hashlib
import json
import os
import platform
import sys
import tempfile
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

try:
    import resource
except ImportError:  # Windows local benchmark
    resource = None

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ddos_detection_v2.data.config import load_config
from ddos_detection_v2.data.partitions import PartitionPlan
from ddos_detection_v2.data.containment import CONTAINMENT_POLICY_SHA256, fingerprint_intervals
from ddos_detection_v2.data.phase6_statistics import Phase6AuditCollector, average_ranks, write_aggregate_reports
from ddos_detection_v2.data.pipeline import iter_prepared_rows


def peak_rss_bytes() -> tuple[int | None, str]:
    if os.name == "nt":
        class Counters(ctypes.Structure):
            _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
                        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        kernel32 = ctypes.WinDLL("Kernel32.dll", use_last_error=True)
        kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        handle = kernel32.GetCurrentProcess()
        psapi = ctypes.WinDLL("Psapi.dll", use_last_error=True)
        psapi.GetProcessMemoryInfo.argtypes = (ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong)
        psapi.GetProcessMemoryInfo.restype = ctypes.c_int
        ok = psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), ctypes.sizeof(counters))
        return (int(counters.PeakWorkingSetSize), "Windows PeakWorkingSetSize") if ok else (None, "unavailable")
    try:
        if resource is None:
            return None, "unavailable"
        return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024), "resource.ru_maxrss"
    except Exception:
        return None, "unavailable"


def scalar_average_ranks(values):
    order = np.argsort(values, kind="mergesort")
    ranks = np.empty(len(values), dtype=float)
    start = 0
    while start < len(order):
        end = start + 1
        while end < len(order) and values[order[end]] == values[order[start]]:
            end += 1
        ranks[order[start:end]] = (start + 1 + end) / 2.0
        start = end
    return ranks


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, choices=(20_000, 100_000), default=20_000)
    parser.add_argument("--chunksize", type=int, default=20_000)
    args = parser.parse_args()
    if args.rows < 1 or args.chunksize < 1:
        parser.error("rows and chunksize must be positive")
    cfg = load_config(ROOT / "configs/data/protocol_a_binary.json")
    manifest_path = ROOT / "configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_2_v1_20261204.approved_frozen.json"
    plan = PartitionPlan.from_dict(json.loads(manifest_path.read_text(encoding="utf-8")))
    pipeline_timing: dict[str, float] = {}
    collector_timing: dict[str, float] = {}
    rank_input = np.random.default_rng(20261207).normal(size=100_000)
    scalar_rank_started = time.perf_counter()
    scalar_ranks = scalar_average_ranks(rank_input)
    scalar_rank_seconds = time.perf_counter() - scalar_rank_started
    vector_rank_started = time.perf_counter()
    vector_ranks = average_ranks(rank_input)
    vector_rank_seconds = time.perf_counter() - vector_rank_started
    np.testing.assert_array_equal(scalar_ranks, vector_ranks)
    generation_started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="phase6_synthetic_benchmark_") as temp:
        root = Path(temp) / "dataset"
        source_dir = root / "CSV-03-11" / "03-11"
        source_dir.mkdir(parents=True)
        source = source_dir / "generated_fixture.csv"
        headers = list(dict.fromkeys(cfg["metadata_columns"] + cfg["feature_allowlist"] + cfg["excluded_features"]))
        with source.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=headers)
            writer.writeheader()
            varied = [name for name in cfg["feature_allowlist"] if name not in {
                "Source Port", "Destination Port", "Protocol", "Inbound", "Flow Duration"}]
            for i in range(args.rows):
                slot = i % 100
                if slot < 12:
                    label = "BENIGN"
                else:
                    label = ("LDAP", "MSSQL", "NetBIOS", "Portmap")[(i // 12) % 4]
                row = {name: "1" for name in headers}
                for j, name in enumerate(varied):
                    # Deterministic varied numeric features, with reproducible sparse missingness.
                    row[name] = "" if (i + 17 * j) % 997 == 0 else str(((i * 131 + j * 977) % 100_003) / 100.0)
                row.update({"Timestamp": "2018-11-03T09:30:00+00:00", "Label": label,
                    "Flow ID": f"synthetic-{i}", "Source IP": "192.0.2.1", "Destination IP": "192.0.2.2",
                    "Source Port": str((i * 7919) % 65535 + 1), "Destination Port": "443", "Protocol": "6" if i % 3 else "17",
                    "Flow Duration": "0" if i % 500 == 0 else "1000", "Flow Bytes/s": "Infinity" if i % 500 == 0 else "12.5",
                    "Flow Packets/s": "Infinity" if i % 500 == 0 else "3.5", "Fwd Packets/s": "2",
                    "Bwd Packets/s": "1", "Init_Win_bytes_forward": "-1" if i % 7 == 0 else "4096",
                    "Init_Win_bytes_backward": "-1" if i % 11 == 0 else "2048", "Inbound": str(i % 2),
                    "Bwd Header Length": "-1" if i % 997 == 1 else "40"})
                writer.writerow(row)
        generation_seconds = time.perf_counter() - generation_started
        config_sha = hashlib.sha256(json.dumps(cfg, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
        synthetic_identity = {"fold_id": plan.fold_id, "split_manifest_id": plan.manifest_id,
            "feature_order": cfg["feature_allowlist"], "resolved_config_sha256": config_sha,
            "containment_policy_sha256": CONTAINMENT_POLICY_SHA256,
            "split_intervals_sha256": fingerprint_intervals(plan),
            "artifact_file_sha256": "c" * 64, "fitted_state_sha256": "a" * 64,
            "schema_fingerprint_sha256": "b" * 64, "artifact_verification_mode": "synthetic_fixture"}
        medians = {name: 1.0 for name in cfg["feature_allowlist"]}
        collector = Phase6AuditCollector(plan=plan, feature_order=cfg["feature_allowlist"], config=cfg,
                                         profile_metrics=collector_timing)
        collection_started = time.perf_counter()
        for prepared in iter_prepared_rows(root, cfg, plan, chunk_size=args.chunksize,
                feature_partitions={"inner_fit"}, timing_metrics=pipeline_timing):
            collector.observe(replace(prepared, metadata={**prepared.metadata, "synthetic_fixture": True}))
        collection_seconds = time.perf_counter() - collection_started
        finalize_started = time.perf_counter()
        result = collector.finalize(medians=medians, preprocessing_artifact_identity=synthetic_identity)
        finalization_seconds = time.perf_counter() - finalize_started
        serialize_started = time.perf_counter()
        write_aggregate_reports(result, Path(temp) / "phase6_synthetic_benchmark_001")
        serialization_seconds = time.perf_counter() - serialize_started
        peak, peak_source = peak_rss_bytes()
        print("Mode: synthetic fixture only; temporary generated CSV and reports removed on exit")
        print(f"Processed source rows: {result['all_rows']:,}; eligible fit rows: {result['fit_rows']:,}; chunk size: {args.chunksize:,}")
        print(f"Fixture generation: {generation_seconds:.3f} s; collection: {collection_seconds:.3f} s ({result['fit_rows']/collection_seconds:,.0f} eligible rows/s); finalization: {finalization_seconds:.3f} s; report serialization: {serialization_seconds:.3f} s")
        print(f"Average-midrank equivalence (100,000 continuous values): scalar reference {scalar_rank_seconds:.4f} s; vectorized {vector_rank_seconds:.4f} s; exact arrays equal")
        print("Collection stage profile: " + json.dumps({**pipeline_timing, **collector_timing}, sort_keys=True))
        print("Sample-state sizes: " + json.dumps(result["sample_manifest"]["sample_sizes_by_seed"], sort_keys=True))
        print(f"Peak process RSS: {peak / 1024 / 1024:.1f} MiB ({peak_source})" if peak is not None else f"Peak process RSS unavailable ({peak_source})")
        print(f"Environment: Python {platform.python_version()} | pandas {__import__('pandas').__version__} | NumPy {__import__('numpy').__version__}")
        print("No real source CSV read; benchmark medians/fingerprints are explicitly synthetic; no fitted artifact, model, or HPC job created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
