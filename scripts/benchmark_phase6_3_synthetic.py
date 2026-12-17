#!/usr/bin/env python3
"""Synthetic-only benchmark for Phase 6 collector and Fold 1/Fold 2 adapter."""
from __future__ import annotations

import argparse
import csv
import ctypes
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ddos_detection_v2.data.config import load_config
from ddos_detection_v2.data.eligibility import EligibilityAccumulator
from ddos_detection_v2.data.phase6_source_adapter import (
    FOLD_IDS, _collect_fold_pair, _load_plans,
)
from ddos_detection_v2.data.phase6_statistics import (
    Phase6AuditCollector, write_aggregate_reports,
)
from ddos_detection_v2.data.pipeline import iter_prepared_rows, iter_prepared_rows_multi_fold

SOURCE_FILES = ("LDAP.csv", "MSSQL.csv", "NetBIOS.csv", "Portmap.csv", "Syn.csv", "UDP.csv", "UDPLag.csv")
ATTACK_LABELS = ("LDAP", "MSSQL", "NetBIOS", "Portmap", "Syn")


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
        kernel = ctypes.WinDLL("Kernel32.dll", use_last_error=True)
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        psapi = ctypes.WinDLL("Psapi.dll", use_last_error=True)
        psapi.GetProcessMemoryInfo.argtypes = (ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong)
        psapi.GetProcessMemoryInfo.restype = ctypes.c_int
        if psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), ctypes.sizeof(counters)):
            return int(counters.PeakWorkingSetSize), "Windows PeakWorkingSetSize"
        return None, "unavailable"
    try:
        import resource
        scale = 1 if sys.platform == "darwin" else 1024
        return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * scale), "resource.ru_maxrss"
    except (ImportError, OSError, ValueError):
        return None, "unavailable"


def iso(dt) -> str:
    return dt.isoformat(timespec="microseconds")


def timestamp_pool(plans: dict) -> list[tuple[str, int]]:
    p1, p2 = (plans[key] for key in FOLD_IDS)
    choices: list[tuple[str, int]] = []
    def add(dt, duration=0):
        choices.append((iso(dt), duration))
    add(p1.inner_fit_intervals[0][0] + timedelta(minutes=2))
    add(p2.inner_fit_intervals[0][0] + timedelta(minutes=2))
    add(p1.inner_validation_intervals[0][0] + timedelta(minutes=2))
    add(p2.inner_validation_intervals[0][0] + timedelta(minutes=2))
    add(p1.embargo_intervals[0][0] + timedelta(minutes=1))
    add(p2.embargo_intervals[0][0] + timedelta(minutes=1))
    add(p1.outer_cutoff_utc + timedelta(minutes=2))
    # Exact half-open endpoints and a completed-flow boundary crossing exercise routing.
    add(p1.inner_fit_intervals[0][0], 0)
    add(p1.inner_fit_intervals[0][1], 0)
    add(p2.inner_validation_intervals[0][1], 0)
    add(p1.inner_fit_intervals[0][0] + timedelta(microseconds=100), 2_000_000)
    add(p2.inner_fit_intervals[0][0] + timedelta(seconds=10), -1)
    return choices


def feature_row(i: int, headers: list[str], config: dict, timestamp: str, duration: int, raw_label: str) -> dict[str, str]:
    row = {name: "1" for name in headers}
    features = config["feature_allowlist"]
    for j, name in enumerate(features):
        if name == "Source Port":
            row[name] = str((i * 7919) % 65535 + 1)
        elif name == "Destination Port":
            row[name] = str((i * 101) % 1024 + 1)
        elif name == "Protocol":
            row[name] = str((6, 17, 1)[i % 3])
        elif name == "Inbound":
            row[name] = str(i % 2)
        elif name == "Flow Duration":
            row[name] = str(duration)
        else:
            row[name] = str(((i * 131 + j * 977) % 100_003) / 100.0)
            if (i + j * 17) % 997 == 0:
                row[name] = ""
    row.update({"Timestamp": timestamp, "Label": raw_label, "Flow ID": f"synthetic-{i}",
        "Source IP": "192.0.2.1", "Destination IP": "192.0.2.2", "Flow Duration": str(duration),
        "Flow Bytes/s": "Infinity" if duration == 0 and i % 13 == 0 else ("" if i % 101 == 0 else "12.5"),
        "Flow Packets/s": "Infinity" if duration == 0 and i % 17 == 0 else "3.5",
        "Fwd Packets/s": "inf" if i % 113 == 0 else "2.0", "Bwd Packets/s": "1.0",
        "Init_Win_bytes_forward": "-1" if i % 7 == 0 else "4096",
        "Init_Win_bytes_backward": "-1" if i % 11 == 0 else "2048",
        "Bwd Header Length": "-1" if i % 991 == 0 else "40"})
    return row


