#!/usr/bin/env python3
"""Build an immutable synthetic-verification package from committed Git blobs."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ddos_detection_v2.data.phase64_release import REQUIRED_PATHS, RELEASE_ID, check_release
from ddos_detection_v2.data.release_identity import (
    CHECKSUM_INDEX_NAME, MANIFEST_NAME, create_release_checksum_file, create_release_manifest,
)

PRIVATE_MODULES = {"phase6_authorization.py", "phase6_source_adapter.py"}
EXTRAS = {
    "scripts/plot_phase64_assessment.py",
    "runbooks/phase64_fold2_activation_runbook.md",
    "reports/dataset/phase6/PHASE6_4_IMPLEMENTATION_CHECKPOINT.md",
    "reports/dataset/phase6/PHASE6_4_FEATURE_ENGINEERING_DESIGN.md",
    "reports/dataset/phase6/PHASE6_4_FIT_ONLY_ASSESSMENT_SPEC.md",
}


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


def sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def build(commit: str, destination: Path) -> dict:
    if re.fullmatch(r"[0-9a-f]{40}", commit) is None or git("rev-parse", "HEAD").decode().strip() != commit:
        raise ValueError("build requires the explicit current reviewed source commit")
    tree = set(git("ls-tree", "-r", "--name-only", commit).decode().splitlines())
    selected = REQUIRED_PATHS | EXTRAS | {
        name for name in tree if name.startswith("src/ddos_detection_v2/")
        and name.endswith(".py") and Path(name).name not in PRIVATE_MODULES
    } | {name for name in tree if name.startswith("tests/phase64/") and name.endswith(".py")}
    if not selected <= tree:
        raise ValueError(f"missing committed release files: {sorted(selected - tree)}")
    destination.mkdir(parents=True, exist_ok=False)
    output = destination / f"{RELEASE_ID}.zip"
    with tempfile.TemporaryDirectory(prefix="phase64-release-") as temp:
        root = Path(temp) / RELEASE_ID
        for name in sorted(selected):
            data = git("show", f"{commit}:{name}")
            if re.search(rb"(?:/home/[a-zA-Z0-9._-]+/|[A-Z]:\\Users\\|10\.16\.\d+\.\d+|BEGIN [A-Z ]*PRIVATE KEY)", data):
                raise ValueError(f"private-path or credential material in release selection: {name}")
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        manifest = create_release_manifest(root, selected, source_commit_sha=commit, release_id=RELEASE_ID,
                                           approved_release_id=RELEASE_ID)
        manifest_bytes = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
        checksums = create_release_checksum_file(manifest)
        (root / MANIFEST_NAME).write_bytes(manifest_bytes)
        (root / CHECKSUM_INDEX_NAME).write_bytes(checksums)
        with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zipped:
            for name in sorted(selected | {MANIFEST_NAME, CHECKSUM_INDEX_NAME}):
                entry = zipfile.ZipInfo(f"{RELEASE_ID}/{name}", date_time=(2026, 12, 18, 0, 0, 0))
                entry.compress_type = zipfile.ZIP_DEFLATED
                zipped.writestr(entry, (root / name).read_bytes(), compresslevel=6)
        binding = {"release_id": RELEASE_ID, "reviewed_commit_sha": commit,
                   "release_archive_sha256": sha(output.read_bytes()),
                   "release_manifest_sha256": sha(manifest_bytes), "release_file_index_sha256": sha(checksums)}
        verify_root = Path(temp) / "isolated" / RELEASE_ID
        with zipfile.ZipFile(output) as zipped:
            zipped.extractall(verify_root.parent)
        identity = check_release(verify_root, output, commit, binding)
    (destination / f"{output.name}.sha256").write_text(
        f"{identity['archive_sha256']}  {output.name}\n", encoding="ascii", newline="\n")
    (destination / MANIFEST_NAME).write_bytes(manifest_bytes)
    (destination / CHECKSUM_INDEX_NAME).write_bytes(checksums)
    return {**identity, "source_file_count": len(selected), "archive_bytes": output.stat().st_size,
            "scope": "guarded Fold 2 activation preparation only", "target_hpc_verified": False}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.source_commit, args.output_dir), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
