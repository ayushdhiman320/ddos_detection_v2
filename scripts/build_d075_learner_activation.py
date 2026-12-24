#!/usr/bin/env python3
"""Package the exact committed learner candidate and test only its fresh extraction."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

from build_phase66_b_candidate import MEMBERS as BASE, git, sha256
from ddos_detection_v2.data.learner_activation import RELEASE
from ddos_detection_v2.data.release_identity import (
    CHECKSUM_INDEX_NAME, MANIFEST_NAME, create_release_checksum_file, create_release_manifest,
)

MEMBERS = {name for name in BASE if not name.startswith(("hpc/", "tests/")) and "RUNBOOK" not in name} | {
    "scripts/run_d075_learner_activation.py", "scripts/plan_d075_learner_units.py", "hpc/jobs/d075_learner_activation.pbs",
    "tests/d075/test_learner_activation.py", "tests/d075/test_parallel_interfaces.py",
    "reports/dataset/phase4/taxonomy_label_inventory.csv",
    "reports/dataset/phase6/phase66_b_operational_freeze_review_v1/ml_pilot_proposal_v1.json",
    *(f"src/ddos_detection_v2/data/{name}.py" for name in (
        "binary_batch", "binary_ml", "binary_evaluation", "binary_dl", "binary_sequences", "learner_activation",
        "learner_approval", "learner_batch_review", "phase66_b_activation", "protocol_b_review", "hierarchy_routing")),
}


def build(out):
    commit = git("rev-parse", "HEAD").decode().strip()
    files = {name: git("show", f"{commit}:{name}") for name in MEMBERS}
    with TemporaryDirectory(prefix="learner-release-") as temporary:
        base = Path(temporary).resolve()
        staged = base / "tree"
        for name, raw in files.items():
            path = staged / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        manifest = create_release_manifest(staged, MEMBERS, source_commit_sha=commit,
                                           release_id=RELEASE, approved_release_id=RELEASE)
        files[MANIFEST_NAME] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
        files[CHECKSUM_INDEX_NAME] = create_release_checksum_file(manifest)
        archive = base / f"{RELEASE}.zip"
        with zipfile.ZipFile(archive, "x") as bundle:
            for name, raw in sorted(files.items()):
                member = zipfile.ZipInfo(f"{RELEASE}/{name}", date_time=(2026, 12, 24, 0, 0, 0))
                bundle.writestr(member, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
        with zipfile.ZipFile(archive) as bundle:
            if bundle.testzip() is not None or set(bundle.namelist()) != {f"{RELEASE}/{name}" for name in files}:
                raise ValueError("learner archive integrity or inventory differs")
            bundle.extractall(base / "verified")
        root = base / "verified" / RELEASE
        receipt = {"release_id": RELEASE, "commit": commit, "archive_sha256": sha256(archive.read_bytes()),
                   "manifest_sha256": sha256(files[MANIFEST_NAME]), "file_index_sha256": sha256(files[CHECKSUM_INDEX_NAME]),
                   "members": len(files), "target_verified": False, "real_execution_approved": False}
        env = {**os.environ, "PYTHONPATH": os.pathsep.join(str(root / part) for part in ("src", "scripts", "tests/d075")),
               "PYTHONDONTWRITEBYTECODE": "1", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}
        checks = [sys.executable, "-B", "scripts/run_d075_learner_activation.py", "--verify-release", "--archive", str(archive),
                  "--commit", commit, "--archive-sha", receipt["archive_sha256"], "--manifest-sha", receipt["manifest_sha256"],
                  "--index-sha", receipt["file_index_sha256"]]
        first = subprocess.check_output(checks, cwd=root, env=env)
        tests = subprocess.run([sys.executable, "-B", "-m", "unittest", "test_learner_activation", "-v"],
                               cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if tests.returncode:
            raise RuntimeError(tests.stdout.decode(errors="replace"))
        if subprocess.check_output(checks, cwd=root, env=env) != first:
            raise ValueError("candidate changed during verification")
        receipt.update(local_tests_sha256=sha256(tests.stdout), local_candidate_checks=3)
        out.mkdir(exist_ok=False, parents=True)
        (out / archive.name).write_bytes(archive.read_bytes())
        (out / f"{archive.name}.sha256").write_text(f"{receipt['archive_sha256']}  {archive.name}\n",
                                                     encoding="ascii", newline="\n")
        (out / "local_tests.log").write_bytes(tests.stdout)
        (out / "release_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    print(json.dumps(build(parser.parse_args().output_dir), indent=2))
