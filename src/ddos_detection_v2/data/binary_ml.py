"""Binary estimator interface and deterministic fit-only sampling."""
from __future__ import annotations

import hashlib
import json
import platform
import time
from collections import Counter
from importlib.metadata import version
from pathlib import Path

import numpy as np

from .binary_evaluation import BinaryMetrics

MODELS = {
    "ML1": ("Logistic Regression", "standard", {"solver":"lbfgs","C":1.0,"max_iter":200}),
    "ML2": ("Random Forest", "none", {"n_estimators":200,"max_depth":16,"min_samples_leaf":4,"n_jobs":4}),
    "ML3": ("XGBoost", "none", {"n_estimators":250,"max_depth":6,"learning_rate":0.05,"tree_method":"hist",
                               "subsample":0.8,"colsample_bytree":0.9,"n_jobs":4,"eval_metric":"logloss"}),
}
SEED = 20261202


def refuse_real_training():
    raise PermissionError("real binary training is closed before source or fitted-state access")


def validate_matrix(values, supplied_order, expected_order, *, temporal=False):
    x = np.asarray(values)
    ndim = 3 if temporal else 2
    if (tuple(supplied_order) != tuple(expected_order) or len(expected_order) != 59
            or len(set(expected_order)) != 59 or x.ndim != ndim or x.shape[-1] != 59
            or x.dtype.kind != "f" or not np.isfinite(x).all()):
        raise ValueError("ordered 59-feature finite estimator input required")
    return x


