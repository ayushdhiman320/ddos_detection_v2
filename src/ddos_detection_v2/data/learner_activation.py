"""Bounded, independently authorized Protocol A binary pilot candidate."""
from collections import Counter
from importlib.metadata import version
import os
from pathlib import Path
import platform
import re
import subprocess
import time

import numpy as np

from .binary_batch import _write, bounded_fit_sample, label_support, matrices
from .binary_evaluation import BinaryMetrics, THRESHOLD
from .binary_ml import _estimator, attack_scores
from .learner_approval import check_production_learner_inputs, learner_binding, verify_learner_grant, verify_production_acceptance
from .phase64_runtime import peak_memory
from .phase66_acquisition import CHUNK_SIZE, _BoundRows, check_storage, load_frozen_scope
from .phase66_b_activation import canonical, read_private, require, source_metadata
from .phase66_representation import _strict_json, load_contract, sha256
from .release_identity import verify_project_import_origins, verify_release_archive

RELEASE = "d075_learner_activation_candidate_v1"
SCOPE = "protocol_a_real_bounded_binary_pilot"
TARGET = {"python": "3.10.20", "numpy": "2.2.6", "pandas": "2.3.3",
          "scikit-learn": "1.7.2", "xgboost": "3.2.0", "joblib": "1.5.3"}
REQUIRED = {"scripts/run_d075_learner_activation.py", "hpc/jobs/d075_learner_activation.pbs",
            "src/ddos_detection_v2/data/learner_activation.py"}


def versions():
    return {"python": platform.python_version(), **{key: version(key) for key in TARGET if key != "python"}}


def verify_release(root, archive, identity):
    require(identity["release_id"] == RELEASE and archive.name == RELEASE + ".zip"
            and archive.resolve() == archive and not archive.is_relative_to(root), "wrong learner release location")
    verify_project_import_origins(root / "src")
    verify_release_archive(code_root=root, archive_path=archive, required_paths=REQUIRED, approved_input_paths={},
                           strict_inventory=True, expected_release_id=RELEASE, approved_release_id=RELEASE,
                           expected_commit_sha=identity["commit"], authorization={
                               "release_id": RELEASE, "reviewed_commit_sha": identity["commit"],
                               "release_archive_sha256": identity["archive_sha256"],
                               "release_manifest_sha256": identity["manifest_sha256"],
                               "release_file_index_sha256": identity["file_index_sha256"]})


def check_pbs(text, resources):
    entries = re.findall(r"^[ \t]+(queue|Resource_List\.(?:select|walltime|ncpus|ngpus))[ \t]*=[ \t]*(\S+)[ \t]*$", text, re.M)
    values = dict(entries)
    allocation = values.get("Resource_List.select", "").split(":")
    fields = dict(item.split("=", 1) for item in allocation[1:] if "=" in item)
    gib = resources["ram_gib"]
    cpus = str(resources["cpus"])
    require(len(entries) == len(values) and allocation[0] == "1" and len(fields) == len(allocation) - 1
            and values.get("queue") == "workq" and fields.get("ncpus") == cpus
            and fields.get("mem", "").lower() in {f"{gib}gb", f"{gib * 1024}mb", f"{gib * 1024**2}kb", f"{gib * 1024**3}b"}
            and values.get("Resource_List.walltime") == resources["walltime"]
            and values.get("Resource_List.ncpus", cpus) == cpus
            and fields.get("ngpus", "0") == values.get("Resource_List.ngpus", "0") == "0", "PBS allocation differs")


def _allocation(binding):
    actual = versions()
    require(platform.system() == "Linux" and actual == TARGET and os.environ.get("CUDA_VISIBLE_DEVICES") == "",
            "expected the verified CPU learner environment")
    job = os.environ.get("PBS_JOBID", "")
    require(re.fullmatch(r"[0-9]+(?:\.[A-Za-z0-9._-]+)?", job), "a PBS allocation is required")
    resources = binding["model_preset"]["resources"]
    status = subprocess.check_output(["qstat", "-f", job], text=True, timeout=30)
    check_pbs(status, resources)
    hosts = Path(os.environ["PBS_NODEFILE"]).read_text().splitlines()
    require(len(hosts) == resources["cpus"] and len(set(hosts)) == 1, "expected exact single-node CPU slots")
    output = canonical(binding["output_dir"])
    mount = canonical(binding["execution"]["lustre_mount"])
    require(output.parent.is_dir() and output.parent.stat().st_dev == mount.stat().st_dev, "invalid quota filesystem")
    df = subprocess.check_output(["df", "-k", "--output=avail", str(output.parent)], text=True, timeout=30)
    principal = subprocess.check_output(["id", "-un"], text=True, timeout=30).strip()
    require(bool(principal), "missing quota principal")
    quota = subprocess.check_output(["lfs", "quota", "-u", principal, str(mount)], text=True, timeout=30)
    check_storage(output.parent, quota_probe=(df, quota, str(mount)))
    return job, actual


