#!/usr/bin/env python3
"""Verify saved synthetic HPC evidence and render sanitized Phase 6.3 figures.

Reads only a previously downloaded benchmark archive, its extracted synthetic
JSON/CSV reports, and saved scheduler/application logs. It never opens datasets.
Outputs are immutable and written below reports/figures/.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import tarfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_ARCHIVE_SHA256 = "1ed4f4ec5481a9e87edc6cdc0f204c8d817765425816be0a97b96cb6fcc69f85"
EXPECTED_ARCHIVE_SIZE = 9219
EVIDENCE_ARCHIVE = "phase6_synthetic_benchmark_51193.mgmt01.tar.gz"
EVIDENCE_SUMMARY = "reports/dataset/phase6/synthetic_benchmarks/phase6_3_51193_mgmt01_001/benchmark_summary.json"
EVIDENCE_CSV = "reports/dataset/phase6/synthetic_benchmarks/phase6_3_51193_mgmt01_001/benchmark_summary.csv"
EXPECTED_RUN_ID = "20261209_phase6_3_synthetic_benchmark_51193_001"
EXPECTED_WORKLOADS = {("collector", 20_000), ("collector", 100_000),
                      ("adapter", 20_000), ("adapter", 100_000)}
SEEDS = ("20261205", "20261206")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def flatten_scalars(value: Any, prefix: str = "") -> dict[str, Any]:
    result: dict[str, Any] = {}
    if isinstance(value, dict):
        for key, child in value.items():
            child_prefix = f"{prefix}.{key}" if prefix else key
            result.update(flatten_scalars(child, child_prefix))
    elif isinstance(value, (str, int, float, bool)) or value is None:
        result[prefix] = value
    return result


def verify_evidence(evidence_root: Path) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    archive = evidence_root / EVIDENCE_ARCHIVE
    if archive.stat().st_size != EXPECTED_ARCHIVE_SIZE or sha256(archive) != EXPECTED_ARCHIVE_SHA256:
        raise ValueError("downloaded evidence archive size or SHA256 does not match the supplied identity")
    sidecar = Path(str(archive) + ".sha256")
    if sidecar.read_text(encoding="ascii").split()[0].lower() != EXPECTED_ARCHIVE_SHA256:
        raise ValueError("downloaded archive sidecar disagrees with the expected SHA256")

    run_dir = evidence_root / EVIDENCE_SUMMARY
    summary = json.loads(run_dir.read_text(encoding="utf-8"))
    summary_csv = list(csv.DictReader((evidence_root / EVIDENCE_CSV).open(encoding="utf-8-sig", newline="")))
    workloads = summary.get("workloads", [])
    keys = [(item.get("workload", {}).get("mode"), item.get("workload", {}).get("synthetic_source_rows"))
            for item in workloads]
    if set(keys) != EXPECTED_WORKLOADS or len(keys) != len(EXPECTED_WORKLOADS):
        raise ValueError(f"summary JSON workload set is incomplete or duplicated: {keys}")
    if summary.get("provenance") != "synthetic_fixture_only":
        raise ValueError("summary provenance is not synthetic_fixture_only")

    expected_members = {EVIDENCE_SUMMARY.replace("\\", "/"), EVIDENCE_CSV.replace("\\", "/")}
    expected_members.update(f"reports/dataset/phase6/synthetic_benchmarks/phase6_3_51193_mgmt01_001/worker_{i:02d}.json"
                            for i in range(1, 5))
    expected_members.update({"ddos_p6syn_bench.o51193", "transfer/phase6_benchmark_scheduler_51193.mgmt01.txt"})
    tar_members: set[str] = set()
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar.getmembers():
            name = member.name.rstrip("/")
            if name:
                tar_members.add(name)
        if tar_members != expected_members | {"reports/dataset/phase6/synthetic_benchmarks/phase6_3_51193_mgmt01_001"}:
            raise ValueError(f"evidence archive member closure mismatch: {sorted(tar_members ^ (expected_members | {'reports/dataset/phase6/synthetic_benchmarks/phase6_3_51193_mgmt01_001'}))}")
        for name in expected_members:
            extracted = evidence_root / Path(name)
            stream = tar.extractfile(name)
            if stream is None or hashlib.sha256(stream.read()).hexdigest() != sha256(extracted):
                raise ValueError(f"archive member differs from the extracted original: {name}")

    by_key = {}
    for item in workloads:
        work = item["workload"]
        key = (work["mode"], int(work["synthetic_source_rows"]))
        by_key[key] = item
        if item.get("exit_status") != 0 or item.get("provenance") != "synthetic_fixture_only":
            raise ValueError(f"workload failed or lacks synthetic provenance: {key}")
        if item.get("unique_source_rows_traversed") != key[1]:
            raise ValueError(f"unique source traversal count mismatch: {key}")
        for fold in item.get("folds", []):
            if fold["fold_assigned_rows"] != fold["fold_eligible_rows"] + fold["fold_excluded_rows"]:
                raise ValueError(f"fold support does not conserve: {key}/{fold['fold_id']}")
            if fold["unique_source_rows_traversed"] != key[1]:
                raise ValueError(f"per-fold unique traversal count mismatch: {key}/{fold['fold_id']}")
            seed_states = fold["sample_state_capacities"]["realized_sample_sizes_by_seed"]
            if set(seed_states) != set(SEEDS):
                raise ValueError(f"unexpected sampling seed set: {key}/{fold['fold_id']}")
            if seed_states[SEEDS[0]] != seed_states[SEEDS[1]]:
                raise ValueError(f"seed-specific realized sizes differ unexpectedly: {key}/{fold['fold_id']}")

    # Every scalar reported by the JSON summary must agree with the flattened CSV.
    csv_values = {}
    for row in summary_csv:
        key = (row["mode"], int(row["rows"]), row["metric"])
        if key in csv_values:
            raise ValueError(f"duplicate summary CSV metric: {key}")
        csv_values[key] = row["value"]
    for key, value in csv_values.items():
        workload = by_key.get((key[0], key[1]))
        if workload is None:
            raise ValueError(f"summary CSV contains an unknown workload: {key}")
        flattened = flatten_scalars(workload)
        if key[2] not in flattened or value != str(flattened[key[2]]):
            raise ValueError(f"JSON/CSV summary mismatch at {key}: {flattened.get(key[2])!r} vs {value!r}")
    if len(csv_values) != 116:
        raise ValueError(f"summary CSV metric count changed; expected 116 unique metrics, found {len(csv_values)}")

    worker_files = []
    for i in range(1, 5):
        path = evidence_root / Path(EVIDENCE_SUMMARY).parent / f"worker_{i:02d}.json"
        worker = json.loads(path.read_text(encoding="utf-8"))
        key = (worker["workload"]["mode"], int(worker["workload"]["synthetic_source_rows"]))
        if worker != by_key[key]:
            raise ValueError(f"worker_{i:02d}.json differs from summary JSON")
        worker_files.append(path)

    app_log_path = evidence_root / "ddos_p6syn_bench.o51193"
    app_log = app_log_path.read_text(encoding="utf-8")
    if "BENCHMARK_EXIT_STATUS=0" not in app_log or "COMPLETION_MARKER phase6_3_synthetic_benchmark_complete" not in app_log:
        raise ValueError("application log lacks successful exit and completion marker")
    completion_rows = []
    for line in app_log.splitlines():
        if line.startswith('{"event": "workload_complete"'):
            completion_rows.append(json.loads(line))
    if len(completion_rows) != 4 or any(row.get("exit_status") != 0 for row in completion_rows):
        raise ValueError("application completion events are incomplete or failed")
    for row in completion_rows:
        key = (row["mode"], int(row["rows"]))
        workload = by_key[key]
        if row["unique_source_rows"] != workload["unique_source_rows_traversed"]:
            raise ValueError(f"application/JSON unique traversal mismatch: {key}")
        if row["peak_rss_bytes"] != workload["peak_rss_bytes"]:
            raise ValueError(f"application/JSON peak RSS mismatch: {key}")
        if not math.isclose(row["total_elapsed_seconds"], workload["timing_seconds"]["total_elapsed_seconds"], rel_tol=1e-12):
            raise ValueError(f"application/JSON runtime mismatch: {key}")

    scheduler_path = evidence_root / "transfer/phase6_benchmark_scheduler_51193.mgmt01.txt"
    scheduler = scheduler_path.read_text(encoding="utf-8")
    scheduler_fields = {}
    for name, pattern in {
        "job_state": r"job_state\s*=\s*(\S+)",
        "exit_status": r"Exit_status\s*=\s*(\S+)",
        "cpu_percent": r"resources_used\.cpupercent\s*=\s*(\S+)",
        "cpu_time": r"resources_used\.cput\s*=\s*(\S+)",
        "memory_used": r"resources_used\.mem\s*=\s*(\S+)",
        "walltime": r"resources_used\.walltime\s*=\s*(\S+)",
        "allocated_cpus": r"Resource_List\.ncpus\s*=\s*(\S+)",
        "allocated_memory": r"Resource_List\.mem\s*=\s*(\S+)",
        "allocated_walltime": r"Resource_List\.walltime\s*=\s*(\S+)",
        "stageout_status": r"Stageout_status\s*=\s*(\S+)",
    }.items():
        match = re.search(pattern, scheduler)
        if not match:
            raise ValueError(f"scheduler accounting lacks {name}")
        scheduler_fields[name] = match.group(1)
    if (scheduler_fields["job_state"], scheduler_fields["exit_status"], scheduler_fields["allocated_cpus"],
            scheduler_fields["allocated_memory"], scheduler_fields["allocated_walltime"]) != ("F", "0", "1", "8gb", "00:30:00"):
        raise ValueError(f"scheduler outcome/resources disagree with accepted benchmark envelope: {scheduler_fields}")
    if scheduler_fields["stageout_status"] != "1":
        raise ValueError("expected stageout status anomaly not found; update interpretation")
    verification = {
        "archive_sha256": EXPECTED_ARCHIVE_SHA256,
        "archive_size_bytes": EXPECTED_ARCHIVE_SIZE,
        "archive_member_integrity": "PASS; six required evidence files match extracted originals",
        "summary_json_csv_worker_reconciliation": "PASS",
        "application_completion_events": 4,
        "application_exit_statuses": [0, 0, 0, 0],
        "scheduler_accounting_sanitized": scheduler_fields,
        "application_completion_marker": "PASS",
        "summary_csv_scalar_metric_count": len(csv_values),
        "stageout_status_interpretation": "status 1 is unexplained; application exit is 0, marker is present, and evidence archive checksum/member comparisons pass",
    }
    return summary, workloads, verification


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"refusing to write empty aggregate: {path}")
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def create_figures(workloads: list[dict[str, Any]], support_rows: list[dict[str, Any]],
                   capacity_rows: list[dict[str, Any]], output: Path) -> list[dict[str, str]]:
    plt.rcParams.update({"font.size": 10, "axes.titlesize": 12, "axes.labelsize": 10,
                         "figure.facecolor": "white", "axes.facecolor": "white",
                         "savefig.facecolor": "white", "font.family": "DejaVu Sans"})
    palette = {"collector": "#0072B2", "adapter": "#D55E00", "stream": "#0072B2",
               "finalization": "#E69F00", "serialization": "#009E73"}
    figs: list[dict[str, str]] = []

    def save(fig: Any, slug: str, title: str, caption: str) -> None:
        png = output / f"{EXPECTED_RUN_ID}_{slug}.png"
        pdf = output / f"{EXPECTED_RUN_ID}_{slug}.pdf"
        fig.savefig(png, dpi=320, bbox_inches="tight")
        fig.savefig(pdf, bbox_inches="tight")
        plt.close(fig)
        figs.append({"slug": slug, "title": title, "caption": caption,
                     "png": png.as_posix(), "pdf": pdf.as_posix()})

    # 1. Unique source-stream throughput.
    fig, ax = plt.subplots(figsize=(6.8, 4.0))
    xs = np.arange(2)
    width = 0.34
    for offset, mode in enumerate(("collector", "adapter")):
        items = sorted((w for w in workloads if w["workload"]["mode"] == mode),
                       key=lambda w: w["workload"]["synthetic_source_rows"])
        ax.bar(xs + (offset - 0.5) * width,
               [w["workload"]["source_stream_unique_rows_per_second"] for w in items], width,
               color=palette[mode], label=mode.title())
    ax.set_xticks(xs, ["20,000 rows", "100,000 rows"])
    ax.set_ylabel("Unique source rows / second")
    ax.set_title("Synthetic benchmark: source-stream throughput")
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=.2)
    save(fig, "source_stream_throughput", "Source-stream throughput",
         "Unique source records processed per second during streaming; adapter fold views overlap and are not summed.")

    # 2. Streaming and statistical finalization components; do not use the legacy aggregate field.
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    labels = [f"{w['workload']['mode'].title()}\n{w['workload']['synthetic_source_rows']//1000}k"
              for w in workloads]
    xs = np.arange(len(workloads))
    width = .34
    ax.bar(xs - width/2, [w["timing_seconds"]["source_stream_wall_seconds"] for w in workloads], width,
           color=palette["stream"], label="Source stream")
    ax.bar(xs + width/2, [w["timing_seconds"]["statistical_finalization_seconds"] for w in workloads], width,
           color=palette["finalization"], label="Statistical finalization")
    ax.set_xticks(xs, labels)
    ax.set_ylabel("Seconds")
    ax.set_title("Synthetic benchmark: measured runtime components")
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=.2)
    save(fig, "runtime_components", "Runtime component comparison",
         "Source-stream and statistical-finalization wall times from unambiguous fields; CSV/JSON setup and total time are reported separately.")

    # 3. Per-worker peak RSS with a distinct scheduler measure stated in caption.
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    bars = ax.bar(xs, [w["peak_rss_bytes"] / (1024**3) for w in workloads],
                  color=[palette[w["workload"]["mode"]] for w in workloads])
    ax.set_xticks(xs, labels)
    ax.set_ylabel("Worker peak RSS (GiB, 2^30 bytes)")
    ax.set_title("Synthetic benchmark: worker memory")
    ax.grid(axis="y", alpha=.2)
    for bar, w in zip(bars, workloads):
        ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+.02,
                f"{bar.get_height():.2f}", ha="center", va="bottom", fontsize=9)
    save(fig, "peak_rss", "Worker peak RSS",
         "Peak worker-process RSS (`resource.ru_maxrss`) for each synthetic workload. PBS scheduler `resources_used.mem` is a separate accounting measure.")

    # 4. Observed streaming time by synthetic source size only.
    fig, ax = plt.subplots(figsize=(6.8, 4.0))
    for mode in ("collector", "adapter"):
        items = sorted((w for w in workloads if w["workload"]["mode"] == mode),
                       key=lambda w: w["workload"]["synthetic_source_rows"])
        ax.plot([w["workload"]["synthetic_source_rows"] for w in items],
                [w["timing_seconds"]["source_stream_wall_seconds"] for w in items],
                marker="o", linewidth=2, color=palette[mode], label=mode.title())
    ax.set_xlabel("Synthetic unique source records")
    ax.set_ylabel("Source-stream wall time (seconds)")
    ax.set_title("Synthetic streaming scalability (two measured sizes)")
    ax.set_xticks([20_000, 100_000], ["20,000", "100,000"])
    ax.legend(frameon=False)
    ax.grid(alpha=.2)
    save(fig, "streaming_scalability", "Streaming scalability",
         "Only the two observed synthetic sizes are plotted; no intermediate measurements or real-data extrapolation is implied.")

    # 5. Fold support identities within each workload; adapter fold rows are overlapping views.
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 4.2), sharey=True)
    for ax, n in zip(axes, (20_000, 100_000)):
        rows = [r for r in support_rows if int(r["synthetic_source_rows"]) == n]
        xlabels = [f"{r['mode'].title()}\nFold {r['fold_number']}" for r in rows]
        x = np.arange(len(rows))
        eligible = np.array([int(r["eligible_rows"]) for r in rows])
        excluded = np.array([int(r["excluded_rows"]) for r in rows])
        ax.bar(x, eligible, color="#009E73", label="Eligible")
        ax.bar(x, excluded, bottom=eligible, color="#CC79A7", label="Excluded")
        ax.scatter(x, [int(r["eligible_inner_fit_rows"]) for r in rows], marker="D", s=28,
                   color="#333333", label="Eligible inner-fit")
        ax.set_xticks(x, xlabels)
        ax.set_title(f"{n:,} unique source rows")
        ax.grid(axis="y", alpha=.2)
    axes[0].set_ylabel("Fold-assigned rows")
    fig.suptitle("Synthetic fold support conservation", y=.98)
    fig.text(.5, .91, "Each stacked bar: assigned = eligible + excluded; diamond = eligible inner-fit",
             ha="center", va="center", fontsize=9)
    handles, labels = axes[1].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=8, loc="lower center", ncol=3)
    fig.tight_layout(rect=[0, .10, 1, .86])
    save(fig, "fold_support_conservation", "Fold support conservation",
         "For each fold view, assigned rows equal eligible plus excluded rows. Adapter Fold 1/Fold 2 populations overlap; they are not unique source counts.")

    # 6. Sampling capacity utilization, max state where multiple raw labels exist.
    selected = [r for r in capacity_rows if r["scope"] in {"natural", "attack", "mi_state_max", "raw_label_descriptive_max"}]
    scopes = [("natural", "Natural sample / cap"), ("attack", "Attack sample / cap"),
              ("mi_state_max", "Largest MI raw-label state / cap"),
              ("raw_label_descriptive_max", "Largest descriptive label sample / cap")]
    groups = []
    for workload in workloads:
        mode = workload["workload"]["mode"]
        n = workload["workload"]["synthetic_source_rows"]
        for fold in workload["folds"]:
            groups.append((mode, n, int(fold["fold_id"].rsplit("-", 1)[1])))
    unique_groups = list(dict.fromkeys(groups))
    fig, ax = plt.subplots(figsize=(9.0, 4.6))
    x = np.arange(len(unique_groups))
    width = .19
    colors = ["#0072B2", "#D55E00", "#009E73", "#CC79A7"]
    for j, (scope, caption) in enumerate(scopes):
        vals = []
        for mode, n, fold_number in unique_groups:
            matching = [r for r in selected if r["mode"] == mode and int(r["synthetic_source_rows"]) == n
                        and int(r["fold_number"]) == fold_number and r["seed"] == SEEDS[0] and r["scope"] == scope]
            if not matching:
                raise ValueError(f"missing sample utilization record: {(mode,n,fold_number,scope)}")
            vals.append(float(matching[0]["utilization_pct"]))
        ax.bar(x + (j-1.5)*width, vals, width, label=caption, color=colors[j])
    ax.set_xticks(x, [f"{m.title()} {n//1000}k\nF{f}" for m,n,f in unique_groups], rotation=0)
    ax.set_ylabel("Capacity used (%)")
    ax.set_ylim(0, 112)
    ax.set_title("Synthetic sample-state capacity utilization")
    ax.legend(frameon=False, fontsize=8, ncol=2)
    ax.grid(axis="y", alpha=.2)
    save(fig, "sampling_capacity_utilization", "Sample capacity utilization",
         "Largest raw-label states and descriptive samples are shown per fold. Seed counts were reconciled for both approved seeds; no real-fold sample is represented.")
    return figs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-root", type=Path, default=ROOT / "hpc/results/phase6")
    args = parser.parse_args()
    evidence_root = args.evidence_root.resolve(strict=True)
    data_dir = ROOT / "reports/figures/data" / EXPECTED_RUN_ID
    fig_dir = ROOT / "reports/figures/phase6_feature_engineering" / EXPECTED_RUN_ID
    if data_dir.exists() or fig_dir.exists():
        raise SystemExit(f"refusing to overwrite an existing immutable visualization run: {EXPECTED_RUN_ID}")
    summary, workloads, verification = verify_evidence(evidence_root)
    data_dir.mkdir(parents=True, exist_ok=False)
    fig_dir.mkdir(parents=True, exist_ok=False)
    workload_rows, support_rows, capacity_rows = [], [], []
    for item in workloads:
        work, timing = item["workload"], item["timing_seconds"]
        size = int(work["synthetic_source_rows"])
        workload_rows.append({
            "mode": work["mode"], "synthetic_source_rows": size,
            "unique_source_rows_traversed": int(item["unique_source_rows_traversed"]),
            "source_stream_wall_seconds": timing["source_stream_wall_seconds"],
            "source_stream_unique_rows_per_second": work["source_stream_unique_rows_per_second"],
            "statistical_finalization_seconds": timing["statistical_finalization_seconds"],
            "distribution_summary_seconds": timing["distribution_summary_seconds"],
            "spearman_seconds": timing["spearman_seconds"],
            "mutual_information_seconds": timing["mutual_information_seconds"],
            "serialization_seconds": timing["serialization_seconds"],
            "fixture_generation_seconds": timing.get("synthetic_fixture_generation"),
            "support_reference_preparation_seconds": timing.get("synthetic_support_reference_preparation", 0.0),
            "total_elapsed_seconds": timing["total_elapsed_seconds"],
            "collection_wall_including_finalize_seconds_legacy": timing["collection_wall_including_finalize_seconds"],
            "peak_rss_bytes": int(item["peak_rss_bytes"]),
            "peak_rss_gib": item["peak_rss_bytes"] / (1024**3),
            "peak_rss_source": item["peak_rss_source"],
            "exit_status": int(item["exit_status"]),
            "provenance": item["provenance"],
        })
        for fold in item["folds"]:
            fold_num = int(fold["fold_id"].rsplit("-", 1)[1])
            support_rows.append({
                "mode": work["mode"], "synthetic_source_rows": size,
                "unique_source_rows_traversed_once": int(item["unique_source_rows_traversed"]),
                "fold_number": fold_num, "fold_id": fold["fold_id"],
                "assigned_rows": int(fold["fold_assigned_rows"]),
                "eligible_rows": int(fold["fold_eligible_rows"]),
                "excluded_rows": int(fold["fold_excluded_rows"]),
                "eligible_inner_fit_rows": int(fold["eligible_fit_rows"]),
                "conservation_pass": True,
                "overlapping_fold_views": work["mode"] == "adapter",
                "provenance": item["provenance"],
            })
            cap = fold["sample_state_capacities"]
            seeds = cap["realized_sample_sizes_by_seed"]
            for seed, sampled in seeds.items():
                scopes = [
                    ("natural", int(sampled["natural_population_n"]), int(sampled["natural_sample_n"]), int(cap["natural_cap"])),
                    ("attack", int(sampled["attack_population_n"]), int(sampled["attack_sample_n"]), int(cap["class_attack_cap"])),
                ]
                for label, sample_n in sampled["raw_attack_label_state_n"].items():
                    scopes.append((f"mi_state:{label}", int(sampled["attack_population_n"]), int(sample_n), int(cap["mi_per_raw_label_state_cap"])))
                for label, sample_n in sampled["raw_attack_label_descriptive_sample_n"].items():
                    scopes.append((f"raw_label_descriptive:{label}", int(sampled["attack_population_n"]), int(sample_n), int(cap["raw_attack_label_descriptive_cap"])))
                mi_vals = list(sampled["raw_attack_label_state_n"].values())
                desc_vals = list(sampled["raw_attack_label_descriptive_sample_n"].values())
                scopes.extend([
                    ("mi_state_max", int(sampled["attack_population_n"]), max(mi_vals), int(cap["mi_per_raw_label_state_cap"])),
                    ("raw_label_descriptive_max", int(sampled["attack_population_n"]), max(desc_vals), int(cap["raw_attack_label_descriptive_cap"])),
                ])
                for scope, population, sample_n, capacity in scopes:
                    capacity_rows.append({
                        "mode": work["mode"], "synthetic_source_rows": size,
                        "fold_number": fold_num, "fold_id": fold["fold_id"], "seed": seed,
                        "scope": scope, "population_rows": population,
                        "sample_rows": sample_n, "capacity_rows": capacity,
                        "utilization_pct": 100.0 * sample_n / capacity,
                        "natural_sample_rows": int(sampled["natural_sample_n"]),
                        "benign_census_rows": int(sampled["benign_census_n"]),
                        "provenance": item["provenance"],
                    })

    workload_rows.sort(key=lambda r: (r["mode"], r["synthetic_source_rows"]))
    support_rows.sort(key=lambda r: (r["synthetic_source_rows"], r["mode"], r["fold_number"]))
    capacity_rows.sort(key=lambda r: (r["synthetic_source_rows"], r["mode"], r["fold_number"], r["seed"], r["scope"]))
    write_csv(data_dir / "benchmark_workloads.csv", workload_rows)
    write_csv(data_dir / "fold_support.csv", support_rows)
    write_csv(data_dir / "sampling_capacity.csv", capacity_rows)
    inputs = [evidence_root / EVIDENCE_ARCHIVE, evidence_root / EVIDENCE_SUMMARY,
              evidence_root / EVIDENCE_CSV, evidence_root / "ddos_p6syn_bench.o51193",
              evidence_root / "transfer/phase6_benchmark_scheduler_51193.mgmt01.txt"]
    inputs.extend(evidence_root / Path(EVIDENCE_SUMMARY).parent / f"worker_{i:02d}.json" for i in range(1, 5))
    provenance = {
        "run_id": EXPECTED_RUN_ID,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "evidence_class": "HPC synthetic engineering benchmark; not CIC-DDoS2019 observations",
        "evidence_archive": EVIDENCE_ARCHIVE,
        "archive_sha256": EXPECTED_ARCHIVE_SHA256,
        "archive_size_bytes": EXPECTED_ARCHIVE_SIZE,
        "evidence_file_sha256": {str(path.relative_to(evidence_root)).replace("\\", "/"): sha256(path) for path in inputs},
        "evidence_verification": verification,
        "benchmark_software": workloads[0]["environment"],
        "plotting_software": {"python": __import__("platform").python_version(),
                              "matplotlib": matplotlib.__version__, "numpy": np.__version__},
        "benchmark_chunk_rows": summary["chunk_size"],
        "benchmark_created_utc": summary["created_utc"],
        "metrics_source": "verified benchmark_summary.json, benchmark_summary.csv, worker_01..04.json, application log and scheduler accounting",
        "aggregation_script": "scripts/prepare_phase6_3_benchmark_results.py",
        "reproduction_command": "python scripts/prepare_phase6_3_benchmark_results.py --evidence-root hpc/results/phase6",
        "limitations": summary["limitations"],
        "privacy": "raw scheduler/application logs and downloaded tar archive remain under ignored hpc/results and are not committed",
    }
    (data_dir / "provenance.json").write_text(json.dumps(provenance, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    figure_records = create_figures(workloads, support_rows, capacity_rows, fig_dir)
    captions = "# Figure captions and inputs\n\n"
    for i, record in enumerate(figure_records, start=1):
        captions += f"## Figure {i}: {record['title']}\n\n{record['caption']}\n\n"
    captions += f"Source data: `reports/figures/data/{EXPECTED_RUN_ID}/benchmark_workloads.csv`, `fold_support.csv`, and `sampling_capacity.csv`. All measurements are synthetic-only.\n"
    (data_dir / "figure_captions.md").write_text(captions, encoding="utf-8")
    print(f"Evidence verification: PASS; archive SHA256={EXPECTED_ARCHIVE_SHA256}")
    print(f"Summary reconciliation: PASS ({len(workloads)} workloads; {verification['summary_csv_scalar_metric_count']} scalar CSV metrics)")
    print(f"Scheduler: F/exit 0; stageout status {verification['scheduler_accounting_sanitized']['stageout_status']} (unexplained)")
    print(f"Aggregate data: {data_dir.relative_to(ROOT)}")
    print(f"Figures: {fig_dir.relative_to(ROOT)} ({len(figure_records)} figures; PNG+PDF)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
