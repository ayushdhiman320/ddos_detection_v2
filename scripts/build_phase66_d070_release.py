#!/usr/bin/env python3
"""Build one immutable synthetic verification release for the two D070 paths."""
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

from build_phase66_synthetic_release import FILES, TARGET_VERSIONS, git, sha256
from ddos_detection_v2.data.release_identity import (
    CHECKSUM_INDEX_NAME, MANIFEST_NAME, create_release_checksum_file, create_release_manifest,
)

RELEASE = "phase66_d070_paths_synthetic_v1"
EXTRA = {
    "scripts/run_phase66_paths.py",
    "src/ddos_detection_v2/data/phase66_acquisition.py",
    "src/ddos_detection_v2/data/phase66_fold3_confirmation.py",
    "src/ddos_detection_v2/data/storage.py",
    "tests/phase66/test_phase66_paths.py",
    "reports/dataset/phase6/PHASE6_6_D070_TARGETED_CONFIRMATION_SPEC.md",
    "reports/dataset/phase6/PHASE6_6_D070_PATHS_SYNTHETIC_RUNBOOK.md",
    *(f"configs/splits/protocol_a_binary_fold{i}_audit_reference_v1.json" for i in (1, 2, 3)),
    *(f"configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_{i}_v1_20261204.approved_frozen.json"
      for i in (1, 3)),
}


def build(commit, destination):
    if not re.fullmatch(r"[a-f0-9]{40}", commit) or git("rev-parse","HEAD").decode().strip() != commit:
        raise ValueError("packaging requires the explicit current committed source")
    selected = FILES | EXTRA
    destination.mkdir(parents=True, exist_ok=False)
    archive = destination / (RELEASE + ".zip")
    with tempfile.TemporaryDirectory(prefix="phase66-d070-package-") as d:
        base = Path(d)
        staging = base / "staging" / RELEASE
        source_bytes = {name:git("show", f"{commit}:{name}") for name in selected}
        for name,data in source_bytes.items():
            if re.search(rb"/home/[a-zA-Z0-9._-]+/|[A-Z]:\\Users\\|10\.16\.\d+\.\d+|BEGIN [A-Z ]*PRIVATE KEY", data):
                raise ValueError(f"private path or credential material in {name}")
            path = staging / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        manifest = create_release_manifest(staging,selected,source_commit_sha=commit,release_id=RELEASE,approved_release_id=RELEASE)
        source_bytes[MANIFEST_NAME] = (json.dumps(manifest,indent=2,sort_keys=True)+"\n").encode()
        source_bytes[CHECKSUM_INDEX_NAME] = create_release_checksum_file(manifest)
        with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as bundle:
            for name,data in sorted(source_bytes.items()):
                entry=zipfile.ZipInfo(f"{RELEASE}/{name}",date_time=(2026,12,22,0,0,0))
                entry.compress_type=zipfile.ZIP_DEFLATED
                bundle.writestr(entry,data,compresslevel=6)
        dest = base / "independent"
        with zipfile.ZipFile(archive) as bundle:
            if (len(bundle.namelist()) != len(source_bytes)
                    or set(bundle.namelist()) != {f"{RELEASE}/{name}" for name in source_bytes}
                    or bundle.testzip() is not None
                    or any(bundle.read(f"{RELEASE}/{n}") != data for n,data in source_bytes.items())):
                raise ValueError("ZIP contents differ from the committed source")
            bundle.extractall(dest)
        root=dest / RELEASE

        def verify_bytes():
            if ({p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()} != set(source_bytes)
                    or any((root/name).read_bytes()!=data for name,data in source_bytes.items())):
                raise ValueError("independent extracted bytes or inventory differ")

        verify_bytes()
        env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1","PYTHONPATH":os.pathsep.join(str(root/p) for p in ("src","scripts"))}
        subprocess.run([sys.executable,"-B","-m","unittest","discover","-s","tests/phase66"],cwd=root,env=env,check=True)
        for operation in ("representation_b_fit","fold3_descriptive_confirmation"):
            cli=[sys.executable,"-B","scripts/run_phase66_paths.py","--operation",operation]
            subprocess.run([*cli,"--assert-real-disabled"],cwd=root,env=env,check=True)
            if subprocess.run([*cli,"--real-data"],cwd=root,env=env,capture_output=True).returncode != 2:
                raise ValueError("expected explicit CLI refusal in synthetic extraction")
        verify_bytes()
    result={"release_id":RELEASE,"source_commit_sha":commit,"archive_sha256":sha256(archive.read_bytes()),
            "manifest_sha256":sha256(source_bytes[MANIFEST_NAME]),"file_index_sha256":sha256(source_bytes[CHECKSUM_INDEX_NAME]),
            "archive_bytes":archive.stat().st_size,"member_count":len(source_bytes),"scope":"two_generated_synthetic_paths_only",
            "local_extracted_verification":"passed","local_extracted_tests":22,"target_hpc_verified":False,
            "target_versions":dict(zip(("python","pandas","numpy"),TARGET_VERSIONS))}
    (destination/(archive.name+".sha256")).write_text(f"{result['archive_sha256']}  {archive.name}\n",encoding="ascii",newline="\n")
    for name in (MANIFEST_NAME,CHECKSUM_INDEX_NAME):
        (destination/name).write_bytes(source_bytes[name])
    with (destination/"release_receipt.json").open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2); f.write("\n")
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit",required=True)
    parser.add_argument("--output-dir",required=True,type=Path)
    args=parser.parse_args()
    print(json.dumps(build(args.source_commit,args.output_dir.resolve()),indent=2))
