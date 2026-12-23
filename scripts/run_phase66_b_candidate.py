#!/usr/bin/env python3
"""Verify or exercise the closed B acquisition candidate using built-in fixtures."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import platform
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np
import pandas as pd

from ddos_detection_v2.data.phase64_runtime import FIXTURE_MARKER, peak_memory, register_generated_fixture
from ddos_detection_v2.data.phase66_acquisition import SOURCE_ALLOWLIST, _fit_bound_generated, load_frozen_scope
from ddos_detection_v2.data.phase66_b_candidate import (
    MODELS, RELEASE, CandidateReplay, bundle_binding, fit_shared_generated, load_generated_bundle,
    load_production_artifact, open_production_replay, publish_generated, verify_candidate_contract,
)
from ddos_detection_v2.data.phase66_representation import (
    DECISION_SHA256, SCHEMA_SHA256, _json_bytes, _strict_json, _transform_generated, load_contract, sha256,
)
from ddos_detection_v2.data.pipeline import iter_prepared_rows
from ddos_detection_v2.data.release_identity import verify_project_import_origins, verify_release_archive
from run_phase66_paths import _fixture

PRODUCER = {"python": "3.11.11", "numpy": "1.26.4", "pandas": "1.5.3"}
CONSUMER = {"python": "3.10.20", "numpy": "2.2.6", "pandas": "2.3.3"}
ROWS = 600
CHUNK = 73
VERIFY_PATHS = {"scripts/run_phase66_b_candidate.py", "hpc/jobs/phase66_b_acquisition_candidate.pbs",
                "src/ddos_detection_v2/data/phase66_b_candidate.py", "tests/phase66_candidate/test_b_candidate.py"}


def versions():
    return {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__}


@contextmanager
def fixture(contract, plan):
    with tempfile.TemporaryDirectory(prefix="phase66-b-candidate-") as work:
        folder = Path(work).resolve()
        support = _fixture(folder, contract, plan, ROWS)
        (folder / ".phase64_synthetic_fixture.json").write_bytes(_json_bytes(FIXTURE_MARKER))
        register_generated_fixture(folder, [folder / name for name in SOURCE_ALLOWLIST])
        yield folder, support


def validation_vectors(folder, contract, plan, states):
    """A separate generated-only preview after fitting. It cannot influence the state."""
    rows = []
    for row in iter_prepared_rows(folder, contract.baseline, plan,
                                  only_paths=[folder / n for n in SOURCE_ALLOWLIST],
                                  chunk_size=CHUNK, feature_partitions={"inner_validation"}):
        if row.partition == "inner_validation" and row.eligible:
            rows.append(row)
            if len(rows) == 8:
                break
    if len(rows) != 8:
        raise ValueError("expected eight generated validation rows per fold")
    vectors = {code: np.stack([_transform_generated(row, contract, plan, state, scale) for row in rows])
               for code, (state, scale) in states.items()}
    if any(m.shape != (8, 59) or m.dtype != np.float64 or not np.isfinite(m).all() for m in vectors.values()):
        raise ValueError("generated validation shapes, types or values differ")
    return vectors


def produce(output, release):
    if versions() != PRODUCER:
        raise ValueError("candidate producer requires the exact pandas1.5.3 stack")
    output.mkdir(exist_ok=False)
    start = time.monotonic()
    contract = load_contract(ROOT)
    folds = {}
    for fold in (1, 2, 3):
        plan, _ = load_frozen_scope(ROOT, fold)
        with fixture(contract, plan) as (folder, support):
            replay = CandidateReplay(folder, contract, plan, support, CHUNK)
            docs = fit_shared_generated(contract, plan, replay)
            for code, model in MODELS.items():
                independent = CandidateReplay(folder, contract, plan, support, 127)
                reference = _fit_bound_generated(contract, plan, model, independent)
                if _json_bytes(docs[code]) != _json_bytes(reference):
                    raise ValueError(f"shared-pass parity failed for Fold {fold} {code}; stop for owner review")
            binding = bundle_binding(fold, plan, f"synthetic_fold_{fold}", replay.inventory, release,
                                     rows=ROWS, chunk_size=CHUNK)
            directory = output / f"fold_{fold}"
            digest = publish_generated(directory, binding, docs, contract, plan, support)
            states = load_generated_bundle(directory, expected_digest=digest, binding=binding,
                                           contract=contract, plan=plan, support=support)
            vectors = validation_vectors(folder, contract, plan, states)
            folds[str(fold)] = {"bundle_sha256": digest, "source_inventory_sha256": replay.inventory,
                                "shared_source_passes": replay.passes, "independent_reference_passes": 6,
                                "fit_rows": states["ML1"][0].fit_row_count,
                                "artifact_sha256": {code: sha256((directory / code / "preprocessing_b.json").read_bytes()) for code in MODELS},
                                "exact_model_parity": list(MODELS),
                                "expected_vectors": {code: matrix.tolist() for code, matrix in vectors.items()}}
        print(f"B_CANDIDATE_FOLD_{fold}=PASS", flush=True)
    peak, method = peak_memory()
    receipt = {"scope": "generated_candidate_verification_only", "producer_versions": versions(),
               "release": release, "decision_sha256": DECISION_SHA256, "schema_sha256": SCHEMA_SHA256,
               "folds": folds, "elapsed_seconds": time.monotonic() - start, "peak_memory_bytes": peak,
               "memory_method": method, "production_enabled": False}
    with (output / "verification.json").open("xb") as stream:
        stream.write(_json_bytes(receipt))
    print(f"B_CANDIDATE_PRODUCER=PASS receipt_sha256={sha256(_json_bytes(receipt))}")


def consume(source, expected_digest, release):
    if versions() != CONSUMER:
        raise ValueError("candidate consumer requires the exact ddos_env preprocessing stack")
    raw = (source / "verification.json").read_bytes()
    if sha256(raw) != expected_digest:
        raise ValueError("candidate producer receipt checksum differs")
    receipt = _strict_json(raw)
    if (receipt["scope"] != "generated_candidate_verification_only" or receipt["production_enabled"] is not False
            or receipt["producer_versions"] != PRODUCER or receipt["release"] != release
            or receipt["decision_sha256"] != DECISION_SHA256 or receipt["schema_sha256"] != SCHEMA_SHA256
            or set(receipt["folds"]) != {"1", "2", "3"}):
        raise ValueError("candidate bridge receipt identity differs")
    results = {}
    contract = load_contract(ROOT)
    for fold in (1, 2, 3):
        plan, _ = load_frozen_scope(ROOT, fold)
        producer = receipt["folds"][str(fold)]
        binding = bundle_binding(fold, plan, f"synthetic_fold_{fold}", producer["source_inventory_sha256"], release,
                                 rows=ROWS, chunk_size=CHUNK)
        with fixture(contract, plan) as (folder, support):
            states = load_generated_bundle(source / f"fold_{fold}", expected_digest=producer["bundle_sha256"],
                                           binding=binding, contract=contract, plan=plan, support=support)
            actual = validation_vectors(folder, contract, plan, states)
        for code, matrix in actual.items():
            expected = np.asarray(producer["expected_vectors"][code], dtype=np.float64)
            if expected.shape != matrix.shape:
                raise ValueError("candidate bridge oracle shape differs")
            np.testing.assert_allclose(matrix, expected, rtol=1e-12, atol=1e-12, equal_nan=False)
            results[f"fold_{fold}/{code}"] = {"vectors_compared": len(matrix),
                                              "max_absolute_error": float(np.max(np.abs(matrix - expected)))}
    return {"scope": "generated_candidate_cross_environment_verification_only", "versions": versions(),
            "producer_receipt_sha256": expected_digest, "comparisons": results, "production_enabled": False}


def verify_release(args):
    release = {"release_id": RELEASE, "source_commit_sha": args.commit, "archive_sha256": args.archive_sha,
               "manifest_sha256": args.manifest_sha, "file_index_sha256": args.index_sha}
    verify_project_import_origins(ROOT / "src")
    verify_release_archive(code_root=ROOT, archive_path=args.archive,
                           authorization={"release_id": RELEASE, "reviewed_commit_sha": args.commit,
                                          "release_archive_sha256": args.archive_sha,
                                          "release_manifest_sha256": args.manifest_sha,
                                          "release_file_index_sha256": args.index_sha},
                           expected_release_id=RELEASE, approved_release_id=RELEASE,
                           expected_commit_sha=args.commit, required_paths=VERIFY_PATHS,
                           approved_input_paths={}, strict_inventory=True)
    verify_candidate_contract(ROOT)
    return release


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    operation = parser.add_mutually_exclusive_group(required=True)
    for name in ("assert-closed", "real-data", "verify-release", "produce", "consume"):
        operation.add_argument(f"--{name}", action="store_true")
    parser.add_argument("--archive", type=Path)
    for name in ("commit", "archive-sha", "manifest-sha", "index-sha", "receipt-sha"):
        parser.add_argument(f"--{name}")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--generated-bundles", type=Path)
    args = parser.parse_args()
    if args.real_data:
        parser.error("production B acquisition is disabled before input or output access")
    if args.assert_closed:
        for boundary in (open_production_replay, load_production_artifact):
            try:
                boundary()
            except PermissionError:
                continue
            parser.error("production boundary failed to refuse")
        print("B_PRODUCTION_CLI=CLOSED B_SOURCE_ADAPTER=CLOSED B_PRODUCTION_LOADER=CLOSED")
        return
    if not all((args.archive, args.commit, args.archive_sha, args.manifest_sha, args.index_sha)):
        parser.error("reviewed archive, commit and three exact digests are required")
    if not args.verify_release and (args.output is None or args.output.exists() or args.output.resolve().is_relative_to(ROOT)):
        parser.error("new output outside the release tree is required")
    release = verify_release(args)
    if args.verify_release:
        print("B_CANDIDATE_RELEASE=PASS")
    elif args.produce:
        produce(args.output, release)
    else:
        if args.generated_bundles is None or not args.receipt_sha:
            parser.error("consumer requires the generated bundle parent and producer receipt SHA256")
        result = consume(args.generated_bundles, args.receipt_sha, release)
        with args.output.open("xb") as stream:
            stream.write(_json_bytes(result))
        print("B_CANDIDATE_CONSUMER=PASS")


if __name__ == "__main__":
    main()
