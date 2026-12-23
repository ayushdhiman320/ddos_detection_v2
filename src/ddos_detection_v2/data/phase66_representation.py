"""Synthetic-only Representation B contract and verified fitted-state persistence."""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
from dataclasses import asdict, dataclass, replace
from pathlib import Path
import platform

import numpy as np
import pandas as pd

from .containment import CONTAINMENT_POLICY_SHA256, CONTAINMENT_POLICY_VERSION, fingerprint_intervals
from .phase64_features import LogScale, estimate_scale
from .phase6_statistics import BottomKSampler
from .preprocessing import FittedState, PreparedRow, fit_preprocessor, transform_prepared_row, transform_row

CONFIG_PATH = "configs/data/protocol_a_binary_representation_b_synthetic_v1.json"
CONFIG_SHA256 = "5412e16eb48892ebeb798c625908b77a9901198bb6a4ef0b7c7ca5a44e00d9be"
DECISION_PATH = "reports/dataset/phase6/phase65_d068_research_lock_v1/owner_approved_fold2_research_spec_v1.json"
DECISION_SHA256 = "c437c627cdd709b3ec691d086f0b7c36374960189b18c3262f41938c375ece4f"
SCHEMA_SHA256 = "3888118cd6edb5ae37ba9cfe90fe610e6e916d02754a587afa91294358f0e44f"
ARTIFACT_SCHEMA = "phase66-representation-b-synthetic-artifact-v1"
PROFILE_MODELS = {"Logistic Regression", "Random Forest", "XGBoost", "BiLSTM", "CNN-BiLSTM", "BAH-CNN-BiLSTM"}


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def sha256(payload):
    return hashlib.sha256(payload).hexdigest()


def _json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def _strict_json(payload):
    def unique(pairs):
        result = dict(pairs)
        _require(len(result) == len(pairs), "duplicate JSON keys")
        return result

    def reject_constant(value):
        raise ValueError(f"Invalid JSON numeric constant: {value}")

    return json.loads(payload, object_pairs_hook=unique, parse_constant=reject_constant)


def _pinned(root, path, digest):
    data = (root / path).read_bytes().replace(b"\r\n", b"\n")
    _require(sha256(data) == digest, f"pinned document mismatch: {path}")
    return _strict_json(data)


@dataclass(frozen=True)
class Contract:
    proposal: dict
    baseline: dict
    input_order: tuple[str, ...]
    output_order: tuple[str, ...]

    def profile(self, model):
        _require(model in PROFILE_MODELS, "unsupported model profile")
        return self.proposal["baseline_scalers"][model]


def load_contract(root: Path) -> Contract:
    proposal = _pinned(root, CONFIG_PATH, CONFIG_SHA256)
    decision = _pinned(root, DECISION_PATH, DECISION_SHA256)
    baseline = _pinned(root, proposal["baseline_config_path"], proposal["baseline_config_sha256_lf"])
    a = tuple(baseline["feature_allowlist"])
    b = tuple(proposal["estimator_features"])
    omissions = proposal["omissions"]
    _require(proposal["real_execution_enabled"] is False and proposal["operationally_frozen"] is False
             and decision["research_locked"] is True and decision["operationally_frozen"] is False,
             "Representation B real execution is disabled")
    _require(proposal["research_decision_path"] == DECISION_PATH and proposal["research_decision_sha256_lf"] == DECISION_SHA256
             and proposal["representation_id"] == decision["representation_id"]
             and a == tuple(decision["reference_A"]["features"]) and len(set(a)) == 66
             and b == tuple(decision["representation_B"]["ordered_features"]) and len(set(b)) == 59
             and proposal["ordered_estimator_sha256"] == SCHEMA_SHA256
             and sha256(json.dumps(list(b), separators=(",", ":")).encode()) == SCHEMA_SHA256
             and len(set(omissions)) == 7 and b == tuple("LOG-DURATION" if k == "Flow Duration" else k for k in a if k not in omissions)
             and proposal["appends"] == [] and proposal["source_exclusions"] == baseline["excluded_features"]
             and len(set(proposal["source_exclusions"])) == 16, "Representation A/B schema mismatch")
    return Contract(proposal, baseline, a, b)


def refuse_real_execution():
    raise ValueError("Representation B real execution is disabled; generated synthetic fixtures only")


