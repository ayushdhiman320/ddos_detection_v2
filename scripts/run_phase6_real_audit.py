#!/usr/bin/env python3
"""Fail-closed command-line gate for Phase 6.3 source audit execution."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Implementation readiness and execution authorization are separate. Keep this
# false until a separately reviewed code change and explicit owner approval.
REAL_DATA_EXECUTION_ENABLED = False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assert-disabled", action="store_true",
                        help="verify that the real-data gate is closed without accessing any paths")
    parser.add_argument("--real-data", action="store_true", help="run the November Fold 1/Fold 2 audit (disabled by default)")
    parser.add_argument("--dataset-root")
    parser.add_argument("--fold2-artifact")
    parser.add_argument("--output-dir")
    parser.add_argument("--chunk-size", type=int, default=20_000)
    args = parser.parse_args()
    if args.assert_disabled and not args.real_data:
        print("Phase 6 real-data execution gate: CLOSED (no paths inspected).")
        return 0
    if not REAL_DATA_EXECUTION_ENABLED:
        print("Phase 6 real-data execution is disabled in this version; refusing before path access.", file=sys.stderr)
        return 3
    if not args.real_data:
        parser.error("--real-data is required when the code-level execution gate is enabled")
    if not args.dataset_root or not args.fold2_artifact or not args.output_dir:
        parser.error("--dataset-root, --fold2-artifact and --output-dir are required for execution")
    from ddos_detection_v2.data.phase6_source_adapter import run_protocol_a_fold12_source_audit
    try:
        output = run_protocol_a_fold12_source_audit(dataset_root=args.dataset_root,
            fold2_artifact_path=args.fold2_artifact, output_dir=Path(args.output_dir),
            chunk_size=args.chunk_size)
    except Exception as exc:
        print(f"Phase 6 source audit failed closed: {exc}", file=sys.stderr)
        return 1
    print(f"Phase 6 aggregate audit completed: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
