"""Training-only imputation and configurable scaling with explicit approximation metadata."""

from __future__ import annotations

import math
import random
import statistics
from array import array
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any

from .cleaning import CleaningCounts


@dataclass(frozen=True)
class PreparedRow:
    values: dict[str, float | None]
    raw_label: str
    target: int
    partition: str
    cleaning_counts: dict[str, dict[str, int]] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class FittedState:
    protocol_id: str
    config_version: str
    split_manifest_id: str
    feature_order: list[str]
    imputation_values: dict[str, float]
    imputation_methods: dict[str, dict[str, Any]]
    scaler_kind: str
    scaler_center: dict[str, float]
    scaler_scale: dict[str, float]
    scaler_statistics: dict[str, dict[str, Any]]
    fit_row_count: int
    fit_target_counts: dict[str, int]
    fit_raw_label_counts: dict[str, int]
    cleaning_counts: dict[str, dict[str, int]]
    random_seed: int
    state_version: str = "1.0.0"

    def to_dict(self) -> dict[str, Any]:
        return {
            "state_version": self.state_version,
            "protocol_id": self.protocol_id,
            "config_version": self.config_version,
            "split_manifest_id": self.split_manifest_id,
            "feature_order": self.feature_order,
            "imputation_values": self.imputation_values,
            "imputation_methods": self.imputation_methods,
            "scaler_kind": self.scaler_kind,
            "scaler_center": self.scaler_center,
            "scaler_scale": self.scaler_scale,
            "scaler_statistics": self.scaler_statistics,
            "fit_row_count": self.fit_row_count,
            "fit_target_counts": self.fit_target_counts,
            "fit_raw_label_counts": self.fit_raw_label_counts,
            "cleaning_counts": self.cleaning_counts,
            "random_seed": self.random_seed,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "FittedState":
        return cls(**d)


class _RowReservoir:
    """Uniform row reservoir; selection is independent of CSV chunk boundaries."""

    def __init__(self, capacity: int, seed: int, width: int) -> None:
        self.capacity = capacity
        self.rng = random.Random(seed)
        self.rows: list[tuple[float | None, ...]] = []
        self.seen = 0
        self.width = width

    def add(self, values: tuple[float | None, ...]) -> None:
        self.seen += 1
        if len(self.rows) < self.capacity:
            self.rows.append(values)
            return
        index = self.rng.randrange(self.seen)
        if index < self.capacity:
            self.rows[index] = values


def _quantile(values: list[float], q: float) -> float:
    if not values:
        raise ValueError("cannot calculate quantile of empty values")
    ordered = sorted(values)
    pos = (len(ordered) - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return ordered[lo]
    weight = pos - lo
    return ordered[lo] * (1.0 - weight) + ordered[hi] * weight


def _cleaning_snapshot(counts: CleaningCounts) -> dict[str, dict[str, int]]:
    return {
        "missing": dict(counts.missing),
        "nonnumeric": dict(counts.nonnumeric),
        "nonfinite": dict(counts.nonfinite),
        "negative_masked": dict(counts.negative_masked),
    }


def fit_preprocessor(
    row_factory: Callable[[], Iterable[PreparedRow]],
    *, protocol_id: str, config_version: str, split_manifest_id: str,
    feature_order: list[str], scaler_kind: str = "none", seed: int = 20261202,
    reservoir_rows: int = 25_000, max_exact_values_per_feature: int = 25_000,
) -> FittedState:
    """Fit only rows marked inner_fit. row_factory must replay the same ordered input."""
    if scaler_kind not in {"none", "standard", "robust"}:
        raise ValueError(f"unsupported scaler: {scaler_kind}")
    if not feature_order or len(set(feature_order)) != len(feature_order):
        raise ValueError("feature_order must be nonempty and contain no duplicates")
    if reservoir_rows < 100 or max_exact_values_per_feature < 1:
        raise ValueError("quantile capacities are too small/invalid")

    fit_count = 0
    targets: Counter[str] = Counter()
    labels: Counter[str] = Counter()
    cleaning = CleaningCounts()
    exact: dict[str, array | None] = {name: array("d") for name in feature_order}
    valid_counts: Counter[str] = Counter()
    reservoir = _RowReservoir(reservoir_rows, seed, len(feature_order))

    for row in row_factory():
        if row.partition != "inner_fit":
            continue
        fit_count += 1
        targets["BENIGN" if row.target == 0 else "ATTACK"] += 1
        labels[row.raw_label.strip()] += 1
        values = tuple(row.values.get(name) for name in feature_order)
        reservoir.add(values)
        for category, counts in row.cleaning_counts.items():
            dest = getattr(cleaning, category, None)
            if dest is not None:
                for feature, count in counts.items():
                    dest[feature] = dest.get(feature, 0) + int(count)
        for i, name in enumerate(feature_order):
            value = values[i]
            if value is None or not math.isfinite(value):
                if name not in row.cleaning_counts.get("missing", {}):
                    cleaning.missing[name] = cleaning.missing.get(name, 0) + 1
                continue
            valid_counts[name] += 1
            buffer = exact[name]
            if buffer is not None:
                if len(buffer) < max_exact_values_per_feature:
                    buffer.append(value)
                else:
                    exact[name] = None

    if fit_count == 0:
        raise ValueError("no inner_fit rows were provided; no preprocessing artifact fitted")

    medians: dict[str, float] = {}
    imputation_methods: dict[str, dict[str, Any]] = {}
    for i, name in enumerate(feature_order):
        n_valid = valid_counts[name]
        if n_valid == 0:
            raise ValueError(f"feature {name!r} has no valid inner-fit observations")
        buffer = exact[name]
        if buffer is not None:
            vals = list(buffer)
            method = "exact_sorted_values"
            sample_n = len(vals)
        else:
            vals = [r[i] for r in reservoir.rows if r[i] is not None and math.isfinite(r[i])]
            if not vals:
                raise ValueError(f"feature {name!r} has valid fit rows but none in median reservoir")
            method = "approximate_uniform_row_reservoir_median"
            sample_n = len(vals)
        medians[name] = float(statistics.median(vals))
        imputation_methods[name] = {
            "method": method,
            "valid_fit_values": n_valid,
            "sample_values_used": sample_n,
            "exact": method == "exact_sorted_values",
            "seed": seed if method != "exact_sorted_values" else None,
            "reservoir_rows_seen": reservoir.seen if method != "exact_sorted_values" else None,
        }

    centers = {name: 0.0 for name in feature_order}
    scales = {name: 1.0 for name in feature_order}
    scale_stats: dict[str, dict[str, Any]] = {name: {"method": "none", "exact": True} for name in feature_order}
    if scaler_kind == "standard":
        counts = [0] * len(feature_order)
        means = [0.0] * len(feature_order)
        m2 = [0.0] * len(feature_order)
        for row in row_factory():
            if row.partition != "inner_fit":
                continue
            for i, name in enumerate(feature_order):
                value = row.values.get(name)
                if value is None or not math.isfinite(value):
                    value = medians[name]
                counts[i] += 1
                delta = value - means[i]
                means[i] += delta / counts[i]
                m2[i] += delta * (value - means[i])
        for i, name in enumerate(feature_order):
            variance = max(0.0, m2[i] / counts[i])
            centers[name] = means[i]
            scales[name] = math.sqrt(variance) if variance > 0 else 1.0
            scale_stats[name] = {"method": "incremental_welford_population", "exact": True, "count": counts[i], "variance": variance, "zero_variance": variance == 0.0}
    elif scaler_kind == "robust":
        robust_reservoir = _RowReservoir(reservoir_rows, seed ^ 0x5A17, len(feature_order))
        count = 0
        for row in row_factory():
            if row.partition != "inner_fit":
                continue
            count += 1
            vals = []
            for name in feature_order:
                value = row.values.get(name)
                vals.append(medians[name] if value is None or not math.isfinite(value) else value)
            robust_reservoir.add(tuple(vals))
        for i, name in enumerate(feature_order):
            vals = [r[i] for r in robust_reservoir.rows]
            q1, q2, q3 = _quantile(vals, .25), _quantile(vals, .5), _quantile(vals, .75)
            iqr = q3 - q1
            centers[name] = q2
            scales[name] = iqr if iqr > 0 else 1.0
            scale_stats[name] = {"method": "approximate_uniform_row_reservoir_quantiles", "exact": count <= reservoir_rows, "sample_rows": len(vals), "fit_rows": count, "quantiles": {"q25": q1, "q50": q2, "q75": q3}, "zero_iqr": iqr == 0.0, "seed": seed ^ 0x5A17}

    return FittedState(
        protocol_id, config_version, split_manifest_id, list(feature_order), medians,
        imputation_methods, scaler_kind, centers, scales, scale_stats, fit_count,
        dict(targets), dict(labels), _cleaning_snapshot(cleaning), seed,
    )


def transform_row(values: dict[str, float | None], state: FittedState) -> list[float]:
    output: list[float] = []
    for name in state.feature_order:
        value = values.get(name)
        if value is None or not math.isfinite(value):
            value = state.imputation_values[name]
        scaled = (value - state.scaler_center[name]) / state.scaler_scale[name]
        if not math.isfinite(scaled):
            raise ValueError(f"nonfinite transformed value in feature {name!r}")
        output.append(float(scaled))
    return output
