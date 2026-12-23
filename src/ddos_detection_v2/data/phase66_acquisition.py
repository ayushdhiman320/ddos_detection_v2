"""Closed production boundary and shared synthetic acquisition lifecycle for Representation B."""
from __future__ import annotations

import json
from pathlib import Path
import re
import shutil

from .containment import CONTAINMENT_POLICY_SHA256, fingerprint_intervals
from .eligibility import EligibilityAccumulator
from .partitions import PartitionPlan
from .phase64_release import NOVEMBER_RELATIVE, SOURCE_FILES
from .phase64_runtime import enforce_memory_limit, snapshot
from .phase66_representation import (
    CONFIG_SHA256, DECISION_SHA256, SCHEMA_SHA256, _fit_generated, _pinned, _strict_json, sha256,
)
from .pipeline import iter_prepared_rows, schema_fingerprint, source_files
from .release_identity import verify_project_import_origins, verify_release_archive
from .storage import enforce_minimum_headroom, parse_df_available_kib, parse_lustre_quota
from .support_reference import verify_support_reference

SOURCE_ALLOWLIST = tuple(f"{NOVEMBER_RELATIVE}/{name}" for name in sorted(SOURCE_FILES))
RESOURCES = {"queue": "workq", "cpus": 1, "memory_gib": 8, "walltime": "08:00:00", "gpus": 0}
CHUNK_SIZE = 20_000
MIN_HEADROOM = 1024**3
AUTH_SCHEMA = "phase66-run-binding-v2"
FOLD_HASHES = {
    1: ("a2e848500d60321cf513c74c04633ab8d21869c89da8b070599c60a3a07578bc",
        "da4a87db5a2b54933e08e0024676bc04ad68880def20ea5b9435a3ea388fc2be"),
    2: ("23886cabcd1447ff1e0226fd09dd90e299d70436a350688e17674d63be985a02",
        "f1d8ea3c4448039fad15ed5e0b956f4636f7dafbf75e0da747b657938c2db417"),
    3: ("9f97e5fad1949ebd28e2885d8835cb3ba308737a40fab060b3a1a82644e8e715",
        "e5da6fb1a713d2fe9e0851aaadf1c7c9764f22edf86696a08c4f091b5fcf15cb"),
}
OPERATIONS = {"representation_b_fit", "fold3_descriptive_confirmation"}


def load_frozen_scope(root: Path, fold: int):
    manifest_sha, support_sha = FOLD_HASHES[fold]
    manifest = _pinned(root, "configs/splits/approved_frozen/"
                       f"protocol_a_binary_coverage_priority_3fold_fold_{fold}_v1_20261204.approved_frozen.json", manifest_sha)
    ref = _pinned(root, f"configs/splits/protocol_a_binary_fold{fold}_audit_reference_v1.json", support_sha)
    plan = PartitionPlan.from_dict(manifest)
    if (ref["fold_id"] != plan.fold_id or manifest["split_intervals_sha256"] != fingerprint_intervals(plan)
            or manifest["containment_policy"]["sha256"] != CONTAINMENT_POLICY_SHA256
            or sorted(ref["source_files"]) != sorted(SOURCE_FILES)):
        raise ValueError("frozen fold, support, source allowlist or containment identity mismatch")
    return plan, ref


def refuse_production_fit(*_args, **_kwargs):
    raise PermissionError("Phase 6.6 production source adapter is disabled before input access")


