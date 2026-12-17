#!/usr/bin/env python3
"""Build the versioned Phase 6.3 source/test/HPC transfer archive only."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ddos_detection_v2.data.release_identity import (  # noqa: E402
    CHECKSUM_INDEX_NAME, MANIFEST_NAME, create_release_checksum_file, create_release_manifest,
)

ARCHIVE_NAME = "phase6_3_real_audit_activation_v8_20261217.zip"
STAGING_ROOT = "phase6_3_real_audit_activation_v8_20261217"


def selected_files() -> list[Path]:
    result: set[Path] = set()
    top_docs = ("AGENTS.md", "MASTER_BLUEPRINT.md", "PROJECT_STATUS.md", "Decision.md",
        "VISUALIZATION_PLAN.md", "RESEARCH_LOG.md", "EXPERIMENT_PLAN.md",
        "CAUSAL_PREDICTION_CONTRACT.md", "flow.md", "important_paper.md",
        "reports/figures/FIGURE_INDEX.csv")
    for name in top_docs:
        path = ROOT / name
        if path.is_file(): result.add(path)
    result.update(path for path in (ROOT / "configs/data").glob("*.json") if path.is_file())
    result.update(path for path in (ROOT / "configs/splits").rglob("*.json") if path.is_file())
    result.update(path for path in (ROOT / "src/ddos_detection_v2").rglob("*.py") if path.is_file())
    result.update(path for folder in ("tests/data_pipeline", "tests/phase6")
        for path in (ROOT / folder).rglob("*.py") if path.is_file())
    result.update(path for path in (ROOT / "scripts").glob("*.py") if path.is_file())
    result.update(path for path in (ROOT / "hpc/jobs").glob("*.pbs") if path.is_file())
    result.update(ROOT / "reports/dataset/phase5" / name for name in (
        "completed_flow_support_schema_v1.json",
        "completed_flow_support_50289.mgmt01/support_before_after.csv",
        "completed_flow_support_50289.mgmt01/exclusion_by_boundary.csv")
        if (ROOT / "reports/dataset/phase5" / name).is_file())
    for name in ("PHASE6_FEATURE_SEMANTICS_AUDIT.md", "PHASE6_STATISTICAL_AUDIT_SPECIFICATION.md",
                 "feature_semantics_availability_inventory_v1.csv"):
        path = ROOT / "reports/dataset/phase6" / name
        if path.is_file(): result.add(path)
    for name in ("PHASE6_SYNTHETIC_BENCHMARK_RESULTS_20261209.md",):
        path = ROOT / "reports/dataset/phase6" / name
        if path.is_file(): result.add(path)
    runbook = ROOT / "runbooks/phase6_3_activation_v8_runbook_20261217.md"
    if runbook.is_file(): result.add(runbook)
    run_id = "20261209_phase6_3_synthetic_benchmark_51193_001"
    for folder in (ROOT / "reports/figures/data" / run_id,
                   ROOT / "reports/figures/phase6_feature_engineering" / run_id):
        result.update(path for path in folder.rglob("*") if path.is_file())
    forbidden_parts = {"__pycache__", ".venv", "venv", "artifacts", "datasets"}
    for path in result:
        rel = path.relative_to(ROOT)
        if any(part.lower() in forbidden_parts for part in rel.parts):
            raise RuntimeError(f"forbidden path selected for transfer: {rel}")
    return sorted(result, key=lambda path: path.relative_to(ROOT).as_posix())


def validate_test_closure() -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    from check_phase6_hpc_compatibility import (  # noqa: PLC0415
        EXPECTED_PHASE5_TESTS, EXPECTED_PHASE6_TESTS, discover_project_suites,
        failed_discovery_entries,
    )
    phase5, phase6 = discover_project_suites(ROOT)
    counts = (phase5.countTestCases(), phase6.countTestCases())
    failures = [*failed_discovery_entries(phase5), *failed_discovery_entries(phase6)]
    expected = (EXPECTED_PHASE5_TESTS, EXPECTED_PHASE6_TESTS)
    if counts != expected or failures:
        names = [test.id() for test in failures]
        raise SystemExit(f"refusing archive: test closure discovery expected {expected}, got {counts}; _FailedTest={names}")
    print(f"Validated test closure discovery: Phase 5={counts[0]}, Phase 6={counts[1]}, no _FailedTest")


def main() -> int:
    output = ROOT / "hpc/transfers" / ARCHIVE_NAME
    sidecar = Path(str(output) + ".sha256")
    if output.exists() or sidecar.exists():
        raise SystemExit(f"refusing to overwrite immutable archive: {output}")
    files = selected_files()
    if not files:
        raise SystemExit("transfer allowlist selected no files")
    validate_test_closure()
    status = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT,
                            capture_output=True, text=True, check=True).stdout
    if status.strip():
        raise SystemExit("refusing release build from a dirty source tree; commit the reviewed source before packaging")
    source_commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                   capture_output=True, text=True, check=True).stdout.strip()
    relative_paths = [path.relative_to(ROOT).as_posix() for path in files]
    manifest = create_release_manifest(ROOT, relative_paths,
        source_commit_sha=source_commit, release_id=STAGING_ROOT)
    manifest_bytes = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    checksum_bytes = create_release_checksum_file(manifest)
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in files:
            member = f"{STAGING_ROOT}/{path.relative_to(ROOT).as_posix()}"
            archive.write(path, member)
        archive.writestr(f"{STAGING_ROOT}/{MANIFEST_NAME}", manifest_bytes)
        archive.writestr(f"{STAGING_ROOT}/{CHECKSUM_INDEX_NAME}", checksum_bytes)
    with zipfile.ZipFile(output, "r") as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise SystemExit("archive has duplicate member names")
        if archive.testzip() is not None:
            raise SystemExit("archive CRC/integrity validation failed")
        banned = (".csv",)  # only explicit aggregate support and sanitized benchmark CSVs are permitted.
        permitted_csv = {f"{STAGING_ROOT}/reports/dataset/phase5/completed_flow_support_50289.mgmt01/support_before_after.csv",
            f"{STAGING_ROOT}/reports/dataset/phase5/completed_flow_support_50289.mgmt01/exclusion_by_boundary.csv",
            f"{STAGING_ROOT}/reports/dataset/phase6/feature_semantics_availability_inventory_v1.csv",
            f"{STAGING_ROOT}/reports/figures/FIGURE_INDEX.csv",
            f"{STAGING_ROOT}/reports/figures/data/20261209_phase6_3_synthetic_benchmark_51193_001/benchmark_workloads.csv",
            f"{STAGING_ROOT}/reports/figures/data/20261209_phase6_3_synthetic_benchmark_51193_001/fold_support.csv",
            f"{STAGING_ROOT}/reports/figures/data/20261209_phase6_3_synthetic_benchmark_51193_001/sampling_capacity.csv"}
        unexpected_csv = [name for name in names if name.lower().endswith(banned) and name not in permitted_csv]
        if unexpected_csv:
            raise SystemExit(f"unexpected CSV/data member: {unexpected_csv}")
        required = (f"{STAGING_ROOT}/scripts/audit_completed_flow_support.py",
            f"{STAGING_ROOT}/scripts/prepare_phase6_3_benchmark_results.py",
            f"{STAGING_ROOT}/configs/data/protocol_b_hierarchical.template.json",
            f"{STAGING_ROOT}/hpc/jobs/phase5_preprocessing_fit_fold1.pbs",
            f"{STAGING_ROOT}/hpc/jobs/phase5_preprocessing_fit_fold3.pbs",
            f"{STAGING_ROOT}/scripts/benchmark_phase6_3_synthetic.py",
            f"{STAGING_ROOT}/scripts/run_phase6_real_audit.py",
            f"{STAGING_ROOT}/scripts/verify_phase6_release.py",
            f"{STAGING_ROOT}/scripts/verify_phase6_fold2_artifact.py",
            f"{STAGING_ROOT}/{MANIFEST_NAME}",
            f"{STAGING_ROOT}/{CHECKSUM_INDEX_NAME}",
            f"{STAGING_ROOT}/src/ddos_detection_v2/data/phase6_source_adapter.py",
            f"{STAGING_ROOT}/tests/phase6/test_phase6_execution_wiring.py",
            f"{STAGING_ROOT}/hpc/jobs/phase6_3_synthetic_benchmark.pbs",
            f"{STAGING_ROOT}/reports/dataset/phase6/PHASE6_SYNTHETIC_BENCHMARK_RESULTS_20261209.md",
            f"{STAGING_ROOT}/runbooks/phase6_3_activation_v8_runbook_20261217.md")
        missing = [name for name in required if name not in names]
        if missing:
            raise SystemExit(f"archive missing required release files: {missing}")
        if set(names) != ({f"{STAGING_ROOT}/{path.relative_to(ROOT).as_posix()}" for path in files}
                          | {f"{STAGING_ROOT}/{MANIFEST_NAME}", f"{STAGING_ROOT}/{CHECKSUM_INDEX_NAME}"}):
            raise SystemExit("archive member set differs from the selected source closure")
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    sidecar.write_text(f"{digest}  {output.name}\n", encoding="ascii", newline="\n")
    print(f"Archive: {output.relative_to(ROOT)}")
    print(f"Members: {len(files)}; size_bytes: {output.stat().st_size}")
    print(f"SHA256: {digest}")
    print(f"Sidecar: {sidecar.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
