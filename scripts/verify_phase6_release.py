#!/usr/bin/env python3
"""Verify an extracted Phase 6 release against its immutable ZIP without data paths."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ddos_detection_v2.data.release_identity import verify_release_archive  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--expected-archive-sha256", required=True)
    parser.add_argument("--expected-manifest-sha256", required=True)
    parser.add_argument("--expected-file-index-sha256", required=True)
    parser.add_argument("--release-id", required=True)
    parser.add_argument("--source-commit-sha", required=True)
    parser.add_argument("--code-root", type=Path, default=ROOT)
    args = parser.parse_args()
    release_identity = verify_release_archive(code_root=args.code_root,
        archive_path=args.archive,
        authorization={"release_archive_sha256": args.expected_archive_sha256,
                       "release_manifest_sha256": args.expected_manifest_sha256,
                       "release_file_index_sha256": args.expected_file_index_sha256,
                       "release_id": args.release_id,
                       "reviewed_commit_sha": args.source_commit_sha},
        expected_release_id=args.release_id, expected_commit_sha=args.source_commit_sha)
    print(json.dumps({"status": "verified_extraction_matches_archive",
                      **release_identity}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
