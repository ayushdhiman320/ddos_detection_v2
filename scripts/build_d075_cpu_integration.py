#!/usr/bin/env python3
"""Build the D075 CPU verifier from exact committed source and test fresh bytes."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from build_phase66_b_candidate import MEMBERS as ACQUISITION_MEMBERS, git, sha256
from ddos_detection_v2.data.release_identity import (
    CHECKSUM_INDEX_NAME, MANIFEST_NAME, create_release_checksum_file, create_release_manifest,
)
from verify_d075_target_integration import RELEASE, TEST_COUNT

MEMBERS = {name for name in ACQUISITION_MEMBERS if not name.startswith(("hpc/jobs/", "tests/")) and "RUNBOOK" not in name} | {
    "scripts/run_d075_integration.py", "scripts/verify_d075_target_integration.py", "scripts/verify_binary_target_compat.py",
    "hpc/jobs/d075_cpu_integration_v1.pbs", "tests/d075/test_integration.py", "tests/d075/test_release_preparation.py",
    "reports/dataset/phase4/taxonomy_label_inventory.csv", "reports/dataset/phase4/d075_provisional_taxonomy_v1.csv",
    "reports/dataset/phase6/phase66_b_operational_freeze_review_v1/ml_pilot_proposal_v1.json",
    "reports/dataset/phase6/D075_INTEGRATION_CHECKPOINT.md",
    *(f"src/ddos_detection_v2/data/{name}.py" for name in (
        "binary_batch", "binary_ml", "binary_evaluation", "binary_sequences", "binary_dl",
        "learner_approval", "hierarchy_routing", "protocol_b_review")),
}


def build(destination):
    commit = git("rev-parse", "HEAD").decode().strip()
    destination.mkdir(exist_ok=False)
    archive = destination / f"{RELEASE}.zip"
    with tempfile.TemporaryDirectory(prefix="d075-release-") as temp:
        base = Path(temp).resolve()
        staged = base / "staged"
        files = {name: git("show", f"{commit}:{name}") for name in MEMBERS}
        for name, raw in files.items():
            file = staged / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(raw)
        manifest = create_release_manifest(staged, MEMBERS, source_commit_sha=commit, release_id=RELEASE, approved_release_id=RELEASE)
        files[MANIFEST_NAME] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
        files[CHECKSUM_INDEX_NAME] = create_release_checksum_file(manifest)
        with zipfile.ZipFile(archive, "x") as bundle:
            for name, raw in sorted(files.items()):
                entry = zipfile.ZipInfo(f"{RELEASE}/{name}", date_time=(2026, 12, 23, 0, 0, 0))
                bundle.writestr(entry, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
        with zipfile.ZipFile(archive) as bundle:
            if bundle.testzip() is not None or set(bundle.namelist()) != {f"{RELEASE}/{name}" for name in files}:
                raise ValueError("unexpected archive inventory or integrity failure")
            bundle.extractall(base / "verified")
        root = base / "verified" / RELEASE
        identity = {"release_id": RELEASE, "source_commit_sha": commit, "archive_sha256": sha256(archive.read_bytes()),
                    "manifest_sha256": sha256(files[MANIFEST_NAME]), "file_index_sha256": sha256(files[CHECKSUM_INDEX_NAME])}
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        smoke = base / "synthetic"
        subprocess.run([sys.executable, "-B", "scripts/verify_d075_target_integration.py", "--local-cpu-build",
                        "--archive", str(archive), "--commit", commit, "--archive-sha", identity["archive_sha256"],
                        "--manifest-sha", identity["manifest_sha256"], "--index-sha", identity["file_index_sha256"],
                        "--output", str(smoke)], cwd=root, env=env, check=True)
        evidence = json.loads((smoke / "verification.json").read_bytes())
        if evidence["tests_passed"] != TEST_COUNT or not evidence["local_cpu_build"]:
            raise ValueError("local synthetic evidence mismatch")
        (destination / "local_tests.log").write_bytes((smoke / "tests.log").read_bytes())
    for name in (MANIFEST_NAME, CHECKSUM_INDEX_NAME):
        (destination / name).write_bytes(files[name])
    (destination / f"{archive.name}.sha256").write_text(f"{identity['archive_sha256']}  {archive.name}\n", encoding="ascii", newline="\n")
    receipt = {**identity, "members": len(files), "target_cpu_verified": False, "real_execution_enabled": False,
               "local_extracted_evidence": evidence}
    (destination / "release_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.output_dir.resolve()), indent=2))
