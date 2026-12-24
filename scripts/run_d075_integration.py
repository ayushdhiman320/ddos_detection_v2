#!/usr/bin/env python3
"""Exercise D075 generated integration and export the authorized taxonomy inventory."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ddos_detection_v2.data.binary_batch import GeneratedBatchReplay, publish_generated_batch, summarize_generated_units
from ddos_detection_v2.data.binary_evaluation import fold_metric_table
from ddos_detection_v2.data.binary_sequences import refuse_real_sequences
from ddos_detection_v2.data.learner_approval import refuse_unactivated_learner
from ddos_detection_v2.data.phase66_acquisition import load_frozen_scope
from ddos_detection_v2.data.phase66_b_candidate import CandidateReplay, fit_shared_generated
from ddos_detection_v2.data.phase66_representation import _save_new_artifact, load_contract
from ddos_detection_v2.data.protocol_b_review import refuse_protocol_b, taxonomy_review, write_provisional_mapping
from run_phase66_b_candidate import fixture


def run_batch(output, fold, model=None):
    contract = load_contract(ROOT)
    plan, _ = load_frozen_scope(ROOT, fold)
    with fixture(contract, plan) as (source, support):
        with TemporaryDirectory(prefix="d075-batch-artifacts-") as directory:
            replay = CandidateReplay(source, contract, plan, support, 73)
            documents = fit_shared_generated(contract, plan, replay)
            paths = {code: _save_new_artifact(Path(directory) / code, doc) for code, doc in documents.items()
                     if model is None or code == model}
            return publish_generated_batch(output, GeneratedBatchReplay(source, contract, plan, support, 127),
                                           paths, fold=fold, model=model)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    for option in ("synthetic-batch", "synthetic-summary", "taxonomy-review", "taxonomy-mapping",
                   "real-ml", "real-sequences", "real-protocol-b"):
        mode.add_argument(f"--{option}", action="store_true")
    cli.add_argument("--fold", type=int, choices=(1, 2, 3))
    cli.add_argument("--model", choices=("ML1", "ML2", "ML3"))
    cli.add_argument("--run-id")
    cli.add_argument("--output", type=Path)
    cli.add_argument("--unit", nargs=3, action="append", metavar=("OUTPUT_DIR", "FOLD", "MODEL_OR_ALL"))
    args = cli.parse_args()
    for flag, gate in ((args.real_ml, refuse_unactivated_learner), (args.real_sequences, refuse_real_sequences),
                       (args.real_protocol_b, refuse_protocol_b)):
        if flag:
            try:
                gate()
            except PermissionError as exc:
                cli.error(str(exc))
    if args.output is None or args.output.exists():
        cli.error("a new output path is required")
    if args.run_id is not None or (args.model is not None and not args.synthetic_batch):
        cli.error("a model can select a generated unit; real run identities remain closed")
    if args.synthetic_summary:
        if not args.unit:
            cli.error("a complete generated summary requires --unit OUTPUT_DIR FOLD MODEL_OR_ALL")
        try:
            units = [(Path(path), int(fold), None if model == "all" else model) for path, fold, model in args.unit]
            summary = summarize_generated_units(units, require_complete=True)
        except (ValueError, OSError) as exc:
            cli.error(str(exc))
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump({"scope": "generated_synthetic_software_verification",
                       "by_model": summary, "fold_metric_table": list(fold_metric_table(summary))},
                      stream, indent=2, allow_nan=False)
            stream.write("\n")
    elif args.unit:
        cli.error("--unit only applies to --synthetic-summary")
    elif args.taxonomy_review:
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(taxonomy_review(), stream, indent=2)
            stream.write("\n")
    elif args.taxonomy_mapping:
        write_provisional_mapping(args.output)
    else:
        if args.fold is None:
            cli.error("a generated fold identifier is required")
        print(json.dumps(run_batch(args.output, args.fold, args.model), indent=2))


if __name__ == "__main__":
    main()
