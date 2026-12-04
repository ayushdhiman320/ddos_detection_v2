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
from .containment import CONTAINMENT_POLICY_SHA256, CONTAINMENT_POLICY_VERSION, fingerprint_intervals
from .eligibility import EligibilityAccumulator


@dataclass(frozen=True)
class PreparedRow:
    values: dict[str, float | None]
    raw_label: str
    target: int
    partition: str
    cleaning_counts: dict[str, dict[str, int]] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    eligible: bool = False
    exclusion_reason: str = "not_verified"
    eligibility_policy_version: str = ""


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
    containment_policy_version: str = ""
    containment_policy_sha256: str = ""
    split_intervals_sha256: str = ""
    eligibility_report: dict[str, Any] = field(default_factory=dict)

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
            "containment_policy_version": self.containment_policy_version,
            "containment_policy_sha256": self.containment_policy_sha256,
            "split_intervals_sha256": self.split_intervals_sha256,
            "eligibility_report": self.eligibility_report,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "FittedState":
        value = dict(d)
        value.setdefault("containment_policy_version", "")
        value.setdefault("containment_policy_sha256", "")
        value.setdefault("split_intervals_sha256", "")
        value.setdefault("eligibility_report", {})
        return cls(**value)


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
    split_plan: Any | None = None,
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
    robust_reservoir = _RowReservoir(reservoir_rows, seed ^ 0x5A17, len(feature_order)) if scaler_kind == "robust" else None
    scale_counts = [0] * len(feature_order)
    scale_means = [0.0] * len(feature_order)
    scale_m2 = [0.0] * len(feature_order)
    eligibility = EligibilityAccumulator()
    interval_fingerprint = fingerprint_intervals(split_plan) if split_plan is not None else ""
    if protocol_id == "protocol_a_binary":
        if split_plan is None:
            raise ValueError("Protocol A preprocessing requires the exact routing plan for its eligibility fingerprint")
        if split_plan.manifest_id != split_manifest_id:
            raise ValueError("routing plan does not match the preprocessing split manifest")

    def eligible_fit(row: PreparedRow) -> bool:
        if row.eligible and protocol_id == "protocol_a_binary" and row.eligibility_policy_version != CONTAINMENT_POLICY_VERSION:
            raise ValueError("Protocol A row marked eligible without the current completed-flow policy")
        if row.eligible and protocol_id == "protocol_a_binary":
            if row.metadata.get("eligibility_policy_sha256") != CONTAINMENT_POLICY_SHA256:
                raise ValueError("eligible Protocol A row lacks the current containment policy fingerprint")
            if row.metadata.get("split_manifest_id") != split_manifest_id:
                raise ValueError("eligible Protocol A row belongs to a different split manifest")
            if row.metadata.get("split_intervals_sha256") != interval_fingerprint:
                raise ValueError("eligible Protocol A row was routed with different interval boundaries")
        return row.partition == "inner_fit" and row.eligible

    for row in row_factory():
        if "assigned_partition" in row.metadata:
            eligibility.record(row)
        if not eligible_fit(row):
            continue
        fit_count += 1
        targets["BENIGN" if row.target == 0 else "ATTACK"] += 1
        labels[row.raw_label.strip()] += 1
        values = tuple(row.values.get(name) for name in feature_order)
        reservoir.add(values)
        if robust_reservoir is not None:
            # Uniform row selection is value-independent. Retaining raw missing
            # markers lets us apply the learned medians after this single pass.
            robust_reservoir.add(values)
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
            if scaler_kind == "standard":
                scale_counts[i] += 1
                delta = value - scale_means[i]
                scale_means[i] += delta / scale_counts[i]
                scale_m2[i] += delta * (value - scale_means[i])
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
        for i, name in enumerate(feature_order):
            observed_n = scale_counts[i]
            missing_n = fit_count - observed_n
            if observed_n <= 0:
                raise ValueError(f"feature {name!r} has no valid inner-fit observations")
            observed_mean = scale_means[i]
            observed_m2 = scale_m2[i]
            if missing_n:
                # Parallel-Welford merge with `missing_n` copies of the fitted
                # median. This is population Welford on the exact same imputed
                # fit population, without rereading and recleaning source rows.
                imputed_mean = medians[name]
                delta = imputed_mean - observed_mean
                combined_n = observed_n + missing_n
                mean = observed_mean + delta * missing_n / combined_n
                m2 = observed_m2 + delta * delta * observed_n * missing_n / combined_n
            else:
                mean, m2 = observed_mean, observed_m2
            variance = max(0.0, m2 / fit_count)
            centers[name] = mean
            scales[name] = math.sqrt(variance) if variance > 0 else 1.0
            scale_stats[name] = {"method": "single_pass_welford_population_with_parallel_median_imputation", "exact": True,
                                 "count": fit_count, "observed_count": observed_n, "imputed_count": missing_n,
                                 "variance": variance, "zero_variance": variance == 0.0}
    elif scaler_kind == "robust":
        assert robust_reservoir is not None
        count = fit_count
        for i, name in enumerate(feature_order):
            vals = [medians[name] if r[i] is None or not math.isfinite(r[i]) else r[i]
                    for r in robust_reservoir.rows]
            q1, q2, q3 = _quantile(vals, .25), _quantile(vals, .5), _quantile(vals, .75)
            iqr = q3 - q1
            centers[name] = q2
            scales[name] = iqr if iqr > 0 else 1.0
            scale_stats[name] = {"method": "approximate_uniform_row_reservoir_quantiles", "exact": count <= reservoir_rows, "sample_rows": len(vals), "fit_rows": count, "quantiles": {"q25": q1, "q50": q2, "q75": q3}, "zero_iqr": iqr == 0.0, "seed": seed ^ 0x5A17}

    return FittedState(
        protocol_id, config_version, split_manifest_id, list(feature_order), medians,
        imputation_methods, scaler_kind, centers, scales, scale_stats, fit_count,
        dict(targets), dict(labels), _cleaning_snapshot(cleaning), seed,
        "1.1.0", CONTAINMENT_POLICY_VERSION if protocol_id == "protocol_a_binary" else "not_applicable",
        CONTAINMENT_POLICY_SHA256 if protocol_id == "protocol_a_binary" else "",
        interval_fingerprint, eligibility.provenance() if eligibility._counts else {},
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


def transform_prepared_row(
    row: PreparedRow, state: FittedState, *, expected_partition: str,
    split_manifest_id: str,
) -> list[float]:
    """Transform only eligible rows with the matching fold's fit-only artifact."""
    if expected_partition not in {"inner_validation", "outer_validation"}:
        raise ValueError("transformation is restricted to validation or explicit outer diagnostic rows")
    if row.partition != expected_partition:
        raise ValueError(f"row partition {row.partition!r} does not match requested {expected_partition!r}")
    if not row.eligible or row.eligibility_policy_version != CONTAINMENT_POLICY_VERSION:
        raise ValueError("row failed completed-flow eligibility; transformation refused")
    if row.eligibility_policy_version != state.containment_policy_version:
        raise ValueError("row and artifact completed-flow policies differ")
    if row.metadata.get("eligibility_policy_sha256") != state.containment_policy_sha256:
        raise ValueError("row and artifact completed-flow policy fingerprints differ")
    if split_manifest_id != state.split_manifest_id:
        raise ValueError("validation/diagnostic row must use its corresponding fold's fitted artifact")
    if row.metadata.get("split_manifest_id") != split_manifest_id:
        raise ValueError("row was routed using a different split manifest")
    if row.metadata.get("split_intervals_sha256") != state.split_intervals_sha256:
        raise ValueError("row interval fingerprint does not match the fitted artifact")
    return transform_row(row.values, state)
