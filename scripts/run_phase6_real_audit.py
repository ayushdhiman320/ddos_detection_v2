#!/usr/bin/env python3
"""Fail-closed command-line gate for Phase 6.3 source audit execution."""
from __future__ import annotations

import argparse
import getpass
import hashlib
import importlib
import json
import os
import platform
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# v7 implements the real-audit path. Execution still requires a valid,
# run-specific owner authorization bound to the exact immutable release.
REAL_DATA_EXECUTION_ENABLED = True

EXPECTED_ENVIRONMENT = ("3.11.11", "1.5.3", "1.26.4")
EXPECTED_RELEASE_ID = "phase6_3_real_audit_activation_v7_20261217"
EXPECTED_DATASET_ROOT = "/home/richa.kumari/ayushminor/dataset"
EXPECTED_FOLD2_ARTIFACT_PATH = ("/home/richa.kumari/ayushminor/ddos_detection_v2/artifacts/preprocessing/"
    "protocol_a/fold-2/fold2_preprocessing_50426.mgmt01/preprocessing_artifact.json")
EXPECTED_FOLD2_ARTIFACT_SHA256 = "ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1"
EXPECTED_OUTPUT_DIR = ("/home/richa.kumari/ayushminor/ddos_detection_v2/reports/dataset/phase6/"
    "phase6_audit_fold12_20261217_v7_001")
EXPECTED_SUPPORT = {"fold1_fit_eligible_rows": 5_144, "fold2_fit_eligible_rows": 6_473_810,
                    "november_source_rows": 20_364_525}
EXPECTED_FOLD_IDS = ["coverage_priority_3fold-fold-1", "coverage_priority_3fold-fold-2"]
EXPECTED_SOURCE_FILES = ["LDAP.csv", "MSSQL.csv", "NetBIOS.csv", "Portmap.csv", "Syn.csv", "UDP.csv", "UDPLag.csv"]


