#!/usr/bin/env python3
"""Create nine immutable private requests from an operator-supplied evidence inventory."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ddos_detection_v2.data.binary_ml import MODELS, SEED
from ddos_detection_v2.data.learner_activation import RELEASE, verify_release
from ddos_detection_v2.data.learner_approval import ACQUISITION_ARCHIVE_SHA, learner_binding
from ddos_detection_v2.data.phase66_b_activation import read_private
from ddos_detection_v2.data.phase66_representation import _json_bytes, _strict_json


def plan(inventory):
    if set(inventory["folds"]) != {"1", "2", "3"}:
        raise ValueError("declare all three independently reviewed fold inventories")
    requests = {}
    for fold in (1, 2, 3):
        data = inventory["folds"][str(fold)]
        if set(data["models"]) != set(MODELS):
            raise ValueError("every fold requires three model-bound artifacts")
        for model in MODELS:
            member = data["models"][model]
            run = f"d075_pilot_{model.lower()}_fold{fold}_001"
            request = {"model": model, "fold": fold, "run_id": run, "learner_release": inventory["learner_release"],
                       "source_root": inventory["source_root"],
                       "output_dir": f'{inventory["result_root"]}/{model}/fold_{fold}/{SEED}/{run}',
                       "preprocessing": {"model": model, "fold": fold, "artifact_sha256": member["artifact_sha256"],
                                         "acquisition_release_archive_sha256": ACQUISITION_ARCHIVE_SHA,
                                         **{k: data[k] for k in ("bundle_sha256", "source_inventory_sha256",
                                                                 "acquisition_approval_sha256")}},
                       "execution": {"artifact_path": member["artifact_path"], "lustre_mount": inventory["lustre_mount"],
                                     "source_metadata_sha256": data["source_metadata_sha256"]}}
            binding = learner_binding(ROOT, **request)
            requests[run] = (request, binding["model_preset"]["resources"])
    return requests


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", required=True, type=Path)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    inventory = _strict_json(read_private(args.inventory))
    if inventory["learner_release"]["release_id"] != RELEASE:
        parser.error("wrong learner candidate release")
    verify_release(ROOT, args.archive.resolve(strict=True), inventory["learner_release"])
    target = args.output.resolve()
    if target.is_relative_to(ROOT) or target.is_relative_to(Path(inventory["source_root"])):
        parser.error("unit planning must be outside the release and source paths")
    requests = plan(inventory)
    target.mkdir(mode=0o700, exist_ok=False)
    for run, (request, _) in requests.items():
        directory = target / run
        directory.mkdir(mode=0o700)
        with (directory / "request.json").open("xb") as stream:
            stream.write(_json_bytes(request))
        (directory / "request.json").chmod(0o600)
    print(json.dumps({run: resources for run, (_, resources) in requests.items()}, sort_keys=True))


if __name__ == "__main__":
    main()
