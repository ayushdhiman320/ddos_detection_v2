#!/usr/bin/env python3
"""Config-driven, partition-aware Protocol A preprocessing prototype.

This tool never writes into source directories. `fit` requires an approved frozen
split manifest. `transform-preview` is bounded to at most 5,000 rows per input.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from ddos_detection_v2.data.artifacts import load_artifact, save_new_artifact  # noqa: E402
from ddos_detection_v2.data.config import load_config  # noqa: E402
from ddos_detection_v2.data.partitions import PartitionPlan  # noqa: E402
from ddos_detection_v2.data.pipeline import iter_prepared_rows, schema_fingerprint, source_files  # noqa: E402
from ddos_detection_v2.data.preprocessing import fit_preprocessor, transform_prepared_row  # noqa: E402
from ddos_detection_v2.data.quality import candidate_inner_split_from_temporal_report  # noqa: E402


def _new_file(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    return path.open("x", encoding="utf-8", newline="")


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
    config = load_config(args.config)
    with Path(args.split_manifest).open("r", encoding="utf-8") as stream:
        split_doc = json.load(stream)
    plan = PartitionPlan.from_dict(split_doc)
    root = Path(args.dataset_root).expanduser().resolve(strict=True)
    artifact_dir = Path(args.artifact_dir).expanduser().resolve()
    if artifact_dir == root or root in artifact_dir.parents:
        raise ValueError("artifact directory must be outside the source dataset root")
    paths = source_files(root, config)
    fingerprint = schema_fingerprint(paths)
    factory = lambda: iter_prepared_rows(root, config, plan, chunk_size=args.chunk_size)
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
    artifact = save_new_artifact(
        artifact_dir, state, config=config, split_manifest=split_doc, schema_fingerprint=fingerprint
    )
    print(f"New fitted artifact: {artifact}")
    print(f"Fit rows: {state.fit_row_count}; scaler: {state.scaler_kind}")
    return 0


def command_transform_preview(args: argparse.Namespace) -> int:
    state, manifest = load_artifact(args.artifact)
    config = manifest["resolved_config"]
    with Path(args.split_manifest).open("r", encoding="utf-8") as stream:
        plan = PartitionPlan.from_dict(json.load(stream))
    if plan.manifest_id != state.split_manifest_id:
        raise ValueError("split manifest does not match the fitted artifact")
    input_path = Path(args.input).resolve(strict=True)
    dataset_root = Path(args.dataset_root).resolve(strict=True)
    try:
        input_path.relative_to(dataset_root / config["source"]["dataset_group"])
    except ValueError as exc:
        raise ValueError("Protocol A preview is restricted to November source paths") from exc
    out_dir = Path(args.output_dir)
    if out_dir.resolve() == dataset_root or dataset_root in out_dir.resolve().parents:
        raise ValueError("preview output directory must be outside the source dataset root")
    out_dir.mkdir(parents=True, exist_ok=False)
    feature_path, metadata_path = out_dir / "features_preview.csv", out_dir / "metadata_preview.csv"
    feature_rows = iter_prepared_rows(
        dataset_root, config, plan, chunk_size=args.chunk_size,
        only_paths=[input_path], include_outer_diagnostic=args.partition == "outer_validation",
    )
    with feature_path.open("x", encoding="utf-8", newline="") as ff, metadata_path.open("x", encoding="utf-8", newline="") as mf:
        fw = csv.writer(ff)
        fields = ["source_relative_path", "source_row_number", "raw_label", "timestamp_raw", "flow_id", "source_ip", "destination_ip", "target", "partition", "eligible", "exclusion_reason"]
        mw = csv.DictWriter(mf, fieldnames=fields, extrasaction="ignore")
        fw.writerow(state.feature_order); mw.writeheader()
        transformed = 0
        for row in feature_rows:
            if row.partition != args.partition:
                continue
            mw.writerow({**row.metadata, "eligible": row.eligible, "exclusion_reason": row.exclusion_reason})
            if not row.eligible:
                continue
            fw.writerow(transform_prepared_row(
                row, state, expected_partition=args.partition,
                split_manifest_id=plan.manifest_id,
            ))
            transformed += 1
            if transformed >= args.limit_rows:
                break
    print(f"Eligibility-filtered preview written to {out_dir} ({transformed} transformed {args.partition} rows; max {args.limit_rows})")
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
    fit.add_argument("--chunk-size", type=int, default=20_000)
    fit.add_argument("--scaler", choices=("none", "standard", "robust"), default="none")
    fit.set_defaults(func=command_fit)
    preview = subs.add_parser("transform-preview", help="transform at most 5,000 November rows with frozen artifacts")
    preview.add_argument("--artifact", required=True, type=Path)
    preview.add_argument("--split-manifest", required=True, type=Path)
    preview.add_argument("--dataset-root", required=True, type=Path)
    preview.add_argument("--input", required=True, type=Path)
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
