#!/usr/bin/env python3
"""Build and exercise the source-only CPU/GPU synthetic compatibility package."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from build_phase66_synthetic_release import FILES, git, sha256
from ddos_detection_v2.data.release_identity import (
    CHECKSUM_INDEX_NAME, MANIFEST_NAME, create_release_checksum_file, create_release_manifest,
)

RELEASE = "binary_ddos_env_synthetic_v1"
EXTRA = {
    "scripts/run_binary_synthetic.py", "scripts/verify_binary_target_compat.py",
    "scripts/verify_binary_gpu_synthetic.py", "scripts/diagnose_binary_target_environment.py",
    "tests/binary/test_d071_binary.py", "tests/binary/test_ddos_env_compat.py",
    "configs/splits/protocol_a_binary_fold2_audit_reference_v1.json",
    "reports/dataset/phase6/PHASE7_D072_DDOS_ENV_COMPATIBILITY.md",
    *(f"src/ddos_detection_v2/data/{name}.py" for name in (
        "binary_dl", "binary_evaluation", "binary_ml", "binary_sequences", "phase66_acquisition", "storage")),
}
MEMBERS = {p for p in FILES if not p.startswith("tests/") and "RUNBOOK" not in p} | EXTRA


def build(destination, producer_python):
    commit = git("rev-parse", "HEAD").decode().strip()
    destination.mkdir(exist_ok=False)
    archive = destination / f"{RELEASE}.zip"
    with tempfile.TemporaryDirectory(prefix="binary-compat-release-") as directory:
        base = Path(directory).resolve()
        staged = base / "staged" / RELEASE
        payload = {name: git("show", f"{commit}:{name}") for name in MEMBERS}
        for name, raw in payload.items():
            file = staged / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(raw)
        manifest = create_release_manifest(staged, MEMBERS, source_commit_sha=commit,
                                           release_id=RELEASE, approved_release_id=RELEASE)
        payload[MANIFEST_NAME] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
        payload[CHECKSUM_INDEX_NAME] = create_release_checksum_file(manifest)
        with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as bundle:
            for name, raw in sorted(payload.items()):
                item = zipfile.ZipInfo(f"{RELEASE}/{name}", date_time=(2026, 12, 23, 0, 0, 0))
                item.compress_type = zipfile.ZIP_DEFLATED
                bundle.writestr(item, raw, compresslevel=6)
        with zipfile.ZipFile(archive) as bundle:
            if (bundle.testzip() is not None or len(bundle.namelist()) != len(payload)
                    or set(bundle.namelist()) != {f"{RELEASE}/{name}" for name in payload}):
                raise ValueError("package inventory mismatch")
            bundle.extractall(base / "verify")
        root = base / "verify" / RELEASE

        def check_extraction():
            if {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()} != set(payload):
                raise ValueError("unexpected extracted file inventory")
            if any((root / p).read_bytes() != raw for p, raw in payload.items()):
                raise ValueError("extracted bytes differ from committed source")

        check_extraction()
        python_sources = sorted(name for name in MEMBERS if name.endswith(".py"))
        for name in python_sources:
            compile(payload[name], name, "exec")
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
               "PYTHONPATH": os.pathsep.join(str(root / p) for p in ("src", "scripts"))}
        bridge = base / "bridge"
        results = base / "cpu"
        subprocess.run([str(producer_python), "-B", "scripts/verify_binary_target_compat.py", "--produce", str(bridge)],
                       cwd=root, env=env, check=True)
        subprocess.run([sys.executable, "-B", "scripts/verify_binary_target_compat.py", "--cpu", str(bridge),
                        "--output", str(results), "--local-cpu-build"], cwd=root, env=env, check=True)
        tests = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests/binary", "-q"],
                               cwd=root, env=env, check=True, text=True, capture_output=True)
        print(tests.stderr)
        if "Ran 11 tests" not in tests.stderr or "skipped" in tests.stderr:
            raise ValueError("package verification requires all 11 tests without skips")
        subprocess.run([sys.executable, "-B", "scripts/run_binary_synthetic.py", "--assert-real-disabled"],
                       cwd=root, env=env, check=True)
        check_extraction()
        evidence = json.loads((results / "verification.json").read_bytes())
        evidence["producer_versions"] = json.loads((bridge / "bridge.json").read_bytes())["producer"]
    identity = {"release_id": RELEASE, "source_commit_sha": commit,
                "archive_sha256": sha256(archive.read_bytes()), "manifest_sha256": sha256(payload[MANIFEST_NAME]),
                "file_index_sha256": sha256(payload[CHECKSUM_INDEX_NAME]), "member_count": len(payload),
                "gpu_test_source_sha256": sha256(payload["scripts/verify_binary_gpu_synthetic.py"]),
                "local_extracted_tests": 11, "local_compiled_modules": len(python_sources),
                "target_cpu_verified": False, "target_gpu_verified": False,
                "real_execution_enabled": False, "local_generated_cross_environment_evidence": evidence}
    for name in (MANIFEST_NAME, CHECKSUM_INDEX_NAME):
        (destination / name).write_bytes(payload[name])
    (destination / f"{archive.name}.sha256").write_text(
        f"{identity['archive_sha256']}  {archive.name}\n", encoding="ascii", newline="\n")
    (destination / "release_receipt.json").write_text(
        json.dumps(identity, indent=2) + "\n", encoding="utf-8", newline="\n")
    return identity


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--producer-python", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.output_dir.resolve(), args.producer_python.resolve()), indent=2))
