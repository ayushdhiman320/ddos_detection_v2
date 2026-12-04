#!/usr/bin/env python3
"""Fail-closed interpretation of read-only df and Lustre quota probes."""

from __future__ import annotations

import argparse
import os
import sys

from ddos_detection_v2.data.storage import (
    StorageProbeError,
    enforce_minimum_headroom,
    parse_df_available_kib,
    parse_lustre_quota,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--filesystem", default="/home")
    parser.add_argument("--minimum-gib", type=float, default=1.0)
    args = parser.parse_args()
    try:
        if args.minimum_gib <= 0:
            raise StorageProbeError("minimum GiB must be positive")
        df_output = os.environ["DF_AVAILABLE_OUTPUT"]
        quota_output = os.environ["LFS_QUOTA_OUTPUT"]
        available_kib = parse_df_available_kib(df_output)
        quota = parse_lustre_quota(quota_output, args.filesystem)
        minimum_kib = int(args.minimum_gib * 1024 * 1024)
        print(f"Filesystem probe: {args.filesystem}; available={available_kib} KiB ({available_kib / 1048576:.3f} GiB)")
        print(
            "Per-user Lustre quota: "
            f"used={quota.used_kib} KiB; soft={quota.soft_kib if quota.soft_kib is not None else 'unlimited'} KiB; "
            f"hard={quota.hard_kib if quota.hard_kib is not None else 'unlimited'} KiB; grace={quota.grace}"
        )
        if quota.headroom_kib is None:
            print("Per-user quota headroom: unlimited by block quota")
        else:
            print(f"Per-user quota headroom: {quota.headroom_kib} KiB ({quota.headroom_kib / 1048576:.3f} GiB)")
        enforce_minimum_headroom(available_kib, quota, minimum_kib)
        print(f"Storage preflight: PASS (at least {args.minimum_gib:g} GiB under both applicable limits)")
        return 0
    except (KeyError, StorageProbeError) as exc:
        print(f"Storage preflight: FAIL CLOSED: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
