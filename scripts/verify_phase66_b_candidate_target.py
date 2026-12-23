#!/usr/bin/env python3
"""Independently verify the named target evidence and reproduce its generated bridge."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import tarfile

from run_phase66_b_candidate import PRODUCER, CONSUMER, MODELS, ROOT, consume, versions

RUN = "phase66_b_acquisition_candidate_target_001"
PRODUCER_SHA = "230ed931d43d9407533157486eebc9129a6c299afd086cf8b4cf2cc1591f5318"
REPORTS = ROOT / "reports/dataset/phase6"
IDENTITIES = ("release_id", "source_commit_sha", "archive_sha256", "manifest_sha256", "file_index_sha256")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(directory):
    archive = directory / f"{RUN}.tar.gz"
    extracted = directory / f"{RUN}_verified"
    expected, name = archive.with_suffix(".gz.sha256").read_text(encoding="ascii").split()
    archive_sha = sha(archive.read_bytes())
    require((expected, name) == (archive_sha, archive.name), "download sidecar differs")
    tests = {"phase66_tests.log": 22, "candidate_tests.log": 6}
    logs = {**tests, "release_before.log": "B_CANDIDATE_RELEASE=PASS", "release_after.log": "B_CANDIDATE_RELEASE=PASS",
            "closed_gates.log": "B_PRODUCTION_CLI=CLOSED B_SOURCE_ADAPTER=CLOSED B_PRODUCTION_LOADER=CLOSED",
            "consumer.log": "B_CANDIDATE_CONSUMER=PASS", "real_refusal.log": "disabled before input or output access",
            "producer.log": f"B_CANDIDATE_PRODUCER=PASS receipt_sha256={PRODUCER_SHA}"}
    files = set(logs) | {"cross_environment.json", "generated/verification.json"}
    for fold in (1, 2, 3):
        prefix = f"generated/fold_{fold}"
        files.update({f"{prefix}/bundle.json", f"{prefix}/COMPLETE"})
        files.update(f"{prefix}/{code}/preprocessing_b.json{suffix}" for code in MODELS for suffix in ("", ".sha256"))
    dirs = {parent.as_posix() for name in files for parent in PurePosixPath(name).parents if parent.parts}
    with tarfile.open(archive, "r:gz") as package:
        members = package.getmembers()
        require(len(members) == len(dirs | files) and {m.name for m in members} == dirs | files
                and all(m.isdir() if m.name in dirs else m.isfile() and m.size < 2**20 for m in members),
                "target archive inventory differs")
        file_data = {m.name: package.extractfile(m).read() for m in members if m.isfile()}
    actual = list(extracted.rglob("*"))
    require(not extracted.is_symlink() and not any(p.is_symlink() for p in actual)
            and {p.relative_to(extracted).as_posix() for p in actual if p.is_dir()} == dirs
            and {p.relative_to(extracted).as_posix() for p in actual if p.is_file()} == files
            and all((extracted / key).read_bytes() == raw for key, raw in file_data.items()), "extraction differs from target archive")
    local = json.loads((REPORTS / "PHASE6_6_B_ACQUISITION_CANDIDATE_RECEIPT_v1.json").read_bytes())
    release = {key: local[key] for key in IDENTITIES}
    transfer = ROOT / "hpc/transfers" / release["release_id"]
    for name, key in ((f"{release['release_id']}.zip", "archive_sha256"), ("phase6_release_manifest.json", "manifest_sha256"),
                      ("phase6_release.sha256", "file_index_sha256")):
        require(sha((transfer / name).read_bytes()) == release[key], f"reviewed release {name} differs")
    require(sha(file_data["generated/verification.json"]) == PRODUCER_SHA, "producer receipt differs")
    producer = json.loads(file_data["generated/verification.json"])
    require(producer["release"] == release and producer["producer_versions"] == PRODUCER, "producer identity differs")
    for fold, detail in producer["folds"].items():
        require(detail["fit_rows"] == 180 and detail["shared_source_passes"] == 2
                and detail["independent_reference_passes"] == 6 and detail["exact_model_parity"] == list(MODELS)
                and detail["artifact_sha256"].keys() == MODELS.keys(), "producer parity or support differs")
        for code, digest in detail["artifact_sha256"].items():
            require(sha(file_data[f"generated/fold_{fold}/{code}/preprocessing_b.json"]) == digest, "artifact receipt hash differs")
    consumer = json.loads(file_data["cross_environment.json"])
    require(versions() == CONSUMER and consumer == consume(extracted / "generated", PRODUCER_SHA, release),
            "independent consumer result differs from target")
    require(sum(item["vectors_compared"] for item in consumer["comparisons"].values()) == 72
            and all(item["max_absolute_error"] == 0 for item in consumer["comparisons"].values()), "non-exact vector result")
    timing = {}
    for name, expected_log in logs.items():
        log = file_data[name].decode()
        if name in tests:
            elapsed = re.search(fr"^Ran {tests[name]} tests in (\d+\.\d+)s$", log, re.M)
            require(elapsed and log.strip().endswith("OK") and "skipped" not in log.casefold()
                    and len(re.findall(r"^test_", log, re.M)) == tests[name], f"test failure in {name}")
            timing[name] = float(elapsed[1])
        else:
            require(expected_log in log, f"missing target verification evidence in {name}")
    for fold in (1, 2, 3):
        require(f"B_CANDIDATE_FOLD_{fold}=PASS" in file_data["producer.log"].decode(), "missing target fold marker")
    folds = {fold: {key: value for key, value in detail.items() if key != "expected_vectors"}
             for fold, detail in producer["folds"].items()}
    return {"scope": "target_generated_compatibility_only", "target_accepted": True, "real_execution_authorized": False,
            "release": release, "download_sha256": archive_sha, "producer_receipt_sha256": PRODUCER_SHA,
            "consumer_receipt_sha256": sha(file_data["cross_environment.json"]), "verified_files": len(files),
            "tests_passed": tests, "test_seconds": timing, "folds": folds, "independent_cross_environment": consumer}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = verify(ROOT / "hpc/results/phase6")
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print("B_ACQUISITION_TARGET_EVIDENCE=PASS")
