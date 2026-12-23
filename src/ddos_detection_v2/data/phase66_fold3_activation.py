"""Run-bound activation candidate for the dedicated Fold 3 descriptive collector."""
from __future__ import annotations

import json
import os
from pathlib import Path
import platform
import re
import stat
import subprocess
import time

import numpy as np
import pandas as pd

from .phase64_runtime import enforce_memory_limit, peak_memory
from .phase66_acquisition import (
    CHUNK_SIZE, FOLD_HASHES, RESOURCES, SOURCE_ALLOWLIST, _BoundRows, _run_binding, check_storage,
    confirm_unchanged_approval, load_frozen_scope, validate_run_approval,
)
from .phase66_fold3_confirmation import _confirm_bound_generated
from .phase66_representation import CONFIG_PATH, DECISION_PATH, load_contract, sha256
from .release_identity import verify_project_import_origins, verify_release_archive

RELEASE_ID = "phase66_fold3_confirmation_activation_v1"
OPERATION = "fold3_descriptive_confirmation"
SOURCE_ROWS = 20_364_525
VERSIONS = {"python": "3.11.11", "pandas": "1.5.3", "numpy": "1.26.4"}
FOLD3_MANIFEST = ("configs/splits/approved_frozen/"
                  "protocol_a_binary_coverage_priority_3fold_fold_3_v1_20261204.approved_frozen.json")
FOLD3_SUPPORT = "configs/splits/protocol_a_binary_fold3_audit_reference_v1.json"
CRITICAL = {"baseline": "configs/data/protocol_a_binary.json", "configuration": CONFIG_PATH,
            "decision": DECISION_PATH, "fold3_manifest": FOLD3_MANIFEST, "fold3_support": FOLD3_SUPPORT}
MODULES = (
    "artifacts", "chunk_reader", "cleaning", "containment", "eligibility", "labels", "partitions",
    "phase64_features", "phase64_release", "phase64_runtime", "phase6_statistics", "phase66_representation",
    "phase66_acquisition", "phase66_fold3_confirmation", "phase66_fold3_activation", "pipeline",
    "preprocessing", "release_identity", "schema", "storage", "support_reference", "timestamps",
)
REQUIRED = set(CRITICAL.values()) | {
    "src/ddos_detection_v2/__init__.py", "src/ddos_detection_v2/data/__init__.py",
    *(f"src/ddos_detection_v2/data/{name}.py" for name in MODULES),
    "scripts/run_phase66_fold3_activation.py", "hpc/jobs/phase66_fold3_confirmation_v1.pbs",
    "reports/dataset/phase6/PHASE6_6_D072_FOLD3_OPERATOR_RUNBOOK.md",
    "tests/phase66_activation/test_fold3_activation.py",
}


def _require(condition, message):
    if not condition:
        raise PermissionError(message)


def require_release_root(root):
    _require(root.resolve().name == RELEASE_ID, "real Fold 3 candidate requires the exact extracted release tree")


def verify_release(root, release):
    require_release_root(root)
    _require(release["extracted_tree"] == str(root.resolve()) and release["release_id"] == RELEASE_ID,
             "release directory or version differs")
    identity = verify_release_archive(
        code_root=root, archive_path=Path(release["archive_path"]),
        authorization={"release_id": RELEASE_ID, "reviewed_commit_sha": release["source_commit_sha"],
                       "release_archive_sha256": release["archive_sha256"],
                       "release_manifest_sha256": release["manifest_sha256"],
                       "release_file_index_sha256": release["file_index_sha256"]},
        expected_release_id=RELEASE_ID, approved_release_id=RELEASE_ID,
        expected_commit_sha=release["source_commit_sha"], required_paths=REQUIRED,
        approved_input_paths=CRITICAL, strict_inventory=True,
    )
    verify_project_import_origins(root / "src")
    _require(identity["fold3_manifest"] == FOLD_HASHES[3][0] and identity["fold3_support"] == FOLD_HASHES[3][1],
             "release critical Fold 3 inputs differ")
    load_contract(root)
    load_frozen_scope(root, 3)
    return release


def read_private_approval(path):
    path = Path(path)
    _require(not path.is_symlink() and path.is_file(), "explicit private run approval missing")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        info = os.fstat(stream.fileno())
        _require(stat.S_ISREG(info.st_mode) and info.st_size <= 65536, "invalid private approval file")
        if os.name == "posix":
            _require(info.st_uid == os.geteuid() and not info.st_mode & 0o077, "approval must be owner-only")
        payload = stream.read(65537)
        _require(len(payload) <= 65536, "private approval changed size during verification")
        return payload


def inventory_metadata(root):
    """No CSV is opened. Canonical-path and stat-only inventory for later owner review."""
    root = Path(root).resolve(strict=True)
    folder = root / "CSV-03-11" / "03-11"
    _require(folder.resolve(strict=True) == folder, "noncanonical November capture path")
    actual = {p.relative_to(root).as_posix() for p in folder.glob("*.csv")}
    _require(actual == set(SOURCE_ALLOWLIST), "November CSV metadata inventory differs")
    records = []
    for name in SOURCE_ALLOWLIST:
        path = root / name
        info = path.lstat()
        _require(stat.S_ISREG(info.st_mode) and path.resolve() == path and info.st_size > 0,
                 "source inventory must resolve to regular nonempty allowlisted files")
        records.append([name, info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns])
    return sha256(json.dumps(records, separators=(",", ":")).encode("utf-8"))


