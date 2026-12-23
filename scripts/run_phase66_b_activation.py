#!/usr/bin/env python3
"""Versioned B activation gate. Never writes or grants owner authorization."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ddos_detection_v2.data.phase66_b_activation import (
    RELEASE, Context, acquire_authorized, cli_preflight, load_authorized, source_metadata, verify_release,
)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    for name in ("verify-release", "inventory-metadata", "acquire", "verify-artifact"):
        modes.add_argument(f"--{name}", action="store_true")
    for name in ("archive", "commit", "archive-sha", "manifest-sha", "index-sha"):
        parser.add_argument(f"--{name}", required=True)
    fields = ("run_id", "dataset_root", "project_root", "output_dir", "lustre_mount", "freeze_path", "freeze_sha256",
              "approval_path", "approval_sha256", "source_metadata_sha256")
    for name in fields:
        parser.add_argument("--" + name.replace("_", "-"))
    parser.add_argument("--fold", choices=(1, 2, 3), type=int)
    parser.add_argument("--model", choices=("ML1", "ML2", "ML3"))
    parser.add_argument("--bundle-sha256")
    parser.add_argument("--inventory-sha256")
    args = parser.parse_args(argv)
    release = {"release_id": RELEASE, "source_commit_sha": args.commit, "archive_sha256": args.archive_sha,
               "manifest_sha256": args.manifest_sha, "file_index_sha256": args.index_sha,
               "archive_path": str(Path(args.archive).resolve()), "extracted_tree": str(ROOT.resolve())}
    try:
        if args.verify_release:
            verify_release(ROOT, release)
            print("B_ACTIVATION_RELEASE=PASS")
            return
        if args.inventory_metadata:
            if not args.dataset_root:
                parser.error("metadata probe requires the canonical dataset root")
            verify_release(ROOT, release)
            print(source_metadata(Path(args.dataset_root)))
            return
        supplied = {key: getattr(args, key) for key in fields}
        if not args.fold or not all(supplied.values()):
            parser.error("explicit operational freeze and exact run authorization context are required")
        context = Context(release, args.fold, **supplied)
        if args.verify_artifact:
            load_authorized(ROOT, context, args.model, expected_bundle_sha256=args.bundle_sha256,
                            expected_inventory_sha256=args.inventory_sha256)
            print("B_PRODUCTION_ARTIFACT=PASS")
        else:
            cli_preflight(ROOT, context)
            digest = acquire_authorized(ROOT, context)
            print(f"B_PRODUCTION_ACQUISITION_COMPLETE bundle_sha256={digest}")
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f"B_ACTIVATION_REFUSED: {exc}\n")


if __name__ == "__main__":
    main()
