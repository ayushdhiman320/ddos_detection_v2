#!/usr/bin/env python3
"""One CPU-only target verification session for the immutable D075 release."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ddos_detection_v2.data.release_identity import verify_project_import_origins, verify_release_archive
from ddos_detection_v2.data.phase66_representation import sha256
from verify_binary_target_compat import TARGET, versions, require

RELEASE = "d075_cpu_integration_v1"
TEST_COUNT = 13
REQUIRED = {"scripts/verify_d075_target_integration.py", "tests/d075/test_integration.py",
            "tests/d075/test_release_preparation.py", "hpc/jobs/d075_cpu_integration_v1.pbs"}


def verify(args):
    require(not args.output.exists() and not args.output.resolve().is_relative_to(ROOT), True,
            "new generated verification output outside the release tree")
    release = {"release_id": RELEASE, "reviewed_commit_sha": args.commit, "release_archive_sha256": args.archive_sha,
               "release_manifest_sha256": args.manifest_sha, "release_file_index_sha256": args.index_sha}

    def verify_bytes():
        verify_project_import_origins(ROOT / "src")
        verify_release_archive(code_root=ROOT, archive_path=args.archive, authorization=release,
                               expected_release_id=RELEASE, expected_commit_sha=args.commit, approved_release_id=RELEASE,
                               required_paths=REQUIRED, approved_input_paths={}, strict_inventory=True)

    verify_bytes()
    expected = {**TARGET, **({"torch": "2.5.1+cpu"} if args.local_cpu_build else {})}
    actual = versions(TARGET)
    require(actual, expected, "exact consumer dependency stack")
    # Set device visibility before Torch is imported by any generated tests.
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    import torch

    require(torch.version.cuda, None if args.local_cpu_build else "12.1", "Torch build")
    require(torch.cuda.is_available(), False, "CPU-only verification allocation")
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONPATH": os.pathsep.join(str(ROOT / key) for key in ("src", "scripts")),
           **dict.fromkeys(("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"), "1")}
    source_paths = sorted(ROOT.rglob("*.py"))
    for path in source_paths:
        compile(path.read_bytes(), path.relative_to(ROOT).as_posix(), "exec")
    args.output.mkdir(exist_ok=False)
    result = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests/d075", "-v"],
                            cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (args.output / "tests.log").write_bytes(result.stdout)
    result.check_returncode()
    log = result.stdout.decode()
    require(len(set(re.findall(r"^(test_\w+) .* \.\.\. ok\s*$", log, re.M))), TEST_COUNT, "target distinct test successes")
    require(bool(re.search(fr"^Ran {TEST_COUNT} tests in ", log, re.M)) and log.strip().endswith("OK")
            and "skipped" not in log.lower(), True, "target tests and skip status")
    for mode in ("--real-ml", "--real-sequences", "--real-protocol-b"):
        refused = subprocess.run([sys.executable, "-B", "scripts/run_d075_integration.py", mode],
                                 cwd=ROOT, env=env, capture_output=True, text=True)
        require(refused.returncode == 2 and any(word in refused.stderr for word in ("closed", "inactive")), True, mode)
    verify_bytes()
    receipt = {"release": release, "scope": "generated_cpu_integration_only", "versions": actual,
               "local_cpu_build": args.local_cpu_build, "tests_passed": TEST_COUNT, "compiled_modules": len(source_paths),
               "test_log_sha256": sha256(result.stdout), "release_unchanged_before_after": True,
               "ml_model_fold_units": [f"{model}/fold_{fold}" for fold in (1, 2, 3) for model in ("ML1", "ML2", "ML3")],
               "generated_fit_rows_per_fold": 100, "generated_validation_rows_per_unit": 120,
               "dl_cpu_models": ["DL1", "DL2"], "reference_causal_windows": 26, "gpu_verified": False,
               "real_ml_enabled": False, "real_sequences_enabled": False, "protocol_b_enabled": False}
    with (args.output / "verification.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(receipt, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print("D075_CPU_INTEGRATION=PASS")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("archive", "output"):
        parser.add_argument(f"--{flag}", type=Path, required=True)
    for flag in ("commit", "archive-sha", "manifest-sha", "index-sha"):
        parser.add_argument(f"--{flag}", required=True)
    parser.add_argument("--local-cpu-build", action="store_true")
    verify(parser.parse_args())
