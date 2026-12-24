#!/usr/bin/env python3
"""Verify the candidate or handle one explicitly approved Protocol A pilot unit."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ddos_detection_v2.data.learner_activation import RELEASE, run_authorized, verify_release, verify_result, versions, TARGET
from ddos_detection_v2.data.learner_approval import (
    expected_production_acceptance, learner_binding, verify_learner_grant, verify_production_acceptance,
)
from ddos_detection_v2.data.learner_batch_review import plan_learner_waves
from ddos_detection_v2.data.phase66_b_activation import read_private
from ddos_detection_v2.data.phase66_representation import _strict_json


def records(unit):
    unit = unit.resolve(strict=True)
    request = _strict_json(read_private(unit / "request.json"))

    def load(stem):
        return (read_private(unit / f"{stem}.json"), read_private(unit / f"{stem}.sha256").decode("ascii").strip())

    return request, lambda: load("learner_approval"), lambda: load("acquisition_acceptance")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    for name in ("verify-release", "binding", "preflight", "execute", "verify-result", "wave-plan"):
        mode.add_argument(f"--{name}", action="store_true")
    parser.add_argument("--archive", required=True, type=Path)
    for name in ("commit", "archive-sha", "manifest-sha", "index-sha"):
        parser.add_argument(f"--{name}", required=True)
    parser.add_argument("--unit", type=Path, action="append")
    parser.add_argument("--cpus", type=int)
    parser.add_argument("--ram-gib", type=int)
    args = parser.parse_args()
    identity = {"release_id": RELEASE, "commit": args.commit, "archive_sha256": args.archive_sha,
                "manifest_sha256": args.manifest_sha, "file_index_sha256": args.index_sha}
    archive = args.archive.resolve(strict=True)
    verify_release(ROOT, archive, identity)
    if args.verify_release:
        print(json.dumps({"status": "verified_release", "identity": identity, "software": versions(),
                          "target_versions_match": versions() == TARGET}, sort_keys=True))
        return
    if not args.unit or (not args.wave_plan and len(args.unit) != 1):
        parser.error("exactly one unit directory is required outside wave planning")
    units = [records(path) for path in args.unit]
    if any(request["learner_release"] != identity for request, _, _ in units):
        parser.error("unit release identity differs from the verified candidate")
    if args.wave_plan:
        report = plan_learner_waves(ROOT, [{"request": r, "learner_grant": g(), "production_acceptance": a()}
                                           for r, g, a in units], available_cpus=args.cpus, available_ram_gib=args.ram_gib)
    else:
        request, approval, receipt = units[0]
        if args.binding:
            binding = learner_binding(ROOT, **request)
            report = {"binding": binding,
                      "review_template": {**expected_production_acceptance(binding), "accepted": False,
                                          "complete_bundle_verified": False}}
        elif args.verify_result:
            binding = learner_binding(ROOT, **request)
            approved = verify_learner_grant(*approval(), binding)
            accepted = verify_production_acceptance(*receipt(), binding)
            report = verify_result(request["output_dir"], model=request["model"], fold=request["fold"],
                                   run_id=request["run_id"], expected_release=identity)
            expected = binding["expected_validation"]
            labels = {"BENIGN": expected["eligible_binary_class_rows"]["BENIGN"],
                      **expected["eligible_raw_attack_label_rows"]}
            if (report["learner_approval_sha256"] != approved or report["acquisition_acceptance_sha256"] != accepted
                    or report["preprocessing"] != binding["preprocessing"] or report["sample_support"] != binding["fit_quotas"]
                    or report["validation_support"] != labels or report["metrics"]["threshold"] != binding["attack_threshold"]
                    or report["split_intervals_sha256"] != binding["split_intervals_sha256"]):
                parser.error("result evidence does not match exact approved provenance or frozen support")
        else:
            report = run_authorized(ROOT, archive, request, approval, receipt, execute=args.execute)
    print(json.dumps(report, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