def _run_binding(operation, fold, plan, reference, *, release, dataset_root, output_dir,
                 approval_path, source_inventory_sha256, model=None):
    """Build expected record values; no inventory reads or release approval are performed here."""
    if operation not in OPERATIONS or (operation == "fold3_descriptive_confirmation" and (fold != 3 or model is not None)):
        raise ValueError("operation or Fold 3 context differs")
    if operation == "representation_b_fit" and model not in {"Logistic Regression", "Random Forest", "XGBoost",
                                                             "BiLSTM", "CNN-BiLSTM"}:
        raise ValueError("unsupported binary profile")
    if plan.fold_id != f"coverage_priority_3fold-fold-{fold}" or reference["fold_id"] != plan.fold_id:
        raise ValueError("run binding requires matching fold and support")
    keys = {"release_id", "source_commit_sha", "archive_sha256", "manifest_sha256", "file_index_sha256",
            "extracted_tree", "archive_path"}
    if (set(release) != keys or not re.fullmatch(r"[A-Za-z0-9_-]+", release["release_id"])
            or not re.fullmatch(r"[0-9a-f]{40}", release["source_commit_sha"])
            or not all(_digest(release[key]) for key in ("archive_sha256","manifest_sha256","file_index_sha256"))):
        raise ValueError("incomplete exact release identity")
    extracted = Path(release["extracted_tree"]).resolve()
    archive = Path(release["archive_path"]).resolve()
    if (str(extracted) != release["extracted_tree"] or extracted.name != release["release_id"]
            or str(archive) != release["archive_path"]):
        raise ValueError("incomplete exact release identity")
    root, out, record = (Path(p).resolve() for p in (dataset_root, output_dir, approval_path))
    overlaps = lambda a, b: a == b or a in b.parents or b in a.parents
    if overlaps(root, out) or overlaps(extracted, out) or any(
            record == p or p in record.parents for p in (root, out, extracted)):
        raise ValueError("output and authorization must stay outside source and release trees")
    if any(part.casefold() in {"csv-01-12", "csv-03-11"} for p in (root, out) for part in p.parts):
        raise ValueError("capture groups cannot be used as dataset or output roots")
    if not _digest(source_inventory_sha256):
        raise ValueError("missing exact expected source inventory fingerprint")
    return {
        "schema": AUTH_SCHEMA, "operation": operation, "protocol_id": "protocol_a_binary",
        "release": release, "dataset_root": str(root), "output_dir": str(out), "approval_path": str(record),
        "source_allowlist": list(SOURCE_ALLOWLIST), "source_inventory_sha256": source_inventory_sha256,
        "decision_sha256": DECISION_SHA256, "representation_sha256": SCHEMA_SHA256, "config_sha256": CONFIG_SHA256,
        "manifest_sha256": FOLD_HASHES[fold][0], "support_reference_sha256": FOLD_HASHES[fold][1],
        "fold_id": plan.fold_id, "split_intervals_sha256": fingerprint_intervals(plan),
        "containment_sha256": CONTAINMENT_POLICY_SHA256, "expected_fit_support": reference["partitions"]["inner_fit"],
        "resources": RESOURCES, "chunk_size": CHUNK_SIZE, "model": model,
    }


