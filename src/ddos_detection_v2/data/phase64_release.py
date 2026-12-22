"""Phase 6.4 release policy and private, run-specific authorization boundary."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

from .release_identity import verify_project_import_origins, verify_release_archive

RELEASE_ID = "phase6_4_fold2_activation_v2"
AUTHORIZATION_SCHEMA = "phase64-owner-authorization-v2"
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
    "hpc/launch_phase64_real.sh", "runbooks/phase64_fold2_activation_v2_runbook.md", "tests/phase64/test_phase64.py",
    "tests/phase64/test_phase64_activation.py",
}


def check_release(code_root: Path, archive_path: Path, commit: str, digests: dict) -> dict:
    return verify_release_archive(
        code_root=code_root, archive_path=archive_path, authorization=digests,
        expected_release_id=RELEASE_ID, expected_commit_sha=commit, approved_release_id=RELEASE_ID,
        required_paths=REQUIRED_PATHS, approved_input_paths=CRITICAL_PATHS, strict_inventory=True)


def authorization_binding(*, authorization_file, code_root, archive_path, commit, dataset_root,
                          output_dir, chunk_size, interval_sha, containment_sha) -> dict:
    """Build the exact context a V2 record must bind, without opening source files."""
    if not REAL_DATA_EXECUTION_ENABLED:
        raise PermissionError("Phase 6.4 real-data execution is disabled")
    if any(value is None for value in (authorization_file, code_root, archive_path, commit,
                                       dataset_root, output_dir)):
        raise PermissionError("incomplete Phase 6.4 execution context")
    if type(chunk_size) is not int or chunk_size != 20_000:
        raise PermissionError("the approved chunk size is 20,000")
    root, out = Path(dataset_root).resolve(), Path(output_dir).resolve()
    if out.exists() or root == out or root in out.parents or out in root.parents:
        raise PermissionError("output must be a new directory outside the dataset tree")
    release_root = Path(code_root).resolve()
    if out == release_root or release_root in out.parents or out in release_root.parents:
        raise PermissionError("output must be outside the exact extracted release tree")
    if any(part.casefold() in {"csv-01-12", "csv-03-11"} for path in (root, out) for part in path.parts):
        raise PermissionError("dataset and output contexts must not resolve inside a capture group")
    record_path = Path(authorization_file).resolve()
    if any(record_path == p or p in record_path.parents for p in (root, out, release_root)):
        raise PermissionError("authorization must stay outside dataset, output and release trees")
    return {
        "schema": AUTHORIZATION_SCHEMA, "protocol_id": "protocol_a_binary",
        "fold_id": FOLD_ID, "release_id": RELEASE_ID, "reviewed_commit_sha": commit,
        "dataset_root": str(root), "output_dir": str(out),
        "authorization_path": str(record_path),
        "code_root": str(Path(code_root).resolve()), "release_archive_path": str(Path(archive_path).resolve()),
        "source_files": [f"{NOVEMBER_RELATIVE}/{name}" for name in SOURCE_FILES],
        "resources": RESOURCES, "chunk_size": 20_000, "expected_support": EXPECTED_SUPPORT,
        "split_intervals_sha256": interval_sha, "containment_policy_sha256": containment_sha,
    }


def _sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _unique_object(pairs: list[tuple]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key in approval record")
    return result


def confirm_authorization(authorization_file, expected_sha256: str) -> None:
    """Recheck the same bytes after claiming output, before inspecting source inventory."""
    try:
        actual = _sha(Path(authorization_file).read_bytes())
    except OSError as exc:
        raise PermissionError("run authorization is unavailable or was withdrawn") from exc
    if actual != expected_sha256:
        raise PermissionError("run authorization was changed after validation")


def authorize(**context) -> tuple[dict, dict]:
    """Verify the private approval, exact release and authorized run context."""
    binding = authorization_binding(**context)
    try:
        payload = Path(context["authorization_file"]).read_bytes()
        record = json.loads(payload, object_pairs_hook=_unique_object)
    except (OSError, ValueError) as exc:
        raise PermissionError("missing or malformed V2 run authorization") from exc
    if not isinstance(record, dict) or record.get("schema") != AUTHORIZATION_SCHEMA or "expires_at_utc" in record:
        raise PermissionError("Phase 6.4 requires a V2 authorization without an expiry field")
    if (record.get("owner_approved") is not True
            or any(not isinstance(record.get(k), str) or not record[k].strip()
                   for k in ("authorization_id", "reviewed_by", "decision_reference", "reviewed_at_utc"))
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", record["authorization_id"])):
        raise PermissionError("explicit Phase 6.4 owner approval and run identity are required")
    # JSON comparison also distinguishes boolean values from integer resource/support values.
    if any(json.dumps(record.get(k), sort_keys=True) != json.dumps(value, sort_keys=True)
           for k, value in binding.items()):
        raise PermissionError("authorization does not match the Phase 6.4 run contract")
    identity = check_release(Path(context["code_root"]), Path(context["archive_path"]), context["commit"], record)
    if any(record.get(key) != identity[key] for key in CRITICAL_PATHS):
        raise PermissionError("authorized input checksums differ from exact release bytes")
    verify_project_import_origins(Path(context["code_root"]) / "src")
    return identity, {
        "schema": record["schema"], "authorization_id": record["authorization_id"],
        "reviewed_at_utc": record["reviewed_at_utc"], "record_sha256": _sha(payload),
    }
