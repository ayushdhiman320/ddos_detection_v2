#!/usr/bin/env python3
"""Run one synthetic binary model verification or consolidate its saved metrics."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))

from ddos_detection_v2.data.binary_evaluation import summarize_folds
from ddos_detection_v2.data.binary_ml import refuse_real_training, run_generated_estimator
from ddos_detection_v2.data.binary_sequences import refuse_real_sequences
from ddos_detection_v2.data.phase66_representation import SCHEMA_SHA256

MODELS = ("ML1","ML2","ML3","DL1","DL2")


def consolidate(inputs):
    groups = {model:[] for model in MODELS}
    for file in inputs:
        result = json.loads(file.read_bytes())
        if (result["scope"] != "generated_synthetic_software_verification"
                or result["representation_sha256"] != SCHEMA_SHA256):
            raise ValueError("only current Representation B generated verification reports are accepted")
        groups[result["model_id"]].append(result)
    return {model:summarize_folds(rows) for model,rows in groups.items()}


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--synthetic",action="store_true")
    mode.add_argument("--assert-real-disabled",action="store_true")
    mode.add_argument("--real-data",action="store_true")
    mode.add_argument("--summarize",nargs="+",type=Path)
    cli.add_argument("--model",choices=MODELS)
    cli.add_argument("--output-dir",type=Path)
    args = cli.parse_args(argv)
    if args.real_data:
        cli.error("real binary model and temporal source execution are disabled")
    if args.assert_real_disabled:
        for gate in (refuse_real_training,refuse_real_sequences):
            try:
                gate()
            except PermissionError:
                continue
            cli.error("expected independent real execution refusal")
        print("BINARY_TRAINING_GATE=CLOSED PHASE9_REAL_SEQUENCE_GATE=CLOSED")
        return 0
    if args.summarize:
        print(json.dumps(consolidate(args.summarize),indent=2,allow_nan=False))
        return 0
    if args.model is None or args.output_dir is None:
        cli.error("--synthetic requires --model and a new --output-dir")
    if args.model.startswith("ML"):
        result = run_generated_estimator(args.model,args.output_dir)
    else:
        from ddos_detection_v2.data.binary_dl import DLConfig, run_generated_dl
        result = run_generated_dl(DLConfig(args.model),args.output_dir)
    print(json.dumps({key:result[key] for key in ("model_id","status","scope","resource_usage")}))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
