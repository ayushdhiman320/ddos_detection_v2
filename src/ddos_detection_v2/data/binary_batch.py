"""Bounded fit selection and full validation for the gated ML1–ML3 batch."""
from collections import Counter
from dataclasses import dataclass
from hashlib import blake2b
import heapq
from importlib.metadata import version
from pathlib import Path
import platform
import time

import numpy as np
import pandas as pd

from .binary_evaluation import BinaryMetrics, summarize_folds
from .binary_ml import MODELS, SEED, _sample_quotas, attack_scores, create_estimator, refuse_real_training, save_generated_checkpoint, validate_matrix
from .phase64_runtime import peak_memory, require_fixture_root
from .phase66_acquisition import _BoundRows
from .phase66_representation import SCHEMA_SHA256, _json_bytes, _load_artifact, _strict_json, _transform_generated, sha256

PILOT_CAP = 50_000
PILOT_BENIGN_PROTECTED = 10_000
PILOT_ATTACK_PROTECTED = 500
SCOPE = "generated_synthetic_software_verification"


def run_production_batch(*_args, **_kwargs):
    """An acquisition grant does not authorize downstream learner execution."""
    refuse_real_training()


def label_support(reference, partition):
    part = reference["partitions"][partition]
    labels = dict(part["eligible_raw_attack_label_rows"])
    benign = part["eligible_binary_class_rows"].get("BENIGN", 0)
    if benign:
        labels["BENIGN"] = benign
    if sum(labels.values()) != part["eligible_rows"]:
        raise ValueError("binary and raw label support disagree")
    return labels


@dataclass
class _Selection:
    priority: tuple
    key: tuple
    row: object

    def __lt__(self, other):
        return self.priority > other.priority


def bounded_fit_sample(rows, expected, *, cap=PILOT_CAP, benign_min=PILOT_BENIGN_PROTECTED,
                       attack_min=PILOT_ATTACK_PROTECTED, seed=SEED):
    """Match the existing stable-key policy while retaining at most the cap in memory."""
    quotas = _sample_quotas(expected, cap, benign_min=benign_min, attack_min=attack_min)
    heaps = {label: [] for label in quotas}
    observed = Counter()
    previous = None
    for row in rows:
        if not row.eligible or row.partition != "inner_fit":
            continue
        label = row.raw_label
        path, ordinal = row.metadata["source_relative_path"], row.metadata["source_row_number"]
        key = (path, ordinal)
        if (not isinstance(path, str) or not path or "|" in path or type(ordinal) is not int or ordinal < 2
                or (previous is not None and key <= previous) or label not in quotas
                or row.target != int(label != "BENIGN")):
            raise ValueError("invalid, duplicate or out-of-order eligible fit observation")
        previous = key
        observed[label] += 1
        stable = f"{path}:{ordinal}"
        priority = (blake2b(f"{seed}|{stable}".encode(), digest_size=8).digest(), stable)
        selected = heaps[label]
        if len(selected) < quotas[label]:
            heapq.heappush(selected, _Selection(priority, key, row))
        elif priority < selected[0].priority:
            heapq.heapreplace(selected, _Selection(priority, key, row))
    if observed != expected or {label: len(heap) for label, heap in heaps.items()} != quotas:
        raise ValueError("fit cohort or bounded quota differs from the reference")
    ordered = sorted((item for heap in heaps.values() for item in heap), key=lambda item: item.key)
    membership = sha256(_json_bytes([item.key for item in ordered]))
    return [item.row for item in ordered], quotas, membership


class GeneratedBatchReplay(_BoundRows):
    """Use the existing source/reconciliation adapter and isolate each pass's features."""

    def __init__(self, root, contract, plan, support, chunk_size):
        super().__init__(require_fixture_root(root), contract, plan, support, chunk_size)

    def read(self, partition):
        if partition not in {"inner_fit", "inner_validation"}:
            raise ValueError("only the two frozen internal populations are supported")
        require_fixture_root(self.root)
        yield from self._read_partition(partition)
        require_fixture_root(self.root)


def matrices(rows, states, contract, plan):
    return {code: validate_matrix(np.stack([_transform_generated(row, contract, plan, state, scale) for row in rows]),
                                  state.feature_order, contract.output_order)
            for code, (state, scale) in states.items()}