def generate_fixture(dataset_root: Path, config: dict, plans: dict, rows: int) -> float:
    started = time.perf_counter()
    source_dir = dataset_root / "CSV-03-11" / "03-11"
    source_dir.mkdir(parents=True)
    (dataset_root / ".phase6_synthetic_fixture.json").write_text(json.dumps({
        "schema": "phase6-synthetic-fixture-v1", "source_files": sorted(SOURCE_FILES)},
        sort_keys=True), encoding="utf-8")
    headers = list(dict.fromkeys(config["metadata_columns"] + config["feature_allowlist"] + config["excluded_features"]))
    pool = timestamp_pool(plans)
    # Weight the fixture toward useful fit and validation observations, with explicit
    # embargo, outer, invalid-duration, exact-boundary and crossing cases.
    routing_slots = [0] * 34 + [1] * 25 + [2] * 10 + [3] * 10 + [4] * 4 + [5] * 4 + [6] * 5 + list(range(7, 12)) + [11] * 3
    for file_index, filename in enumerate(SOURCE_FILES):
        file_rows = rows // len(SOURCE_FILES) + (1 if file_index < rows % len(SOURCE_FILES) else 0)
        path = source_dir / filename
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=headers)
            writer.writeheader()
            for local_i in range(file_rows):
                i = sum(rows // len(SOURCE_FILES) + (1 if j < rows % len(SOURCE_FILES) else 0) for j in range(file_index)) + local_i
                slot = routing_slots[i % len(routing_slots)]
                timestamp, duration = pool[slot]
                # Deterministic attack-label diversity and a realistic binary skew.
                raw_label = "BENIGN" if i % 5 == 0 else ATTACK_LABELS[(i // 5) % len(ATTACK_LABELS)]
                writer.writerow(feature_row(i, headers, config, timestamp, duration, raw_label))
    return time.perf_counter() - started


def build_references(dataset_root: Path, config: dict, plans: dict, chunk_size: int) -> tuple[dict, float]:
    started = time.perf_counter()
    accumulators = {fold_id: EligibilityAccumulator() for fold_id in FOLD_IDS}
    for rows_by_fold in iter_prepared_rows_multi_fold(dataset_root, config, [plans[f] for f in FOLD_IDS], chunk_size=chunk_size):
        for fold_id in FOLD_IDS:
            accumulators[fold_id].record(rows_by_fold[fold_id])
    references = {}
    for fold_id in FOLD_IDS:
        aggregate = accumulators[fold_id].provenance()["aggregate_rows"]
        by_part = defaultdict(list)
        for row in aggregate:
            by_part[row["partition"]].append(row)
        partitions = {}
        for part, entries in by_part.items():
            assigned = sum(int(row["rows"]) for row in entries)
            eligible_rows = [r for r in entries if r["disposition"] == "eligible"]
            excluded_rows = [r for r in entries if r["disposition"] == "excluded"]
            def counts(rows, key):
                result = Counter()
                for row in rows:
                    result[str(row[key])] += int(row["rows"])
                return dict(sorted((k, int(v)) for k, v in result.items() if v))
            binary_assigned = counts(entries, "binary_class")
            raw_assigned = counts(entries, "raw_label")
            binary_eligible = counts(eligible_rows, "binary_class")
            raw_eligible = counts(eligible_rows, "raw_label")
            binary_excluded = counts(excluded_rows, "binary_class")
            raw_excluded = counts(excluded_rows, "raw_label")
            attack_raw = {row["raw_label"]: int(row["rows"]) for row in eligible_rows if row["binary_class"] == "ATTACK"}
            partitions[part] = {
                "assigned_rows": assigned, "eligible_rows": sum(int(r["rows"]) for r in eligible_rows),
                "excluded_rows": sum(int(r["rows"]) for r in excluded_rows),
                "eligible_binary_class_rows": binary_eligible,
                "eligible_raw_attack_label_rows": attack_raw,
                "assigned_binary_class_rows": binary_assigned, "assigned_raw_label_rows": raw_assigned,
                "eligible_raw_label_rows": raw_eligible, "excluded_binary_class_rows": binary_excluded,
                "excluded_raw_label_rows": raw_excluded,
            }
        references[fold_id] = {"reference_id": f"synthetic-reference-{fold_id}", "fold_id": fold_id,
            "source_files": list(SOURCE_FILES), "partitions": partitions}
    return references, time.perf_counter() - started


def summarize_report(report: dict) -> dict:
    counts = report["partition_counts"]
    assigned = sum(v for k, v in counts.items() if k.endswith("|assigned"))
    eligible = sum(v for k, v in counts.items() if k.endswith("|eligible"))
    excluded = sum(v for k, v in counts.items() if k.endswith("|excluded"))
    return {"fold_id": report["fold_id"], "unique_source_rows_traversed": report.get("source_traversal", {}).get("unique_source_records_traversed_once", report["all_rows"]),
        "fold_assigned_rows": assigned, "fold_eligible_rows": eligible, "fold_excluded_rows": excluded,
        "eligible_fit_rows": report["fit_rows"],
        "sample_state_capacities": {
            "natural_cap": report["sample_manifest"]["natural_cap"],
            "class_attack_cap": report["sample_manifest"]["class_attack_cap"],
            "raw_attack_label_descriptive_cap": report["sample_manifest"]["raw_attack_label_cap"],
            "mi_per_raw_label_state_cap": report["sample_manifest"]["mi_per_raw_label_state_cap"],
            "realized_sample_sizes_by_seed": report["sample_manifest"]["sample_sizes_by_seed"],
        }}


def run_worker(mode: str, rows: int, chunksize: int, result_path: Path) -> int:
    started_total = time.perf_counter()
    started_utc = datetime.now(timezone.utc).isoformat()
    cfg = load_config(ROOT / "configs/data/protocol_a_binary.json")
    plans = _load_plans(ROOT)
    plans = {f: plans[f] for f in FOLD_IDS}
    pipeline_metrics: dict[str, float] = {}
    collector_metrics: dict[str, float] = {}
    progress = lambda name, chunks, count, seconds: print(
        f"PROGRESS mode={mode} rows={rows} file={name} chunks={chunks} file_rows={count} elapsed={seconds:.2f}s", flush=True)
    with tempfile.TemporaryDirectory(prefix="phase6_3_benchmark_worker_") as tmp:
        temp = Path(tmp)
        dataset = temp / "dataset"
        fixture_generation, support_preparation = 0.0, 0.0
        reference = None
        if mode == "adapter":
            fixture_generation = generate_fixture(dataset, cfg, plans, rows)
            reference, support_preparation = build_references(dataset, cfg, plans, chunksize)
            identity_plan = plans[FOLD_IDS[1]]
            from ddos_detection_v2.data.containment import CONTAINMENT_POLICY_SHA256, fingerprint_intervals
            import hashlib
            config_sha = hashlib.sha256(json.dumps(cfg, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            artifact_identity = {"fold_id": identity_plan.fold_id, "split_manifest_id": identity_plan.manifest_id,
                "feature_order": cfg["feature_allowlist"], "resolved_config_sha256": config_sha,
                "containment_policy_sha256": CONTAINMENT_POLICY_SHA256,
                "split_intervals_sha256": fingerprint_intervals(identity_plan),
                "artifact_file_sha256": "c" * 64, "fitted_state_sha256": "a" * 64,
                "schema_fingerprint_sha256": "b" * 64, "artifact_verification_mode": "synthetic_fixture"}
            medians = {feature: 1.0 for feature in cfg["feature_allowlist"]}
            synthetic_artifact = temp / "synthetic_phase5_artifact_fixture.json"
            synthetic_artifact.write_text(json.dumps({"identity": artifact_identity, "medians": medians}, sort_keys=True), encoding="utf-8")
            artifact_fixture = json.loads(synthetic_artifact.read_text(encoding="utf-8"))
            collect_started = time.perf_counter()
            reports, unique_rows = _collect_fold_pair(dataset, cfg, plans, reference, chunk_size=chunksize,
                medians=artifact_fixture["medians"], artifact_identity=artifact_fixture["identity"], synthetic_fixture=True,
                progress_callback=progress, pipeline_timing_metrics=pipeline_metrics,
                collector_timing_metrics=collector_metrics)
            collection_wall = time.perf_counter() - collect_started
            serialization_started = time.perf_counter()
            for index, fold_id in enumerate(FOLD_IDS, start=1):
                write_aggregate_reports(reports[fold_id], temp / f"phase6_synthetic_benchmark_adapter_{rows}_{index:03d}")
            serialization_seconds = time.perf_counter() - serialization_started
            fold_summaries = [summarize_report(reports[f]) for f in FOLD_IDS]
            fit_sum = sum(item["eligible_fit_rows"] for item in fold_summaries)
            traversed_unique = unique_rows
        else:
            fixture_generation = generate_fixture(dataset, cfg, plans, rows)
            plan = plans[FOLD_IDS[1]]
            collector = Phase6AuditCollector(plan=plan, feature_order=cfg["feature_allowlist"], config=cfg,
                profile_metrics=collector_metrics, synthetic_only=True)
            from ddos_detection_v2.data.containment import CONTAINMENT_POLICY_SHA256, fingerprint_intervals
            import hashlib
            config_sha = hashlib.sha256(json.dumps(cfg, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            identity = {"fold_id": plan.fold_id, "split_manifest_id": plan.manifest_id,
                "feature_order": cfg["feature_allowlist"], "resolved_config_sha256": config_sha,
                "containment_policy_sha256": CONTAINMENT_POLICY_SHA256,
                "split_intervals_sha256": fingerprint_intervals(plan),
                "artifact_file_sha256": "c" * 64, "fitted_state_sha256": "a" * 64,
                "schema_fingerprint_sha256": "b" * 64, "artifact_verification_mode": "synthetic_fixture"}
            medians = {feature: 1.0 for feature in cfg["feature_allowlist"]}
            synthetic_artifact = temp / "synthetic_phase5_artifact_fixture.json"
            synthetic_artifact.write_text(json.dumps({"identity": identity, "medians": medians}, sort_keys=True), encoding="utf-8")
            artifact_fixture = json.loads(synthetic_artifact.read_text(encoding="utf-8"))
            collect_started = time.perf_counter()
            for prepared in iter_prepared_rows(dataset, cfg, plan, chunk_size=chunksize,
                    feature_partitions={"inner_fit"}, timing_metrics=pipeline_metrics, progress_callback=progress):
                from dataclasses import replace
                collector.observe(replace(prepared, metadata={**prepared.metadata, "synthetic_fixture": True}))
            collection_wall = time.perf_counter() - collect_started
            finalize_started = time.perf_counter()
            report = collector.finalize(medians=artifact_fixture["medians"], preprocessing_artifact_identity=artifact_fixture["identity"])
            collector_metrics["finalization_wall_seconds"] = time.perf_counter() - finalize_started
            serialization_started = time.perf_counter()
            write_aggregate_reports(report, temp / f"phase6_synthetic_benchmark_single_{rows}_001")
            serialization_seconds = time.perf_counter() - serialization_started
            fold_summaries = [summarize_report(report)]
            fit_sum = report["fit_rows"]
            traversed_unique = report["all_rows"]
        peak, peak_source = peak_rss_bytes()
        total_elapsed = time.perf_counter() - started_total
        source_stream_wall = (collector_metrics.get("source_stream_wall_seconds", collection_wall)
            if mode == "adapter" else collection_wall)
        source_row_rate = traversed_unique / source_stream_wall if source_stream_wall else None
        fit_row_rate = fit_sum / source_stream_wall if source_stream_wall else None
        end_to_end_source_rate = traversed_unique / collection_wall if collection_wall else None
        end_to_end_fit_rate = fit_sum / collection_wall if collection_wall else None
        output = {
            "provenance": "synthetic_fixture_only",
            "workload": {"mode": mode, "synthetic_source_rows": rows, "chunk_size": chunksize,
                "source_file_count": len(SOURCE_FILES) if mode == "adapter" else 7,
                "source_stream_unique_rows_per_second": source_row_rate,
                "eligible_fit_fold_rows_per_second": fit_row_rate,
                "end_to_end_collection_unique_source_rows_per_second": end_to_end_source_rate,
                "end_to_end_collection_eligible_fit_fold_rows_per_second": end_to_end_fit_rate,
                "throughput_note": "adapter fit throughput sums overlapping fold populations; source throughput counts unique source records once"},
            "timing_seconds": {"synthetic_fixture_generation": fixture_generation,
                "synthetic_support_reference_preparation": support_preparation,
                "collection_wall_including_finalize_seconds": collection_wall,
                "source_stream_wall_seconds": source_stream_wall,
                "source_pipeline_stage_seconds": pipeline_metrics,
                "cleaning_and_statistical_collection_profile_seconds": collector_metrics,
                "statistical_finalization_seconds": collector_metrics.get("statistical_finalization_wall_seconds", collector_metrics.get("finalization_wall_seconds", 0.0)),
                "distribution_summary_seconds": collector_metrics.get("distribution_quantiles_skew_and_flags", 0.0),
                "spearman_seconds": collector_metrics.get("pairwise_complete_spearman", 0.0),
                "mutual_information_seconds": collector_metrics.get("mutual_information_encoding_and_scoring", 0.0),
                "serialization_seconds": serialization_seconds,
                "total_elapsed_seconds": total_elapsed},
            "started_utc": started_utc, "finished_utc": datetime.now(timezone.utc).isoformat(),
            "peak_rss_bytes": peak, "peak_rss_source": peak_source,
            "unique_source_rows_traversed": traversed_unique,
            "folds": fold_summaries,
            "sample_state_capacities": {f["fold_id"]: f["sample_state_capacities"] for f in fold_summaries},
            "environment": {"python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__},
            "exit_status": 0,
        }
        result_path.write_text(json.dumps(output, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({"event": "workload_complete", "mode": mode, "rows": rows,
            "unique_source_rows": traversed_unique, "folds": [
                {"fold_id": f["fold_id"], "assigned": f["fold_assigned_rows"], "eligible": f["fold_eligible_rows"], "eligible_fit": f["eligible_fit_rows"]}
                for f in fold_summaries], "peak_rss_bytes": peak, "total_elapsed_seconds": total_elapsed,
            "exit_status": 0}, sort_keys=True), flush=True)
    return 0


def flatten_metrics(result: dict) -> list[dict]:
    records = []
    for name, value in result.items():
        if isinstance(value, (str, int, float, bool)) or value is None:
            records.append({"metric": name, "value": value})
        elif isinstance(value, dict):
            for subname, subvalue in value.items():
                if isinstance(subvalue, (str, int, float, bool)) or subvalue is None:
                    records.append({"metric": f"{name}.{subname}", "value": subvalue})
    return records


def run_all(output_dir: Path, chunksize: int, smoke: bool) -> int:
    if output_dir.exists():
        raise SystemExit(f"refusing to overwrite existing benchmark run directory: {output_dir}")
    output_dir.mkdir(parents=True)
    if smoke:
        jobs = [("collector", 120), ("adapter", 120)]
    else:
        jobs = [(mode, rows) for rows in (20_000, 100_000) for mode in ("collector", "adapter")]
    results = []
    for index, (mode, rows) in enumerate(jobs, start=1):
        worker_result = output_dir / f"worker_{index:02d}.json"
        cmd = [sys.executable, str(Path(__file__).resolve()), "--worker", "--mode", mode,
               "--rows", str(rows), "--chunksize", str(chunksize), "--result-json", str(worker_result)]
        print(f"START synthetic workload mode={mode} rows={rows} chunk_size={chunksize}", flush=True)
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        assert proc.stdout is not None
        for line in proc.stdout:
            print(line.rstrip(), flush=True)
        status = proc.wait()
        if status != 0:
            raise SystemExit(f"synthetic workload failed: mode={mode}, rows={rows}, exit={status}")
        result = json.loads(worker_result.read_text(encoding="utf-8"))
        results.append(result)
    summary = {"provenance": "synthetic_fixture_only", "created_utc": pd.Timestamp.now(tz="UTC").isoformat(),
        "chunk_size": chunksize, "workloads": results,
        "limitations": ["Synthetic throughput is not a real-data runtime estimate.",
            "Real input characteristics, filesystem performance, quota state, and scheduler conditions differ.",
            "No December source, real fitted artifact, model, or real audit was accessed or executed."]}
    target_json = output_dir / "benchmark_summary.json"
    target_csv = output_dir / "benchmark_summary.csv"
    target_json.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with target_csv.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=("mode", "rows", "metric", "value"))
        writer.writeheader()
        for result in results:
            for rec in flatten_metrics(result):
                writer.writerow({"mode": result["workload"]["mode"], "rows": result["workload"]["synthetic_source_rows"], **rec})
    print(f"SYNTHETIC ONLY. Summary JSON: {target_json}; CSV: {target_csv}", flush=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--chunksize", type=int, default=20_000)
    parser.add_argument("--smoke", action="store_true", help="run 120-row synthetic smoke workload for both modes")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--mode", choices=("collector", "adapter"), help=argparse.SUPPRESS)
    parser.add_argument("--rows", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--result-json", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.chunksize != 20_000:
        parser.error("Phase 6.3 benchmark chunk size is frozen at 20,000")
    if args.worker:
        if args.mode is None or args.rows is None or args.result_json is None:
            parser.error("internal worker requires --mode, --rows and --result-json")
        return run_worker(args.mode, args.rows, args.chunksize, args.result_json)
    if args.mode or args.rows or args.result_json:
        parser.error("worker-only options cannot be used without --worker")
    if args.output_dir is None:
        parser.error("--output-dir is required")
    if not args.smoke:
        # Standard work must use both prespecified synthetic input sizes.
        pass
    return run_all(args.output_dir, args.chunksize, args.smoke)


if __name__ == "__main__":
    raise SystemExit(main())
