#!/usr/bin/env python3
"""Build one immutable, dedicated Fold 3 activation candidate from committed bytes."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ddos_detection_v2.data.phase66_fold3_activation import RELEASE_ID, REQUIRED, VERSIONS
from ddos_detection_v2.data.phase66_representation import sha256
from ddos_detection_v2.data.release_identity import (
    CHECKSUM_INDEX_NAME, MANIFEST_NAME, create_release_checksum_file, create_release_manifest,
)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def build(commit, destination):
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or git("rev-parse", "HEAD").decode().strip() != commit:
        raise ValueError("package the exact current reviewed source commit")
    destination.mkdir(parents=True, exist_ok=False)
    archive = destination / f"{RELEASE_ID}.zip"
    with tempfile.TemporaryDirectory(prefix="d072-activation-") as tmp:
        work = Path(tmp).resolve()
        staging = work / "staging" / RELEASE_ID
        payload = {file: git("show", f"{commit}:{file}") for file in REQUIRED}
        for name, data in payload.items():
            if re.search(rb"/home/(?:richa|soft)/|[A-Z]:\\Users\\|10\.16\.\d+\.\d+|BEGIN [A-Z ]*PRIVATE KEY", data):
                raise ValueError(f"private material candidate: {name}")
            path = staging / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        manifest = create_release_manifest(staging, REQUIRED, source_commit_sha=commit, release_id=RELEASE_ID,
                                           approved_release_id=RELEASE_ID)
        payload[MANIFEST_NAME] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
        payload[CHECKSUM_INDEX_NAME] = create_release_checksum_file(manifest)
        with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as bundle:
            for name, data in sorted(payload.items()):
                info = zipfile.ZipInfo(f"{RELEASE_ID}/{name}", date_time=(2026, 12, 23, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                bundle.writestr(info, data, compresslevel=6)
        with zipfile.ZipFile(archive) as bundle:
            if bundle.testzip() is not None or set(bundle.namelist()) != {f"{RELEASE_ID}/{p}" for p in payload}:
                raise ValueError("invalid release ZIP")
            bundle.extractall(work / "independent")
        extracted = work / "independent" / RELEASE_ID
        receipt = {"release_id": RELEASE_ID, "source_commit_sha": commit, "archive_sha256": sha256(archive.read_bytes()),
                   "manifest_sha256": sha256(payload[MANIFEST_NAME]), "file_index_sha256":sha256(payload[CHECKSUM_INDEX_NAME]),
                   "member_count":len(payload), "archive_bytes":archive.stat().st_size,
                   "target_versions":VERSIONS, "activation_approved":False, "real_data_run":False,
                   "target_activation_candidate_verified":False}
        env = {**os.environ, "PYTHONPATH": str(extracted / "src"), "PYTHONDONTWRITEBYTECODE": "1"}
        command = [sys.executable, "-B", "scripts/run_phase66_fold3_activation.py",
                   "--archive", str(archive), "--commit", commit, "--archive-sha", receipt["archive_sha256"],
                   "--manifest-sha", receipt["manifest_sha256"], "--index-sha", receipt["file_index_sha256"]]
        subprocess.run([*command, "--verify-release"], cwd=extracted, env=env, check=True)
        blocked = subprocess.run([*command, "--real-data", "--dataset-root", str(work/"no_source"),
                                  "--project-root", str(work), "--lustre-mount", str(work),
                                  "--output-dir", str(work/"must_not_exist"), "--run-id", "must_not_exist",
                                  "--approval-path", str(work/"not_created.json"), "--source-inventory-sha256", "0"*64],
                                 cwd=extracted, env=env, capture_output=True, text=True)
        if blocked.returncode == 0 or "explicit private run approval missing" not in blocked.stderr or (work/"must_not_exist").exists():
            detail = blocked.stderr.strip().splitlines()
            raise ValueError(f"unexpected missing-approval result: {detail[-1] if detail else blocked.returncode}")
        checked = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests/phase66_activation"],
                                 cwd=extracted, env=env, check=True, capture_output=True, text=True)
        print(checked.stderr)
        if "Ran 7 tests" not in checked.stderr or "skipped" in checked.stderr:
            raise ValueError("targeted activation tests were incomplete")
        subprocess.run([*command, "--verify-release"], cwd=extracted, env=env, check=True)
        if not all((extracted / name).read_bytes() == raw for name, raw in payload.items()):
            raise ValueError("extracted bytes changed")
    receipt["local_verification"] = {"targeted_tests_passed":7, "missing_approval_refused":True,
                                     "release_identity_before_after":True}
    (destination / f"{archive.name}.sha256").write_text(
        f"{receipt['archive_sha256']}  {archive.name}\n", encoding="ascii", newline="\n")
    for name in (MANIFEST_NAME, CHECKSUM_INDEX_NAME):
        (destination / name).write_bytes(payload[name])
    with (destination / "release_receipt.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(receipt, stream, indent=2)
        stream.write("\n")
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.source_commit, args.output_dir.resolve()), indent=2))
