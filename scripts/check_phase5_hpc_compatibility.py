#!/usr/bin/env python3
"""Synthetic-only compatibility probe for Phase 5 audit and loader behavior.

Creates seven tiny CSV fixtures in a temporary directory, compares vectorized
aggregation with the scalar reference, and checks report schemas/conservation.
It never opens a dataset CSV or submits a job.
"""
from __future__ import annotations

import csv
import json
import platform
import sys
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from audit_completed_flow_support import (  # noqa: E402
    frame_records, frame_records_scalar_reference, load_manifests, make_routing, run, utc,
)


def check(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def main() -> int:
    check(sys.version_info >= (3, 11), f"Python 3.11+ required; found {sys.version.split()[0]}")
    check(tuple(int(x) for x in pd.__version__.split(".")[:2]) >= (1, 5), f"pandas 1.5+ required; found {pd.__version__}")
    check(tuple(int(x) for x in np.__version__.split(".")[:2]) >= (1, 24), f"NumPy 1.24+ required; found {np.__version__}")

    manifests = load_manifests(ROOT / "configs/splits/approved_candidates")
    routing = make_routing(manifests[0], utc("2018-11-04T00:00:00Z"))
    fixture = pd.DataFrame({
        "Timestamp": [
            "2018-11-03T09:15:00Z",  # fit inclusive start, zero duration
            "2018-11-03T09:54:59Z",  # flow completion at fit exclusive end
            "2018-11-03T09:55:00Z",  # embargo priority
            "2018-11-03T16:00:00Z",  # outer diagnostic
            "bad-timestamp",
        ],
        "Flow Duration": [0, 1_000_000, 0, 0, 0],
        "Label": ["BENIGN", "LDAP", "MSSQL", "UDP", "BENIGN"],
    })
    vector = frame_records(fixture, routing, "BENIGN", {"LDAP", "MSSQL", "UDP"})
    scalar = frame_records_scalar_reference(fixture, routing, "BENIGN", {"LDAP", "MSSQL", "UDP"})
    check(vector == scalar, "vectorized aggregate differs from scalar reference on edge fixture")

    with tempfile.TemporaryDirectory(prefix="ddos_phase5_compat_") as tmp:
        tmp_path = Path(tmp)
        source = tmp_path / "dataset/CSV-03-11/03-11"
        source.mkdir(parents=True)
        sample = pd.DataFrame({
            "  Timestamp ": fixture["Timestamp"],
            "Flow  Duration": fixture["Flow Duration"],
            " Label ": fixture["Label"],
        })
        files = ["LDAP.csv", "MSSQL.csv", "NetBIOS.csv", "Portmap.csv", "Syn.csv", "UDP.csv", "UDPLag.csv"]
        for filename in files:
            sample.to_csv(source / filename, index=False)
        output = tmp_path / "reports/compatibility_probe"
        args = Namespace(
            dataset_root=str(tmp_path / "dataset"),
            manifest_dir=str(ROOT / "configs/splits/approved_candidates"),
            feature_config=str(ROOT / "configs/data/protocol_a_binary.json"),
            schema_file=str(ROOT / "reports/dataset/phase5/completed_flow_support_schema_v1.json"),
            output_dir=str(output), run_id="synthetic_hpc_compatibility", chunksize=2,
        )
        run_status = run(args)
        partial_path = output / "partial_error.log"
        details = partial_path.read_text(encoding="utf-8") if partial_path.exists() else ""
        check(run_status == 0, f"synthetic seven-file audit did not complete: {details}")
        summary = json.loads((output / "audit_summary.json").read_text(encoding="utf-8"))
        check(summary["gate_evidence_status"] == "audit_complete_owner_review_required_not_gate_approved", "wrong evidence status")
        check(all(fold["conserved"] and all(fold["checks"].values()) for fold in summary["row_conservation_by_fold"].values()), "row/class/raw-label conservation failed")
        with (output / "support_before_after.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        keys = [(r["fold_id"], r["partition"], r["support_type"], r["label"]) for r in rows]
        check(len(keys) == len(set(keys)), "duplicate support output keys")
        check(any(r["partition"] == "outer_validation" and r["after_rows"] not in ("", "NA") for r in rows), "outer diagnostic support missing")

    # Exercises the actual Protocol A iterator, fit/transform eligibility guards,
    # policy fingerprints, audit parity, chunk invariance, and safety gates.
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests" / "data_pipeline"))
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    check(result.wasSuccessful(), "full synthetic data-pipeline suite failed")

    print(f"Phase 5 synthetic HPC compatibility: PASS")
    print(f"Python {sys.version.split()[0]} | pandas {pd.__version__} | NumPy {np.__version__} | {platform.platform()}")
    print("Checks: vector/scalar nanosecond parity, exact boundaries, loader/audit parity, fit/transform eligibility, artifact fingerprints, chunk invariance, December and pending-manifest rejection, seven-file aggregate fixture")
    print("No real dataset files read; no preprocessing fit; no model training; no job submitted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