def _digest(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def validate_run_approval(payload, binding, verify_release):
    """Verify a record against an independently bound, byte-verifying release callback."""
    try:
        record = _strict_json(payload)
        extra = {"owner_approved", "authorization_id", "reviewed_by", "decision_reference", "reviewed_at_utc"}
        if (set(record) != set(binding) | extra or record["owner_approved"] is not True
                or any(not isinstance(record[k], str) or not record[k].strip() for k in extra - {"owner_approved"})
                or any(json.dumps(record[k], sort_keys=True) != json.dumps(value, sort_keys=True)
                       for k, value in binding.items())
                or verify_release(binding["release"]) != binding["release"]):
            raise ValueError("approval, exact run binding or verified release differs")
    except (ValueError, TypeError, KeyError, OSError) as exc:
        raise PermissionError("incomplete or mismatched run approval") from exc
    return sha256(payload)


def confirm_unchanged_approval(payload, digest):
    if sha256(payload) != digest:
        raise PermissionError("approval bytes changed after output claim")


def verify_bound_release(release, *, activation_id, required_paths):
    """Dormant activation verifier. A future release must have a separate pinned ID/inventory."""
    if release["release_id"] != activation_id or not required_paths:
        raise PermissionError("activation release has not been separately pinned")
    root = Path(release["extracted_tree"])
    verify_release_archive(
        code_root=root, archive_path=Path(release["archive_path"]),
        authorization={"release_id": activation_id, "reviewed_commit_sha": release["source_commit_sha"],
                       "release_archive_sha256": release["archive_sha256"],
                       "release_manifest_sha256": release["manifest_sha256"],
                       "release_file_index_sha256": release["file_index_sha256"]},
        expected_release_id=activation_id, approved_release_id=activation_id,
        expected_commit_sha=release["source_commit_sha"], required_paths=required_paths, strict_inventory=True,
    )
    verify_project_import_origins(root / "src")
    return release


def _claim_verified_context(binding, read_record, verify_release, quota_probe):
    """Future claim ordering, tested using in-memory records and no source access."""
    if quota_probe is None:
        raise PermissionError("production claim requires a verified user quota probe")
    approval = validate_run_approval(read_record(), binding, verify_release)
    out = Path(binding["output_dir"])
    check_storage(out.parent, quota_probe=quota_probe)
    out.mkdir(exist_ok=False)
    confirm_unchanged_approval(read_record(), approval)
    return out, approval


def check_storage(output_parent, *, quota_probe=None):
    if shutil.disk_usage(output_parent).free < MIN_HEADROOM:
        raise OSError("less than 1 GiB filesystem headroom")
    if quota_probe is not None:
        df, lustre, mount = quota_probe
        enforce_minimum_headroom(parse_df_available_kib(df), parse_lustre_quota(lustre, mount))


def claim_output(path):
    path = Path(path)
    check_storage(path.parent)
    path.mkdir(exist_ok=False)
    return path


def _inspect_inventory(root, config):
    root = root.resolve(strict=True)
    files = tuple(source_files(root, config))
    actual = tuple(p.relative_to(root).as_posix() for p in files)
    if actual != SOURCE_ALLOWLIST:
        raise ValueError("source files differ from the exact November allowlist")
    if (root / "CSV-01-12").is_symlink() or any(p.is_symlink() or p.resolve() != p for p in files):
        raise ValueError("noncanonical source inventory")
    stamps = snapshot(list(files), root)
    schema = schema_fingerprint(list(files))
    content = {"source_stability": stamps, "normalized_header_sha256": schema}
    digest = sha256(json.dumps(content, separators=(",", ":"), sort_keys=True).encode())
    return files, digest


class _BoundRows:
    """Canonical replay shared by generated fixture modes; no public dataset-root entry point."""
    def __init__(self, root, contract, plan, support, chunk_size):
        if not 1 <= chunk_size <= CHUNK_SIZE or support["fold_id"] != plan.fold_id:
            raise ValueError("chunk bounds or fold reference differs")
        self.root, self.contract, self.plan, self.support = root, contract, plan, support
        self.chunk_size = chunk_size
        self.files, self.inventory = _inspect_inventory(root, contract.baseline)
        self.passes = 0
        self.report = None

    def __call__(self):
        yield from self._read_partition("inner_fit")

    def _read_partition(self, feature_partition):
        enforce_memory_limit()
        if _inspect_inventory(self.root, self.contract.baseline) != (self.files, self.inventory):
            raise ValueError("source identity changed before canonical replay")
        tracker = EligibilityAccumulator()
        for i, row in enumerate(iter_prepared_rows(
                self.root, self.contract.baseline, self.plan, only_paths=list(self.files),
                chunk_size=self.chunk_size, feature_partitions={feature_partition})):
            if i % self.chunk_size == 0:
                enforce_memory_limit()
            tracker.record(row)
            yield row
        enforce_memory_limit()
        if _inspect_inventory(self.root, self.contract.baseline) != (self.files, self.inventory):
            raise ValueError("source identity changed during canonical replay")
        report = tracker.provenance()
        verify_support_reference(report, self.support, fold_id=self.plan.fold_id)
        if self.report is not None and report != self.report:
            raise ValueError("row support changed between source passes")
        self.report = report
        self.passes += 1


def _fit_bound_generated(contract, plan, model, replay):
    artifact = _fit_generated(contract, plan, model, replay, replay.inventory)
    if replay.passes != 2 or artifact["fit_state"]["eligibility_report"] != replay.report:
        raise ValueError("two complete fit traversals and aggregate conservation required")
    return artifact
