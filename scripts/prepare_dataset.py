#!/usr/bin/env python3
"""Config-driven, partition-aware Protocol A preprocessing prototype.

This tool never writes into source directories. `fit` requires an approved frozen
split manifest. `transform-preview` is bounded to at most 5,000 rows per input.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import socket
import shutil
import sys
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from ddos_detection_v2.data.artifacts import load_artifact, save_new_artifact  # noqa: E402
from ddos_detection_v2.data.artifacts import fingerprint_json  # noqa: E402
from ddos_detection_v2.data.config import load_config  # noqa: E402
from ddos_detection_v2.data.partitions import PartitionPlan  # noqa: E402
from ddos_detection_v2.data.pipeline import iter_prepared_rows, schema_fingerprint, source_files  # noqa: E402
from ddos_detection_v2.data.preprocessing import fit_preprocessor, transform_prepared_row  # noqa: E402
from ddos_detection_v2.data.quality import candidate_inner_split_from_temporal_report  # noqa: E402
from ddos_detection_v2.data.support_reference import verify_support_reference  # noqa: E402
from ddos_detection_v2.data.containment import fingerprint_intervals  # noqa: E402


def _new_file(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    return path.open("x", encoding="utf-8", newline="")


def _source_signature(root: Path, paths: list[Path]) -> list[dict[str, int | str]]:
    signatures = []
    for path in paths:
        stat = path.stat()
        signatures.append({"path": path.relative_to(root).as_posix(), "size_bytes": stat.st_size,
                           "mtime_ns": stat.st_mtime_ns, "ctime_ns": stat.st_ctime_ns,
                           "device": stat.st_dev, "inode": stat.st_ino})
    return signatures


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def command_plan(args: argparse.Namespace) -> int:
    report = candidate_inner_split_from_temporal_report(
        args.temporal_report, outer_cutoff_utc=args.outer_cutoff, fit_fraction=args.fit_fraction
    )
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    with _new_file(target) as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(f"Candidate split report written: {target}")
    print(f"Boundary candidate: {report['candidate_inner_validation_start_utc']}")
    print(f"Actual fit fraction: {report['actual_fit_fraction']:.4f}")
    print(f"Validation raw labels: {report['inner_validation_raw_label_counts']}")
    print(report["assessment"])
    return 0


def command_fit(args: argparse.Namespace) -> int:
    started = time.monotonic()
    config_file_sha256 = _sha256_file(Path(args.config))
    manifest_file_sha256 = _sha256_file(Path(args.split_manifest))
    support_reference_sha256 = _sha256_file(Path(args.support_reference))
    config = load_config(args.config)
    with Path(args.split_manifest).open("r", encoding="utf-8") as stream:
        split_doc = json.load(stream)
    plan = PartitionPlan.from_dict(split_doc)
    root = Path(args.dataset_root).expanduser().resolve(strict=True)
    artifact_dir = Path(args.artifact_dir).expanduser().resolve()
    report_dir = Path(args.report_dir).expanduser().resolve()
    if artifact_dir == root or root in artifact_dir.parents:
        raise ValueError("artifact directory must be outside the source dataset root")
    if report_dir == root or root in report_dir.parents:
        raise ValueError("fit report directory must be outside the source dataset root")
    if config["protocol_id"] != "protocol_a_binary":
        raise ValueError("this verified fit runner is restricted to Protocol A binary")
    if len(config["feature_allowlist"]) != 66:
        raise ValueError(f"Protocol A binary fit requires exactly 66 approved features; found {len(config['feature_allowlist'])}")
    if artifact_dir.exists():
        raise FileExistsError(f"refusing to use existing immutable artifact directory: {artifact_dir}")
    if report_dir.exists():
        raise FileExistsError(f"refusing to use existing fit report directory: {report_dir}")
    artifact_dir.parent.mkdir(parents=True, exist_ok=True)
    disk = shutil.disk_usage(artifact_dir.parent)
    required_free = int(args.minimum_free_gb * 1024**3)
    if disk.free < required_free:
        raise OSError(f"insufficient free storage: {disk.free} bytes available; {required_free} required")
    paths = source_files(root, config)
    if len(paths) != args.expected_source_file_count:
        raise ValueError(f"expected {args.expected_source_file_count} approved November source files; found {len(paths)}")
    with Path(args.support_reference).open("r", encoding="utf-8") as stream:
        support_reference = json.load(stream)
    allowed_names = sorted(support_reference.get("source_files", []))
    if sorted(p.name for p in paths) != allowed_names:
        raise ValueError("source file allowlist does not match the independent support reference")
    source_before = _source_signature(root, paths)
    fingerprint = schema_fingerprint(paths)

    scan_number = 0
    def factory():
        nonlocal scan_number
        scan_number += 1
        print(f"SOURCE_SCAN {scan_number}: starting {len(paths)} November CSVs", flush=True)
        def progress(source_rel: str, chunks: int, rows: int, elapsed: float) -> None:
            print(f"SOURCE_SCAN {scan_number}: file={source_rel} chunks={chunks} rows={rows} elapsed_s={elapsed:.1f}", flush=True)
        return iter_prepared_rows(root, config, plan, chunk_size=args.chunk_size,
                                  progress_callback=progress, feature_partitions={"inner_fit"})

    state = fit_preprocessor(
        factory,
        protocol_id=config["protocol_id"],
        config_version=config["config_version"],
        split_manifest_id=plan.manifest_id,
        feature_order=config["feature_allowlist"],
        scaler_kind=args.scaler,
        seed=int(config["imputation"]["seed"]),
        reservoir_rows=int(config["imputation"]["reservoir_rows"]),
        max_exact_values_per_feature=int(config["imputation"]["max_exact_values_per_feature"]),
        split_plan=plan,
    )
    if scan_number != 1:
        raise RuntimeError(f"single-pass preprocessing expected 1 full source scan; observed {scan_number}")
    support_check = verify_support_reference(state.eligibility_report, support_reference, fold_id=plan.fold_id)
    source_after = _source_signature(root, source_files(root, config))
    if source_after != source_before:
        raise RuntimeError("source file list, size, or mtime changed during preprocessing fit")
    if (_sha256_file(Path(args.config)) != config_file_sha256
            or _sha256_file(Path(args.split_manifest)) != manifest_file_sha256
            or _sha256_file(Path(args.support_reference)) != support_reference_sha256):
        raise RuntimeError("config, manifest, or support reference changed during preprocessing fit")
    artifact = save_new_artifact(
        artifact_dir, state, config=config, split_manifest=split_doc, schema_fingerprint=fingerprint
    )
    loaded_state, _ = load_artifact(artifact)
    if loaded_state.to_dict() != state.to_dict():
        raise RuntimeError("saved artifact reload did not reproduce the fitted state")
    integrity = {"preprocessing_artifact.json": _sha256_file(artifact)}
    eligibility_path = artifact.parent / "eligibility_report.csv"
    if eligibility_path.exists():
        integrity[eligibility_path.name] = _sha256_file(eligibility_path)
    try:
        import numpy as np
        import pandas as pd
        import resource
        peak_rss_kb = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    except (ImportError, AttributeError):
        np = None
        pd = None
        peak_rss_kb = None
    run_report = {
        "run_id": artifact_dir.name,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "protocol_id": config["protocol_id"], "fold_id": plan.fold_id,
        "split_manifest_id": plan.manifest_id,
        "split_manifest_sha256": manifest_file_sha256,
        "split_intervals_sha256": fingerprint_intervals(plan),
        "containment_policy_version": state.containment_policy_version,
        "containment_policy_sha256": state.containment_policy_sha256,
        "schema_fingerprint_sha256": fingerprint,
        "resolved_config_sha256": fingerprint_json(config),
        "config_file_sha256": config_file_sha256,
        "feature_count": len(state.feature_order), "feature_order": state.feature_order,
        "chunk_size": args.chunk_size, "source_scan_count": scan_number,
        "source_scan_scope": "single full pass over approved November source allowlist; medians, eligibility, and scaling statistics accumulated together",
        "source_files_before": source_before, "source_files_after": source_after,
        "source_files_stable": True,
        "support_reference_check": support_check,
        "support_reference_sha256": support_reference_sha256,
        "fit_rows": state.fit_row_count, "fit_binary_class_rows": state.fit_target_counts,
        "fit_raw_label_rows": state.fit_raw_label_counts,
        "cleaning_counts": state.cleaning_counts,
        "imputation_methods": {name: {**method, "imputed_fit_values": state.fit_row_count - int(method["valid_fit_values"])}
                               for name, method in state.imputation_methods.items()},
        "scaler_kind": state.scaler_kind, "scaling_statistics": state.scaler_statistics,
        "scaler_center": state.scaler_center, "scaler_scale": state.scaler_scale,
        "zero_variance_features": [name for name, s in state.scaler_statistics.items() if s.get("zero_variance")],
        "zero_iqr_features": [name for name, s in state.scaler_statistics.items() if s.get("zero_iqr")],
        "random_seed": state.random_seed,
        "reservoir_rows": int(config["imputation"]["reservoir_rows"]),
        "max_exact_values_per_feature": int(config["imputation"]["max_exact_values_per_feature"]),
        "runtime_seconds": time.monotonic() - started,
        "peak_rss_kb": peak_rss_kb,
        "job_id": os.environ.get("PBS_JOBID", "local-or-unset"),
        "hostname": socket.gethostname(),
        "free_storage_bytes_at_start": disk.free,
        "software": {"python": sys.version, "platform": platform.platform(),
                     "numpy": getattr(np, "__version__", None), "pandas": getattr(pd, "__version__", None)},
        "artifact_sha256": integrity,
        "artifact_reloaded_and_verified": True,
    }
    report_dir.mkdir(parents=True, exist_ok=False)
    fit_report_path = report_dir / "fit_run_report.json"
    with fit_report_path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(run_report, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
    print(f"New fitted artifact: {artifact}")
    print(f"Fit rows: {state.fit_row_count}; scaler: {state.scaler_kind}; full source scans: {scan_number}")
    print(f"Support reference: PASS ({support_reference.get('reference_id')})")
    print(f"Run report: {fit_report_path}")
    return 0


def command_transform_preview(args: argparse.Namespace) -> int:
    started = time.monotonic()
    state, manifest = load_artifact(args.artifact)
    config = manifest["resolved_config"]
    with Path(args.split_manifest).open("r", encoding="utf-8") as stream:
        plan = PartitionPlan.from_dict(json.load(stream))
    if plan.manifest_id != state.split_manifest_id:
        raise ValueError("split manifest does not match the fitted artifact")
    dataset_root = Path(args.dataset_root).resolve(strict=True)
    input_paths = [Path(p).resolve(strict=True) for p in args.input] if args.input else source_files(dataset_root, config)
    approved = {p.resolve() for p in source_files(dataset_root, config)}
    if not input_paths or any(p not in approved for p in input_paths):
        raise ValueError("Protocol A preview inputs must be approved November source files")
    out_dir = Path(args.output_dir)
    if out_dir.resolve() == dataset_root or dataset_root in out_dir.resolve().parents:
        raise ValueError("preview output directory must be outside the source dataset root")
    if state.split_intervals_sha256 != fingerprint_intervals(plan):
        raise ValueError("artifact interval fingerprint does not match frozen Fold 2 manifest")
    if state.feature_order != config["feature_allowlist"] or len(state.feature_order) != 66:
        raise ValueError("artifact feature order/dimensionality differs from the approved 66-feature config")
    out_dir.mkdir(parents=True, exist_ok=False)
    feature_path, metadata_path = out_dir / "features_preview.csv", out_dir / "metadata_preview.csv"
    artifact_hash_before = _sha256_file(Path(args.artifact))
    eligibility_path = Path(args.artifact).parent / "eligibility_report.csv"
    eligibility_hash_before = _sha256_file(eligibility_path) if eligibility_path.exists() else None
    approved_paths = sorted(approved)
    before_sources = _source_signature(dataset_root, approved_paths)
    def progress(source_rel: str, chunks: int, rows: int, elapsed: float) -> None:
        print(f"PREVIEW_SCAN: file={source_rel} chunks={chunks} rows={rows} elapsed_s={elapsed:.1f}", flush=True)
    feature_rows = iter_prepared_rows(
        dataset_root, config, plan, chunk_size=args.chunk_size, only_paths=input_paths,
        include_outer_diagnostic=args.partition == "outer_validation", progress_callback=progress,
        feature_partitions={args.partition},
    )
    transformed = 0
    before_values = {name: [] for name in state.feature_order}
    after_values = {name: [] for name in state.feature_order}
    before_missing = {name: 0 for name in state.feature_order}
    with feature_path.open("x", encoding="utf-8", newline="") as ff, metadata_path.open("x", encoding="utf-8", newline="") as mf:
        fw = csv.writer(ff)
        fields = ["source_relative_path", "source_row_number", "raw_label", "timestamp_raw", "target", "partition", "eligible", "exclusion_reason", "artifact_id", "split_manifest_id"]
        mw = csv.DictWriter(mf, fieldnames=fields, extrasaction="ignore")
        fw.writerow(state.feature_order); mw.writeheader()
        for row in feature_rows:
            if row.partition != args.partition or not row.eligible:
                continue
            for name in state.feature_order:
                value = row.values.get(name)
                if value is None or not math.isfinite(value):
                    before_missing[name] += 1
                else:
                    before_values[name].append(float(value))
            transformed_row = transform_prepared_row(
                row, state, expected_partition=args.partition,
                split_manifest_id=plan.manifest_id,
            )
            if len(transformed_row) != len(state.feature_order) or not all(math.isfinite(v) for v in transformed_row):
                raise RuntimeError("preview transformed output failed feature count or finiteness check")
            fw.writerow(transformed_row)
            for name, value in zip(state.feature_order, transformed_row):
                after_values[name].append(float(value))
            mw.writerow({**row.metadata, "eligible": row.eligible, "exclusion_reason": row.exclusion_reason,
                         "artifact_id": manifest["run_id"], "split_manifest_id": plan.manifest_id})
            transformed += 1
            if transformed >= args.limit_rows:
                break
    if transformed != args.limit_rows:
        raise RuntimeError(f"preview found {transformed} eligible {args.partition} rows; required exactly {args.limit_rows}")
    after_sources = _source_signature(dataset_root, approved_paths)
    if after_sources != before_sources:
        raise RuntimeError("source file list, size, or mtime changed during preview")
    artifact_hash_after = _sha256_file(Path(args.artifact))
    eligibility_hash_after = _sha256_file(eligibility_path) if eligibility_path.exists() else None
    if artifact_hash_after != artifact_hash_before or eligibility_hash_after != eligibility_hash_before:
        raise RuntimeError("fitted artifact or eligibility report changed during preview")
    def distribution_summary(values: list[float]) -> dict[str, float | int]:
        if not values:
            return {"n": 0}
        ordered = sorted(values)
        def quantile(q: float) -> float:
            position = (len(ordered) - 1) * q
            lower, upper = math.floor(position), math.ceil(position)
            if lower == upper:
                return ordered[lower]
            weight = position - lower
            return ordered[lower] * (1.0 - weight) + ordered[upper] * weight
        return {"n": len(ordered), "min": ordered[0], "q25": quantile(.25),
                "median": quantile(.5), "q75": quantile(.75), "max": ordered[-1]}
    feature_distributions = {
        name: {"before_imputation_and_scaling": distribution_summary(before_values[name]),
              "before_missing": before_missing[name],
              "after_imputation_and_scaling": distribution_summary(after_values[name])}
        for name in state.feature_order
    }
    preview_report = {
        "partition": args.partition, "transformed_rows": transformed,
        "limit_rows_applied_to_eligible_transformed_rows": True,
        "feature_count": len(state.feature_order), "feature_order": state.feature_order,
        "feature_distribution_summaries": feature_distributions,
        "containment_policy_version": state.containment_policy_version,
        "containment_policy_sha256": state.containment_policy_sha256,
        "feature_order_matches_config": state.feature_order == config["feature_allowlist"],
        "all_transformed_values_finite": True, "fold_id": plan.fold_id,
        "split_manifest_id": plan.manifest_id, "split_intervals_sha256": state.split_intervals_sha256,
        "artifact_id": manifest["run_id"], "artifact_sha256_before": artifact_hash_before,
        "artifact_sha256_after": artifact_hash_after,
        "eligibility_report_sha256_before": eligibility_hash_before,
        "eligibility_report_sha256_after": eligibility_hash_after,
        "source_files_stable": True, "source_files": before_sources,
        "runtime_seconds": time.monotonic() - started,
    }
    with (out_dir / "preview_report.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(preview_report, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
    print(f"Eligibility-filtered preview written to {out_dir} ({transformed} transformed {args.partition} rows; max {args.limit_rows})")
    print(f"Artifact unchanged: {artifact_hash_before == artifact_hash_after}; finite {transformed}x{len(state.feature_order)} matrix verified")
    return 0


def command_verify(_: argparse.Namespace) -> int:
    suite = unittest.defaultTestLoader.discover(str(REPO / "tests" / "data_pipeline"))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    plan = subs.add_parser("plan-inner-split", help="derive a candidate from an existing temporal-block report only")
    plan.add_argument("--temporal-report", required=True, type=Path)
    plan.add_argument("--outer-cutoff", default="2018-11-03T15:55:00+00:00")
    plan.add_argument("--fit-fraction", type=float, default=.85)
    plan.add_argument("--output", required=True, type=Path)
    plan.set_defaults(func=command_plan)
    fit = subs.add_parser("fit", help="fit preprocessing on approved inner-fit rows only")
    fit.add_argument("--config", required=True, type=Path)
    fit.add_argument("--split-manifest", required=True, type=Path)
    fit.add_argument("--dataset-root", required=True, type=Path)
    fit.add_argument("--artifact-dir", required=True, type=Path)
    fit.add_argument("--report-dir", required=True, type=Path)
    fit.add_argument("--chunk-size", type=int, default=20_000)
    fit.add_argument("--scaler", choices=("none", "standard", "robust"), default="none")
    fit.add_argument("--support-reference", required=True, type=Path)
    fit.add_argument("--expected-source-file-count", required=True, type=int)
    fit.add_argument("--minimum-free-gb", type=float, default=1.0)
    fit.set_defaults(func=command_fit)
    preview = subs.add_parser("transform-preview", help="transform at most 5,000 November rows with frozen artifacts")
    preview.add_argument("--artifact", required=True, type=Path)
    preview.add_argument("--split-manifest", required=True, type=Path)
    preview.add_argument("--dataset-root", required=True, type=Path)
    preview.add_argument("--input", action="append", type=Path, help="approved November CSV; repeat to restrict inputs (default: all approved files)")
    preview.add_argument("--output-dir", required=True, type=Path)
    preview.add_argument("--limit-rows", required=True, type=int, choices=range(1, 5001))
    preview.add_argument("--partition", choices=("inner_validation", "outer_validation"), default="inner_validation")
    preview.add_argument("--chunk-size", type=int, default=20_000)
    preview.set_defaults(func=command_transform_preview)
    verify = subs.add_parser("verify", help="run synthetic standard-library tests")
    verify.set_defaults(func=command_verify)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