def validate_owner_authorization(record: dict, *, dataset_root: Path, artifact_path: Path,
                                 output_dir: Path, release_archive_path: Path,
                                 code_root: Path, expected_release_id: str,
                                 expected_commit_sha: str) -> dict[str, str]:
    """Require an independently reviewed, run-specific owner record (not a token)."""
    required_text = ("authorization_id", "decision_reference", "reviewed_by", "reviewed_at_utc", "expires_at_utc",
                     "release_id", "reviewed_commit_sha", "release_archive_sha256", "fold2_artifact_sha256",
                     "release_archive_path", "release_manifest_sha256", "release_file_index_sha256",
                     "feature_config_sha256", "fold1_manifest_sha256", "fold2_manifest_sha256",
                     "fold1_support_reference_sha256", "fold2_support_reference_sha256", "support_report_sha256")
    if not isinstance(record, dict):
        raise ValueError("owner authorization record must be a JSON object")
    if record.get("owner_approved") is not True:
        raise ValueError("owner authorization record does not explicitly approve this run")
    if any(not isinstance(record.get(key), str) or not record[key].strip() for key in required_text):
        raise ValueError("owner authorization record is missing reviewed identity/reference fields")
    if record.get("protocol_id") != "protocol_a_binary" or record.get("fold_ids") != EXPECTED_FOLD_IDS:
        raise ValueError("authorization scope must be Protocol A binary Fold 1/Fold 2 only")
    if record.get("release_id") != expected_release_id:
        raise ValueError("authorization release ID does not match the requested release")
    if record.get("reviewed_commit_sha") != expected_commit_sha:
        raise ValueError("authorization reviewed commit does not match the requested release")
    if record.get("source_files") != EXPECTED_SOURCE_FILES:
        raise ValueError("authorization source allowlist differs from the seven November files")
    if record.get("fold2_artifact_sha256") != EXPECTED_FOLD2_ARTIFACT_SHA256:
        raise ValueError("authorization Fold 2 artifact SHA256 differs from the accepted Phase 5 artifact")
    try:
        reviewed = datetime.fromisoformat(record["reviewed_at_utc"].replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("reviewed_at_utc must be an ISO timestamp with timezone") from exc
    if reviewed.tzinfo is None:
        raise ValueError("reviewed_at_utc must include a timezone")
    try:
        expiry = datetime.fromisoformat(record["expires_at_utc"].replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("expires_at_utc must be an ISO timestamp with timezone") from exc
    now = datetime.now(timezone.utc)
    if expiry.tzinfo is None or reviewed.astimezone(timezone.utc) > now:
        raise ValueError("authorization review time is invalid or in the future")
    if expiry.astimezone(timezone.utc) <= reviewed.astimezone(timezone.utc) or now >= expiry.astimezone(timezone.utc):
        raise ValueError("authorization is expired or expires_at_utc has no timezone")
    fixed_paths = {
        "dataset_root": (str(dataset_root), EXPECTED_DATASET_ROOT),
        "fold2_artifact_path": (str(artifact_path), EXPECTED_FOLD2_ARTIFACT_PATH),
        "output_dir": (str(output_dir), EXPECTED_OUTPUT_DIR),
    }
    for key, (provided, required) in fixed_paths.items():
        if provided != required or record.get(key) != required:
            raise ValueError(f"requested {key} differs from the frozen v7 execution configuration")
    if not re.fullmatch(r"[0-9a-f]{40}", expected_commit_sha):
        raise ValueError("submitted reviewed commit SHA is invalid")
    if not re.fullmatch(r"[0-9a-f]{40}", record["reviewed_commit_sha"]):
        raise ValueError("authorization reviewed commit SHA is invalid")
    if not re.fullmatch(r"[0-9a-f]{64}", record["release_archive_sha256"]):
        raise ValueError("authorization release archive SHA256 is invalid")
    if not re.fullmatch(r"[0-9a-f]{64}", record["fold2_artifact_sha256"]):
        raise ValueError("authorization Fold 2 artifact SHA256 is invalid")
    if not re.fullmatch(r"[0-9a-f]{64}", record["release_manifest_sha256"]):
        raise ValueError("authorization release manifest SHA256 is invalid")
    if not re.fullmatch(r"[0-9a-f]{64}", record["release_file_index_sha256"]):
        raise ValueError("authorization release file-index SHA256 is invalid")
    from ddos_detection_v2.data.release_identity import ensure_project_import_root, verify_release_archive
    source_root = code_root / "src"
    ensure_project_import_root(source_root)
    release_identity = verify_release_archive(code_root=code_root, archive_path=release_archive_path,
        authorization=record, expected_release_id=expected_release_id,
        expected_commit_sha=expected_commit_sha)
    if record.get("release_manifest_sha256") != release_identity["manifest_sha256"]:
        raise ValueError("authorization release manifest checksum does not match")
    for key in ("feature_config_sha256", "fold1_manifest_sha256", "fold2_manifest_sha256",
                "fold1_support_reference_sha256", "fold2_support_reference_sha256", "support_report_sha256"):
        if record.get(key) != release_identity[key]:
            raise ValueError(f"authorization input identity mismatch: {key}")
    if record.get("release_archive_path") != str(release_archive_path.resolve()):
        raise ValueError("authorization does not cover the requested release archive path")
    if record.get("chunk_size") != 20_000:
        raise ValueError("authorization must bind the approved 20,000-row chunk size")
    if record.get("expected_support") != EXPECTED_SUPPORT:
        raise ValueError("authorization expected Protocol A fit/source support differs from the approved scope")
    expected_resources = {"queue": "workq", "cpus": 1, "memory": "8gb",
                          "walltime": "08:00:00", "gpu": False}
    if record.get("resource_request") != expected_resources:
        raise ValueError("authorization resource request differs from the approved one-CPU workq configuration")
    if record.get("dataset_root") != str(dataset_root.resolve()):
        raise ValueError("authorization does not cover the requested dataset_root")
    if record.get("fold2_artifact_path") != str(artifact_path.resolve()):
        raise ValueError("authorization does not cover the requested fold2_artifact_path")
    if record.get("output_dir") != str(output_dir.resolve()):
        raise ValueError("authorization does not cover the requested output_dir")
    if output_dir.exists():
        raise ValueError("authorized output directory already exists; immutable output must be new")
    artifact_sha = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
    if record.get("fold2_artifact_sha256") != artifact_sha:
        raise ValueError("authorization Fold 2 artifact checksum does not match")
    return release_identity


def require_target_environment() -> None:
    import numpy as np
    import pandas as pd
    found = (platform.python_version(), pd.__version__, np.__version__)
    if found != EXPECTED_ENVIRONMENT:
        raise RuntimeError(f"target environment mismatch: expected {EXPECTED_ENVIRONMENT}, found {found}")
    print(f"Environment compatibility: PASS Python {found[0]} | pandas {found[1]} | NumPy {found[2]}", flush=True)


def require_storage_headroom(dataset_root: Path) -> None:
    from ddos_detection_v2.data.storage import (
        enforce_minimum_headroom, parse_df_available_kib, parse_lustre_quota,
    )
    df = subprocess.run(["df", "-k", "--output=avail", str(dataset_root)], capture_output=True, text=True, check=False)
    if df.returncode != 0:
        raise RuntimeError(f"filesystem free-space probe failed: {df.stderr.strip()}")
    quota = subprocess.run(["lfs", "quota", "-u", getpass.getuser(), "/home"], capture_output=True, text=True, check=False)
    if quota.returncode != 0:
        raise RuntimeError(f"Lustre user-quota probe failed: {quota.stderr.strip()}")
    available_kib = parse_df_available_kib(df.stdout)
    user_quota = parse_lustre_quota(quota.stdout, "/home")
    print(f"Filesystem free space: {available_kib} KiB ({available_kib / 1048576:.3f} GiB)", flush=True)
    print(f"Per-user /home quota: used={user_quota.used_kib} KiB; soft={user_quota.soft_kib}; hard={user_quota.hard_kib}; grace={user_quota.grace}; headroom={user_quota.headroom_kib}", flush=True)
    enforce_minimum_headroom(available_kib, user_quota, 1_048_576)
    print("Storage preflight: PASS (>=1 GiB under applicable filesystem and user quota limits)", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    gate_checks = parser.add_mutually_exclusive_group()
    gate_checks.add_argument("--assert-disabled", action="store_true",
                        help="assert the gate is closed without accessing any paths")
    gate_checks.add_argument("--assert-enabled", action="store_true",
                        help="assert the implementation gate is open without accessing any paths")
    gate_checks.add_argument("--gate-status", action="store_true",
                        help="report gate state without accessing any paths")
    parser.add_argument("--real-data", action="store_true", help="run the November Fold 1/Fold 2 audit (disabled by default)")
    parser.add_argument("--dataset-root")
    parser.add_argument("--fold2-artifact")
    parser.add_argument("--output-dir")
    parser.add_argument("--authorization-file")
    parser.add_argument("--release-archive")
    parser.add_argument("--release-id")
    parser.add_argument("--reviewed-commit-sha")
    parser.add_argument("--chunk-size", type=int, default=20_000)
    args = parser.parse_args()
    if args.assert_disabled:
        if REAL_DATA_EXECUTION_ENABLED:
            print("Phase 6 real-data execution gate: OPEN; disabled assertion FAILED (no paths inspected).", file=sys.stderr)
            return 1
        print("Phase 6 real-data execution gate: CLOSED (no paths inspected).")
        return 0
    if args.assert_enabled:
        if not REAL_DATA_EXECUTION_ENABLED:
            print("Phase 6 real-data execution gate: CLOSED; enabled assertion FAILED (no paths inspected).", file=sys.stderr)
            return 1
        print("Phase 6 real-data execution gate: OPEN; run-specific authorization still required (no paths inspected).")
        return 0
    if args.gate_status:
        state = "OPEN; run-specific authorization still required" if REAL_DATA_EXECUTION_ENABLED else "CLOSED"
        print(f"Phase 6 real-data execution gate: {state} (no paths inspected).")
        return 0
    if not REAL_DATA_EXECUTION_ENABLED:
        print("Phase 6 real-data execution is disabled in this version; refusing before path access.", file=sys.stderr)
        return 3
    if not args.real_data:
        parser.error("--real-data is required when the code-level execution gate is enabled")
    if not args.dataset_root or not args.fold2_artifact or not args.output_dir:
        parser.error("--dataset-root, --fold2-artifact and --output-dir are required for execution")
    if not args.authorization_file or not args.release_archive or not args.release_id or not args.reviewed_commit_sha:
        parser.error("--authorization-file, --release-archive, --release-id and --reviewed-commit-sha are required")
    if args.release_id != EXPECTED_RELEASE_ID:
        parser.error(f"--release-id must be {EXPECTED_RELEASE_ID}")
    if args.chunk_size != 20_000:
        parser.error("the approved Phase 6.3 release requires --chunk-size 20000")
    started = time.monotonic()
    try:
        dataset_root, artifact_path, output_dir = map(Path, (args.dataset_root, args.fold2_artifact, args.output_dir))
        release_archive_path = Path(args.release_archive)
        code_root = Path(__file__).resolve().parents[1]
        with Path(args.authorization_file).open("r", encoding="utf-8") as stream:
            authorization = json.load(stream)
        release_identity = validate_owner_authorization(authorization, dataset_root=dataset_root,
            artifact_path=artifact_path, output_dir=output_dir, release_archive_path=release_archive_path,
            code_root=code_root, expected_release_id=args.release_id,
            expected_commit_sha=args.reviewed_commit_sha)
        from ddos_detection_v2.data.release_identity import verify_project_import_origins
        adapter_module = importlib.import_module("ddos_detection_v2.data.phase6_source_adapter")
        verify_project_import_origins(code_root / "src")
        require_target_environment()
        require_storage_headroom(dataset_root.resolve(strict=True))
        def progress(source_file: str, chunks: int, rows: int, elapsed: float) -> None:
            print(f"PROGRESS file={source_file} chunks={chunks} file_rows={rows} elapsed_seconds={elapsed:.1f}", flush=True)
        print(f"AUDIT START UTC {datetime.now(timezone.utc).isoformat()} Protocol A Fold1/Fold2; November allowlist only", flush=True)
        output = adapter_module.run_protocol_a_fold12_source_audit(dataset_root=args.dataset_root,
            fold2_artifact_path=args.fold2_artifact, output_dir=Path(args.output_dir),
            chunk_size=args.chunk_size, progress_callback=progress,
            project_root=code_root, execution_release_identity=release_identity,
            expected_artifact_sha256=authorization["fold2_artifact_sha256"],
            expected_source_rows=authorization["expected_support"]["november_source_rows"],
            expected_fit_rows={
                "coverage_priority_3fold-fold-1": authorization["expected_support"]["fold1_fit_eligible_rows"],
                "coverage_priority_3fold-fold-2": authorization["expected_support"]["fold2_fit_eligible_rows"],
            })
    except Exception as exc:
        print(f"Phase 6 source audit failed closed: {exc}", file=sys.stderr)
        print(f"AUDIT FAILURE UTC {datetime.now(timezone.utc).isoformat()} elapsed_seconds={time.monotonic()-started:.1f}", file=sys.stderr)
        return 1
    print(f"AUDIT COMPLETE UTC {datetime.now(timezone.utc).isoformat()} output={output} elapsed_seconds={time.monotonic()-started:.1f}", flush=True)
    print("COMPLETION_MARKER phase6_3_fold12_aggregate_audit_complete", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
