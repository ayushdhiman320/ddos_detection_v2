"""Shared UTC timestamp parsing used by the audit and preprocessing loader."""

from __future__ import annotations

from typing import Iterable

import pandas as pd


def parse_timestamp_values(values: Iterable[object]) -> pd.DatetimeIndex:
    """Vector-parse with audit settings; retry scalar NaTs for pandas-version format inference.

    pandas 2+ can infer one strict format for an array and coerce other valid ISO
    precision variants to NaT, while scalar parsing accepts them. Retrying only
    vector NaTs preserves the audit's UTC/error policy and yields consistent results
    under both pandas 1.5.3 on HPC and newer local versions.
    """
    raw = list(values)
    parsed = pd.to_datetime(raw, errors="coerce", utc=True)
    result = pd.DatetimeIndex(parsed)
    missing = result.isna()
    if missing.any():
        fixed = list(result)
        for index in missing.nonzero()[0]:
            candidate = pd.to_datetime(raw[int(index)], errors="coerce", utc=True)
            if not pd.isna(candidate):
                fixed[int(index)] = candidate
        result = pd.DatetimeIndex(fixed)
    return result
