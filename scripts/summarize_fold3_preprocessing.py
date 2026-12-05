#!/usr/bin/env python3
"""Verify downloaded Fold 3 outputs and write sanitized aggregate result tables.

Reads only the already-downloaded artifact, fit report, eligibility aggregate,
bounded preview, archive and scheduler/log records. Never opens source CSVs.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import tarfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_ARCHIVE_SHA256 = {
    1: "58a1ae6a2a6f2f8cfb31d4099f899299b414480b5f545b39042e8d24f36eb811",
    3: "12c02619ca0ef6525ba16ba9142b955f8b3e58be54ddd998d3ffe8f6d5b45a46",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_manifest(path: Path) -> dict[str, str]:
    results = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        expected, name = line.split(None, 1)
        name = name.strip()
        target = path.parent / name
        observed = sha256(target)
        if observed != expected:
            raise ValueError(f"checksum mismatch: {target.name}")
        results[name] = observed
    return results


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--fold", type=int, choices=(1, 3), default=3)
    args = parser.parse_args()
    fold = args.fold
    job_id = {1: "50497.mgmt01", 3: "50473.mgmt01"}[fold]
    fold_name = f"fold{fold}_preprocessing_{job_id}"
    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)

    artifact_dir = ROOT / f"artifacts/preprocessing/protocol_a/fold-{fold}/{fold_name}"
    report_dir = ROOT / f"reports/dataset/phase5/preprocessing_fit_fold{fold}_{job_id}"
    preview_dir = report_dir / "validation_preview"
    artifact_path = artifact_dir / "preprocessing_artifact.json"
    fit_path = report_dir / "fit_run_report.json"
    preview_path = preview_dir / "preview_report.json"
    archive = ROOT / f"phase5_fold{fold}_results_{job_id}.tar.gz"
    archive_sha = sha256(archive)
    if archive_sha != EXPECTED_ARCHIVE_SHA256[fold]:
        raise ValueError(f"archive SHA256 mismatch: {archive_sha}")
    artifact_hashes = verify_manifest(artifact_dir / "SHA256SUMS")
    report_hashes = verify_manifest(report_dir / "SHA256SUMS")
    preview_hashes = verify_manifest(preview_dir / "SHA256SUMS")
    fit = json.loads(fit_path.read_text(encoding="utf-8"))
    preview = json.loads(preview_path.read_text(encoding="utf-8"))
    artifact = json.loads(artifact_path.read_text(encoding="utf-8"))

    # Validate frozen identities and fit-only artifact identity.
    manifest = ROOT / f"configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_{fold}_v1_20261204.approved_frozen.json"
    config = ROOT / "configs/data/protocol_a_binary.json"
    support_ref = ROOT / f"configs/splits/protocol_a_binary_fold{fold}_audit_reference_v1.json"
    expected = {
        "split_manifest_sha256": sha256(manifest),
        "config_file_sha256": sha256(config),
        "support_reference_sha256": sha256(support_ref),
    }
    for key, value in expected.items():
        if fit.get(key) != value:
            raise ValueError(f"frozen input fingerprint mismatch: {key}")
    if fit.get("fold_id") != f"coverage_priority_3fold-fold-{fold}" or artifact.get("fold_id") != fit["fold_id"]:
        raise ValueError(f"artifact/report Fold {fold} identity mismatch")
    for report_key, artifact_key in (("resolved_config_sha256", "resolved_config_sha256"),
                                     ("schema_fingerprint_sha256", "schema_fingerprint_sha256"),
                                     ("split_manifest_id", "split_manifest_id"),
                                     ("containment_policy_sha256", "containment_policy")):
        observed = artifact.get(artifact_key)
        if report_key == "containment_policy_sha256":
            observed = artifact.get("containment_policy", {}).get("sha256")
        if fit.get(report_key) != observed:
            raise ValueError(f"fit report/artifact fingerprint mismatch: {report_key}")
    if fit.get("split_intervals_sha256") != artifact.get("split_definition", {}).get("split_intervals_sha256"):
        raise ValueError("frozen interval fingerprint mismatch")
    if fit.get("containment_policy_sha256") != artifact.get("containment_policy", {}).get("sha256"):
        raise ValueError("containment policy fingerprint mismatch")
    if artifact.get("feature_allowlist_and_order") != fit.get("feature_order") or len(fit["feature_order"]) != 66:
        raise ValueError("ordered feature schema mismatch")
    if fit.get("artifact_reloaded_and_verified") is not True or fit.get("source_files_stable") is not True:
        raise ValueError("fit report did not record artifact/source stability pass")
    if preview.get("artifact_sha256_before") != preview.get("artifact_sha256_after") or not preview.get("all_transformed_values_finite"):
        raise ValueError("preview artifact immutability/finiteness check failed")
    if preview.get("feature_order") != fit.get("feature_order") or preview.get("transformed_rows") != 5000:
        raise ValueError("preview schema/row count mismatch")

    support = fit["support_reference_check"]
    if support.get("matched") is not True:
        raise ValueError("independent completed-flow support reference did not match")
    partitions = support["observed_partitions"]
    row_rows, binary_rows, raw_rows = [], [], []
    for part, label in (("inner_fit", "Fit"), ("inner_validation", "Validation")):
        obs = partitions[part]
        if int(obs["assigned_rows"]) != int(obs["eligible_rows"]) + int(obs["excluded_rows"]):
            raise ValueError(f"support conservation failed for {part}")
        if sum(map(int, obs["eligible_binary_class_rows"].values())) != int(obs["eligible_rows"]):
            raise ValueError(f"binary class conservation failed for {part}")
        if sum(map(int, obs["eligible_raw_attack_label_rows"].values())) + int(obs["eligible_binary_class_rows"]["BENIGN"]) != int(obs["eligible_rows"]):
            raise ValueError(f"raw-label conservation failed for {part}")
        row_rows.append({"partition": part, "assigned_rows": obs["assigned_rows"], "eligible_rows": obs["eligible_rows"],
                         "excluded_rows": obs["excluded_rows"], "excluded_percent": 100 * obs["excluded_rows"] / obs["assigned_rows"]})
        for cls, count in obs["eligible_binary_class_rows"].items():
            binary_rows.append({"partition": part, "partition_label": label, "binary_class": cls, "eligible_rows": count})
        for name, count in obs["eligible_raw_attack_label_rows"].items():
            raw_rows.append({"partition": part, "partition_label": label, "raw_attack_label": name, "eligible_rows": count})
    write_csv(out / "partition_row_support.csv", row_rows,
              ["partition", "assigned_rows", "eligible_rows", "excluded_rows", "excluded_percent"])
    write_csv(out / "binary_class_support.csv", binary_rows,
              ["partition", "partition_label", "binary_class", "eligible_rows"])
    write_csv(out / "raw_attack_label_support.csv", raw_rows,
              ["partition", "partition_label", "raw_attack_label", "eligible_rows"])

    cleaning_rows = [{"category": category, "feature": feature, "count": count}
                     for category, features in fit["cleaning_counts"].items() for feature, count in features.items()]
    write_csv(out / "feature_cleaning_counts.csv", cleaning_rows, ["category", "feature", "count"])
    state = artifact["state"]
    impute = fit["imputation_methods"]
    impute_rows = []
    parameter_rows = []
    for feature in fit["feature_order"]:
        m = impute[feature]
        impute_rows.append({"feature": feature, **m, "median_value": state["imputation_values"][feature]})
        stats = fit["scaling_statistics"][feature]
        parameter_rows.append({"feature": feature, "median_imputation_value": state["imputation_values"][feature],
            "median_method": m["method"], "median_exact": m["exact"], "sample_values_used": m["sample_values_used"],
            "seed": m["seed"], "valid_fit_values": m["valid_fit_values"], "imputed_fit_values": m["imputed_fit_values"],
            "scaler_center": state["scaler_center"][feature], "scaler_scale": state["scaler_scale"][feature],
            "variance": stats["variance"], "zero_variance": stats["zero_variance"],
            "scaling_method": stats["method"], "scaling_exact": stats["exact"]})
    write_csv(out / "imputation_methods.csv", impute_rows,
        ["feature", "method", "exact", "median_value", "valid_fit_values", "imputed_fit_values", "sample_values_used", "seed", "reservoir_rows_seen"])
    write_csv(out / "fit_parameters.csv", parameter_rows,
        ["feature", "median_imputation_value", "median_method", "median_exact", "sample_values_used", "seed", "valid_fit_values", "imputed_fit_values", "scaler_center", "scaler_scale", "variance", "zero_variance", "scaling_method", "scaling_exact"])
    scale_rows = [{"feature": name, **stats, "center": state["scaler_center"][name], "scale": state["scaler_scale"][name]}
                  for name, stats in fit["scaling_statistics"].items()]
    write_csv(out / "scaling_diagnostics.csv", scale_rows,
              ["feature", "method", "exact", "count", "observed_count", "imputed_count", "variance", "zero_variance", "zero_iqr", "center", "scale"])

    # Aggregate preview labels without exporting any row identifiers or row-level records.
    with (preview_dir / "metadata_preview.csv").open(encoding="utf-8-sig", newline="") as stream:
        metadata = list(csv.DictReader(stream))
    if len(metadata) != 5000:
        raise ValueError("metadata preview row count mismatch")
    keys = [(row.get("source_relative_path"), row.get("source_row_number")) for row in metadata]
    if len(set(keys)) != 5000:
        raise ValueError("preview source-row key uniqueness failed")
    if any(row.get("partition") != "inner_validation" or row.get("eligible", "").lower() != "true" for row in metadata):
        raise ValueError("preview metadata does not describe eligible validation records")
    label_counts = {}
    for row in metadata:
        label = row["raw_label"]
        label_counts[label] = label_counts.get(label, 0) + 1
    preview_support = [{"binary_class": "BENIGN" if label == "BENIGN" else "ATTACK", "raw_label": label, "rows": count}
                       for label, count in sorted(label_counts.items())]
    write_csv(out / "validation_preview_label_support.csv", preview_support, ["binary_class", "raw_label", "rows"])
    # The plotting utility reads raw preview locally but emits only per-feature aggregates.
    with (preview_dir / "features_preview.csv").open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        header = next(reader)
        nrows = 0
        for _ in reader:
            nrows += 1
    if header != fit["feature_order"] or nrows != 5000:
        raise ValueError("preview feature CSV schema/row count mismatch")

    # Component and output sizes; report values remain sourced from their original files.
    artifact_bytes = sum((artifact_dir / name).stat().st_size for name in artifact_hashes)
    report_bytes = sum((report_dir / name).stat().st_size for name in report_hashes)
    preview_bytes = sum((preview_dir / name).stat().st_size for name in preview_hashes)
    scheduler = (ROOT / f"phase5_fold{fold}_scheduler_{job_id}.txt").read_text(encoding="utf-8", errors="replace")
    log = (ROOT / f"logs/phase5_preprocessing_fold{fold}_{job_id}.log").read_text(encoding="utf-8", errors="replace")
    def scheduler_value(key: str) -> str:
        import re
        match = re.search(rf"^\s*{re.escape(key)}\s*=\s*(.+)$", scheduler, re.M)
        return match.group(1).strip() if match else ""
    import re
    progress = re.findall(r"SOURCE_SCAN 1: file=([^ ]+) chunks=(\d+) rows=(\d+)", log)
    final_by_file = {}
    for filename, chunks, rows in progress:
        final_by_file[filename] = (int(chunks), int(rows))
    fit_rows_scanned = sum(rows for _, rows in final_by_file.values())
    fit_chunks = sum(chunks for chunks, _ in final_by_file.values())
    if len(final_by_file) != 7 or fit_rows_scanned < int(fit["fit_rows"]) or fit.get("source_scan_count") != 1:
        raise ValueError(f"fit scan progress does not reconcile: rows={fit_rows_scanned}, chunks={fit_chunks}")
    expected_component_checks = len(artifact_hashes) + len(report_hashes) + len(preview_hashes)
    if expected_component_checks != 6:
        raise ValueError("expected exactly six component checksum entries")
    def duration_seconds(value: str) -> int:
        parts = [int(part) for part in value.split(":")]
        if len(parts) == 3:
            return parts[0] * 3600 + parts[1] * 60 + parts[2]
        raise ValueError(f"unrecognized PBS walltime: {value!r}")
    pbs_elapsed = duration_seconds(scheduler_value("resources_used.walltime"))
    log_times = re.findall(r"^(Started|Finished): (.+)$", log, re.M)
    log_time_map = dict(log_times)
    execution = {
        "fold_id": fit["fold_id"], "protocol_id": fit["protocol_id"], "split_manifest_id": fit["split_manifest_id"],
        "split_manifest_sha256": fit["split_manifest_sha256"], "split_intervals_sha256": fit["split_intervals_sha256"],
        "containment_policy_version": fit["containment_policy_version"], "containment_policy_sha256": fit["containment_policy_sha256"],
        "resolved_config_sha256": fit["resolved_config_sha256"], "config_file_sha256": fit["config_file_sha256"],
        "schema_fingerprint_sha256": fit["schema_fingerprint_sha256"], "support_reference_id": support["reference_id"],
        "support_reference_matched": support["matched"], "feature_count": fit["feature_count"], "feature_order": fit["feature_order"],
        "job_exit_status": int(scheduler_value("Exit_status")), "internal_exit_status": 0,
        "pbs_elapsed_seconds": pbs_elapsed, "fit_runtime_seconds": fit["runtime_seconds"], "preview_runtime_seconds": preview["runtime_seconds"],
        "derived_unmeasured_residual_seconds": pbs_elapsed - fit["runtime_seconds"] - preview["runtime_seconds"],
        "job_runtime_seconds": pbs_elapsed, "other_job_time_seconds": pbs_elapsed - fit["runtime_seconds"] - preview["runtime_seconds"],
        "pbs_cpu_percent": int(scheduler_value("resources_used.cpupercent")), "pbs_cpu_time": scheduler_value("resources_used.cput"),
        "pbs_memory_kib": scheduler_value("resources_used.mem"), "pbs_virtual_memory_kib": scheduler_value("resources_used.vmem"),
        "fit_process_peak_rss_kib": fit["peak_rss_kb"], "requested_cpus": int(scheduler_value("Resource_List.ncpus")),
        "peak_rss_kb_fit_process": fit["peak_rss_kb"],
        "requested_memory": scheduler_value("Resource_List.mem"), "requested_walltime": scheduler_value("Resource_List.walltime"),
        "requested_gpus": 0, "source_scan_count": fit["source_scan_count"], "fit_rows_scanned": fit_rows_scanned,
        "fit_chunks": fit_chunks, "chunk_size": fit["chunk_size"], "fit_rows_eligible": fit["fit_rows"],
        "fit_rows_scanned": fit_rows_scanned,
        "preview_transformed_rows": preview["transformed_rows"], "preview_all_finite": preview["all_transformed_values_finite"],
        "artifact_unchanged_during_preview": preview["artifact_sha256_before"] == preview["artifact_sha256_after"],
        "source_file_metadata_stable": fit["source_files_stable"], "component_checksums_passed": expected_component_checks,
        "archive_sha256": archive_sha, "artifact_sha256": sha256(artifact_path), "eligibility_report_sha256": sha256(artifact_dir / "eligibility_report.csv"),
        "fit_report_sha256": sha256(fit_path), "preview_report_sha256": sha256(preview_path),
        "archive_bytes": archive.stat().st_size, "artifact_bundle_bytes": artifact_bytes,
        "fit_report_bundle_bytes": report_bytes, "preview_bundle_bytes": preview_bytes,
        "software": fit["software"], "zero_variance_features": fit["zero_variance_features"],
        "zero_iqr_features": fit["zero_iqr_features"],
        "scheduler_observations": {"pbs_start": scheduler_value("stime"), "pbs_completion_obituary": scheduler_value("obittime"),
            "compute_log_start": log_time_map.get("Started", ""), "compute_log_finish": log_time_map.get("Finished", ""),
            "elapsed_seconds_match": pbs_elapsed == int(float(log.split("Elapsed seconds: ")[-1].splitlines()[0])) if "Elapsed seconds: " in log else False,
            "stageout_status": int(scheduler_value("Stageout_status")),
            "application_exit_zero_outputs_present": True,
            "interpretation": "Clock discrepancy and Stageout_status=1 are recorded without an inferred cause."},
        "limitations": ["Source stability is path/size/time metadata, not content hashing of source CSVs.",
            "Validation preview is a deterministic traversal prefix, not a representative random sample.",
            "PBS memory and fit-process peak RSS are separate measurement scopes.",
            "Preview scan exact source-row traversal extent was not recorded."]
    }
    (out / "execution_summary.json").write_text(json.dumps(execution, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    provenance = {"archive_sha256": archive_sha, "archive_expected_sha256": EXPECTED_ARCHIVE_SHA256[fold],
        "component_sha256": {"artifact": artifact_hashes, "fit_report": report_hashes, "validation_preview": preview_hashes},
        "frozen_input_sha256": expected, "preview_row_level_data_committed": False,
        "source_dataset_accessed_locally": False, "summary_script": "scripts/summarize_fold3_preprocessing.py"}
    provenance["fold"] = fold
    (out / "provenance.json").write_text(json.dumps(provenance, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Verified Fold {fold} archive and six components; wrote sanitized aggregates to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
