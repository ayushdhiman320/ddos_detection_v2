#!/usr/bin/env python3
"""Only generated Representation B artifact interchange and CPU smoke tests."""
import argparse
from dataclasses import replace
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
from ddos_detection_v2.data.binary_ml import MODELS, run_generated_estimator
from ddos_detection_v2.data.phase66_representation import (
    DECISION_SHA256, SCHEMA_SHA256, _load_artifact, _project, _transform_generated, load_contract, sha256,
)
from ddos_detection_v2.data.pipeline import iter_prepared_rows
from run_phase66_synthetic import _inventory, _write_fixture, load_fixture_plan, run_generated

PRODUCER = {"python": "3.11.11", "numpy": "1.26.4", "pandas": "1.5.3"}
TARGET = {"python": "3.10.20", "numpy": "2.2.6", "pandas": "2.3.3",
          "scikit-learn": "1.7.2", "xgboost": "3.2.0", "joblib": "1.5.3", "torch": "2.5.1+cu121"}
ROWS = 600
ATOL = 1e-12


def versions(keys):
    return {k: platform.python_version() if k == "python" else version(k) for k in keys}


def require(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label}: expected {expected!r}, found {actual!r}")


def _probe(folder, model, artifact):
    """Regenerate precisely the known fixture, with no external source input."""
    contract, plan = load_contract(ROOT), load_fixture_plan()
    paths = _write_fixture(folder, contract, plan, ROWS)
    inventory = _inventory(folder, paths)
    doc, state, scale = _load_artifact(artifact, contract, plan, model, inventory)
    rows = []
    for row in iter_prepared_rows(folder, contract.baseline, plan, chunk_size=73, only_paths=list(paths)):
        if row.partition == "inner_validation" and row.eligible:
            rows.append(row)
            if len(rows) == 16:
                break
    require(len(rows), 16, "generated probe row count")
    # Inject one post-cleaning edge case into a generated row, preserving order.
    # Routing and cleaning themselves are exercised by the underlying fixtures.
    rows[0] = replace(rows[0], values={**rows[0].values, "Flow Duration": 0.0,
                                     "Flow Bytes/s": None, "Init_Win_bytes_forward": -1.0})
    missing = contract.output_order.index("Flow Bytes/s")
    sentinel = contract.output_order.index("Init_Win_bytes_forward")
    log = contract.output_order.index("LOG-DURATION")
    zeros = [i for i, row in enumerate(rows) if row.values["Flow Duration"] == 0]
    if not zeros or any(_project(rows[i], contract, scale).values["LOG-DURATION"] != 0 or
                        _project(rows[i], contract, scale).values["Flow Bytes/s"] is not None for i in zeros):
        raise ValueError("generated zero duration/undefined rate probe missing")
    vectors = np.stack([_transform_generated(row, contract, plan, state, scale) for row in rows])
    for col, name, expected in ((missing, "Flow Bytes/s", state.imputation_values["Flow Bytes/s"]),
                                (sentinel, "Init_Win_bytes_forward", -1),
                                (log, "LOG-DURATION", 0)):
        target = (expected - state.scaler_center[name]) / state.scaler_scale[name]
        np.testing.assert_allclose(vectors[zeros, col], target, rtol=ATOL, atol=ATOL)
    require(vectors.dtype, np.dtype("float64"), "artifact output dtype")
    require(vectors.shape, (16, 59), "artifact output shape")
    require(bool(np.isfinite(vectors).all()), True, "finite artifact output")
    return doc, vectors


