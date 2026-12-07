"""Feature value parsing and Protocol A invalid-value rules."""

from __future__ import annotations

import math
from dataclasses import dataclass, field


MISSING_TOKENS = {"", "na", "n/a", "nan", "null", "none"}
FLOW_RATE_FEATURES = {"Flow Bytes/s", "Flow Packets/s"}


@dataclass
class CleaningCounts:
    missing: dict[str, int] = field(default_factory=dict)
    missing_token: dict[str, int] = field(default_factory=dict)
    nonnumeric: dict[str, int] = field(default_factory=dict)
    nonfinite: dict[str, int] = field(default_factory=dict)
    positive_infinity: dict[str, int] = field(default_factory=dict)
    negative_infinity: dict[str, int] = field(default_factory=dict)
    negative_masked: dict[str, int] = field(default_factory=dict)
    zero_duration_undefined: dict[str, int] = field(default_factory=dict)


def clean_numeric_feature(
    name: str, raw: str | None, counts: CleaningCounts | None = None,
    *, flow_duration: float | None = None,
) -> float | None:
    text = "" if raw is None else raw.strip()
    if text.casefold() in MISSING_TOKENS:
        if counts is not None:
            counts.missing[name] = counts.missing.get(name, 0) + 1
            counts.missing_token[name] = counts.missing_token.get(name, 0) + 1
        value = None
    else:
        try:
            number = float(text)
        except (ValueError, TypeError):
            if counts is not None:
                counts.nonnumeric[name] = counts.nonnumeric.get(name, 0) + 1
            value = None
        else:
            if not math.isfinite(number):
                if counts is not None:
                    counts.nonfinite[name] = counts.nonfinite.get(name, 0) + 1
                    destination = counts.positive_infinity if number > 0 else counts.negative_infinity if number < 0 else None
                    if destination is not None:
                        destination[name] = destination.get(name, 0) + 1
                value = None
            else:
                value = number
    if name in FLOW_RATE_FEATURES and (flow_duration is None or flow_duration == 0):
        if value is not None and counts is not None:
            counts.missing[name] = counts.missing.get(name, 0) + 1
            if flow_duration == 0:
                counts.zero_duration_undefined[name] = counts.zero_duration_undefined.get(name, 0) + 1
        return None
    if name == "Bwd Header Length" and value is not None and value < 0:
        if counts is not None:
            counts.negative_masked[name] = counts.negative_masked.get(name, 0) + 1
        return None
    return value
