#!/usr/bin/env python3
"""Fail-closed command-line gate for Phase 6.3 source audit execution."""
from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# Implementation readiness and execution authorization are separate. Keep this
# false until a separately reviewed code change and explicit owner approval.
REAL_DATA_EXECUTION_ENABLED = False

EXPECTED_ENVIRONMENT = ("3.11.11", "1.5.3", "1.26.4")
EXPECTED_FOLD_IDS = ["coverage_priority_3fold-fold-1", "coverage_priority_3fold-fold-2"]
EXPECTED_SOURCE_FILES = ["LDAP.csv", "MSSQL.csv", "NetBIOS.csv", "Portmap.csv", "Syn.csv", "UDP.csv", "UDPLag.csv"]


def validate_owner_authorization(record: dict, *, dataset_root: Path, artifact_path: Path,
                                 output_dir: Path, release_archive_path: Path) -> None:
    """Require an independently reviewed, run-specific owner record (not a token)."""
    required_text = ("authorization_id", "decision_reference", "reviewed_by", "reviewed_at_utc", "expires_at_utc")
    if not isinstance(record, dict) or any(not isinstance(record.get(key), str) or not record[key].strip() for key in required_text):
        raise ValueError("owner authorization record is missing reviewed identity/reference fields")
    if record.get("owner_approved") is not True:
        raise ValueError("owner authorization record does not explicitly approve this run")
    if record.get("protocol_id") != "protocol_a_binary" or record.get("fold_ids") != EXPECTED_FOLD_IDS:
        raise ValueError("authorization scope must be Protocol A binary Fold 1/Fold 2 only")
    if record.get("source_files") != EXPECTED_SOURCE_FILES:
        raise ValueError("authorization source allowlist differs from the seven November files")
    comparisons = {
        "dataset_root": str(dataset_root.resolve()),
        "fold2_artifact_path": str(artifact_path.resolve()),
        "output_dir": str(output_dir.resolve()),
    }
    for key, expected in comparisons.items():
        if record.get(key) != expected:
            raise ValueError(f"authorization does not cover the requested {key}")
    try:
        reviewed = datetime.fromisoformat(record["reviewed_at_utc"].replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("reviewed_at_utc must be an ISO timestamp with timezone") from exc
    if reviewed.tzinfo is None:
        raise ValueError("reviewed_at_utc must include a timezone")
    expiry = datetime.fromisoformat(record["expires_at_utc"].replace("Z", "+00:00"))
    if expiry.tzinfo is None or datetime.now(timezone.utc) >= expiry.astimezone(timezone.utc):
        raise ValueError("authorization is expired or expires_at_utc has no timezone")
    if not re.fullmatch(r"[0-9a-f]{40}", record.get("reviewed_commit_sha", "")):
        raise ValueError("authorization must identify the reviewed 40-character Git commit SHA")
    archive_sha = hashlib.sha256(release_archive_path.read_bytes()).hexdigest()
    if record.get("release_archive_sha256") != archive_sha:
        raise ValueError("authorization release archive checksum does not match")
    artifact_sha = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
    if record.get("fold2_artifact_sha256") != artifact_sha:
        raise ValueError("authorization Fold 2 artifact checksum does not match")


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
    parser.add_argument("--assert-disabled", action="store_true",
                        help="verify that the real-data gate is closed without accessing any paths")
    parser.add_argument("--real-data", action="store_true", help="run the November Fold 1/Fold 2 audit (disabled by default)")
    parser.add_argument("--dataset-root")
    parser.add_argument("--fold2-artifact")
    parser.add_argument("--output-dir")
    parser.add_argument("--authorization-file")
    parser.add_argument("--release-archive")
    parser.add_argument("--chunk-size", type=int, default=20_000)
    args = parser.parse_args()
    if args.assert_disabled and not args.real_data:
        print("Phase 6 real-data execution gate: CLOSED (no paths inspected).")
        return 0
    if not REAL_DATA_EXECUTION_ENABLED:
        print("Phase 6 real-data execution is disabled in this version; refusing before path access.", file=sys.stderr)
        return 3
    if not args.real_data:
        parser.error("--real-data is required when the code-level execution gate is enabled")
    if not args.dataset_root or not args.fold2_artifact or not args.output_dir:
        parser.error("--dataset-root, --fold2-artifact and --output-dir are required for execution")
    if not args.authorization_file or not args.release_archive:
        parser.error("--authorization-file and --release-archive with the separately reviewed run-specific owner record are required")
    from ddos_detection_v2.data.phase6_source_adapter import run_protocol_a_fold12_source_audit
    started = time.monotonic()
    try:
        dataset_root, artifact_path, output_dir = map(Path, (args.dataset_root, args.fold2_artifact, args.output_dir))
        release_archive_path = Path(args.release_archive)
        with Path(args.authorization_file).open("r", encoding="utf-8") as stream:
            authorization = json.load(stream)
        validate_owner_authorization(authorization, dataset_root=dataset_root,
            artifact_path=artifact_path, output_dir=output_dir, release_archive_path=release_archive_path)
        require_target_environment()
        require_storage_headroom(dataset_root.resolve(strict=True))
        def progress(source_file: str, chunks: int, rows: int, elapsed: float) -> None:
            print(f"PROGRESS file={source_file} chunks={chunks} file_rows={rows} elapsed_seconds={elapsed:.1f}", flush=True)
        print(f"AUDIT START UTC {datetime.now(timezone.utc).isoformat()} Protocol A Fold1/Fold2; November allowlist only", flush=True)
        output = run_protocol_a_fold12_source_audit(dataset_root=args.dataset_root,
            fold2_artifact_path=args.fold2_artifact, output_dir=Path(args.output_dir),
            chunk_size=args.chunk_size, progress_callback=progress)
    except Exception as exc:
        print(f"Phase 6 source audit failed closed: {exc}", file=sys.stderr)
        print(f"AUDIT FAILURE UTC {datetime.now(timezone.utc).isoformat()} elapsed_seconds={time.monotonic()-started:.1f}", file=sys.stderr)
        return 1
    print(f"AUDIT COMPLETE UTC {datetime.now(timezone.utc).isoformat()} output={output} elapsed_seconds={time.monotonic()-started:.1f}", flush=True)
    print("COMPLETION_MARKER phase6_3_fold12_aggregate_audit_complete", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
