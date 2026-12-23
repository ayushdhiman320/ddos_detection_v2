#!/usr/bin/env python3
"""Build the closed acquisition release from Git and test a fresh extraction."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

from build_phase66_synthetic_release import FILES, git, sha256
from ddos_detection_v2.data.phase66_acquisition import FOLD_HASHES
from ddos_detection_v2.data.phase66_b_candidate import RELEASE
from ddos_detection_v2.data.release_identity import (
    CHECKSUM_INDEX_NAME, MANIFEST_NAME, create_release_checksum_file, create_release_manifest,
)

MEMBERS = (FILES - {"reports/dataset/phase6/PHASE6_6_SYNTHETIC_COMPATIBILITY_RUNBOOK.md"}) | {
    "configs/data/protocol_a_binary_b_acquisition_candidate_v1.json",
    "reports/dataset/phase6/d072_followup_verification_v1/b_acquisition_review_manifest_v1.json",
    "reports/dataset/phase6/PHASE6_6_B_ACQUISITION_CANDIDATE_RUNBOOK.md",
    "scripts/run_phase66_b_candidate.py", "scripts/run_phase66_paths.py",
    "tests/phase66/test_phase66_paths.py", "tests/phase66_candidate/test_b_candidate.py",
    "hpc/jobs/phase66_b_acquisition_candidate.pbs",
    *(f"src/ddos_detection_v2/data/{name}.py" for name in
      ("phase66_b_candidate", "phase66_acquisition", "phase66_fold3_confirmation", "storage")),
    *(f"configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_{fold}_v1_20261204.approved_frozen.json"
      for fold in FOLD_HASHES),
    *(f"configs/splits/protocol_a_binary_fold{fold}_audit_reference_v1.json" for fold in FOLD_HASHES),
}


def build(destination, consumer_python):
    commit = git("rev-parse", "HEAD").decode().strip()
    payload = {name: git("show", f"{commit}:{name}") for name in sorted(MEMBERS)}
    for name, raw in payload.items():
        if re.search(rb"(?:/home/[a-zA-Z0-9._-]+/|[A-Z]:\\Users\\|10\.16\.\d+\.\d+|BEGIN [A-Z ]*PRIVATE KEY)", raw):
            raise ValueError(f"private-path or credential material in release: {name}")
    destination.mkdir(exist_ok=False)
    archive = destination / f"{RELEASE}.zip"
    with tempfile.TemporaryDirectory(prefix="b-acquisition-build-") as folder:
        base = Path(folder).resolve()
        stage = base / "staged"
        for name, raw in payload.items():
            file = stage / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(raw)
        manifest = create_release_manifest(stage, MEMBERS, source_commit_sha=commit,
                                           release_id=RELEASE, approved_release_id=RELEASE)
        payload[MANIFEST_NAME] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
        payload[CHECKSUM_INDEX_NAME] = create_release_checksum_file(manifest)
        with zipfile.ZipFile(archive, "x") as bundle:
            for name, raw in sorted(payload.items()):
                member = zipfile.ZipInfo(f"{RELEASE}/{name}", date_time=(2026, 12, 23, 0, 0, 0))
                bundle.writestr(member, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
        with zipfile.ZipFile(archive) as bundle:
            if bundle.testzip() is not None or len(bundle.namelist()) != len(payload):
                raise ValueError("archive integrity or inventory differs")
            bundle.extractall(base / "extracted")
        root = base / "extracted" / RELEASE
        identity = {"release_id": RELEASE, "source_commit_sha": commit,
                    "archive_sha256": sha256(archive.read_bytes()), "manifest_sha256": sha256(payload[MANIFEST_NAME]),
                    "file_index_sha256": sha256(payload[CHECKSUM_INDEX_NAME])}
        args = ["--archive", str(archive), "--commit", commit, "--archive-sha", identity["archive_sha256"],
                "--manifest-sha", identity["manifest_sha256"], "--index-sha", identity["file_index_sha256"]]
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1",
               "PYTHONPATH": os.pathsep.join(str(root / name) for name in ("src", "scripts"))}
        compiled = [name for name in MEMBERS if name.endswith(".py")]
        for name in compiled:
            compile((root / name).read_bytes(), name, "exec")

        def invoke(python, *parameters, capture=False):
            return subprocess.run([str(python), "-B", *parameters], cwd=root, env=env,
                                  text=True, check=True, capture_output=capture)

        cli = "scripts/run_phase66_b_candidate.py"
        invoke(sys.executable, cli, "--assert-closed")
        tests = {}
        for suite, total in (("phase66", 22), ("phase66_candidate", 6)):
            result = invoke(sys.executable, "-m", "unittest", "discover", "-s", f"tests/{suite}", "-q", capture=True)
            if f"Ran {total} tests" not in result.stderr or "skipped" in result.stderr:
                raise ValueError(f"test count differs for {suite}")
            print(result.stderr)
            tests[suite] = total
        generated = base / "generated"
        invoke(sys.executable, cli, "--produce", *args, "--output", str(generated))
        producer_raw = (generated / "verification.json").read_bytes()
        consumer_result = base / "cross_environment.json"
        invoke(consumer_python, cli, "--consume", *args, "--generated-bundles", str(generated),
               "--receipt-sha", sha256(producer_raw), "--output", str(consumer_result))
        invoke(sys.executable, cli, "--verify-release", *args)
        if any((root / name).read_bytes() != raw for name, raw in payload.items()) or sha256(archive.read_bytes()) != identity["archive_sha256"]:
            raise ValueError("release archive or extracted tree changed during verification")
        results = json.loads(producer_raw)
        for fold in results["folds"].values():
            del fold["expected_vectors"]
        receipt = {**identity, "member_count": len(payload), "compiled_modules": len(compiled),
                   "tests_passed": tests, "target_verified": False, "operational_freeze_approved": False,
                   "real_fit_enabled": False, "local_producer": results,
                   "local_cross_environment": json.loads(consumer_result.read_bytes())}
        shutil.copytree(generated, destination / "generated_evidence")
        shutil.copyfile(consumer_result, destination / "cross_environment.json")
    for name in (MANIFEST_NAME, CHECKSUM_INDEX_NAME):
        (destination / name).write_bytes(payload[name])
    (destination / f"{archive.name}.sha256").write_text(f"{identity['archive_sha256']}  {archive.name}\n", encoding="ascii", newline="\n")
    (destination / "release_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--consumer-python", required=True, type=Path)
    arguments = parser.parse_args()
    print(json.dumps(build(arguments.output_dir.resolve(), arguments.consumer_python.resolve()), indent=2))
