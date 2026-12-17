"""Shared, file-backed authorization checks for Phase 6.3 source execution.

This is an application-level workflow guardrail. A Python caller or OS user
with filesystem access can alter the program or authorization file; it is not
a cryptographic capability or sandbox.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REAL_DATA_EXECUTION_ENABLED = True
EXPECTED_RELEASE_ID = "phase6_3_real_audit_activation_v8_20261217"
EXPECTED_DATASET_ROOT = "/home/richa.kumari/ayushminor/dataset"
EXPECTED_FOLD2_ARTIFACT_PATH = ("/home/richa.kumari/ayushminor/ddos_detection_v2/artifacts/preprocessing/"
    "protocol_a/fold-2/fold2_preprocessing_50426.mgmt01/preprocessing_artifact.json")
EXPECTED_FOLD2_ARTIFACT_SHA256 = "ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1"
EXPECTED_OUTPUT_DIR = ("/home/richa.kumari/ayushminor/ddos_detection_v2/reports/dataset/phase6/"
    "phase6_audit_fold12_20261217_v8_001")
EXPECTED_SUPPORT = {"fold1_fit_eligible_rows": 5_144, "fold2_fit_eligible_rows": 6_473_810,
                    "november_source_rows": 20_364_525}
EXPECTED_FOLD_IDS = ["coverage_priority_3fold-fold-1", "coverage_priority_3fold-fold-2"]
EXPECTED_SOURCE_FILES = ["LDAP.csv", "MSSQL.csv", "NetBIOS.csv", "Portmap.csv", "Syn.csv", "UDP.csv", "UDPLag.csv"]


def _require_gate_open() -> None:
    if not REAL_DATA_EXECUTION_ENABLED:
        raise ValueError("real-data execution gate is disabled")


def validate_authorization_record(record: dict[str, Any], *, dataset_root: Path,
                                  artifact_path: Path, output_dir: Path,
                                  release_archive_path: Path, code_root: Path,
                                  expected_release_id: str,
                                  expected_commit_sha: str) -> dict[str, str]:
    """Validate the actual record contents against the requested run context."""
    _require_gate_open()
    required_text = (
        "authorization_id", "decision_reference", "reviewed_by", "reviewed_at_utc", "expires_at_utc",
        "release_id", "reviewed_commit_sha", "release_archive_sha256", "fold2_artifact_sha256",
        "release_archive_path", "release_manifest_sha256", "release_file_index_sha256",
        "feature_config_sha256", "fold1_manifest_sha256", "fold2_manifest_sha256",
        "fold1_support_reference_sha256", "fold2_support_reference_sha256", "support_report_sha256",
    )
    if not isinstance(record, dict):
        raise ValueError("owner authorization record must be a JSON object")
    if record.get("owner_approved") is not True:
        raise ValueError("owner authorization record does not explicitly approve this run")
    if any(not isinstance(record.get(key), str) or not record[key].strip() for key in required_text):
        raise ValueError("owner authorization record is missing reviewed identity/reference fields")
    if record.get("protocol_id") != "protocol_a_binary" or record.get("fold_ids") != EXPECTED_FOLD_IDS:
        raise ValueError("authorization scope must be Protocol A binary Fold 1/Fold 2 only")
    if record.get("release_id") != expected_release_id or expected_release_id != EXPECTED_RELEASE_ID:
        raise ValueError("authorization release ID does not match the required v8 release")
    if record.get("reviewed_commit_sha") != expected_commit_sha:
        raise ValueError("authorization reviewed commit does not match the requested release")
    if record.get("source_files") != EXPECTED_SOURCE_FILES:
        raise ValueError("authorization source allowlist differs from the seven November files")
    if record.get("fold2_artifact_sha256") != EXPECTED_FOLD2_ARTIFACT_SHA256:
        raise ValueError("authorization Fold 2 artifact SHA256 differs from the accepted Phase 5 artifact")
    try:
        reviewed = datetime.fromisoformat(record["reviewed_at_utc"].replace("Z", "+00:00"))
        expiry = datetime.fromisoformat(record["expires_at_utc"].replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("review and expiry values must be ISO timestamps with timezone") from exc
    if reviewed.tzinfo is None or expiry.tzinfo is None:
        raise ValueError("review and expiry timestamps must include a timezone")
    now = datetime.now(timezone.utc)
    reviewed_utc, expiry_utc = reviewed.astimezone(timezone.utc), expiry.astimezone(timezone.utc)
    if reviewed_utc > now:
        raise ValueError("authorization review time is in the future")
    if expiry_utc <= reviewed_utc or now >= expiry_utc:
        raise ValueError("authorization is expired or its expiry does not follow review")

    fixed_paths = {
        "dataset_root": (str(Path(dataset_root).resolve()), EXPECTED_DATASET_ROOT),
        "fold2_artifact_path": (str(Path(artifact_path).resolve()), EXPECTED_FOLD2_ARTIFACT_PATH),
        "output_dir": (str(Path(output_dir).resolve()), EXPECTED_OUTPUT_DIR),
    }
    for key, (provided, required) in fixed_paths.items():
        if provided != required or record.get(key) != required:
            raise ValueError(f"requested {key} differs from the frozen v8 execution configuration")
    if not re.fullmatch(r"[0-9a-f]{40}", expected_commit_sha):
        raise ValueError("submitted reviewed commit SHA is invalid")
    for key in ("release_archive_sha256", "fold2_artifact_sha256", "release_manifest_sha256", "release_file_index_sha256",
                "feature_config_sha256", "fold1_manifest_sha256", "fold2_manifest_sha256",
                "fold1_support_reference_sha256", "fold2_support_reference_sha256", "support_report_sha256"):
        if not re.fullmatch(r"[0-9a-f]{64}", record[key]):
            raise ValueError(f"authorization field {key} is not a lowercase SHA256")
    if record.get("release_archive_path") != str(release_archive_path.resolve()):
        raise ValueError("authorization does not cover the requested release archive path")
    if record.get("chunk_size") != 20_000:
        raise ValueError("authorization must bind the approved 20,000-row chunk size")
    if record.get("expected_support") != EXPECTED_SUPPORT:
        raise ValueError("authorization expected Protocol A fit/source support differs from the approved scope")
    expected_resources = {"queue": "workq", "cpus": 1, "memory": "8gb", "walltime": "08:00:00", "gpu": False}
    if record.get("resource_request") != expected_resources:
        raise ValueError("authorization resource request differs from the approved one-CPU workq configuration")
    if output_dir.exists():
        raise ValueError("authorized output directory already exists; immutable output must be new")

    from .release_identity import ensure_project_import_root, verify_project_import_origins, verify_release_archive
    source_root = code_root / "src"
    ensure_project_import_root(source_root)
    verify_project_import_origins(source_root)
    identity = verify_release_archive(code_root=code_root, archive_path=release_archive_path,
        authorization=record, expected_release_id=expected_release_id, expected_commit_sha=expected_commit_sha)
    for key in ("feature_config_sha256", "fold1_manifest_sha256", "fold2_manifest_sha256",
                "fold1_support_reference_sha256", "fold2_support_reference_sha256", "support_report_sha256"):
        if record.get(key) != identity[key]:
            raise ValueError(f"authorization input identity mismatch: {key}")
    if record.get("release_manifest_sha256") != identity["manifest_sha256"]:
        raise ValueError("authorization release manifest checksum does not match")
    if record.get("release_file_index_sha256") != identity["checksum_file_sha256"]:
        raise ValueError("authorization release file-index checksum does not match")
    artifact_sha = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
    if record.get("fold2_artifact_sha256") != artifact_sha:
        raise ValueError("authorization Fold 2 artifact checksum does not match")
    return identity


def authorize_real_audit_from_file(*, authorization_file: str | Path, dataset_root: str | Path,
                                   artifact_path: str | Path, output_dir: str | Path,
                                   release_archive_path: str | Path, code_root: str | Path,
                                   expected_release_id: str, expected_commit_sha: str
                                   ) -> tuple[dict[str, Any], dict[str, str]]:
    """Reload and validate the private record at each real source boundary."""
    _require_gate_open()
    authorization_path = Path(authorization_file)
    with authorization_path.open("r", encoding="utf-8") as stream:
        record = json.load(stream)
    context = {"dataset_root": Path(dataset_root), "artifact_path": Path(artifact_path),
               "output_dir": Path(output_dir), "release_archive_path": Path(release_archive_path),
               "code_root": Path(code_root), "expected_release_id": expected_release_id,
               "expected_commit_sha": expected_commit_sha}
    identity = validate_authorization_record(record, **context)
    return record, identity
