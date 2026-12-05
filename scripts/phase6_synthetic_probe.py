#!/usr/bin/env python3
"""Run Phase 6.3 synthetic-only verification; real source paths are rejected."""
from __future__ import annotations

import argparse
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--synthetic-self-check", action="store_true", help="run the synthetic Phase 6 suite")
    parser.add_argument("--dataset-root", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.dataset_root is not None:
        raise SystemExit("real-data mode is disabled; Phase 6.3 source execution requires a later explicit gate")
    if not args.synthetic_self_check:
        parser.error("this implementation supports only --synthetic-self-check")
    sys.path.insert(0, str(ROOT / "src"))
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests" / "phase6"))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    print("Phase 6.3 verification mode: SYNTHETIC ONLY")
    print("Real source CSVs: not opened; no dataset-root mode exists.")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
