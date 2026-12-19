#!/usr/bin/env python3
"""Verify the exact Phase 6.4 package and extraction with independently supplied digests."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ddos_detection_v2.data.phase64_release import RELEASE_ID, check_release


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--archive-sha", required=True)
    parser.add_argument("--manifest-sha", required=True)
    parser.add_argument("--index-sha", required=True)
    args = parser.parse_args()
    binding = {
        "release_id": RELEASE_ID, "reviewed_commit_sha": args.source_commit,
        "release_archive_sha256": args.archive_sha, "release_manifest_sha256": args.manifest_sha,
        "release_file_index_sha256": args.index_sha,
    }
    print(json.dumps(check_release(ROOT, args.archive, args.source_commit, binding), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