def export_generated(destination, portable_test=False):
    producer = versions(PRODUCER)
    if not portable_test:
        require(producer, PRODUCER, "approved producer stack")
    destination.mkdir(exist_ok=False)
    profiles = {}
    for model_id, (model, profile, _) in MODELS.items():
        output = destination / model_id
        run_generated(output, rows=ROWS, chunk_size=41, model=model)
        artifact = output / "preprocessing_b.json"
        with tempfile.TemporaryDirectory(prefix="bridge-producer-") as temp:
            _, vectors = _probe(Path(temp).resolve(), model, artifact)
        profiles[model_id] = {"model": model, "profile": profile, "artifact_sha256": sha256(artifact.read_bytes()),
                              "generated_expected_vectors": vectors.tolist()}
    receipt = {"scope": "generated_bridge_only", "producer": producer, "portable_test": portable_test,
               "decision_sha256": DECISION_SHA256, "schema_sha256": SCHEMA_SHA256, "models": profiles}
    with (destination / "bridge.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(receipt, stream, allow_nan=False, indent=2)
        stream.write("\n")


def check_generated(source, portable_test=False):
    receipt = json.loads((source / "bridge.json").read_bytes())
    require(receipt["scope"], "generated_bridge_only", "fixture scope")
    require(receipt["decision_sha256"], DECISION_SHA256, "D068 checksum")
    require(receipt["schema_sha256"], SCHEMA_SHA256, "59-feature checksum")
    require(receipt["portable_test"], portable_test, "fixture verification mode")
    require(set(receipt["models"]), set(MODELS), "exact model inventory")
    if not portable_test:
        require(receipt["producer"], PRODUCER, "bridge producer versions")
    comparisons = {}
    for model_id, (model, profile, _) in MODELS.items():
        declared = receipt["models"][model_id]
        require((declared["model"], declared["profile"]), (model, profile), "expected model profile")
        artifact = source / model_id / "preprocessing_b.json"
        require(sha256(artifact.read_bytes()), declared["artifact_sha256"], "producer artifact checksum")
        with tempfile.TemporaryDirectory(prefix="bridge-consumer-") as temp:
            doc, vectors = _probe(Path(temp).resolve(), model, artifact)
        require(doc["software"], receipt["producer"], "artifact producer identity")
        expected = np.asarray(declared["generated_expected_vectors"], dtype=np.float64)
        require(expected.shape, (16, 59), "expected probe shape")
        np.testing.assert_allclose(vectors, expected, rtol=ATOL, atol=ATOL, equal_nan=False)
        comparisons[model_id] = {"artifact_sha256": declared["artifact_sha256"], "vectors_compared": 16,
                                 "max_absolute_error": float(np.max(np.abs(expected - vectors)))}
    return comparisons


def cpu_suite(source, destination, local_cpu_build=False):
    actual = versions(TARGET)
    expected = dict(TARGET)
    if local_cpu_build:
        expected["torch"] = "2.5.1+cpu"
    require(actual, expected, "consumer stack")
    import torch
    from ddos_detection_v2.data.binary_dl import DLConfig, run_generated_dl

    require(torch.version.cuda, None if local_cpu_build else "12.1", "Torch build runtime")
    comparisons = check_generated(source)
    destination.mkdir(exist_ok=False)
    results = [run_generated_estimator(model, destination / model) for model in MODELS]
    results.extend(run_generated_dl(DLConfig(model), destination / model) for model in ("DL1", "DL2"))
    for item in results:
        require(item["scope"], "generated_synthetic_software_verification", "generated-only operation")
        require(item["status"], "complete", "model smoke completion")
        require(item["representation_sha256"], SCHEMA_SHA256, "estimator feature schema")
    summary = {"scope": "generated_cpu_software_verification", "local_cpu_build": local_cpu_build,
               "versions": actual, "bridge": comparisons,
               "models": {item["model_id"]: {"status": item["status"], **item["resource_usage"]} for item in results}}
    with (destination / "verification.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(summary, stream, allow_nan=False, indent=2)
        stream.write("\n")
    print("BINARY_CPU_SYNTHETIC_COMPATIBILITY=PASS")
    return summary


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    options = cli.add_mutually_exclusive_group(required=True)
    options.add_argument("--produce", type=Path)
    options.add_argument("--cpu", type=Path, metavar="GENERATED_BRIDGE")
    cli.add_argument("--output", type=Path)
    cli.add_argument("--local-cpu-build", action="store_true")
    args = cli.parse_args()
    if args.produce:
        if args.output or args.local_cpu_build:
            cli.error("producer accepts only the exact producer environment and new destination")
        export_generated(args.produce)
    else:
        if not args.output:
            cli.error("CPU verification requires a new --output directory")
        cpu_suite(args.cpu, args.output, args.local_cpu_build)