def _check_row(row, plan, *, interval_sha=None):
    interval_sha = fingerprint_intervals(plan) if interval_sha is None else interval_sha
    _require(plan.protocol_id == "protocol_a_binary" and row.eligible
             and row.eligibility_policy_version == CONTAINMENT_POLICY_VERSION
             and row.metadata.get("eligibility_policy_sha256") == CONTAINMENT_POLICY_SHA256
             and row.metadata.get("fold_id") == plan.fold_id
             and row.metadata.get("split_manifest_id") == plan.manifest_id
             and row.metadata.get("split_intervals_sha256") == interval_sha,
             "row eligibility, fold or interval identity differs")


def _check_scale(scale, contract, plan, *, reference=True):
    policy = contract.proposal["scale"]
    seed = policy["reference_seed" if reference else "diagnostic_seed"]
    _require(scale.candidate == "LOG-DURATION" and scale.fold_id == plan.fold_id and scale.seed == seed
             and type(scale.positive_n) is int and type(scale.sample_n) is int
             and 0 <= scale.positive_n <= scale.sample_n <= policy["capacity"],
             "log scale scope or sample support differs")
    if not reference and scale.value is None:
        return
    _require(scale.positive_n >= policy["minimum_positive"] and _finite(scale.value) and scale.value > 0,
             "log scale unavailable or invalid; defer this fold for owner review")


def _finite(value):
    return type(value) in (float, int) and math.isfinite(value)


def _project(row, contract, scale):
    _require(tuple(row.values) == contract.input_order, "cleaned source feature order differs from Representation A")
    x = row.values["Flow Duration"]
    transformed = None
    if x is not None and math.isfinite(x) and x >= 0:
        ratio = x / scale.value
        transformed = (math.log1p(ratio) if math.isfinite(ratio) else
                       float(np.logaddexp(0, math.log(x) - math.log(scale.value))))
        _require(math.isfinite(transformed), "nonfinite log output for valid duration")
    output = {name: transformed if name == "LOG-DURATION" else row.values[name] for name in contract.output_order}
    counts = {}
    for kind, entries in row.cleaning_counts.items():
        counts[kind] = {("LOG-DURATION" if name == "Flow Duration" else name): n for name, n in entries.items()
                        if name == "Flow Duration" or name in output}
    return replace(row, values=output, cleaning_counts=counts)


def _fit_generated(contract, plan, model, rows, source_inventory_sha256):
    """Internal two-pass core. The public driver supplies only generated fixture rows."""
    interval_sha = fingerprint_intervals(plan)
    policy = contract.proposal["scale"]
    profile = contract.profile(model)
    samplers = [BottomKSampler(policy["capacity"], policy[key], plan.fold_id, 1)
                for key in ("reference_seed", "diagnostic_seed")]
    for row in rows():
        if row.partition != "inner_fit" or not row.eligible:
            continue
        _check_row(row, plan, interval_sha=interval_sha)
        _require(tuple(row.values) == contract.input_order, "cleaned source feature order differs from Representation A")
        x = row.values["Flow Duration"]
        value = np.array([np.nan if x is None else x], dtype=np.float64)
        for sampler in samplers:
            sampler.add(value, row.metadata["source_relative_path"], row.metadata["source_row_number"] - 2)
    scales = [estimate_scale("LOG-DURATION", sampler.matrix()[:, 0], plan.fold_id, sampler.seed)
              for sampler in samplers]
    _check_scale(scales[0], contract, plan)
    _check_scale(scales[1], contract, plan, reference=False)
    totals = samplers[0].seen
    sampling = [
        {"estimate": asdict(scale), "membership_sha256": sampler.membership_sha256()}
        for scale, sampler in zip(scales, samplers)
    ]
    del samplers

    def projected_fit_rows():
        for row in rows():
            if row.partition == "inner_fit" and row.eligible:
                _check_row(row, plan, interval_sha=interval_sha)
                yield _project(row, contract, scales[0])
            else:
                yield row

    state = fit_preprocessor(
        projected_fit_rows, protocol_id=plan.protocol_id, config_version=contract.proposal["config_version"],
        split_manifest_id=plan.manifest_id, feature_order=list(contract.output_order), scaler_kind=profile,
        seed=contract.proposal["imputation"]["seed"], reservoir_rows=contract.proposal["imputation"]["reservoir_rows"],
        max_exact_values_per_feature=contract.proposal["imputation"]["max_exact_values_per_feature"], split_plan=plan,
    )
    _require(state.fit_row_count == totals, "fit passes did not conserve eligible support")
    doc = {
        **_artifact_binding(contract, plan, model, source_inventory_sha256),
        "log_scale_samples": sampling,
        "fit_state": state.to_dict(),
        "fit_state_sha256": sha256(_json_bytes(state.to_dict())),
        "software": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__},
    }
    _validate_artifact(doc, contract, plan, model, source_inventory_sha256)
    return doc


