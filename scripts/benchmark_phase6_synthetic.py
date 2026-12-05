#!/usr/bin/env python3
"""Benchmark 20,000-row Phase 6 pipeline chunks using generated fixtures only."""
from __future__ import annotations

import argparse
import ctypes
import csv
import json
import os
import platform
import random
import sys
import tempfile
import time
from dataclasses import replace
from pathlib import Path

try:
    import resource
except ImportError:  # Windows local benchmark
    resource = None

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ddos_detection_v2.data.config import load_config
from ddos_detection_v2.data.partitions import PartitionPlan
from ddos_detection_v2.data.phase6_statistics import Phase6AuditCollector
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=20_000)
    parser.add_argument("--chunksize", type=int, default=20_000)
    args = parser.parse_args()
    if args.rows < 1 or args.chunksize < 1:
        parser.error("rows and chunksize must be positive")
    cfg = load_config(ROOT / "configs/data/protocol_a_binary.json")
    manifest_path = ROOT / "configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_1_v1_20261204.approved_frozen.json"
    plan = PartitionPlan.from_dict(json.loads(manifest_path.read_text(encoding="utf-8")))
    rng = random.Random(20261205)
    with tempfile.TemporaryDirectory(prefix="phase6_synthetic_benchmark_") as temp:
        root = Path(temp) / "dataset"
        source_dir = root / "CSV-03-11" / "03-11"
        source_dir.mkdir(parents=True)
        source = source_dir / "generated_fixture.csv"
        headers = list(dict.fromkeys(cfg["metadata_columns"] + cfg["feature_allowlist"] + cfg["excluded_features"]))
        with source.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=headers)
            writer.writeheader()
            for i in range(args.rows):
                label = "BENIGN" if i % 2 == 0 else ("Syn" if (i // 2) % 2 else "UDP")
                row = {name: "1" for name in headers}
                row.update({"Timestamp": "2018-11-03T09:30:00+00:00", "Label": label,
                    "Flow ID": f"synthetic-{i}", "Source IP": "192.0.2.1", "Destination IP": "192.0.2.2",
                    "Source Port": str(rng.randrange(1, 65536)), "Destination Port": "443", "Protocol": "6",
                    "Flow Duration": "0" if i % 500 == 0 else "1000", "Flow Bytes/s": "Infinity" if i % 500 == 0 else "12.5",
                    "Flow Packets/s": "Infinity" if i % 500 == 0 else "3.5", "Fwd Packets/s": "2",
                    "Bwd Packets/s": "1", "Init_Win_bytes_forward": "-1" if i % 7 == 0 else "4096",
                    "Init_Win_bytes_backward": "-1" if i % 11 == 0 else "2048", "Inbound": str(i % 2)})
                writer.writerow(row)

        collector = Phase6AuditCollector(plan=plan, feature_order=cfg["feature_allowlist"], config=cfg)
        started = time.perf_counter()
        for prepared in iter_prepared_rows(root, cfg, plan, chunk_size=args.chunksize, feature_partitions={"inner_fit"}):
            collector.observe(replace(prepared, metadata={**prepared.metadata, "synthetic_fixture": True}))
        result = collector.finalize()
        elapsed = time.perf_counter() - started
        peak, peak_source = peak_rss_bytes()
        print("Mode: synthetic fixture only; temporary generated CSV removed on exit")
        print(f"Rows: {result['fit_rows']:,}; chunk size: {args.chunksize:,}; elapsed: {elapsed:.3f} s; throughput: {result['fit_rows']/elapsed:,.0f} rows/s")
        print(f"Peak process RSS: {peak / 1024 / 1024:.1f} MiB ({peak_source})" if peak is not None else f"Peak process RSS unavailable ({peak_source})")
        print(f"Environment: Python {platform.python_version()} | pandas {__import__('pandas').__version__} | NumPy {__import__('numpy').__version__}")
        print("No real source CSV read; no output files, fitted artifacts, model, or HPC job created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