def publish_generated_batch(output, replay, artifacts, *, fold, seed=SEED, chunk_size=32, model=None):
    """Exercise a fold batch or an independently scheduled unit on a fresh registered fixture."""
    selected = tuple(MODELS) if model is None else (model,)
    if (type(replay) is not GeneratedBatchReplay or replay.passes or set(artifacts) != set(selected)
            or any(code not in MODELS for code in selected)
            or fold not in (1, 2, 3) or replay.plan.fold_id != f"coverage_priority_3fold-fold-{fold}"
            or not 1 <= chunk_size <= 20_000):
        raise ValueError("batch requires matched, unused generated inputs")
    started = time.monotonic()
    contract, plan = replay.contract, replay.plan
    states, digests = {}, {}
    for code in selected:
        model_name = MODELS[code][0]
        path = artifacts[code]
        doc, state, scale = _load_artifact(path, contract, plan, model_name, replay.inventory)
        if doc["fit_state"]["fit_raw_label_counts"] != label_support(replay.support, "inner_fit"):
            raise ValueError("artifact fit support differs from the independent reference")
        raw = path.read_bytes()
        if raw != _json_bytes(doc):
            raise ValueError("generated artifact bytes differ from the verified state")
        states[code] = (state, scale)
        digests[code] = sha256(raw)
    sample, quotas, membership = bounded_fit_sample(replay.read("inner_fit"), label_support(replay.support, "inner_fit"),
                                                      cap=100, benign_min=20, attack_min=8, seed=seed)
    if any(state.eligibility_report != replay.report for state, _ in states.values()):
        raise ValueError("artifact eligibility provenance differs from replay")
    output = Path(output)
    output.mkdir(exist_ok=False)
    candidates = matrices(sample, states, contract, plan)
    target = np.asarray([row.target for row in sample])
    parameters = {code: ({"max_iter": 80} if code == "ML1" else {"n_estimators": 8, "n_jobs": 1}) for code in selected}
    learners, paths, checkpoints = {}, {}, {}
    for code in selected:
        (output / code).mkdir()
        trained = create_estimator(code, seed, generated_fixture=True, overrides=parameters[code])
        trained.fit(candidates[code], target)
        model_path, loaded = save_generated_checkpoint(code, trained, output / code, seed=seed, parameters=parameters[code])
        np.testing.assert_array_equal(attack_scores(trained, candidates[code]), attack_scores(loaded, candidates[code]))
        learners[code] = loaded
        paths[code] = model_path
        checkpoints[code] = sha256(model_path.read_bytes())
    del candidates, sample

    metrics = {code: BinaryMetrics() for code in selected}
    observed = Counter()
    buffer = []

    def score():
        targets = [row.target for row in buffer]
        labels = [row.raw_label for row in buffer]
        for code, x in matrices(buffer, states, contract, plan).items():
            metrics[code].update(attack_scores(learners[code], x), targets, labels)
        observed.update(labels)
        buffer.clear()

    for row in replay.read("inner_validation"):
        if row.eligible and row.partition == "inner_validation":
            buffer.append(row)
            if len(buffer) == chunk_size:
                score()
    if buffer:
        score()
    if replay.passes != 2 or not observed or observed != label_support(replay.support, "inner_validation"):
        raise ValueError("batch validation may only complete with exact eligible raw-label coverage")
    peak, method = peak_memory()
    timing = {"elapsed_seconds": time.monotonic() - started, "peak_memory_bytes": peak, "memory_method": method}
    manifest = {}
    for code in selected:
        _, scaler, defaults = MODELS[code]
        result = {"scope": SCOPE, "status": "complete", "model_id": code, "fold_id": fold,
                  "representation_sha256": SCHEMA_SHA256, "split_manifest_id": plan.manifest_id,
                  "split_intervals_sha256": states[code][0].split_intervals_sha256,
                  "preprocessing_artifact_sha256": digests[code], "model_artifact_sha256": checkpoints[code],
                  "sample_membership_sha256": membership, "sample_support": quotas, "validation_support": dict(observed),
                  "validation_eligibility_sha256": replay.report["aggregate_sha256"], "seeds": {"fit": seed},
                  "scaler": scaler, "hyperparameters": {**defaults, **parameters[code]},
                  "software": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
                               **{name: version(name) for name in ("scikit-learn", "xgboost", "joblib")}},
                  "metrics": metrics[code].report(), "resource_usage": timing}
        path = output / code / "result.json"
        manifest[path.relative_to(output).as_posix()] = _write(path, result)
        manifest[paths[code].relative_to(output).as_posix()] = checkpoints[code]
    summary = {"scope": SCOPE, "fit_passes": 1, "validation_passes": 1, "fit_sample_rows": sum(quotas.values()),
               "validation_rows": sum(observed.values()), "fold_id": fold, "model_ids": list(selected), "files": manifest}
    complete = _write(output / "batch.json", summary)
    with (output / ".complete.pending").open("x", encoding="ascii", newline="\n") as stream:
        stream.write(f"{complete}\n")
    (output / ".complete.pending").rename(output / "COMPLETE")
    return summary