def _artifact_binding(contract, plan, model, inventory, *, production=False):
    return {
        "artifact_schema": "phase66-representation-b-production-artifact-v1" if production else ARTIFACT_SCHEMA,
        "scope": "real_november_fold_inner_fit" if production else "generated_synthetic_only",
        "representation_id": contract.proposal["representation_id"], "decision_sha256": DECISION_SHA256,
        "representation_config_sha256": CONFIG_SHA256, "estimator_schema_sha256": SCHEMA_SHA256,
        "estimator_features": list(contract.output_order), "estimator_dtype": "float64",
        "formula": contract.proposal["replacement"], "scale_sampling": contract.proposal["scale"],
        "fold_id": plan.fold_id, "manifest_id": plan.manifest_id, "split_intervals_sha256": fingerprint_intervals(plan),
        "containment_policy_version": CONTAINMENT_POLICY_VERSION, "containment_policy_sha256": CONTAINMENT_POLICY_SHA256,
        "source_inventory_sha256": inventory, "model": model, "scaler_kind": contract.profile(model),
    }


def _validate_artifact(doc, contract, plan, model, source_inventory_sha256, *, production=False):
    expected = _artifact_binding(contract, plan, model, source_inventory_sha256, production=production)
    _require(set(doc) == set(expected) | {"fit_state", "fit_state_sha256", "log_scale_samples", "software"}
             and all(doc[key] == value for key, value in expected.items()), "artifact representation, fold, source or profile differs")
    _require(_is_digest(source_inventory_sha256), "invalid source-inventory fingerprint")
    raw = doc["fit_state"]
    _require(sha256(_json_bytes(raw)) == doc["fit_state_sha256"], "fitted state checksum mismatch")
    state = FittedState.from_dict(raw)
    _require(set(raw) == set(state.to_dict()), "fitted-state inventory incomplete")
    order = tuple(state.feature_order)
    _require(state.state_version == "1.1.0" and state.protocol_id == plan.protocol_id
             and state.config_version == contract.proposal["config_version"]
             and state.split_manifest_id == plan.manifest_id and state.split_intervals_sha256 == expected["split_intervals_sha256"]
             and state.containment_policy_version == CONTAINMENT_POLICY_VERSION
             and state.containment_policy_sha256 == CONTAINMENT_POLICY_SHA256
             and order == contract.output_order and state.scaler_kind == expected["scaler_kind"]
             and state.random_seed == contract.proposal["imputation"]["seed"],
             "fitted state identity differs from artifact envelope")
    for vector in (state.imputation_values, state.scaler_center, state.scaler_scale):
        _require(set(vector) == set(order) and all(_finite(v) for v in vector.values()), "invalid fitted parameter vector")
    _require(all(v > 0 for v in state.scaler_scale.values()), "nonpositive fitted scale")
    if state.scaler_kind == "none":
        _require(set(state.scaler_center.values()) == {0.0} and set(state.scaler_scale.values()) == {1.0},
                 "none profile requires identity scaling")
    _require(set(state.imputation_methods) == set(state.scaler_statistics) == set(order),
             "incomplete imputation or scaling metadata")
    n = state.fit_row_count
    _require(type(n) is int and n > 0 and set(state.fit_target_counts) <= {"BENIGN", "ATTACK"}
             and all(isinstance(k, str) and k and type(v) is int and v > 0
                     for counts in (state.fit_target_counts, state.fit_raw_label_counts) for k, v in counts.items())
             and sum(state.fit_target_counts.values()) == sum(state.fit_raw_label_counts.values()) == n
             and state.fit_target_counts.get("BENIGN", 0) == state.fit_raw_label_counts.get("BENIGN", 0),
             "fit raw-label or class support does not conserve")
    report = state.eligibility_report
    rows = report["aggregate_rows"]
    canonical = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode("utf-8")
    fields = {"fold_id", "partition", "binary_class", "raw_label", "raw_attack_label",
              "disposition", "exclusion_reason", "rows"}
    _require(rows and report["policy_version"] == CONTAINMENT_POLICY_VERSION
             and report["policy_sha256"] == CONTAINMENT_POLICY_SHA256
             and report["contains_row_identifiers"] is False
             and sha256(canonical) == report["aggregate_sha256"]
             and all(set(row) == fields and row["fold_id"] == plan.fold_id and
                     type(row["rows"]) is int and row["rows"] > 0 for row in rows)
             and report["total_rows"] == sum(row["rows"] for row in rows),
             "eligibility inventory or aggregate hash differs")
    classes, labels = Counter(), Counter()
    for row in rows:
        if row["partition"] == "inner_fit" and row["disposition"] == "eligible":
            classes[row["binary_class"]] += row["rows"]
            labels[row["raw_label"]] += row["rows"]
    _require(classes == state.fit_target_counts and labels == state.fit_raw_label_counts,
             "eligibility aggregate disagrees with fit support")
    imputation = contract.proposal["imputation"]
    for name in order:
        method = state.imputation_methods[name]
        valid_n, sampled_n = method["valid_fit_values"], method["sample_values_used"]
        exact = valid_n <= imputation["max_exact_values_per_feature"]
        _require(type(valid_n) is int and type(sampled_n) is int and 0 < sampled_n <= valid_n <= n
                 and method["exact"] is exact
                 and method["method"] == ("exact_sorted_values" if exact else "approximate_uniform_row_reservoir_median")
                 and method["seed"] == (None if exact else imputation["seed"])
                 and method["reservoir_rows_seen"] == (None if exact else n)
                 and (sampled_n == valid_n if exact else sampled_n <= imputation["reservoir_rows"]),
                 "imputation metadata or support differs")
        stats = state.scaler_statistics[name]
        if state.scaler_kind == "standard":
            _require(stats["count"] == n and stats["observed_count"] == valid_n and stats["imputed_count"] == n - valid_n
                     and stats["method"] == "single_pass_welford_population_with_parallel_median_imputation"
                     and stats["exact"] is True and _finite(stats["variance"]) and stats["variance"] >= 0
                     and stats["zero_variance"] is (stats["variance"] == 0)
                     and state.scaler_scale[name] == (math.sqrt(stats["variance"]) if stats["variance"] else 1.0),
                     "population scaling metadata or support differs")
        else:
            _require(stats == {"method": "none", "exact": True}, "none scaling metadata differs")
    _require(len(doc["log_scale_samples"]) == 2, "missing reference or diagnostic sampling evidence")
    scales = []
    for i, sample in enumerate(doc["log_scale_samples"]):
        _require(set(sample) == {"estimate", "membership_sha256"} and _is_digest(sample["membership_sha256"]),
                 "invalid log sample inventory")
        scale = LogScale(**sample["estimate"])
        _check_scale(scale, contract, plan, reference=(i == 0))
        _require(scale.sample_n == min(n, contract.proposal["scale"]["capacity"]), "sample size differs from eligible fit support")
        scales.append(scale)
    software = doc["software"]
    _require(set(software) == {"python", "pandas", "numpy"} and all(isinstance(x, str) and x for x in software.values()),
             "missing software identity")
    return state, scales[0]