class _LearnerReplay(_BoundRows):
    def __init__(self, source, contract, plan, support, before_source, inventory):
        self.before_source = before_source
        before_source()
        super().__init__(source, contract, plan, support, CHUNK_SIZE)
        require(self.inventory == inventory, "header and source inventory differ from accepted acquisition")

    def read(self, partition):
        require(partition == ("inner_fit", "inner_validation")[min(self.passes, 1)] and self.passes < 2,
                "expected one fit replay followed by one full validation replay")
        self.before_source()
        for i, row in enumerate(self._read_partition(partition), 1):
            if i % 200_000 == 0:
                print(f"LEARNER_REPLAY={partition} routed_rows={i}", flush=True)
            yield row
        self.before_source()
        require(self.report["total_rows"] == 20_364_525, "November row support differs from the frozen envelope")


def _fit_and_score(replay, state, binding, output, *, expected_eligibility):
    model, seed = binding["model"], binding["seed"]
    selected, quotas, membership = bounded_fit_sample(
        replay.read("inner_fit"), label_support(replay.support, "inner_fit"), cap=binding["fit_cap"], seed=seed)
    require(quotas == binding["fit_quotas"] and replay.report == expected_eligibility, "fit quotas or eligibility differ")
    states = {model: state}

    def transform(rows):
        return matrices(rows, states, replay.contract, replay.plan)[model]

    features = transform(selected)
    targets = np.asarray([row.target for row in selected])
    parameters = {**binding["model_preset"]["parameters"], **binding["resolved_parameters"]}
    fitted = _estimator(model, seed, parameters).fit(features, targets)
    if model == "ML3":
        checkpoint = output / "model.json"
        fitted.save_model(checkpoint)
        loaded = _estimator(model, seed, parameters)
        loaded.load_model(checkpoint)
    else:
        import joblib

        checkpoint = output / "model.joblib"
        with checkpoint.open("xb") as stream:
            joblib.dump(fitted, stream)
        loaded = joblib.load(checkpoint)
    original_scores, restored_scores = attack_scores(fitted, features), attack_scores(loaded, features)
    # Parallel forest prediction may sum trees in different floating-point orders.
    tolerance = 8 * np.finfo(np.float64).eps if model == "ML2" else 0
    np.testing.assert_allclose(original_scores, restored_scores, rtol=0, atol=tolerance)
    np.testing.assert_array_equal(original_scores >= THRESHOLD, restored_scores >= THRESHOLD)
    reload_delta = float(np.max(np.abs(original_scores - restored_scores)))
    del fitted, features, targets, selected
    counts, buffer, metrics = Counter(), [], BinaryMetrics()

    def score():
        labels = [row.raw_label for row in buffer]
        metrics.update(attack_scores(loaded, transform(buffer)), [row.target for row in buffer], labels)
        counts.update(labels)
        buffer.clear()

    for row in replay.read("inner_validation"):
        if row.eligible and row.partition == "inner_validation":
            buffer.append(row)
            if len(buffer) == CHUNK_SIZE:
                score()
    if buffer:
        score()
    require(replay.passes == 2 and counts == label_support(replay.support, "inner_validation"),
            "incomplete natural-prevalence validation")
    return checkpoint, {"hyperparameters": parameters, "sample_support": quotas, "sample_membership_sha256": membership,
                        "validation_support": dict(counts), "validation_eligibility_sha256": replay.report["aggregate_sha256"],
                        "checkpoint_reload_max_abs_error": reload_delta, "checkpoint_reload_atol": tolerance,
                        "metrics": metrics.report()}


