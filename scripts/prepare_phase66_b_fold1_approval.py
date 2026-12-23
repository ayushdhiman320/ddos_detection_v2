#!/usr/bin/env python3
"""Bind only the owner-approved Fold 1 run on HPC, without reading CSV contents."""
import argparse
from dataclasses import replace
import os
from pathlib import Path
import subprocess
import sys

RELEASE = {
    "release_id": "phase66_b_production_activation_v1",
    "source_commit_sha": "5175b0bb27ff4d0c230be5d8c19e300640740388",
    "archive_sha256": "9c21f38e3a937d763a073fc4e355e187a471d52f5f87da1c144efd12f1278b85",
    "manifest_sha256": "2608eb8f52485f77c49d5966daaa660a3a5ef532a5f217bcf5f7a466d74c191f",
    "file_index_sha256": "95a068b8a0b7b4a76caccbd4ba1a460ef96e31ab9a0583344b921d0d29d39ff1",
}
REVIEW_COMMIT = "fb15c2c7e4f1ce7b74822db0803062d3da7d3b94"
FREEZE_SPEC_SHA = "519e783cf2bf1fcad756d6546f20867aef80104f9dabe7f4b72cd2419d5377ce"
FOLD1_PROPOSAL_SHA = "13afdbcd4f76b95621fa2c3b3b0316310058b860383975f8af54fc2772d654dc"
RUN_ID = "phase66_b_fold1_acquisition_001"


def prepare(args):
    if os.name != "posix" or not sys.platform.startswith("linux"):
        raise ValueError("run approval requires the target Linux context")
    root = args.release_root.resolve(strict=True)
    sys.path.insert(0, str(root / "src"))
    from ddos_detection_v2.data import phase66_b_activation as activation
    from ddos_detection_v2.data.phase66_representation import _json_bytes, _strict_json, sha256

    activation.require(activation.PRODUCER == {"python": sys.version.split()[0], "numpy": activation.np.__version__,
                                                 "pandas": activation.pd.__version__}, "use the verified producer environment")
    release = {**RELEASE, "archive_path": str(args.archive.resolve(strict=True)), "extracted_tree": str(root)}
    activation.verify_release(root, release)
    project = activation.canonical(args.project_root)
    out = project / "artifacts/phase66_b" / RUN_ID
    approval = activation.canonical(args.approval_path)
    context = activation.Context(release, 1, RUN_ID, args.dataset_root, str(project), str(out), args.lustre_mount,
                                 args.freeze_path, args.freeze_sha, str(approval), "0" * 64, args.source_metadata_sha)
    freeze_expected, run, _, _ = activation.bindings(root, context)
    freeze_raw = activation.read_private(Path(context.freeze_path))
    activation.check_record(freeze_raw, context.freeze_sha256, freeze_expected)
    freeze = _strict_json(freeze_raw)
    activation.require(freeze["decision_reference"] == f"Owner-approved operational freeze {REVIEW_COMMIT} spec SHA256 {FREEZE_SPEC_SHA}",
                       "private freeze decision reference differs from the approved public review")
    activation.require(run["expected_fit_support"]["eligible_rows"] == 5_144 and not out.exists() and not approval.exists(),
                       "Fold 1 fit support differs or the run/approval path already exists")
    mount = Path(context.lustre_mount)
    activation.require(mount.stat().st_dev == out.parent.stat().st_dev, "output is on a different quota filesystem")
    principal = subprocess.check_output(["id", "-un"], text=True, timeout=30).strip()
    activation.require(bool(principal), "cannot identify the quota principal")
    df = subprocess.check_output(["df", "-k", "--output=avail", str(out.parent)], text=True, timeout=30)
    quota = subprocess.check_output(["lfs", "quota", "-u", principal, str(mount)], text=True, timeout=30)
    activation.check_storage(out.parent, quota_probe=(df, quota, str(mount)))
    activation.require(activation.source_metadata(Path(context.dataset_root)) == args.source_metadata_sha,
                       "November stat inventory changed")
    review = {key: freeze[key] for key in ("reviewed_by", "reviewed_at_utc")}
    run_ref = f"Owner-approved Fold 1 only {REVIEW_COMMIT} proposal SHA256 {FOLD1_PROPOSAL_SHA}"
    raw = _json_bytes({**run, **review, "decision_reference": run_ref})
    complete = replace(context, approval_sha256=sha256(raw))
    activation.check_record(raw, complete.approval_sha256, run)
    fd = os.open(approval, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
    activation.cli_preflight(root, complete)
    print(complete.approval_sha256)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("release-root", "archive"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    for name in ("project-root", "dataset-root", "lustre-mount", "freeze-path", "freeze-sha", "approval-path", "source-metadata-sha"):
        parser.add_argument(f"--{name}", required=True)
    prepare(parser.parse_args())