def _is_digest(value):
    return isinstance(value, str) and len(value) == 64 and all(x in "0123456789abcdef" for x in value)


def _save_new_artifact(directory, doc):
    data = _json_bytes(doc)
    directory.mkdir(parents=True, exist_ok=False)
    staging = directory / ".preprocessing_b.json.partial"
    with staging.open("xb") as stream:
        stream.write(data)
    final = directory / "preprocessing_b.json"
    staging.rename(final)
    with (directory / "preprocessing_b.json.sha256").open("x", encoding="ascii", newline="\n") as stream:
        stream.write(f"{sha256(data)}  {final.name}\n")
    return final


def _load_artifact(path, contract, plan, model, source_inventory_sha256):
    try:
        data = path.read_bytes()
        sidecar = path.with_suffix(path.suffix + ".sha256").read_text(encoding="ascii").split()
        _require(sidecar == [sha256(data), path.name], "artifact file checksum mismatch")
        doc = _strict_json(data)
        state, scale = _validate_artifact(doc, contract, plan, model, source_inventory_sha256)
        return doc, state, scale
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
        raise ValueError(f"invalid or incompatible Representation B artifact: {exc}") from exc


def _transform_generated(row: PreparedRow, contract, plan, state, scale):
    _check_row(row, plan)
    _check_scale(scale, contract, plan)
    _require(tuple(state.feature_order) == contract.output_order and state.split_manifest_id == plan.manifest_id
             and state.split_intervals_sha256 == fingerprint_intervals(plan)
             and state.containment_policy_sha256 == CONTAINMENT_POLICY_SHA256, "transformation state does not match the row")
    projected = _project(row, contract, scale)
    if row.partition == "inner_fit":
        output = transform_row(projected.values, state)
    else:
        output = transform_prepared_row(projected, state, expected_partition=row.partition, split_manifest_id=plan.manifest_id)
    return np.asarray(output, dtype=np.float64)
