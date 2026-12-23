#!/usr/bin/env python3
"""Single-operation candidate CLI for the separately approved Fold 3 confirmation."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ddos_detection_v2.data.phase66_fold3_activation import (
    RELEASE_ID, cli_preflight, expected_binding, inventory_metadata, run_authorized, verify_release,
)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    for name in ("verify-release", "inventory-metadata", "describe-binding", "real-data"):
        mode.add_argument("--" + name, action="store_true")
    for name in ("archive", "commit", "archive-sha", "manifest-sha", "index-sha"):
        cli.add_argument("--" + name, required=True)
    for name in ("dataset-root", "output-dir", "project-root", "lustre-mount", "run-id",
                 "approval-path", "source-inventory-sha256"):
        cli.add_argument("--" + name)
    args = cli.parse_args(argv)
    release = {"release_id": RELEASE_ID, "source_commit_sha": args.commit, "archive_sha256": args.archive_sha,
               "manifest_sha256": args.manifest_sha, "file_index_sha256": args.index_sha,
               "archive_path": str(Path(args.archive).resolve()), "extracted_tree": str(ROOT.resolve())}
    if args.verify_release:
        verify_release(ROOT, release)
        print("FOLD3_ACTIVATION_RELEASE_BYTES=PASS")
        return 0
    if args.inventory_metadata:
        verify_release(ROOT, release)
        if not args.dataset_root:
            cli.error("metadata-only inventory requires a dataset root")
        print(inventory_metadata(args.dataset_root))
        return 0
    fields = ("dataset_root", "output_dir", "project_root", "lustre_mount", "run_id",
              "approval_path", "source_inventory_sha256")
    context = {key: getattr(args, key) for key in fields}
    if not all(context.values()):
        cli.error("complete immutable run context is required")
    context["release"] = release
    if args.describe_binding:
        verify_release(ROOT, release)
        print(json.dumps({"review_only_required_binding": expected_binding(ROOT, context),
                          "valid_run_approval": False}, indent=2))
        return 0
    approval_sha = cli_preflight(ROOT, context)
    return run_authorized(ROOT, context, cli_approval_sha=approval_sha)


if __name__ == "__main__":
    raise SystemExit(main())
