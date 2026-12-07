#!/usr/bin/env python3
"""Fail-closed Phase 6 real-audit launch gate; production collector is not enabled."""
from __future__ import annotations

import argparse
import sys

# Do not enable until the real-data adapter, row-level parity checks and release
# review are implemented and separately approved. This is deliberately false.
REAL_DATA_EXECUTION_ENABLED = False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assert-disabled", action="store_true",
                        help="verify that the real-data gate is closed without accessing any paths")
    parser.add_argument("--real-data", action="store_true", help="reserved; currently disabled")
    args = parser.parse_args()
    if args.assert_disabled and not args.real_data:
        print("Phase 6 real-data execution gate: CLOSED (no paths inspected).")
        return 0
    if not REAL_DATA_EXECUTION_ENABLED:
        print("Phase 6 real-data execution is disabled in this version; refusing before path access.", file=sys.stderr)
        return 3
    print("No production source-row adapter is present; refusing closed.", file=sys.stderr)
    return 3


if __name__ == "__main__":
    raise SystemExit(main())
