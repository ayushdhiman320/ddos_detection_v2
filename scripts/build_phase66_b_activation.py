#!/usr/bin/env python3
"""Build production-candidate bytes from Git and verify with generated inputs only."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

from build_phase66_b_candidate import MEMBERS as CANDIDATE_MEMBERS, git, sha256
from ddos_detection_v2.data.phase66_b_activation import ACCEPTANCE_PATH, PRODUCER, RELEASE
from ddos_detection_v2.data.release_identity import (
    CHECKSUM_INDEX_NAME, MANIFEST_NAME, create_release_checksum_file, create_release_manifest,
)
from run_phase66_b_candidate import versions

MEMBERS = (CANDIDATE_MEMBERS - {"hpc/jobs/phase66_b_acquisition_candidate.pbs",
                               "reports/dataset/phase6/PHASE6_6_B_ACQUISITION_CANDIDATE_RUNBOOK.md"}) | {
    ACCEPTANCE_PATH, "reports/dataset/phase6/PHASE6_6_B_PRODUCTION_ACTIVATION_RUNBOOK.md",
    "src/ddos_detection_v2/data/phase66_b_activation.py", "scripts/run_phase66_b_activation.py",
    "hpc/jobs/phase66_b_activation_v1.pbs", "tests/phase66_b_activation/test_b_activation.py",
}
SUITES = {"phase66": 22, "phase66_candidate": 6, "phase66_b_activation": 5}


def build(destination):
    if versions() != PRODUCER:
        raise ValueError("activation builder requires the exact producer runtime")
    commit = git("rev-parse", "HEAD").decode().strip()
    data = {name: git("show", f"{commit}:{name}") for name in sorted(MEMBERS)}
    for name, raw in data.items():
        if re.search(rb"(?:/home/[a-zA-Z0-9._-]+/|[A-Z]:\\Users\\|10\.16\.\d+\.\d+|BEGIN [A-Z ]*PRIVATE KEY)", raw):
            raise ValueError(f"private material in release selection: {name}")
    destination.mkdir(exist_ok=False)
    archive = destination / f"{RELEASE}.zip"
    with tempfile.TemporaryDirectory(prefix="b-activation-release-") as folder:
        base = Path(folder).resolve()
        stage = base / "staged"
        for name, raw in data.items():
            file = stage / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(raw)
        manifest = create_release_manifest(stage, MEMBERS, source_commit_sha=commit, release_id=RELEASE, approved_release_id=RELEASE)
        data[MANIFEST_NAME] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
        data[CHECKSUM_INDEX_NAME] = create_release_checksum_file(manifest)
        with zipfile.ZipFile(archive, "x") as bundle:
            for name, raw in sorted(data.items()):
                member = zipfile.ZipInfo(f"{RELEASE}/{name}", date_time=(2026, 12, 23, 0, 0, 0))
                bundle.writestr(member, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
        with zipfile.ZipFile(archive) as bundle:
            if bundle.testzip() is not None or len(bundle.namelist()) != len(data):
                raise ValueError("activation ZIP integrity or inventory differs")
            bundle.extractall(base / "verified")
        root = base / "verified" / RELEASE
        archive_sha = sha256(archive.read_bytes())
        manifest_sha = sha256(data[MANIFEST_NAME])
        index_sha = sha256(data[CHECKSUM_INDEX_NAME])
        args = ["--archive", str(archive), "--commit", commit, "--archive-sha", archive_sha,
                "--manifest-sha", manifest_sha, "--index-sha", index_sha]
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
               "PYTHONPATH": os.pathsep.join(str(root / name) for name in ("src", "scripts"))}
        cli = [sys.executable, "-B", "scripts/run_phase66_b_activation.py"]
        subprocess.run([*cli, "--verify-release", *args], cwd=root, env=env, check=True)
        refusal = subprocess.run([*cli, "--acquire", *args], cwd=root, env=env, text=True, capture_output=True)
        if refusal.returncode != 2 or "operational freeze and exact run authorization" not in refusal.stderr:
            raise ValueError("activation CLI did not refuse the missing authorization context")
        sources = [name for name in MEMBERS if name.endswith(".py")]
        for name in sources:
            compile((root / name).read_bytes(), name, "exec")
        logs = []
        for suite, count in SUITES.items():
            test = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", f"tests/{suite}", "-q"],
                                  cwd=root, env=env, check=True, capture_output=True, text=True)
            if f"Ran {count} tests" not in test.stderr or "skipped" in test.stderr:
                raise ValueError(f"unexpected test count for {suite}")
            logs.append(f"{suite}\n{test.stderr}")
        subprocess.run([*cli, "--verify-release", *args], cwd=root, env=env, check=True)
        if any((root / name).read_bytes() != raw for name, raw in data.items()) or sha256(archive.read_bytes()) != archive_sha:
            raise ValueError("activation bytes changed during tests")
    receipt = {"release_id": RELEASE, "source_commit_sha": commit, "archive_sha256": archive_sha,
               "manifest_sha256": manifest_sha, "file_index_sha256": index_sha, "members": len(data),
               "compiled_python_modules": len(sources), "tests_passed": SUITES, "local_producer": PRODUCER,
               "production_style_generated_parity": {"folds": [1, 2, 3], "artifact_bindings": 9, "shared_full_passes_per_fold": 2},
               "operational_freeze_approved": False, "owner_run_approvals_created": False, "target_activation_verified": False}
    for name in (MANIFEST_NAME, CHECKSUM_INDEX_NAME):
        (destination / name).write_bytes(data[name])
    (destination / f"{archive.name}.sha256").write_text(f"{archive_sha}  {archive.name}\n", encoding="ascii", newline="\n")
    (destination / "release_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")
    (destination / "local_regression.log").write_text("\n".join(logs), encoding="utf-8", newline="\n")
    print("\n".join(logs))
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.output_dir.resolve()), indent=2))