def run_authorized(root, archive, request, approval_loader, receipt_loader, *, execute):
    """Review the exact private records before accepting an artifact or any CSV path."""
    binding = learner_binding(root, **request)
    require("execution" in binding, "exact production execution bindings required")
    verify_release(root, archive, binding["learner_release"])
    approval, receipt = approval_loader(), receipt_loader()
    verify_learner_grant(*approval, binding)
    verify_production_acceptance(*receipt, binding)
    require(approval[1] != receipt[1], "independent receipt and execution grant required")
    source, output, artifact = (canonical(value) for value in (binding["source_root"], binding["output_dir"],
                                                               binding["execution"]["artifact_path"]))
    for path in (output, source):
        require(not path.is_relative_to(root) and not root.is_relative_to(path), "source/output overlaps release")
    require(not os.path.lexists(output), "learner output has already been claimed")
    plan, support = load_frozen_scope(root, request["fold"])
    contract = load_contract(root)
    artifact_bytes = read_private(artifact)
    state = check_production_learner_inputs(binding=binding, approval=approval, acquisition_acceptance=receipt,
                                           artifact_bytes=artifact_bytes, contract=contract, plan=plan)
    if not execute:
        return {"status": "approved_binding_only", "run_id": binding["run_id"], "scope": SCOPE}
    job, software = _allocation(binding)
    started = time.monotonic()
    output.mkdir(mode=0o700, exist_ok=False)

    def before_source():
        require(approval_loader() == approval and receipt_loader() == receipt and read_private(artifact) == artifact_bytes,
                "private authorization or artifact changed")
        require(source_metadata(source) == binding["execution"]["source_metadata_sha256"], "approved November stat inventory changed")

    replay = _LearnerReplay(source, contract, plan, support, before_source,
                            binding["preprocessing"]["source_inventory_sha256"])
    checkpoint, metrics = _fit_and_score(replay, state, binding, output, expected_eligibility=state[0].eligibility_report)
    before_source()
    verify_release(root, archive, binding["learner_release"])
    peak, method = peak_memory()
    result = {"scope": SCOPE, "status": "complete", "model_id": binding["model"], "fold_id": request["fold"],
              "run_id": binding["run_id"], "pbs_job_id": job, "representation_sha256": binding["schema_sha256"],
              "split_intervals_sha256": binding["split_intervals_sha256"], "preprocessing": binding["preprocessing"],
              "learner_release": binding["learner_release"], "seeds": {"fit": binding["seed"]}, "source_passes": 2,
              "learner_approval_sha256": approval[1], "acquisition_acceptance_sha256": receipt[1],
              "checkpoint": checkpoint.name, "model_artifact_sha256": sha256(checkpoint.read_bytes()),
              "software": software, "resource_usage": {"peak_memory_bytes": peak, "memory_method": method,
                                                       "elapsed_seconds": time.monotonic() - started}, **metrics}
    digest = _write(output / "result.json", result)
    with (output / ".complete.pending").open("x", encoding="ascii", newline="\n") as stream:
        stream.write(f"{digest}\n")
    (output / ".complete.pending").rename(output / "COMPLETE")
    return result


def verify_result(folder, *, model, fold, run_id, expected_release):
    """Check a returned immutable result as bytes. No checkpoint deserialization."""
    folder = Path(folder)
    name = "model.json" if model == "ML3" else "model.joblib"
    entries = list(folder.iterdir())
    require(not folder.is_symlink() and {p.name for p in entries} == {name, "result.json", "COMPLETE"}
            and all(p.is_file() and not p.is_symlink() for p in entries), "learner evidence incomplete or unexpected")
    raw = (folder / "result.json").read_bytes()
    result = _strict_json(raw)
    require((folder / "COMPLETE").read_bytes() == f"{sha256(raw)}\n".encode("ascii")
            and result["model_artifact_sha256"] == sha256((folder / name).read_bytes())
            and (result["scope"], result["status"], result["model_id"], result["fold_id"], result["run_id"], result["checkpoint"])
            == (SCOPE, "complete", model, fold, run_id, name)
            and result["learner_release"] == expected_release and result["source_passes"] == 2
            and result["metrics"]["evaluated_rows"] == sum(result["validation_support"].values()),
            "learner evidence digest, support or identity differs")
    return result