def _write(path, value):
    payload = _json_bytes(value)
    with path.open("xb") as stream:
        stream.write(payload)
    return sha256(payload)


def read_generated_batch(output, *, fold, model=None):
    """Accept only a complete, checksum-consistent generated batch."""
    output = Path(output)
    selected = tuple(MODELS) if model is None else (model,)
    if any(code not in MODELS for code in selected):
        raise ValueError("unknown generated model selection")
    expected = {f"{code}/result.json" for code in selected} | {
        f"{code}/generated_model.{('json' if code == 'ML3' else 'joblib')}" for code in selected}
    files = {p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()}
    if output.is_symlink() or any(p.is_symlink() for p in output.rglob("*")) or files != expected | {"batch.json", "COMPLETE"}:
        raise ValueError("incomplete generated batch inventory")
    raw = (output / "batch.json").read_bytes()
    if (output / "COMPLETE").read_bytes() != f"{sha256(raw)}\n".encode("ascii"):
        raise ValueError("generated batch completion digest differs")
    bundle = _strict_json(raw)
    if bundle["scope"] != SCOPE or bundle["fold_id"] != fold or bundle["model_ids"] != list(selected) or set(bundle["files"]) != expected:
        raise ValueError("wrong generated batch context")
    for name, value in bundle["files"].items():
        if sha256((output / name).read_bytes()) != value:
            raise ValueError("generated batch member digest differs")
    return bundle


def summarize_generated_batches(outputs):
    """Consolidate only verified fold outputs, following D040's per-model rules."""
    return summarize_generated_units((output, fold, None) for output, fold in outputs)


def summarize_generated_units(outputs, *, require_complete=False):
    """Combine independent units and/or shared batches without opening model checkpoints."""
    models = {key: [] for key in MODELS}
    seen = set()
    cohorts = {}
    for output, fold, model in outputs:
        output = Path(output)
        bundle = read_generated_batch(output, fold=fold, model=model)
        for code in bundle["model_ids"]:
            if (code, fold) in seen:
                raise ValueError("duplicate learner model/fold unit")
            seen.add((code, fold))
            row = _strict_json((output / code / "result.json").read_bytes())
            if (row["model_id"], row["fold_id"], row["scope"], row["representation_sha256"]) != (code, fold, SCOPE, SCHEMA_SHA256):
                raise ValueError("generated metric record identity differs from its model/fold boundary")
            if (row["metrics"]["evaluated_rows"] != bundle["validation_rows"]
                    or sum(row["validation_support"].values()) != bundle["validation_rows"]):
                raise ValueError("learner metrics do not reconcile with validation support")
            cohort = tuple(row[key] for key in ("split_intervals_sha256", "sample_membership_sha256",
                                               "validation_eligibility_sha256", "validation_support"))
            if cohorts.setdefault(fold, cohort) != cohort:
                raise ValueError("learner peers do not have the same fit cohort and validation support")
            models[code].append(row)
    if require_complete and seen != {(code, fold) for code in MODELS for fold in (1, 2, 3)}:
        raise ValueError("the consolidated learner portfolio requires all nine units")
    return {code: summarize_folds(rows) for code, rows in models.items()}
