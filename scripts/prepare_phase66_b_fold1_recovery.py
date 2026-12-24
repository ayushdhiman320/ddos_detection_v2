#!/usr/bin/env python3
"""Prepare the exact Fold 1 retry approval after a policy check and live preflight."""
import argparse
from dataclasses import replace
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import NamedTemporaryFile

from prepare_phase66_b_fold1_approval import FREEZE_SPEC_SHA, RELEASE, REVIEW_COMMIT

RUN_ID = "phase66_b_fold1_acquisition_002"
STAGE = "phase66_b_fold1_operator_v2"


def prepare(args):
    if not args.confirm_resubmission_permitted:
        raise ValueError("confirm that current cluster policy permits resubmission and no administrative prohibition is known")
    if os.name != "posix" or not sys.platform.startswith("linux"):
        raise ValueError("retry preparation requires the target Linux context")
    reviewer = args.reviewed_by.strip()
    if not reviewer or not reviewer.isprintable() or len(reviewer) > 300:
        raise ValueError("supply the actual person recording the owner approval")

    stage = Path.home().resolve(strict=True) / STAGE
    if not stage.is_dir() or stage.is_symlink() or stage.stat().st_uid != os.geteuid() or stage.stat().st_mode & 0o077:
        raise ValueError("a canonical owner-only retry stage is required")
    root = stage / RELEASE["release_id"]
    archive = stage / f'{RELEASE["release_id"]}.zip'
    freeze_path = stage / "phase66_b_operational_freeze_v1.json"
    approval = stage / f"{RUN_ID}.json"
    protected_names = (approval.name, "fold1_submission_claim", "fold1_job_id.txt",
                       "fold1_application_direct.log", "fold1_pbs_stageout.log")
    if any(os.path.lexists(stage / name) for name in protected_names):
        raise FileExistsError("retry state already exists; preserve it for review")

    sys.path.insert(0, str(root / "src"))
    from ddos_detection_v2.data import phase66_b_activation as activation
    from ddos_detection_v2.data.phase66_representation import _json_bytes, _strict_json, sha256

    activation.require(activation.PRODUCER == {"python": sys.version.split()[0], "numpy": activation.np.__version__,
                                                 "pandas": activation.pd.__version__}, "use the verified producer environment")
    release = {**RELEASE, "archive_path": str(archive), "extracted_tree": str(root)}
    activation.verify_release(root, release)
    project = activation.canonical(args.project_root)
    out = project / "artifacts/phase66_b" / RUN_ID
    activation.require(not os.path.lexists(out), "retry output already exists")
    context = activation.Context(release, 1, RUN_ID, args.dataset_root, str(project), str(out), args.lustre_mount,
                                 str(freeze_path), args.freeze_sha, str(approval), "0" * 64, args.source_metadata_sha)
    freeze_expected, run, _, _ = activation.bindings(root, context)
    freeze_raw = activation.read_private(freeze_path)
    activation.check_record(freeze_raw, args.freeze_sha, freeze_expected)
    freeze = _strict_json(freeze_raw)
    activation.require(freeze["decision_reference"] == f"Owner-approved operational freeze {REVIEW_COMMIT} spec SHA256 {FREEZE_SPEC_SHA}",
                       "private freeze differs from the approved D074 review")
    activation.require(run["expected_fit_support"]["eligible_rows"] == 5_144 and run["source_rows"] == 20_364_525
                       and run["source_passes"] == 2 and run["chunk_size"] == 20_000
                       and run["resources"] == activation.RESOURCES, "unexpected Fold 1 support or execution settings")

    queue = subprocess.check_output(["qstat", "-Qf", "workq"], text=True, timeout=30)
    activation.require(all(re.findall(rf"^\s*{field}\s*=\s*(\S+)\s*$", queue, re.M) == ["True"]
                           for field in ("enabled", "started")), "workq must be enabled and started")
    mount = Path(context.lustre_mount)
    activation.require(mount.stat().st_dev == out.parent.stat().st_dev, "output is on a different quota filesystem")
    principal = subprocess.check_output(["id", "-un"], text=True, timeout=30).strip()
    activation.require(bool(principal), "cannot identify the quota principal")
    df = subprocess.check_output(["df", "-k", "--output=avail", str(out.parent)], text=True, timeout=30)
    quota = subprocess.check_output(["lfs", "quota", "-u", principal, str(mount)], text=True, timeout=30)
    activation.check_storage(out.parent, quota_probe=(df, quota, str(mount)))
    activation.require(activation.source_metadata(Path(context.dataset_root)) == args.source_metadata_sha,
                       "November stat inventory changed")

    record = {**run, "reviewed_by": reviewer, "reviewed_at_utc": args.reviewed_at_utc,
              "decision_reference": f"Owner approved one controlled PBS retry: {RUN_ID}. "
                                    "Operator confirmed current cluster policy permits resubmission "
                                    "and no administrative prohibition is known."}
    raw = _json_bytes(record)
    complete = replace(context, approval_sha256=sha256(raw))
    activation.check_record(raw, complete.approval_sha256, run)
    activation.require(activation.read_private(freeze_path) == freeze_raw and not os.path.lexists(out),
                       "freeze or output state changed during preparation")
    # A same-directory hard link makes the complete, owner-only record visible exclusively.
    with NamedTemporaryFile(dir=stage, prefix=".retry-approval-") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
        os.link(stream.name, approval)
    activation.cli_preflight(root, complete)
    print(complete.approval_sha256)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project-root", "dataset-root", "lustre-mount", "freeze-sha", "source-metadata-sha",
                 "reviewed-by", "reviewed-at-utc"):
        parser.add_argument(f"--{name}", required=True)
    parser.add_argument("--confirm-resubmission-permitted", action="store_true", required=True,
                        help="Attest that current cluster policy permits resubmission and there is no known administrative prohibition.")
    prepare(parser.parse_args())
