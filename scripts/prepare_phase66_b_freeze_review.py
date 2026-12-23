#!/usr/bin/env python3
"""Verify the named synthetic target download and write review-only plans."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ddos_detection_v2.data.binary_ml import MODELS as ESTIMATORS, SEED, _sample_quotas
from ddos_detection_v2.data.containment import CONTAINMENT_POLICY_SHA256, fingerprint_intervals
from ddos_detection_v2.data.phase66_acquisition import CHUNK_SIZE, FOLD_HASHES, MIN_HEADROOM, RESOURCES, SOURCE_ALLOWLIST, load_frozen_scope
from ddos_detection_v2.data.phase66_b_activation import PRODUCER, RELEASE, SOURCE_ROWS, check_pbs_status
from ddos_detection_v2.data.phase66_b_candidate import PROFILES
from ddos_detection_v2.data.phase66_representation import (
    CONFIG_PATH, CONFIG_SHA256, DECISION_PATH, DECISION_SHA256, SCHEMA_SHA256, _json_bytes, load_contract, sha256,
)
from run_phase66_b_candidate import versions

RUN = "phase66_b_production_activation_target_001"
ZIP_SHA = "9c21f38e3a937d763a073fc4e355e187a471d52f5f87da1c144efd12f1278b85"
REPORTS = ROOT / "reports/dataset/phase6"
SUITES = {"phase66": 22, "phase66_candidate": 6, "phase66_b_activation": 5}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_target(directory):
    names = {f"{suite}.log" for suite in SUITES} | {"release_before.log", "release_after.log", "real_refusal.log",
                                                          "pbs_resources.log", "filesystem.log", "quota.log"}
    archive = directory / f"{RUN}.tar.gz"
    sidecar = directory / f"{archive.name}.sha256"
    extract = directory / f"{RUN}_verified"
    actual = sha256(archive.read_bytes())
    require(sidecar.read_text(encoding="ascii").split() == [actual, archive.name], "target download checksum differs")
    with tarfile.open(archive, "r:gz") as bundle:
        entries = bundle.getmembers()
        require(len(entries) == len(names) and {e.name for e in entries} == names
                and all(e.isfile() and e.size < 65536 for e in entries), "unexpected evidence archive inventory")
        logs = {e.name: bundle.extractfile(e).read() for e in entries}
    extracted = list(extract.iterdir())
    require(not extract.is_symlink() and {p.name for p in extracted} == names
            and all(p.is_file() and not p.is_symlink() and p.read_bytes() == logs[p.name] for p in extracted),
            "extracted evidence differs from archived bytes")
    return actual, logs


def verify_logs(logs):
    times = {}
    for suite, count in SUITES.items():
        log = logs[f"{suite}.log"].decode()
        result = re.fullmatch(fr"Ran {count} tests in (\d+\.\d+)s", log.strip().splitlines()[-3])
        success = re.findall(r"^(test_\w+) .* \.\.\. ok$", log, re.M)
        require(result and len(set(success)) == len(success) == count and log.strip().endswith("\nOK")
                and not re.search(r"\b(?:skipped|FAIL(?:ED)?|ERROR)\b", log), f"target test evidence differs in {suite}")
        times[suite] = float(result[1])
    require(b"test_all_folds_production_path_and_independent_fit_parity" in logs["phase66_b_activation.log"]
            and b"test_all_folds_approximate_median_parity" in logs["phase66_candidate.log"], "missing parity test evidence")
    require(all(logs[f"release_{step}.log"].strip() == b"B_ACTIVATION_RELEASE=PASS" for step in ("before", "after")),
            "before or after release identity verification failed")
    require(b"error: explicit operational freeze and exact run authorization context are required" in logs["real_refusal.log"],
            "missing refusal for absent authorization context")
    pbs = logs["pbs_resources.log"].decode()
    require(re.search(r"^Job Id: 53740(?:\.\S+)?$", pbs, re.M) and re.search(r"^\s+job_state = R$", pbs, re.M)
            and re.search(r"^\s+resources_used\.ncpus = 1$", pbs, re.M), "unexpected PBS identity or resource snapshot")
    # Test the captured allocation through the real resource parser. Only the synthetic walltime differs.
    require(pbs.count("Resource_List.walltime = 00:30:00") == 1, "synthetic request walltime differs")
    check_pbs_status(pbs.replace("Resource_List.walltime = 00:30:00", "Resource_List.walltime = 08:00:00"))
    quota = logs["quota.log"].decode().splitlines()
    require(quota[-2].casefold().split() == "filesystem used quota limit grace files quota limit grace".split(), "quota display header differs")
    mount, used, soft, hard, grace, files, file_soft, file_hard, file_grace = quota[-1].split()
    require((grace, file_soft, file_hard, file_grace) == ("-", "0", "0", "-") and files.isdecimal()
            and all(re.fullmatch(r"\d+(?:\.\d+)?G", value) for value in (used, soft, hard)), "quota snapshot cannot be interpreted")
    used_g, soft_g, hard_g = (float(v[:-1]) for v in (used, soft, hard))
    fs = logs["filesystem.log"].decode().splitlines()
    require(fs[0].split() == ["Filesystem", "Size", "Used", "Avail", "Use%", "Mounted", "on"]
            and fs[1].split()[-1] == mount and len(fs) == 2, "filesystem display and quota mount differ")
    return {"test_seconds": times,
            "pbs": {"queue": "workq", "ncpus": 1, "memory_gib": 8, "gpu_requested": 0, "synthetic_walltime": "00:30:00",
                    "snapshot_state": "running", "completion_exit_captured": bool(re.search(r"^\s*Exit_status =", pbs, re.M))},
            "storage": {"human_readable_filesystem_available": fs[1].split()[-3], "user_used_g": used_g,
                        "soft_quota_g": soft_g, "hard_quota_g": hard_g,
                        "approximate_effective_headroom_g": round(min(soft_g, hard_g) - used_g, 2), "grace": "clear",
                        "user_files": int(files), "file_quota": "unlimited", "live_kib_probe_verified": False}}


def locally_verify_release(release):
    require(versions() == PRODUCER, "run independent verification in the exact producer environment")
    package = ROOT / "hpc/transfers" / RELEASE
    archive = package / f"{RELEASE}.zip"
    require(sha256(archive.read_bytes()) == release["archive_sha256"] == ZIP_SHA, "reviewed ZIP SHA256 differs")
    for name, key in (("phase6_release_manifest.json", "manifest_sha256"), ("phase6_release.sha256", "file_index_sha256")):
        require(sha256((package / name).read_bytes()) == release[key], f"reviewed {name} differs")
    sidecar = (package / f"{archive.name}.sha256").read_text(encoding="ascii").split()
    require(sidecar == [ZIP_SHA, archive.name], "reviewed release sidecar differs")
    with tempfile.TemporaryDirectory(prefix="b-freeze-review-") as temp:
        with zipfile.ZipFile(archive) as z:
            require(z.testzip() is None and len(z.namelist()) == release["members"], "activation ZIP inventory or integrity differs")
            z.extractall(temp)
        root = Path(temp) / RELEASE
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
               "PYTHONPATH": os.pathsep.join(str(root / p) for p in ("src", "scripts"))}
        cli = [sys.executable, "-B", "scripts/run_phase66_b_activation.py"]
        opts = ["--archive", str(archive), "--commit", release["source_commit_sha"], "--archive-sha", ZIP_SHA,
                "--manifest-sha", release["manifest_sha256"], "--index-sha", release["file_index_sha256"]]
        subprocess.run([*cli, "--verify-release", *opts], cwd=root, env=env, check=True)
        blocked = subprocess.run([*cli, "--acquire", *opts], cwd=root, env=env, capture_output=True, text=True)
        require(blocked.returncode == 2 and "explicit operational freeze and exact run authorization context are required" in blocked.stderr,
                "local packaged CLI failed to reject missing approvals")
        for suite, count in SUITES.items():
            tested = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", f"tests/{suite}", "-q"],
                                    cwd=root, env=env, text=True, capture_output=True, check=True)
            require(f"Ran {count} tests" in tested.stderr and tested.stderr.strip().endswith("OK") and "skipped" not in tested.stderr,
                    f"unexpected local test result for {suite}")
            print(tested.stderr, flush=True)
        subprocess.run([*cli, "--verify-release", *opts], cwd=root, env=env, check=True)


def write(directory, name, content):
    raw = _json_bytes(content)
    with (directory / name).open("xb") as stream:
        stream.write(raw)
    value = sha256(raw)
    with (directory / f"{name}.sha256").open("x", encoding="ascii", newline="\n") as stream:
        stream.write(f"{value}  {name}\n")
    return value


def prepare(output):
    require(not output.exists(), "choose a new review directory")
    activation = json.loads((REPORTS / "PHASE6_6_B_PRODUCTION_ACTIVATION_RECEIPT_v1.json").read_bytes())
    download, raw_logs = read_target(ROOT / "hpc/results/phase6")
    evidence = verify_logs(raw_logs)
    locally_verify_release(activation)
    release = {key: activation[key] for key in ("release_id", "source_commit_sha", "archive_sha256", "manifest_sha256", "file_index_sha256")}
    output.mkdir(exist_ok=False)
    accepted_sha = write(output, "target_acceptance.json", {
        "scope": "generated_only_target_acceptance", "target_synthetic_accepted": True, "real_execution_approved": False,
        "release": release, "download_sha256": download, "verified_members": {k: sha256(v) for k, v in raw_logs.items()},
        "target_release_pass_markers": ["before", "after"], "local_exact_release_verified_before_and_after": True,
        "target_tests_passed": SUITES, "local_packaged_tests_passed": SUITES,
        "parity_cases_asserted_by_target_test": 9, "independent_local_parity_cases": 9,
        "absence_of_approval_refused": True, **evidence,
    })
    contract = load_contract(ROOT)
    scopes, quotas = [], {}
    for fold in (1, 2, 3):
        plan, reference = load_frozen_scope(ROOT, fold)
        scope = {"fold": fold, "fold_id": plan.fold_id, "manifest_id": plan.manifest_id,
                 "manifest_sha256_lf": FOLD_HASHES[fold][0], "support_reference_sha256_lf": FOLD_HASHES[fold][1],
                 "split_intervals_sha256": fingerprint_intervals(plan), "support": reference["partitions"]}
        scopes.append(scope)
        fit = reference["partitions"]["inner_fit"]
        counts = {"BENIGN": fit["eligible_binary_class_rows"]["BENIGN"], **fit["eligible_raw_attack_label_rows"]}
        quotas[str(fold)] = _sample_quotas(counts, 50_000, benign_min=10_000, attack_min=500)
    freeze_sha = write(output, "operational_freeze_spec_v1.json", {
        "schema": "phase66-b-operational-freeze-review-v1", "status": "owner_review_pending", "grant_created": False,
        "release": release, "target_acceptance_sha256": accepted_sha, "decision": {"id": "D068", "path": DECISION_PATH, "sha256_lf": DECISION_SHA256},
        "configuration": {"path": CONFIG_PATH, "sha256_lf": CONFIG_SHA256,
                          "baseline_path": contract.proposal["baseline_config_path"], "baseline_sha256_lf": contract.proposal["baseline_config_sha256_lf"]},
        "cleaning_implementation_sha256": sha256((ROOT / "src/ddos_detection_v2/data/cleaning.py").read_bytes().replace(b"\r\n", b"\n")),
        "representation_a_ordered": contract.input_order, "representation_b_ordered": contract.output_order,
        "representation_b_schema_sha256": SCHEMA_SHA256, "source_exclusions_ordered": contract.proposal["source_exclusions"],
        "containment_sha256": CONTAINMENT_POLICY_SHA256, "folds": scopes, "source_allowlist": SOURCE_ALLOWLIST,
        "method": {key: contract.proposal[key] for key in ("replacement", "scale", "imputation", "scaling_profiles")},
        "profiles": PROFILES, "full_passes_per_fold": 2, "feature_partition": "inner_fit", "producer": PRODUCER,
        "resources": RESOURCES, "chunk_size": CHUNK_SIZE, "minimum_headroom_bytes": MIN_HEADROOM,
        "evaluation": {"decision": "D040", "attack_threshold": .5, "stress_fold": 1, "primary_folds": [2, 3],
                       "primary_metric": "binary_macro_f1", "aggregation": "unweighted arithmetic mean of Fold 2 and Fold 3"},
        "experiment_budget": {"core": 14, "optional": 2}, "december_locked": True,
        "separate_gates": ["per_fold_run_approval", "real_ml_training", "phase9_sequences", "gpu_binding", "protocol_b", "deployment"],
    })
    for scope in scopes:
        fold = scope["fold"]
        run = f"phase66_b_fold{fold}_acquisition_001"
        write(output, f"fold_{fold}_run_proposal_v1.json", {
            "schema": "phase66-b-per-fold-review-proposal-v1", "status": "proposal_only", "grant_created": False,
            "proposed_run_id": run, "release": release, "freeze_review_spec_sha256": freeze_sha, "scope": scope,
            "source_allowlist": SOURCE_ALLOWLIST, "expected_rows_per_pass": SOURCE_ROWS, "full_passes": 2,
            "resources": RESOURCES, "chunk_size": CHUNK_SIZE, "producer": PRODUCER, "model_profiles": PROFILES,
            "output_relative_to_project": f"artifacts/phase66_b/{run}",
            "artifact_members": [f"bundle/{model}/preprocessing_b.json" for model in PROFILES],
            "pending_private_bindings": ["canonical dataset and project roots", "Lustre mount", "approved stat inventory SHA256",
                                         "private freeze record and SHA256", "run-specific private approval and SHA256"],
        })
    profiles = json.loads((ROOT / "configs/experiments/d071_binary_execution_proposal_v1.json").read_bytes())["profiles"]
    write(output, "ml_pilot_proposal_v1.json", {
        "status": "proposal_only", "training_approved": False, "producer_artifacts_required": True,
        "learner_runtime": "ddos_env", "seed": SEED, "fit_cap": 50_000, "protected_benign_cap": 10_000,
        "protected_per_raw_attack_cap": 500, "fit_quotas_by_fold": quotas,
        "selection": "fit-only stratified bottom-k, count-proportional largest remainder, lexical label tie-break",
        "weighting": "none beyond fit sampling", "validation": "all eligible at natural prevalence",
        "attack_threshold": .5, "stress_fold": 1, "primary_folds": [2, 3], "maximum_concurrent_cpu_units_proposed": 2,
        "models": {code: {"model": name, "parameters": params, "resources": profiles[code]}
                   for code, (name, _, params) in ESTIMATORS.items()},
        "explicit_parameter_resolution": {"ML1": {"penalty": "l2", "class_weight": None},
                                          "ML2": {"class_weight": None}, "ML3": {"objective": "binary:logistic", "scale_pos_weight": 1}},
    })
    print(f"OPERATIONAL_FREEZE_REVIEW_ONLY sha256={freeze_sha}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    prepare(parser.parse_args().output)
