#!/usr/bin/env python3
"""Package only committed Phase 6.6 generated-fixture compatibility inputs."""
from __future__ import annotations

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
from ddos_detection_v2.data.phase66_representation import CONFIG_PATH, DECISION_PATH, sha256
from ddos_detection_v2.data.release_identity import (
    CHECKSUM_INDEX_NAME, MANIFEST_NAME, create_release_checksum_file, create_release_manifest,
)
from run_phase66_synthetic import FOLD2_PATH, TARGET_VERSIONS

RELEASE = "phase66_representation_b_synthetic_v1"
MODULES = (
    "artifacts", "chunk_reader", "cleaning", "containment", "eligibility", "labels", "partitions", "phase64_features",
    "phase64_release", "phase64_runtime", "phase66_representation", "phase6_statistics", "pipeline", "preprocessing",
    "release_identity", "schema", "support_reference", "timestamps",
)
FILES = {
    CONFIG_PATH, DECISION_PATH, FOLD2_PATH, "configs/data/protocol_a_binary.json",
    "scripts/run_phase66_synthetic.py", "tests/phase66/test_phase66_representation.py",
    "reports/dataset/phase6/PHASE6_6_SYNTHETIC_COMPATIBILITY_RUNBOOK.md",
    "src/ddos_detection_v2/__init__.py", "src/ddos_detection_v2/data/__init__.py",
    *(f"src/ddos_detection_v2/data/{name}.py" for name in MODULES),
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def build(commit, destination):
    if not re.fullmatch(r"[a-f0-9]{40}", commit) or git("rev-parse", "HEAD").decode().strip() != commit:
        raise ValueError("packaging requires the explicit current reviewed source commit")
    destination.mkdir(parents=True, exist_ok=False)
    archive = destination / f"{RELEASE}.zip"
    with tempfile.TemporaryDirectory(prefix="phase66-package-") as temp:
        base = Path(temp)
        staging = base / "staging" / RELEASE
        for name in sorted(FILES):
            payload = git("show", f"{commit}:{name}")
            if re.search(rb"(?:/home/[a-zA-Z0-9._-]+/|[A-Z]:\\Users\\|10\.16\.\d+\.\d+|BEGIN [A-Z ]*PRIVATE KEY)", payload):
                raise ValueError(f"private-path or credential material in release selection: {name}")
            path = staging / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
        manifest = create_release_manifest(staging, FILES, source_commit_sha=commit, release_id=RELEASE,
                                           approved_release_id=RELEASE)
        manifest_bytes = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
        checksums = create_release_checksum_file(manifest)
        (staging / MANIFEST_NAME).write_bytes(manifest_bytes)
        (staging / CHECKSUM_INDEX_NAME).write_bytes(checksums)
        with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as bundle:
            for name in sorted(FILES | {MANIFEST_NAME, CHECKSUM_INDEX_NAME}):
                entry = zipfile.ZipInfo(f"{RELEASE}/{name}", date_time=(2026, 12, 22, 0, 0, 0))
                entry.compress_type = zipfile.ZIP_DEFLATED
                bundle.writestr(entry, (staging / name).read_bytes(), compresslevel=6)
        identity = {"release_id": RELEASE, "source_commit_sha": commit,
                    "archive_sha256": sha256(archive.read_bytes()),
                    "manifest_sha256": sha256(manifest_bytes), "file_index_sha256": sha256(checksums)}
        extraction = base / "independent"
        members = FILES | {MANIFEST_NAME, CHECKSUM_INDEX_NAME}
        with zipfile.ZipFile(archive) as bundle:
            names = bundle.namelist()
            if len(names) != len(members) or set(names) != {f"{RELEASE}/{name}" for name in members} or bundle.testzip():
                raise ValueError("synthetic release member inventory or integrity differs")
            for name in members:
                if bundle.read(f"{RELEASE}/{name}") != (staging / name).read_bytes():
                    raise ValueError(f"archived synthetic release member differs: {name}")
            bundle.extractall(extraction)
        extracted = extraction / RELEASE

        def verify_bytes():
            local = {p.relative_to(extracted).as_posix() for p in extracted.rglob("*") if p.is_file()}
            if local != members or any((extracted / name).read_bytes() != (staging / name).read_bytes() for name in members):
                raise ValueError("extracted synthetic release bytes or inventory differ")

        verify_bytes()
        env = {**os.environ, "PYTHONPATH": os.pathsep.join(str(extracted / p) for p in ("src", "scripts")),
               "PYTHONDONTWRITEBYTECODE": "1"}
        subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests/phase66"],
                       cwd=extracted, env=env, check=True)
        subprocess.run([sys.executable, "-B", "scripts/run_phase66_synthetic.py", "--assert-real-disabled"],
                       cwd=extracted, env=env, check=True)
        verify_bytes()
    (destination / f"{archive.name}.sha256").write_text(
        f"{identity['archive_sha256']}  {archive.name}\n", encoding="ascii", newline="\n")
    (destination / MANIFEST_NAME).write_bytes(manifest_bytes)
    (destination / CHECKSUM_INDEX_NAME).write_bytes(checksums)
    result = {
        **identity, "scope": "generated_synthetic_only", "member_count": len(FILES) + 2, "archive_bytes": archive.stat().st_size,
        "local_extracted_verification": "passed", "target_hpc_verified": False,
        "target_versions": dict(zip(("python", "pandas", "numpy"), TARGET_VERSIONS)),
    }
    (destination / "release_receipt.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.source_commit, args.output_dir.resolve()), indent=2))
