"""Float64 candidate formulas for cleaned, pre-imputation flow features."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .phase6_statistics import type7_quantile

FWD_PACKETS = "Total Fwd Packets"
BWD_PACKETS = "Total Backward Packets"
COUNTS = (FWD_PACKETS, BWD_PACKETS)
FWD_BYTES = "Total Length of Fwd Packets"
BWD_BYTES = "Total Length of Bwd Packets"
LOG_UNITS = {"LOG-DURATION": "exported duration units", "LOG-BWD-BYTES": "exported byte units"}
MIN_POSITIVE = 100

INPUTS = {
    "LOG-DURATION": ("Flow Duration",),
    "LOG-BWD-BYTES": (BWD_BYTES,),
    "SHARE-PACKETS": COUNTS,
    "SHARE-BYTES": (FWD_BYTES, BWD_BYTES),
    "ASYM-PACKET-SIZE": ("Fwd Packet Length Mean", "Bwd Packet Length Mean", *COUNTS),
    "CV-IAT-FLOW": ("Flow IAT Std", "Flow IAT Mean", *COUNTS),
    "CV-IAT-FWD": ("Fwd IAT Std", "Fwd IAT Mean", FWD_PACKETS),
    "CV-IAT-BWD": ("Bwd IAT Std", "Bwd IAT Mean", BWD_PACKETS),
}
ACTIVE = tuple(INPUTS)[:6]
DEFERRED = tuple(INPUTS)[6:]
REASONS = ("eligible", "missing_input", "nonfinite_input", "invalid_domain",
           "fractional_packet_count", "zero_denominator", "one_sided", "insufficient_packets",
           "numerical_failure", "scale_deferred")


@dataclass(frozen=True)
class LogScale:
    candidate: str
    fold_id: str
    seed: int
    positive_n: int
    sample_n: int
    value: float | None


@dataclass
class Evaluation:
    values: np.ndarray
    reason: np.ndarray
    flags: dict[str, np.ndarray]


def estimate_scale(candidate: str, values: np.ndarray, fold_id: str, seed: int) -> LogScale:
    if candidate not in LOG_UNITS:
        raise ValueError("only log candidates accept scales")
    x = np.asarray(values, dtype=np.float64)
    if x.ndim != 1:
        raise ValueError("scale sample must be one-dimensional")
    positive = x[np.isfinite(x) & (x > 0)]
    scale = type7_quantile(positive, .5) if len(positive) >= MIN_POSITIVE else None
    if scale is not None and (not np.isfinite(scale) or scale <= 0):
        scale = None
    return LogScale(candidate, fold_id, seed, len(positive), len(x), scale)


def evaluate(candidate: str, inputs: dict[str, np.ndarray], *, fold_id: str,
             scale: LogScale | None = None, screen_only: bool = False) -> Evaluation:
    """Return values and exclusive reason codes plus overlapping diagnostic flags."""
    if candidate in DEFERRED and not screen_only:
        raise ValueError("directional IAT is restricted to support screening")
    names = INPUTS[candidate]
    vectors = {name: np.asarray(inputs[name], dtype=np.float64) for name in names}
    a, *rest = vectors.values()
    if a.ndim != 1 or any(v.shape != a.shape for v in rest):
        raise ValueError("candidate columns must be aligned one-dimensional vectors")
    values = np.full(a.shape, np.nan, dtype=np.float64)
    reason = np.zeros(a.shape, dtype=np.uint8)
    flags = {}

    def mark(name: str, mask: np.ndarray) -> None:
        flags[name] = mask
        reason[mask & (reason == 0)] = REASONS.index(name)

    mark("missing_input", np.logical_or.reduce([np.isnan(v) for v in vectors.values()]))
    mark("nonfinite_input", np.logical_or.reduce([np.isinf(v) for v in vectors.values()]))
    mark("invalid_domain", np.logical_or.reduce([np.isfinite(v) & (v < 0) for v in vectors.values()]))
    packet_counts = [v for name, v in vectors.items() if name in COUNTS]
    if packet_counts:
        mark("fractional_packet_count", np.logical_or.reduce([
            np.isfinite(v) & (v != np.trunc(v)) for v in packet_counts
        ]))

    if candidate.startswith("SHARE") or candidate == "ASYM-PACKET-SIZE":
        b = rest[0]
        mark("zero_denominator", (a == 0) & (b == 0))
        direction = packet_counts if candidate == "ASYM-PACKET-SIZE" else (a, b)
        left, right = direction
        one_sided = ((left == 0) & (right > 0)) | ((right == 0) & (left > 0))
        if candidate == "ASYM-PACKET-SIZE":
            mark("one_sided", one_sided)
            mark("insufficient_packets", (left == 0) & (right == 0))
        else:
            flags["one_sided"] = one_sided
        good = reason == 0
        if not screen_only:
            magnitude = np.maximum(a[good], b[good])
            x, y = a[good] / magnitude, b[good] / magnitude
            values[good] = ((x - y) if candidate == "ASYM-PACKET-SIZE" else x) / (x + y)
    elif candidate.startswith("CV-"):
        mean = rest[0]
        mark("zero_denominator", mean == 0)
        if len(packet_counts) == 2:
            left, right = packet_counts
            flags["one_sided"] = ((left == 0) & (right > 0)) | ((right == 0) & (left > 0))
            # Clip only the count comparison inputs, never candidate values.
            too_few = np.minimum(left, 3) + np.minimum(right, 3) < 3
        else:
            too_few = packet_counts[0] < 3
        mark("insufficient_packets", too_few)
        good = reason == 0
        if not screen_only:
            with np.errstate(over="ignore", under="ignore"):
                values[good] = a[good] / mean[good]
    else:
        if scale is not None and (scale.candidate != candidate or scale.fold_id != fold_id):
            raise ValueError("cross-candidate or cross-fold scale reuse is forbidden")
        if not screen_only:
            if (scale is None or scale.positive_n < MIN_POSITIVE or scale.value is None
                    or not np.isfinite(scale.value) or scale.value <= 0):
                mark("scale_deferred", np.ones(a.shape, dtype=bool))
                return Evaluation(values, reason, flags)
            good = reason == 0
            x = a[good]
            with np.errstate(over="ignore", under="ignore"):
                ratio = x / scale.value
                transformed = np.log1p(ratio)
            overflow = np.isinf(ratio)
            transformed[overflow] = np.logaddexp(0, np.log(x[overflow]) - np.log(scale.value))
            values[good] = transformed

    if not screen_only:
        bad_result = (reason == 0) & ~np.isfinite(values)
        mark("numerical_failure", bad_result)
        values[bad_result] = np.nan
    return Evaluation(values, reason, flags)


def candidate_representation(baseline: dict[str, np.ndarray], feature_order: list[str], *,
                             fold_id: str, scales: dict[str, LogScale]) -> dict[str, np.ndarray]:
    """Build a separate provisional 70-column representation in baseline order."""
    if len(feature_order) != 66 or len(set(feature_order)) != 66:
        raise ValueError("expected the ordered 66-feature baseline")
    for name in LOG_UNITS:
        scale = scales.get(name)
        if (scale is None or scale.candidate != name or scale.fold_id != fold_id
                or scale.value is None or not np.isfinite(scale.value) or scale.value <= 0
                or scale.positive_n < MIN_POSITIVE):
            raise ValueError(f"complete candidate representation requires a valid fold-specific scale for {name}")
    result = {name: np.asarray(baseline[name], dtype=np.float64) for name in feature_order}
    for candidate in ACTIVE:
        values = evaluate(candidate, baseline, fold_id=fold_id, scale=scales.get(candidate)).values
        if candidate in LOG_UNITS:
            replacement = INPUTS[candidate][0]
            result = {candidate if name == replacement else name: values if name == replacement else value
                      for name, value in result.items()}
        else:
            result[candidate] = values
    return result
