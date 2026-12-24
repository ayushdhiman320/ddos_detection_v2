#!/usr/bin/env python3
"""Reconcile the named D075 target results with the immutable CPU release."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
RUN = "d075_cpu_integration_target_001"
RELEASE = "d075_cpu_integration_v1"
NAMES = {"verification.json", "tests.log"}


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def local_release(receipt):
    base = ROOT / "hpc/transfers" / RELEASE
    archive = base / f"{RELEASE}.zip"
    zip_sha = sha(archive.read_bytes())
    check(zip_sha == receipt["archive_sha256"]
          and (base / f"{archive.name}.sha256").read_text().split() == [zip_sha, archive.name], "local ZIP or sidecar differs")
    with zipfile.ZipFile(archive) as bundle:
        prefix = f"{RELEASE}/"
        manifest_raw = bundle.read(prefix + "phase6_release_manifest.json")
        index = bundle.read(prefix + "phase6_release.sha256")
        check(sha(manifest_raw) == receipt["manifest_sha256"] and sha(index) == receipt["file_index_sha256"]
              and (base / "phase6_release_manifest.json").read_bytes() == manifest_raw
              and (base / "phase6_release.sha256").read_bytes() == index, "reviewed manifest or index differs")
        manifest = json.loads(manifest_raw)
        check(manifest["release_id"] == RELEASE and manifest["source_commit_sha"] == receipt["source_commit_sha"],
              "embedded release ID or source commit differs")
        files = {item["path"]: item["sha256"] for item in manifest["files"]}
        check(bundle.testzip() is None and len(bundle.namelist()) == receipt["members"] == len(files) + 2
              and set(bundle.namelist()) == {prefix + k for k in files.keys() | {"phase6_release_manifest.json", "phase6_release.sha256"}}
              and index == "".join(f"{digest}  {name}\n" for name, digest in sorted(files.items())).encode(),
              "reviewed ZIP inventory differs")
        check(all(sha(bundle.read(prefix + name)) == digest for name, digest in files.items()), "reviewed ZIP member differs")
        tests = set()
        for name in sorted(k for k in files if k.startswith("tests/d075/test_") and k.endswith(".py")):
            module = Path(name).stem
            for item in ast.parse(bundle.read(prefix + name)).body:
                if isinstance(item, ast.ClassDef):
                    tests.update((method.name, f"{module}.{item.name}") for method in item.body
                                 if isinstance(method, ast.FunctionDef) and method.name.startswith("test_"))
    return tests, sum(name.endswith(".py") for name in files)


def verify(downloads):
    archive = downloads / f"{RUN}.tar.gz"
    archive_sha = sha(archive.read_bytes())
    check(archive.with_suffix(".gz.sha256").read_text().split() == [archive_sha, archive.name], "target archive checksum differs")
    directory = downloads / f"{RUN}_verified"
    with tarfile.open(archive, "r:gz") as bundle:
        members = bundle.getmembers()
        check(len(members) == len(NAMES) and {item.name for item in members} == NAMES
              and all(item.isfile() and item.size < 65536 for item in members), "target archive inventory differs")
        files = {item.name: bundle.extractfile(item).read() for item in members}
    paths = list(directory.iterdir())
    check(not directory.is_symlink() and {path.name for path in paths} == NAMES
          and all(not path.is_symlink() and path.is_file() and path.read_bytes() == files[path.name] for path in paths),
          "downloaded extraction differs from the archive")
    reviewed = json.loads((ROOT / "reports/dataset/phase6/D075_CPU_INTEGRATION_RELEASE_RECEIPT_v1.json").read_bytes())
    expected_tests, compiled = local_release(reviewed)
    actual = json.loads(files["verification.json"])
    baseline = reviewed["local_extracted_evidence"]
    expected = {**baseline, "versions": {**baseline["versions"], "torch": "2.5.1+cu121"},
                "local_cpu_build": False, "test_log_sha256": sha(files["tests.log"])}
    check(actual == expected and actual["compiled_modules"] == compiled, "target identity, stack, scope or evidence fields differ")
    log = files["tests.log"].decode().splitlines()
    successes = [tuple(match.groups()) for line in log
                 if (match := re.fullmatch(r"(test_\w+) \((\w+\.\w+)(?:\.\1)?\) \.\.\. ok", line))]
    timing = [match[1] for line in log if (match := re.fullmatch(r"Ran 13 tests in (\d+\.\d+)s", line))]
    check(len(successes) == len(expected_tests) == 13 and set(successes) == expected_tests
          and len(timing) == 1 and log[-1] == "OK"
          and not any(re.search(r"\b(?:skipped|FAILED|ERROR)\b", line) for line in log), "target regressions differ")
    return {"scope": "generated_cpu_target_acceptance_only", "target_cpu_accepted": True, "target_gpu_accepted": False,
            "real_execution_authorized": False, "download_sha256": archive_sha,
            "verified_members": {name: sha(raw) for name, raw in sorted(files.items())},
            "target_tests_elapsed_seconds": float(timing[0]), "target": actual,
            "basis": "archived target verifier receipt and named test logs plus independent exact local ZIP verification",
            "pbs_accounting_in_archive": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = verify(ROOT / "hpc/results/phase6")
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print("D075_TARGET_CPU_DOWNLOAD=VERIFIED")