def _sample_quotas(counts, cap, *, benign_min, attack_min):
    if ("BENIGN" not in counts or len(counts)<2 or any(type(n) is not int or n <= 0 for n in counts.values())
            or cap <= 0 or benign_min < 1 or attack_min < 1):
        raise ValueError("invalid sampling support or budget")
    cap = min(cap, sum(counts.values()))
    chosen = {label:min(n, benign_min if label=="BENIGN" else attack_min) for label,n in sorted(counts.items())}
    remaining = cap - sum(chosen.values())
    if remaining < 0:
        raise ValueError("cap cannot preserve proposed minimum support")
    available = {label:counts[label]-chosen[label] for label in chosen}
    total = sum(available.values())
    if remaining:
        increments = {label:remaining*n//total for label,n in available.items()}
        order = sorted((label for label,n in available.items() if n > increments[label]),
                       key=lambda label:(-(remaining*available[label] % total),label))
        for label in order[:remaining - sum(increments.values())]:
            increments[label] += 1
        chosen = {label:chosen[label]+increments[label] for label in chosen}
    return chosen


def sample_fit_indices(records, *, cap, seed, benign_min, attack_min):
    """Bounded fixture input: each record carries (partition, raw_label, stable synthetic key)."""
    counts = Counter(label for part,label,_ in records if part == "inner_fit")
    quotas = _sample_quotas(counts,cap,benign_min=benign_min,attack_min=attack_min)
    strata = {label:[] for label in quotas}
    keys = set()
    for i,(part,label,key) in enumerate(records):
        if part != "inner_fit":
            continue
        if not isinstance(key,str) or not key or "|" in key or key in keys:
            raise ValueError("ambiguous fit record key")
        keys.add(key)
        priority = hashlib.blake2b(f"{seed}|{key}".encode(),digest_size=8).digest()
        strata[label].append((priority,key,i))
    chosen = sorted(i for label,ranked in strata.items() for _,_,i in sorted(ranked)[:quotas[label]])
    return chosen, quotas


def create_estimator(model_id, seed, *, generated_fixture=False, overrides=None):
    if not generated_fixture:
        refuse_real_training()
    proposed = dict(MODELS[model_id][2])
    if overrides:
        if not set(overrides) <= set(proposed):
            raise ValueError("unexpected estimator parameter name")
        proposed.update(overrides)
    return _estimator(model_id, seed, proposed)


def _estimator(model_id, seed, parameters):
    if model_id == "ML1":
        from sklearn.linear_model import LogisticRegression
        return LogisticRegression(random_state=seed, **parameters)
    if model_id == "ML2":
        from sklearn.ensemble import RandomForestClassifier
        return RandomForestClassifier(random_state=seed, **parameters)
    from xgboost import XGBClassifier
    return XGBClassifier(random_state=seed, **{"objective": "binary:logistic", **parameters})


def attack_scores(estimator, values):
    if list(estimator.classes_) != [0,1]:
        raise ValueError("expected ordered model classes BENIGN/ATTACK")
    score = np.asarray(estimator.predict_proba(values)[:,1],dtype=np.float64)
    if not np.isfinite(score).all() or np.any((score<0)|(score>1)):
        raise ValueError("invalid ATTACK probabilities")
    return score


def evaluate_chunks(chunks):
    metrics = BinaryMetrics()
    for scores,targets,labels in chunks:
        metrics.update(scores,targets,labels)
    return metrics.report()


def save_generated_checkpoint(model_id, estimator, output, *, seed, parameters):
    """Round-trip only the checkpoint created by this process."""
    if model_id == "ML3":
        path = output / "generated_model.json"
        if path.exists():
            raise FileExistsError(path)
        estimator.save_model(path)
        clone = create_estimator(model_id, seed, generated_fixture=True, overrides=parameters)
        clone.load_model(path)
    else:
        import joblib

        path = output / "generated_model.joblib"
        with path.open("xb") as stream:
            joblib.dump(estimator, stream)
        clone = joblib.load(path)
    return path, clone


def run_generated_estimator(model_id, root, *, seed=SEED):
    """Own the fixture source and fitted artifact; no path into an external dataset."""
    import tempfile

    from .phase66_representation import (
        SCHEMA_SHA256, _fit_generated, _load_artifact, _save_new_artifact, _transform_generated, load_contract, sha256,
    )
    from .phase66_acquisition import load_frozen_scope
    from .phase64_runtime import peak_memory
    from .pipeline import iter_prepared_rows
    from run_phase66_synthetic import _inventory, _write_fixture

    started = time.perf_counter()
    output = Path(root)
    output.mkdir(exist_ok=False)
    repository = Path(__file__).resolve().parents[3]
    contract = load_contract(repository)
    plan,_ = load_frozen_scope(repository,2)
    model, profile, _ = MODELS[model_id]
    with tempfile.TemporaryDirectory(prefix="d071-binary-fixture-") as d:
        folder = Path(d).resolve()
        paths = _write_fixture(folder,contract,plan,600)
        inventory = _inventory(folder,paths)

        def prepared():
            yield from iter_prepared_rows(folder,contract.baseline,plan,chunk_size=41,only_paths=list(paths))

        # Keep generated preprocessing compatible with the same model/fold/schema.
        doc = _fit_generated(contract,plan,model,prepared,inventory)
        artifact = _save_new_artifact(output/"preprocessing",doc)
        _,state,scale = _load_artifact(artifact,contract,plan,model,inventory)
        if state.scaler_kind != profile:
            raise ValueError("model scaler profile differs")
        eligible = [r for r in prepared() if r.eligible and r.partition in {"inner_fit","inner_validation"}]
        x = validate_matrix(np.stack([_transform_generated(r,contract,plan,state,scale) for r in eligible]),
                            contract.output_order,contract.output_order)
        index,support = sample_fit_indices([(r.partition,r.raw_label,f"{r.metadata['source_relative_path']}:{r.metadata['source_row_number']}")
                                            for r in eligible],cap=100,seed=seed,benign_min=20,attack_min=8)
        val = [i for i,row in enumerate(eligible) if row.partition=="inner_validation"]
        y = np.asarray([r.target for r in eligible])
        labels = [r.raw_label for r in eligible]
        parameters = ({"n_estimators":8,"n_jobs":1} if model_id in {"ML2","ML3"} else {"max_iter":80})
        estimator = create_estimator(model_id,seed,generated_fixture=True,overrides=parameters)
        estimator.fit(x[index],y[index])
        model_path, clone = save_generated_checkpoint(model_id, estimator, output, seed=seed, parameters=parameters)
        np.testing.assert_array_equal(attack_scores(estimator,x[val]),attack_scores(clone,x[val]))
        metrics = evaluate_chunks((attack_scores(clone,x[idx]),y[idx],[labels[i] for i in idx])
                                  for start in range(0,len(val),32) for idx in [val[start:start+32]])
        peak,method = peak_memory()
        result = {
            "scope":"generated_synthetic_software_verification","status":"complete","model_id":model_id,
            "fold_id":2,"representation_sha256":SCHEMA_SHA256,"preprocessing_artifact_sha256":sha256(artifact.read_bytes()),
            "split_manifest_id":plan.manifest_id,"split_intervals_sha256":state.split_intervals_sha256,
            "model_artifact_sha256":sha256(model_path.read_bytes()),"sample_support":support,"seeds":{"fit":seed},
            "scaler":profile,"hyperparameters":{**MODELS[model_id][2],**parameters},"metrics":metrics,
            "resource_usage":{"elapsed_seconds":time.perf_counter()-started,"peak_memory_bytes":peak,"memory_method":method},
            "software":{"python":platform.python_version(),"numpy":np.__version__,"joblib":version("joblib"),
                        **({"scikit-learn":version("scikit-learn")} if model_id != "ML3" else {"xgboost":version("xgboost")})},
        }
        with (output/"result.json").open("x",encoding="utf-8",newline="\n") as stream:
            json.dump(result,stream,indent=2,allow_nan=False);stream.write("\n")
        return result
