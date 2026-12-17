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

# v8 implements the real-audit path. Execution still requires a valid,
# run-specific owner authorization bound to the exact immutable release.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ddos_detection_v2.data.phase6_authorization import (
    EXPECTED_DATASET_ROOT, EXPECTED_FOLD2_ARTIFACT_PATH, EXPECTED_FOLD2_ARTIFACT_SHA256,
    EXPECTED_FOLD_IDS, EXPECTED_OUTPUT_DIR, EXPECTED_RELEASE_ID, EXPECTED_SOURCE_FILES,
    EXPECTED_SUPPORT, REAL_DATA_EXECUTION_ENABLED,
    authorize_real_audit_from_file, validate_authorization_record as validate_owner_authorization,
)

EXPECTED_ENVIRONMENT = ("3.11.11", "1.5.3", "1.26.4")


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
        authorization, release_identity = authorize_real_audit_from_file(
            authorization_file=args.authorization_file, dataset_root=dataset_root, artifact_path=artifact_path,
            output_dir=output_dir, release_archive_path=release_archive_path, code_root=code_root,
            expected_release_id=args.release_id, expected_commit_sha=args.reviewed_commit_sha)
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
            project_root=code_root, authorization_file=args.authorization_file,
            release_archive_path=release_archive_path, release_id=args.release_id,
            reviewed_commit_sha=args.reviewed_commit_sha)
    except Exception as exc:
        print(f"Phase 6 source audit failed closed: {exc}", file=sys.stderr)
        print(f"AUDIT FAILURE UTC {datetime.now(timezone.utc).isoformat()} elapsed_seconds={time.monotonic()-started:.1f}", file=sys.stderr)
        return 1
    print(f"AUDIT COMPLETE UTC {datetime.now(timezone.utc).isoformat()} output={output} elapsed_seconds={time.monotonic()-started:.1f}", flush=True)
    print("COMPLETION_MARKER phase6_3_fold12_aggregate_audit_complete", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
