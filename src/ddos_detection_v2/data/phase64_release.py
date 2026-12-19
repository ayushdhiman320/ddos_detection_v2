"""Phase 6.4 release policy and private, run-specific authorization boundary."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

from .release_identity import verify_project_import_origins, verify_release_archive

RELEASE_ID = "phase6_4_fold2_activation_v1"
# The checkout remains closed. The extracted tree name is only a prerequisite;
# real access additionally requires full byte verification and owner approval.
REAL_DATA_EXECUTION_ENABLED = Path(__file__).resolve().parents[3].name == RELEASE_ID
FOLD_ID = "coverage_priority_3fold-fold-2"
SOURCE_FILES = ("LDAP.csv", "MSSQL.csv", "NetBIOS.csv", "Portmap.csv", "Syn.csv", "UDP.csv", "UDPLag.csv")
NOVEMBER_RELATIVE = "CSV-03-11/03-11"
EXPECTED_SUPPORT = {"fit_eligible": 6_473_810, "fit_benign": 12_047, "fit_attack": 6_461_763,
                    "source_rows": 20_364_525}
RESOURCES = {"queue": "workq", "cpus": 1, "memory_gib": 8, "walltime": "08:00:00", "gpus": 0}
CRITICAL_PATHS = {
    "feature_config_sha256": "configs/data/protocol_a_binary.json",
    "fold2_manifest_sha256": "configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_2_v1_20261204.approved_frozen.json",
    "fold2_support_reference_sha256": "configs/splits/protocol_a_binary_fold2_audit_reference_v1.json",
    "candidate_registry_sha256": "reports/dataset/phase6/feature_engineering_candidate_registry_v1.csv",
}
REQUIRED_PATHS = set(CRITICAL_PATHS.values()) | {
    "src/ddos_detection_v2/data/phase64_release.py",
    "src/ddos_detection_v2/data/phase64_assessment.py",
    "src/ddos_detection_v2/data/phase64_features.py",
    "src/ddos_detection_v2/data/phase64_runtime.py",
    "scripts/run_phase64_assessment.py", "scripts/verify_phase64_release.py",
    "hpc/jobs/phase64_fold2_assessment.pbs",
    "hpc/launch_phase64_real.sh", "tests/phase64/test_phase64.py",
    "tests/phase64/test_phase64_activation.py",
}


def check_release(code_root: Path, archive_path: Path, commit: str, digests: dict) -> dict:
    return verify_release_archive(
        code_root=code_root, archive_path=archive_path, authorization=digests,
        expected_release_id=RELEASE_ID, expected_commit_sha=commit, approved_release_id=RELEASE_ID,
        required_paths=REQUIRED_PATHS, approved_input_paths=CRITICAL_PATHS, strict_inventory=True)


def authorization_window(reviewed: str, expires: str, *, now: datetime | None = None) -> datetime:
    if not isinstance(reviewed, str) or not isinstance(expires, str):
        raise PermissionError("authorization timestamps must be explicit")
    try:
        start, end = [datetime.fromisoformat(value.replace("Z", "+00:00")) for value in (reviewed, expires)]
    except ValueError as exc:
        raise PermissionError("invalid authorization timestamps") from exc
    current = now if now is not None else datetime.now(timezone.utc)
    if start.utcoffset() != timedelta(0) or end.utcoffset() != timedelta(0) or not start <= current < end:
        raise PermissionError("authorization is not currently valid; verify UTC clocks")
    if end - start > timedelta(hours=24):
        raise PermissionError("authorization window exceeds 24 hours")
    return end.astimezone(timezone.utc)


def authorize(*, authorization_file, code_root, archive_path, commit, dataset_root, output_dir,
              chunk_size, interval_sha, containment_sha) -> tuple[dict, datetime]:
    """Load the exact private record only after a separately activated code gate."""
    if not REAL_DATA_EXECUTION_ENABLED:
        raise PermissionError("Phase 6.4 real-data execution is disabled")
    if any(value is None for value in (authorization_file, code_root, archive_path, commit,
                                       dataset_root, output_dir)):
        raise PermissionError("incomplete Phase 6.4 execution context")
    record = json.loads(Path(authorization_file).read_bytes())
    if (not isinstance(record, dict) or record.get("owner_approved") is not True
            or any(not isinstance(record.get(k), str) or not record[k].strip()
                   for k in ("authorization_id", "reviewed_by", "decision_reference"))):
        raise PermissionError("Phase 6.4-specific owner approval is required")
    deadline = authorization_window(record.get("reviewed_at_utc"), record.get("expires_at_utc"))
    root, out = Path(dataset_root).resolve(), Path(output_dir).resolve()
    if out.exists() or root == out or root in out.parents or out in root.parents:
        raise PermissionError("output must be a new directory outside the dataset tree")
    release_root = Path(code_root).resolve()
    if out == release_root or release_root in out.parents or out in release_root.parents:
        raise PermissionError("output must be outside the exact extracted release tree")
    if any(part.casefold() in {"csv-01-12", "csv-03-11"} for path in (root, out) for part in path.parts):
        raise PermissionError("dataset and output contexts must not resolve inside a capture group")
    expected = {
        "schema": "phase64-owner-authorization-v1", "protocol_id": "protocol_a_binary",
        "fold_id": FOLD_ID, "release_id": RELEASE_ID, "reviewed_commit_sha": commit,
        "dataset_root": str(root), "output_dir": str(out),
        "code_root": str(Path(code_root).resolve()), "release_archive_path": str(Path(archive_path).resolve()),
        "source_files": [f"{NOVEMBER_RELATIVE}/{name}" for name in SOURCE_FILES],
        "resources": RESOURCES, "chunk_size": 20_000, "expected_support": EXPECTED_SUPPORT,
        "split_intervals_sha256": interval_sha, "containment_policy_sha256": containment_sha,
    }
    if chunk_size != 20_000 or any(record.get(k) != value for k, value in expected.items()):
        raise PermissionError("authorization does not match the Phase 6.4 run contract")
    identity = check_release(Path(code_root), Path(archive_path), commit, record)
    if any(record.get(key) != identity[key] for key in CRITICAL_PATHS):
        raise PermissionError("authorized input checksums differ from exact release bytes")
    verify_project_import_origins(Path(code_root) / "src")
    if datetime.now(timezone.utc) >= deadline:
        raise PermissionError("authorization expired during release verification")
    return identity, deadline