def expected_binding(root, context):
    plan, reference = load_frozen_scope(root, 3)
    authorization = Path(context["approval_path"])
    _require(authorization.is_absolute() and not authorization.is_symlink(), "approval path must be absolute and regular")
    run = context["run_id"]
    out = Path(context["output_dir"])
    project = Path(context["project_root"]).resolve()
    mount = Path(context["lustre_mount"]).resolve()
    _require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", run) is not None and out.name == run
             and out.is_absolute() and out.resolve() == out and out.is_relative_to(project)
             and out != project and out.parent.is_dir() and out.is_relative_to(mount),
             "run output must be a canonical named leaf in the project and quota mount")
    binding = _run_binding(OPERATION, 3, plan, reference, release=context["release"],
                           dataset_root=context["dataset_root"], output_dir=out, approval_path=authorization,
                           source_inventory_sha256=context["source_inventory_sha256"])
    _require(str(authorization) == binding["approval_path"], "approval path is not canonical")
    return {**binding, "schema": "phase66-fold3-owner-authorization-v2", "run_id": run,
            "project_root": str(project), "lustre_mount": str(mount),
            "explicit_activation_approval": True, "expected_source_rows": SOURCE_ROWS}


def _check_approval(root, context):
    require_release_root(root)
    binding = expected_binding(root, context)
    payload = read_private_approval(binding["approval_path"])
    digest = validate_run_approval(payload, binding, lambda release: verify_release(root, release))
    return binding, digest


def cli_preflight(root, context):
    """CLI check. This does not authorize the source adapter or claim output."""
    binding, digest = _check_approval(root, context)
    _require(not Path(binding["output_dir"]).exists(), "run destination is already claimed")
    return digest


def _versions():
    return {"python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__}


def _quota(binding):
    parent = str(Path(binding["output_dir"]).parent)
    mount = binding["lustre_mount"]
    user = subprocess.check_output(["id", "-un"], text=True).strip()
    _require(bool(user), "could not determine quota principal")
    df = subprocess.check_output(["df", "-k", "--output=avail", parent], text=True)
    quota = subprocess.check_output(["lfs", "quota", "-u", user, mount], text=True)
    return df, quota, mount


def _publish(path, payload):
    pending = path.with_name("." + path.name + ".pending")
    with pending.open("xb") as stream:
        stream.write(payload)
    pending.rename(path)


def run_authorized(root, context, *, cli_approval_sha=None):
    """Independently verify approval, claim once, and perform only the one-pass assessment."""
    binding, approval_sha = _check_approval(root, context)
    _require(cli_approval_sha is None or cli_approval_sha == approval_sha, "approval changed after CLI preflight")
    _require(_versions() == VERSIONS, "unexpected target environment")
    _require(bool(os.environ.get("PBS_JOBID")), "approved real execution requires a PBS job")
    enforce_memory_limit()
    check_storage(Path(binding["output_dir"]).parent, quota_probe=_quota(binding))
    out = Path(binding["output_dir"])
    out.mkdir(mode=0o700, exist_ok=False)
    started = time.monotonic()
    status = 1
    with (out / "application.log").open("x", encoding="utf-8", buffering=1) as log:
        print(f"STARTED RUN={binding['run_id']} JOB={os.environ['PBS_JOBID']} FOLD={binding['fold_id']}", file=log)
        try:
            confirm_unchanged_approval(read_private_approval(binding["approval_path"]), approval_sha)
            source = Path(binding["dataset_root"])
            expected = binding["source_inventory_sha256"]
            _require(inventory_metadata(source) == expected, "source metadata differs from approved run")
            contract = load_contract(root)
            plan, reference = load_frozen_scope(root, 3)
            rows = _BoundRows(source, contract, plan, reference, CHUNK_SIZE)

            def logged_rows():
                for count, row in enumerate(rows(), 1):
                    if count % 200_000 == 0:
                        print(f"routed_rows={count}", file=log)
                    yield row

            class LoggedReplay:
                def __call__(self):
                    return logged_rows()

                def __getattr__(self, name):
                    return getattr(rows, name)

            result = _confirm_bound_generated(contract, plan, LoggedReplay())
            _require(result["support_report"]["total_rows"] == SOURCE_ROWS, "total source routing differs")
            enforce_memory_limit()
            _require(inventory_metadata(source) == expected, "source metadata changed during confirmation")
            result["scope"] = "real_november_fold3_eligible_fit_descriptive_only"
            report = (json.dumps(result, indent=2, allow_nan=False) + "\n").encode("utf-8")
            peak, memory_method = peak_memory()
            provenance = {"status": "complete", "scope": result["scope"], "run_id": binding["run_id"],
                          "fold_id": plan.fold_id, "source_rows": SOURCE_ROWS, "source_traversals": 1,
                          "result_sha256": sha256(report), "approval_sha256": approval_sha, "release": {
                              k: v for k, v in binding["release"].items() if not k.endswith("_path") and k != "extracted_tree"},
                          "decision_sha256": binding["decision_sha256"], "schema_sha256": binding["representation_sha256"],
                          "split_intervals_sha256": binding["split_intervals_sha256"],
                          "containment_sha256": binding["containment_sha256"],
                          "approved_metadata_sha256": expected, "software": _versions(),
                          "elapsed_seconds": time.monotonic()-started, "peak_memory_bytes": peak, "memory_method": memory_method}
            _publish(out / "confirmation.json", report)
            _publish(out / "verification.json", (json.dumps(provenance, indent=2, allow_nan=False) + "\n").encode())
            print("PHASE66_FOLD3_CONFIRMATION_COMPLETE", file=log)
            status = 0
        except Exception as exc:
            print(f"FAILED {type(exc).__name__}: {exc}", file=log)
            raise
        finally:
            with (out / "exit_status").open("x", encoding="ascii") as stream:
                stream.write(f"{status}\n")
            print(f"ELAPSED_SECONDS={time.monotonic()-started:.6f} EXIT={status}", file=log)
    return 0
