"""Immutable, versioned preprocessing artifact persistence."""

from __future__ import annotations

import hashlib
import csv
import json
import math
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .partitions import PartitionPlan
from .containment import CONTAINMENT_POLICY_SHA256, CONTAINMENT_POLICY_VERSION, fingerprint_intervals
from .preprocessing import FittedState


class ArtifactError(RuntimeError):
    pass


def fingerprint_json(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def save_new_artifact(
    directory: str | Path, state: FittedState, *, config: dict[str, Any],
    split_manifest: dict[str, Any], schema_fingerprint: str,
) -> Path:
    plan = PartitionPlan.from_dict(split_manifest)
    if plan.manifest_id != state.split_manifest_id:
        raise ArtifactError("split definition is not frozen or does not match fitted state")
    if config.get("protocol_id") != state.protocol_id or config.get("config_version") != state.config_version:
        raise ArtifactError("resolved configuration does not match fitted state")
    if state.protocol_id == "protocol_a_binary":
        if state.containment_policy_version != CONTAINMENT_POLICY_VERSION or state.containment_policy_sha256 != CONTAINMENT_POLICY_SHA256:
            raise ArtifactError("Protocol A artifact lacks the current completed-flow policy fingerprint")
        if state.split_intervals_sha256 != fingerprint_intervals(plan):
            raise ArtifactError("fitted eligibility interval fingerprint does not match the frozen split")
        if not state.eligibility_report.get("aggregate_rows"):
            raise ArtifactError("Protocol A artifact requires aggregate eligibility accounting")
    path = Path(directory)
    try:
        path.mkdir(parents=True, exist_ok=False)
    except FileExistsError as exc:
        raise ArtifactError(f"refusing to overwrite existing artifact directory: {path}") from exc
    manifest = {
        "artifact_format_version": "1.0.0",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "protocol_id": state.protocol_id,
        "config_version": state.config_version,
        "run_id": path.name,
        "fold_id": plan.fold_id or plan.manifest_id,
        "artifact_role": plan.role,
        "split_manifest_id": state.split_manifest_id,
        "split_definition": split_manifest,
        "resolved_config": config,
        "resolved_config_sha256": fingerprint_json(config),
        "fitted_state_sha256": fingerprint_json(state.to_dict()),
        "schema_fingerprint_sha256": schema_fingerprint,
        "containment_policy": {
            "version": state.containment_policy_version,
            "sha256": state.containment_policy_sha256,
            "split_intervals_sha256": state.split_intervals_sha256,
            "eligibility_aggregate_sha256": state.eligibility_report.get("aggregate_sha256", ""),
            "report_file": "eligibility_report.csv",
        },
        "feature_allowlist_and_order": state.feature_order,
        "cleaning_rules": config.get("cleaning", {}),
        "fitting_rows": state.fit_row_count,
        "fitting_target_counts": state.fit_target_counts,
        "fitting_raw_label_counts": state.fit_raw_label_counts,
        "software": {"python": sys.version, "platform": platform.platform()},
        "quality_verification": {
            "fit_rows_positive": state.fit_row_count > 0,
            "feature_order_unique": len(state.feature_order) == len(set(state.feature_order)),
            "all_imputation_values_finite": all(math.isfinite(v) for v in state.imputation_values.values()),
            "all_scaler_parameters_finite": all(
                math.isfinite(v)
                for v in [*state.scaler_center.values(), *state.scaler_scale.values()]
            ),
            "no_zero_scale_parameters": all(v != 0 for v in state.scaler_scale.values()),
        },
        "state": state.to_dict(),
    }
    target = path / "preprocessing_artifact.json"
    # Exclusive file creation prevents silently replacing any existing artifact file.
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    fd = os.open(target, flags, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as out:
            json.dump(manifest, out, indent=2, sort_keys=True, allow_nan=False)
            out.write("\n")
    except Exception:
        target.unlink(missing_ok=True)
        path.rmdir()
        raise
    if state.eligibility_report.get("aggregate_rows"):
        report_path = path / "eligibility_report.csv"
        fields = ["fold_id", "partition", "binary_class", "raw_label", "raw_attack_label", "disposition", "exclusion_reason", "rows"]
        with report_path.open("x", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(state.eligibility_report["aggregate_rows"])
    return target


def load_artifact(path: str | Path) -> tuple[FittedState, dict[str, Any]]:
    with Path(path).open("r", encoding="utf-8") as stream:
        manifest = json.load(stream)
    if manifest.get("artifact_format_version") != "1.0.0":
        raise ArtifactError("unsupported artifact format version")
    state = FittedState.from_dict(manifest["state"])
    if state.feature_order != manifest.get("feature_allowlist_and_order"):
        raise ArtifactError("artifact feature order does not match fitted state")
    split_doc = manifest.get("split_definition", {})
    expected_fold_id = split_doc.get("fold_id") or split_doc.get("manifest_id")
    if manifest.get("split_manifest_id") != state.split_manifest_id or split_doc.get("manifest_id") != state.split_manifest_id:
        raise ArtifactError("artifact split manifest ID does not match fitted state")
    if manifest.get("fold_id") != expected_fold_id:
        raise ArtifactError("artifact fold ID does not match split definition")
    if fingerprint_json(state.to_dict()) != manifest.get("fitted_state_sha256"):
        raise ArtifactError("fitted-state checksum mismatch")
    if state.protocol_id == "protocol_a_binary":
        policy = manifest.get("containment_policy", {})
        if (policy.get("version") != CONTAINMENT_POLICY_VERSION
                or policy.get("sha256") != CONTAINMENT_POLICY_SHA256
                or policy.get("split_intervals_sha256") != state.split_intervals_sha256
                or policy.get("eligibility_aggregate_sha256") != state.eligibility_report.get("aggregate_sha256")):
            raise ArtifactError("artifact completed-flow policy or eligibility provenance is inconsistent")
    if not all(manifest.get("quality_verification", {}).values()):
        raise ArtifactError("artifact failed stored quality verification")
    return state, manifest
