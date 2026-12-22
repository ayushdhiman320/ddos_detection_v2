#!/usr/bin/env python3
"""Run both closed Phase 6.6 paths against newly generated in-process fixtures."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import platform
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from run_phase66_synthetic import SOURCE_NAMES, TARGET_VERSIONS, _write_fixture
from ddos_detection_v2.data.phase64_runtime import peak_memory
from ddos_detection_v2.data.phase66_acquisition import (
    SOURCE_ALLOWLIST, _BoundRows, _fit_bound_generated, claim_output, load_frozen_scope, refuse_production_fit,
)
from ddos_detection_v2.data.phase66_fold3_confirmation import PAIRS, _confirm_bound_generated, refuse_real_confirmation
from ddos_detection_v2.data.phase66_representation import _load_artifact, _save_new_artifact, load_contract, sha256

OPERATIONS = ("representation_b_fit", "fold3_descriptive_confirmation")


def _fixture(folder, contract, plan, rows):
    paths = _write_fixture(folder, contract, plan, rows)
    # Known constructed alias pairs test confirmation without historical values.
    for path in paths:
        with path.open(encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            headers = reader.fieldnames
            active = list(reader)
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            for row in active:
                for left, right in PAIRS:
                    row[left] = row[right]
                writer.writerow(row)
    for relative in SOURCE_ALLOWLIST:
        path = folder / relative
        if not path.exists():
            with path.open("x",encoding="utf-8",newline="") as f:
                csv.writer(f).writerow(headers)
    cases = ("inner_fit", "inner_fit", "inner_fit", "inner_fit", "embargo",
             "inner_validation", "inner_validation", "inner_fit", "inner_fit", "inner_fit")
    counts = {part: Counter() for part in ("inner_fit", "inner_validation", "embargo")}
    for i in range(rows):
        case = i % 10
        part = cases[case]
        label = "BENIGN" if (i // 10) % 3 == 0 else SOURCE_NAMES[i % 2].removesuffix(".csv")
        counts[part]["assigned"] += 1
        if case in (0, 1, 2, 5, 6):
            counts[part]["eligible"] += 1
            counts[part]["BENIGN" if label == "BENIGN" else "ATTACK"] += 1
            if label != "BENIGN":
                counts[part][f"raw:{label}"] += 1
    return {"fold_id":plan.fold_id,"reference_id":"generated_fixture_independent_case_counts","partitions":{
        part: {"assigned_rows":ctr["assigned"],"eligible_rows":ctr["eligible"],
               "excluded_rows":ctr["assigned"]-ctr["eligible"],
               "eligible_binary_class_rows":{x:ctr[x] for x in ("BENIGN","ATTACK") if ctr[x]},
               "eligible_raw_attack_label_rows":{l[4:]:n for l,n in ctr.items() if l.startswith("raw:")}}
        for part,ctr in counts.items()}}


def run_fixture(operation, output, *, rows=3000, chunk_size=137):
    if operation not in OPERATIONS or not 510 <= rows <= 5000 or not 1 <= chunk_size <= 20000:
        raise ValueError("unsupported synthetic operation, rows or chunk size")
    out = claim_output(Path(output).resolve())
    contract = load_contract(ROOT)
    plan, _ = load_frozen_scope(ROOT, 3 if operation == OPERATIONS[1] else 2)
    start = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="phase66-path-") as d:
        folder = Path(d).resolve()
        support = _fixture(folder, contract, plan, rows)
        replay = _BoundRows(folder, contract, plan, support, chunk_size)
        if operation == OPERATIONS[0]:
            doc = _fit_bound_generated(contract, plan,"Logistic Regression",replay)
            path = _save_new_artifact(out/"artifact", doc)
            _, state, scale = _load_artifact(path, contract, plan,"Logistic Regression",replay.inventory)
            detail = {"artifact_sha256":sha256(path.read_bytes()),"fit_rows":state.fit_row_count,
                      "reference_positive_n":scale.positive_n,"reference_scale":scale.value}
        else:
            doc = _confirm_bound_generated(contract, plan, replay)
            pending = out/".confirmation.pending"
            with pending.open("x",encoding="utf-8",newline="\n") as f:
                json.dump(doc,f,indent=2,allow_nan=False); f.write("\n")
            target = out/"confirmation.json"
            pending.rename(target)
            detail = {"report_sha256":sha256(target.read_bytes()),"pair_observations":len(doc["redundancy_pair_seed"]),
                      "classification":doc["classification"]}
    peak, metric = peak_memory()
    summary = {"scope":"generated_synthetic_only","operation":operation,"fold_id":plan.fold_id,
               "real_execution_enabled":False,"source_passes":replay.passes,"fixture_rows":rows,
               "chunk_size":chunk_size,"elapsed_seconds":time.perf_counter()-start,"peak_memory_bytes":peak,
               "memory_method":metric,**detail}
    with (out/"verification.json").open("x",encoding="utf-8",newline="\n") as f:
        json.dump(summary,f,indent=2,allow_nan=False);f.write("\n")
    return summary


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--operation",choices=OPERATIONS,required=True)
    modes=parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--assert-real-disabled",action="store_true")
    modes.add_argument("--real-data",action="store_true")
    modes.add_argument("--synthetic",action="store_true")
    parser.add_argument("--output-dir",type=Path)
    parser.add_argument("--require-target-versions",action="store_true")
    args=parser.parse_args(argv)
    gate=refuse_production_fit if args.operation==OPERATIONS[0] else refuse_real_confirmation
    if args.real_data:
        parser.error("real-data execution is disabled at the CLI")
    if args.assert_real_disabled:
        try:
            gate()
        except PermissionError:
            print(f"{args.operation}: CLI and adapter real-data gates CLOSED")
            return 0
        parser.error("real-data adapter did not refuse")
    if args.output_dir is None:
        parser.error("--synthetic requires a new --output-dir")
    if args.require_target_versions:
        import pandas as pd
        import numpy as np
        if (platform.python_version(),pd.__version__,np.__version__) != TARGET_VERSIONS:
            parser.error("Python, pandas or NumPy version differs from the target contract")
    print(json.dumps(run_fixture(args.operation,args.output_dir)))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
