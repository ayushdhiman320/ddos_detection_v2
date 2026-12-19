"""Phase 6.3 aggregate statistics collector and report writer.

The collector defaults to synthetic-fixture-only mode. Production source traversal
is isolated in the Phase 6.3 runner and requires verified release identity and a
separate run-specific owner authorization.
"""
from __future__ import annotations

import hashlib
import heapq
import json
import math
import platform
import re
import sys
import time
from datetime import datetime, timezone
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Iterable

import numpy as np
import pandas as pd

from .artifacts import ArtifactError, load_artifact
from .containment import CONTAINMENT_POLICY_SHA256, CONTAINMENT_POLICY_VERSION, fingerprint_intervals
from .eligibility import EligibilityAccumulator
from .partitions import PartitionPlan
from .preprocessing import PreparedRow
from .support_reference import verify_support_reference

SEEDS = (20261205, 20261206)
NATURAL_CAP = 100_000
ATTACK_CAP = 25_000
RAW_LABEL_CAP = 5_000
MI_PER_CLASS_CAP = 16_830
PORT_CAP = 64
PORT_MIN_FREQUENCY = 50
DISCRETE_MAX_LEVELS = 32
MI_MAX_BINS = 16
SPEARMAN_MIN_N = 100
SPEARMAN_CUE = 0.95
NEAR_CONSTANT_TOLERANCE = 1e-6
INITIAL_WINDOW_FEATURES = {"Init_Win_bytes_forward", "Init_Win_bytes_backward"}
PORT_FEATURES = {"Source Port", "Destination Port"}
INBOUND_FEATURE = "Inbound"
RATE_FEATURES = ("Flow Bytes/s", "Flow Packets/s", "Fwd Packets/s", "Bwd Packets/s")


class Phase6AuditError(ValueError):
    """Invalid audit input or a closed evidence gate."""


def validate_preprocessing_artifact_identity(identity: dict[str, Any] | None, *, plan: Any,
                                             feature_order: list[str], config: dict[str, Any]) -> dict[str, Any]:
    """Validate provenance of the existing, independently fitted Phase 5 artifact."""
    if not isinstance(identity, dict):
        raise Phase6AuditError("MI requires the existing fold-specific Phase 5 artifact identity")
    expected = {
        "fold_id": plan.fold_id,
        "split_manifest_id": plan.manifest_id,
        "feature_order": feature_order,
        "resolved_config_sha256": _canonical_json_sha256(config),
        "containment_policy_sha256": CONTAINMENT_POLICY_SHA256,
        "split_intervals_sha256": fingerprint_intervals(plan),
    }
    for key, value in expected.items():
        if identity.get(key) != value:
            raise Phase6AuditError(f"Phase 5 artifact identity mismatch: {key}")
    for key in ("artifact_file_sha256", "fitted_state_sha256", "schema_fingerprint_sha256"):
        value = identity.get(key)
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
            raise Phase6AuditError(f"Phase 5 artifact identity lacks a valid {key}")
    if identity.get("artifact_verification_mode") not in {"synthetic_fixture", "verified_phase5_artifact"}:
        raise Phase6AuditError("Phase 5 artifact identity lacks an explicit verification mode")
    return {key: identity[key] for key in (*expected.keys(), "artifact_file_sha256", "fitted_state_sha256", "schema_fingerprint_sha256", "artifact_verification_mode")}


def _canonical_json_sha256(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def preflight_phase5_artifact_identity(artifact_path: str | Path, *, plan: Any,
                                       feature_order: list[str], config: dict[str, Any]) -> dict[str, Any]:
    """Validate artifact/fold/config identity before opening any source CSV header."""
    path = Path(artifact_path).resolve(strict=True)
    if not path.is_file():
        raise Phase6AuditError("Phase 5 artifact path must be a regular file")
    try:
        state, manifest = load_artifact(path)
        saved_plan = PartitionPlan.from_dict(manifest.get("split_definition", {}))
    except (ArtifactError, OSError, ValueError, KeyError) as exc:
        raise Phase6AuditError(f"Phase 5 artifact preflight failed: {exc}") from exc
    schema_sha = manifest.get("schema_fingerprint_sha256")
    if not isinstance(schema_sha, str) or not re.fullmatch(r"[0-9a-f]{64}", schema_sha):
        raise Phase6AuditError("Phase 5 artifact lacks a valid schema fingerprint")
    if (state.protocol_id != "protocol_a_binary" or state.split_manifest_id != plan.manifest_id
            or saved_plan.fold_id != plan.fold_id or saved_plan.manifest_id != plan.manifest_id
            or manifest.get("fold_id") != plan.fold_id
            or manifest.get("feature_allowlist_and_order") != feature_order
            or state.feature_order != feature_order
            or manifest.get("resolved_config") != config
            or manifest.get("resolved_config_sha256") != _canonical_json_sha256(config)
            or state.split_intervals_sha256 != fingerprint_intervals(plan)
            or state.containment_policy_sha256 != CONTAINMENT_POLICY_SHA256):
        raise Phase6AuditError("Phase 5 artifact fold/config/feature/interval/containment identity mismatch")
    identity = {"fold_id": plan.fold_id, "split_manifest_id": plan.manifest_id,
        "feature_order": feature_order, "resolved_config_sha256": _canonical_json_sha256(config),
        "containment_policy_sha256": CONTAINMENT_POLICY_SHA256,
        "artifact_file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "fitted_state_sha256": manifest["fitted_state_sha256"],
        "schema_fingerprint_sha256": schema_sha,
        "split_intervals_sha256": fingerprint_intervals(plan),
        "artifact_verification_mode": "verified_phase5_artifact"}
    return validate_preprocessing_artifact_identity(identity, plan=plan,
        feature_order=feature_order, config=config)


def load_verified_phase5_medians(artifact_path: str | Path, *, plan: Any,
                                 feature_order: list[str], config: dict[str, Any],
                                 expected_schema_fingerprint_sha256: str) -> tuple[dict[str, float], dict[str, Any]]:
    """Load medians from the integrity-checked Phase 5 artifact and bind all identities."""
    path = Path(artifact_path).resolve(strict=True)
    if not path.is_file() or not isinstance(expected_schema_fingerprint_sha256, str) or not re.fullmatch(
            r"[0-9a-f]{64}", expected_schema_fingerprint_sha256):
        raise Phase6AuditError("verified artifact path and expected schema fingerprint are required")
    try:
        state, manifest = load_artifact(path)
    except (ArtifactError, OSError, ValueError, KeyError) as exc:
        raise Phase6AuditError(f"Phase 5 artifact verification failed: {exc}") from exc
    saved_plan = PartitionPlan.from_dict(manifest.get("split_definition", {}))
    intervals_sha256 = fingerprint_intervals(plan)
    if (state.protocol_id != "protocol_a_binary" or state.split_manifest_id != plan.manifest_id
            or saved_plan.fold_id != plan.fold_id or saved_plan.manifest_id != plan.manifest_id
            or manifest.get("fold_id") != plan.fold_id
            or manifest.get("feature_allowlist_and_order") != feature_order
            or state.feature_order != feature_order
            or manifest.get("resolved_config") != config
            or manifest.get("resolved_config_sha256") != _canonical_json_sha256(config)
            or manifest.get("schema_fingerprint_sha256") != expected_schema_fingerprint_sha256
            or state.split_intervals_sha256 != intervals_sha256
            or manifest.get("containment_policy", {}).get("split_intervals_sha256") != intervals_sha256
            or state.containment_policy_sha256 != CONTAINMENT_POLICY_SHA256):
        raise Phase6AuditError("Phase 5 artifact does not match fold/config/schema/interval/containment identities")
    medians = state.imputation_values
    if set(medians) != set(feature_order) or any(not math.isfinite(float(medians[name])) for name in feature_order):
        raise Phase6AuditError("verified Phase 5 artifact has incomplete or nonfinite fit medians")
    identity = {
        "fold_id": plan.fold_id, "split_manifest_id": plan.manifest_id,
        "feature_order": feature_order, "resolved_config_sha256": _canonical_json_sha256(config),
        "containment_policy_sha256": CONTAINMENT_POLICY_SHA256,
        "artifact_file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "fitted_state_sha256": manifest["fitted_state_sha256"],
        "schema_fingerprint_sha256": manifest["schema_fingerprint_sha256"],
        "split_intervals_sha256": intervals_sha256,
        "artifact_verification_mode": "verified_phase5_artifact",
    }
    return {name: float(medians[name]) for name in feature_order}, identity


def _source_key(seed: int, fold_id: str, relative_path: str, row_ordinal: int) -> tuple[int, bytes, int]:
    path = relative_path.replace("\\", "/")
    _validate_source_relative_path(path)
    if row_ordinal < 0:
        raise Phase6AuditError("negative row ordinals are rejected")
    if "|" in fold_id or "|" in path:
        raise Phase6AuditError("hash key fields containing the serialization delimiter are rejected")
    serialized = f"{seed}|{fold_id}|{path}|{row_ordinal}".encode("utf-8")
    priority = int.from_bytes(hashlib.blake2b(serialized, digest_size=8).digest(), "big", signed=False)
    return priority, path.encode("utf-8"), row_ordinal


def _validate_source_relative_path(relative_path: str) -> None:
    path = relative_path.replace("\\", "/")
    pure = PurePosixPath(path)
    if pure.is_absolute() or ".." in pure.parts or not path.startswith("CSV-03-11/03-11/"):
        raise Phase6AuditError("source-relative path must be within the November Protocol A capture directory")
    if "CSV-01-12" in path or "|" in path or "\x00" in path:
        raise Phase6AuditError("December or noncanonical source paths are rejected")


@dataclass
class _WorstFirst:
    key: tuple[int, bytes, int]

    def __lt__(self, other: "_WorstFirst") -> bool:
        # heap root is the lexically worst retained (largest) original key.
        return self.key > other.key


class BottomKSampler:
    """Bounded deterministic bottom-k retaining only selected feature vectors."""

    def __init__(self, capacity: int, seed: int, fold_id: str, width: int) -> None:
        if capacity < 1 or width < 1:
            raise ValueError("sampler capacity and feature width must be positive")
        self.capacity, self.seed, self.fold_id, self.width = capacity, seed, fold_id, width
        self.seen = 0
        self._heap: list[tuple[_WorstFirst, int, np.ndarray, str | None]] = []
        self._serial = 0

    def add(self, values: np.ndarray, relative_path: str, row_ordinal: int) -> None:
        if values.shape != (self.width,):
            raise Phase6AuditError("sample row does not match the frozen feature width")
        key = _source_key(self.seed, self.fold_id, relative_path, row_ordinal)
        self.add_with_key(values, key)

    def add_with_key(self, values: np.ndarray, key: tuple[int, bytes, int], label: str | None = None) -> None:
        """Key injection is exposed for deterministic hash-collision fixtures only."""
        self.seen += 1
        if len(self._heap) < self.capacity:
            heapq.heappush(self._heap, (_WorstFirst(key), self._serial, np.array(values, dtype=np.float64, copy=True), label))
            self._serial += 1
            return
        worst_key = self._heap[0][0].key
        if key < worst_key:
            heapq.heapreplace(self._heap, (_WorstFirst(key), self._serial, np.array(values, dtype=np.float64, copy=True), label))
            self._serial += 1

    def ordered(self) -> list[np.ndarray]:
        return [value for _key, value in sorted(((entry[0].key, entry[2]) for entry in self._heap), key=lambda pair: pair[0])]

    def ordered_labels(self) -> list[str | None]:
        return [label for _key, label in sorted(((entry[0].key, entry[3]) for entry in self._heap), key=lambda pair: pair[0])]

    def matrix(self) -> np.ndarray:
        rows = self.ordered()
        return np.vstack(rows) if rows else np.empty((0, self.width), dtype=np.float64)

    def membership_sha256(self, limit: int | None = None) -> str:
        """Hash selected priorities and tie-breaks in sorted order, without exporting keys."""
        keys = sorted(entry[0].key for entry in self._heap)
        digest = hashlib.sha256(b"bottom-k-membership-v1\n")
        for priority, path, ordinal in keys[:limit]:
            digest.update(f"{priority}|".encode("ascii") + path + f"|{ordinal}\n".encode("ascii"))
        return digest.hexdigest()


def largest_remainder_attack_quotas(support: dict[str, int], quota: int) -> dict[str, int]:
    """Allocate an exact capped total proportional to raw-label support.

    Ties use ascending UTF-8 byte ordering. Saturated labels are removed and
    remaining seats are reallocated until the requested total or support ends.
    """
    if quota < 0 or any(int(value) < 0 for value in support.values()):
        raise ValueError("quota and support must be nonnegative")
    labels = sorted((label for label, n in support.items() if n > 0), key=lambda s: s.encode("utf-8"))
    total = sum(int(support[label]) for label in labels)
    target = min(quota, total)
    result = {label: 0 for label in labels}
    remaining = target
    active = labels[:]
    while remaining and active:
        active_total = sum(int(support[label]) - result[label] for label in active)
        if active_total <= 0:
            break
        ideals = {label: remaining * (int(support[label]) - result[label]) / active_total for label in active}
        floors = {label: min(int(math.floor(ideals[label])), int(support[label]) - result[label]) for label in active}
        placed = sum(floors.values())
        for label, n in floors.items():
            result[label] += n
        remaining -= placed
        active = [label for label in active if result[label] < int(support[label])]
        if remaining == 0 or not active:
            break
        order = sorted(active, key=lambda label: (-(ideals.get(label, 0.0) - math.floor(ideals.get(label, 0.0))), label.encode("utf-8")))
        for label in order:
            if remaining == 0:
                break
            if result[label] < int(support[label]):
                result[label] += 1
                remaining -= 1
        active = [label for label in active if result[label] < int(support[label])]
    if sum(result.values()) != target:
        raise AssertionError("largest-remainder allocation failed to conserve the requested quota")
    return result


def type7_quantile(values: Iterable[float], probability: float) -> float:
    array = np.asarray(list(values), dtype=np.float64)
    array = array[np.isfinite(array)]
    if not len(array) or probability < 0 or probability > 1:
        raise ValueError("Type-7 quantile requires finite values and probability in [0,1]")
    ordered = np.sort(array, kind="mergesort")
    h = (len(ordered) - 1) * probability
    lo = int(math.floor(h))
    hi = int(math.ceil(h))
    return float(ordered[lo] + (h - lo) * (ordered[hi] - ordered[lo]))


def adjusted_fisher_pearson(values: Iterable[float]) -> float | None:
    array = np.asarray(list(values), dtype=np.float64)
    array = array[np.isfinite(array)]
    n = len(array)
    if n < 3:
        return None
    mean = float(np.mean(array))
    centered = array - mean
    m2 = float(np.mean(centered * centered))
    if m2 == 0.0:
        return None
    m3 = float(np.mean(centered * centered * centered))
    return float(math.sqrt(n * (n - 1)) / (n - 2) * m3 / (m2 ** 1.5))


def average_ranks(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values)
    if values.ndim != 1:
        raise ValueError("rank input must be one-dimensional")
    order = np.argsort(values, kind="mergesort")
    sorted_values = values[order]
    if not len(order):
        return np.empty(0, dtype=np.float64)
    starts = np.r_[0, np.flatnonzero(sorted_values[1:] != sorted_values[:-1]) + 1]
    ends = np.r_[starts[1:], len(order)]
    # Midranks are exactly (one-based first rank + one-based last rank) / 2.
    group_ranks = (starts.astype(np.float64) + 1.0 + ends.astype(np.float64)) / 2.0
    ranks = np.empty(len(values), dtype=np.float64)
    ranks[order] = np.repeat(group_ranks, ends - starts)
    return ranks


def spearman_pairwise(matrix: np.ndarray, feature_names: list[str], *, minimum_n: int = SPEARMAN_MIN_N) -> list[dict[str, Any]]:
    x = np.asarray(matrix, dtype=np.float64)
    if x.ndim != 2 or x.shape[1] != len(feature_names):
        raise ValueError("Spearman matrix and feature names do not align")
    nominal = PORT_FEATURES | {"Protocol", INBOUND_FEATURE}
    rows: list[dict[str, Any]] = []
    for i, left in enumerate(feature_names):
        if left in nominal:
            continue
        for j in range(i + 1, len(feature_names)):
            right = feature_names[j]
            if right in nominal:
                continue
            mask = np.isfinite(x[:, i]) & np.isfinite(x[:, j])
            n = int(np.sum(mask))
            rho: float | None = None
            status = "insufficient_pairwise_support" if n < minimum_n else "measured"
            if n >= minimum_n:
                a, b = average_ranks(x[mask, i]), average_ranks(x[mask, j])
                if np.std(a) == 0 or np.std(b) == 0:
                    status, rho = "constant_rank_vector", None
                else:
                    rho = float(np.corrcoef(a, b)[0, 1])
                    if not math.isfinite(rho):
                        rho, status = None, "nonfinite_rank_correlation"
            rows.append({"feature_left": left, "feature_right": right, "pairwise_valid_n": n,
                         "spearman_rho": rho, "status": status,
                         "investigation_cue": rho is not None and abs(rho) >= SPEARMAN_CUE})
    return rows


def _encode_discrete(values: np.ndarray) -> tuple[np.ndarray, dict[str, Any]]:
    categories, inverse = np.unique(values, return_inverse=True)
    return inverse.astype(np.int64), {"method": "observed_discrete_levels", "levels": [float(x) for x in categories]}


def _encode_port(values: np.ndarray) -> tuple[np.ndarray, dict[str, Any]]:
    counts = Counter(float(x) for x in values)
    retained = [value for value, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
                if count >= PORT_MIN_FREQUENCY][:PORT_CAP]
    code = {value: i for i, value in enumerate(retained)}
    other_code = len(retained)
    encoded = np.fromiter((code.get(float(value), other_code) for value in values), dtype=np.int64, count=len(values))
    pooled = int(np.sum(encoded == other_code)) if retained else len(values)
    return encoded, {"method": "top_frequency_categories_with_other", "retained_values": retained,
                     "retained_level_count": len(retained), "other_sample_n": pooled,
                     "frequency_threshold": PORT_MIN_FREQUENCY, "category_cap": PORT_CAP}


def _encode_continuous(values: np.ndarray) -> tuple[np.ndarray, dict[str, Any]]:
    if len(values) == 0:
        return np.empty(0, dtype=np.int64), {"method": "quantile_bins", "bin_edges": [], "effective_bins": 0}
    probabilities = np.linspace(0.0, 1.0, MI_MAX_BINS + 1)
    edges = np.asarray([type7_quantile(values, float(q)) for q in probabilities], dtype=np.float64)
    unique_edges = np.unique(edges)
    interior = unique_edges[1:-1]
    encoded = np.searchsorted(interior, values, side="right").astype(np.int64)
    effective = int(len(np.unique(encoded)))
    return encoded, {"method": "type7_equal_frequency_bins", "bin_edges": [float(x) for x in unique_edges],
                     "collapsed_edge_count": int(len(edges) - len(unique_edges)), "effective_bins": effective,
                     "maximum_bins": MI_MAX_BINS}


def encode_mi_feature(name: str, values: np.ndarray) -> tuple[np.ndarray | None, dict[str, Any]]:
    """Encode one already-imputed balanced fit sample without target-guided bins."""
    x = np.asarray(values, dtype=np.float64)
    if x.ndim != 1 or not np.all(np.isfinite(x)):
        raise Phase6AuditError("MI inputs must be a finite one-dimensional imputed fit sample")
    if name == INBOUND_FEATURE:
        return None, {"method": "excluded_unverified_semantics"}
    if name in PORT_FEATURES:
        return _encode_port(x)
    if name == "Protocol":
        return _encode_discrete(x)
    levels = np.unique(x)
    if len(levels) <= DISCRETE_MAX_LEVELS:
        return _encode_discrete(x)
    return _encode_continuous(x)


def mutual_information_from_codes(x_codes: np.ndarray, y: np.ndarray) -> dict[str, Any]:
    """Return raw plug-in MI (nats) and the nonnegative first-order adjustment."""
    x = np.asarray(x_codes, dtype=np.int64)
    y = np.asarray(y, dtype=np.int64)
    if x.ndim != 1 or y.ndim != 1 or len(x) != len(y) or not len(x):
        raise ValueError("MI code and target vectors must be nonempty, one-dimensional and aligned")
    if np.any(x < 0) or np.any(y < 0):
        raise ValueError("MI codes must be nonnegative")
    _, xi = np.unique(x, return_inverse=True)
    _, yi = np.unique(y, return_inverse=True)
    kx, ky, n = int(xi.max()) + 1, int(yi.max()) + 1, len(xi)
    table = np.zeros((kx, ky), dtype=np.int64)
    np.add.at(table, (xi, yi), 1)
    px = table.sum(axis=1)
    py = table.sum(axis=0)
    nzx, nzy = np.nonzero(table)
    cells = table[nzx, nzy].astype(np.float64)
    terms = (cells / n) * np.log((cells * n) / (px[nzx] * py[nzy]))
    raw = float(np.sum(terms))
    adjustment = float((kx - 1) * (ky - 1) / (2.0 * n))
    corrected = max(0.0, raw - adjustment)
    return {"raw_mi_nats": raw, "first_order_adjustment_nats": adjustment,
            "adjusted_mi_nats": corrected, "sample_n": n,
            "effective_x_categories": kx, "effective_y_categories": ky,
            "contingency_table": table.tolist(),
            "adjustment_interpretation": "approximate first-order bias adjustment; not exact or universally unbiased"}


def rank_mi_scores(scores: list[dict[str, Any]], feature_order: list[str]) -> list[dict[str, Any]]:
    index = {name: i for i, name in enumerate(feature_order)}
    ranked = sorted(scores, key=lambda item: (-float(item["adjusted_mi_nats"]), index[item["feature"]]))
    return [{**row, "rank": rank} for rank, row in enumerate(ranked, start=1)]


def _mi_seed_sensitivity(rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_seed = {seed: {row["feature"]: int(row["rank"]) for row in rows if row["seed"] == seed} for seed in SEEDS}
    common = sorted(set(by_seed[SEEDS[0]]) & set(by_seed[SEEDS[1]]))
    if len(common) < 2:
        return {"status": "insufficient_mi_rankings", "common_feature_n": len(common),
                "rank_spearman": None, "top10_jaccard": None}
    a = np.asarray([by_seed[SEEDS[0]][name] for name in common], dtype=np.float64)
    b = np.asarray([by_seed[SEEDS[1]][name] for name in common], dtype=np.float64)
    rho = float(np.corrcoef(a, b)[0, 1]) if np.std(a) > 0 and np.std(b) > 0 else None
    top_a = set(sorted(by_seed[SEEDS[0]], key=by_seed[SEEDS[0]].get)[:10])
    top_b = set(sorted(by_seed[SEEDS[1]], key=by_seed[SEEDS[1]].get)[:10])
    union = top_a | top_b
    return {"status": "measured", "seed_a": SEEDS[0], "seed_b": SEEDS[1],
            "common_feature_n": len(common), "rank_spearman": rho,
            "rank_spearman_status": "measured" if rho is not None else "constant_rank_vector",
            "top10_jaccard": len(top_a & top_b) / len(union) if union else None,
            "top10_intersection_n": len(top_a & top_b), "top10_union_n": len(union)}


def validate_fold3_release_token(token: dict[str, Any] | None, *, expected_schema_sha256: str,
                                 expected_fold2_evidence_sha256: str) -> dict[str, Any]:
    """Require an explicit owner-locked Fold 2 decision before Fold 3 release.

    This is a workflow gate, not cryptographic identity verification. The
    sequential run boundary is the primary protection against premature output.
    """
    if not isinstance(token, dict):
        raise Phase6AuditError("Fold 3 is closed: approved Fold 2 release token is required")
    required_strings = ("decision_record_id", "approved_by", "fold2_schema_sha256", "fold2_evidence_sha256")
    if any(not isinstance(token.get(key), str) or not token[key].strip() for key in required_strings):
        raise Phase6AuditError("Fold 3 is closed: release token is incomplete or unapproved")
    if token.get("status") != "owner_approved_locked":
        raise Phase6AuditError("Fold 3 is closed: release token is not owner-approved and locked")
    if token["fold2_schema_sha256"] != expected_schema_sha256:
        raise Phase6AuditError("Fold 3 is closed: Fold 2 schema fingerprint mismatch")
    if token["fold2_evidence_sha256"] != expected_fold2_evidence_sha256:
        raise Phase6AuditError("Fold 3 is closed: Fold 2 evidence fingerprint mismatch")
    return {"decision_record_id": token["decision_record_id"], "status": token["status"],
            "fold2_schema_sha256": token["fold2_schema_sha256"],
            "fold2_evidence_sha256": token["fold2_evidence_sha256"],
            "approved_by": token["approved_by"]}


@dataclass
class _VectorMoments:
    width: int
    count: np.ndarray = field(init=False)
    mean: np.ndarray = field(init=False)
    m2: np.ndarray = field(init=False)
    minimum: np.ndarray = field(init=False)
    maximum: np.ndarray = field(init=False)
    zeros: np.ndarray = field(init=False)
    negatives: np.ndarray = field(init=False)
    missing: np.ndarray = field(init=False)
    missing_token: np.ndarray = field(init=False)
    nonnumeric: np.ndarray = field(init=False)
    nonfinite: np.ndarray = field(init=False)
    positive_infinity: np.ndarray = field(init=False)
    negative_infinity: np.ndarray = field(init=False)
    negative_masked: np.ndarray = field(init=False)
    minus_one: np.ndarray = field(init=False)

    def __post_init__(self) -> None:
        self.count = np.zeros(self.width, dtype=np.int64)
        self.mean = np.zeros(self.width, dtype=np.float64)
        self.m2 = np.zeros(self.width, dtype=np.float64)
        self.minimum = np.full(self.width, np.inf)
        self.maximum = np.full(self.width, -np.inf)
        self.zeros = np.zeros(self.width, dtype=np.int64)
        self.negatives = np.zeros(self.width, dtype=np.int64)
        self.missing = np.zeros(self.width, dtype=np.int64)
        self.missing_token = np.zeros(self.width, dtype=np.int64)
        self.nonnumeric = np.zeros(self.width, dtype=np.int64)
        self.nonfinite = np.zeros(self.width, dtype=np.int64)
        self.positive_infinity = np.zeros(self.width, dtype=np.int64)
        self.negative_infinity = np.zeros(self.width, dtype=np.int64)
        self.negative_masked = np.zeros(self.width, dtype=np.int64)
        self.minus_one = np.zeros(self.width, dtype=np.int64)

    def add(self, values: np.ndarray, cleaning: dict[str, dict[str, int]]) -> None:
        finite = np.isfinite(values)
        self.missing += ~finite
        delta = np.zeros(self.width, dtype=np.float64)
        np.subtract(values, self.mean, out=delta, where=finite)
        updated_count = self.count + finite
        increment = np.zeros(self.width, dtype=np.float64)
        np.divide(delta, updated_count, out=increment, where=finite)
        self.mean += increment
        residual = np.zeros(self.width, dtype=np.float64)
        np.subtract(values, self.mean, out=residual, where=finite)
        self.m2 += delta * residual
        self.count = updated_count
        np.minimum(self.minimum, values, out=self.minimum, where=finite)
        np.maximum(self.maximum, values, out=self.maximum, where=finite)
        self.zeros += finite & (values == 0.0)
        self.negatives += finite & (values < 0.0)
        self.minus_one += finite & (values == -1.0)
        categories = {
            "missing_token": self.missing_token,
            "nonnumeric": self.nonnumeric,
            "nonfinite": self.nonfinite,
            "positive_infinity": self.positive_infinity,
            "negative_infinity": self.negative_infinity,
            "negative_masked": self.negative_masked,
        }
        for category, destination in categories.items():
            for feature, n in cleaning.get(category, {}).items():
                destination[self._index(feature)] += int(n)

    def add_batch(self, values: np.ndarray, cleanings: list[dict[str, dict[str, int]]]) -> None:
        """Merge a bounded row batch with vectorized Chan/Welford moments."""
        batch = np.asarray(values, dtype=np.float64)
        if batch.ndim != 2 or batch.shape[1] != self.width or batch.shape[0] != len(cleanings):
            raise Phase6AuditError("moment batch and cleaning-counter rows are not aligned")
        if not len(batch):
            return
        finite = np.isfinite(batch)
        count = finite.sum(axis=0, dtype=np.int64)
        safe_values = np.where(finite, batch, 0.0)
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            batch_mean = np.divide(safe_values.sum(axis=0, dtype=np.float64), count,
                                   out=np.zeros(self.width, dtype=np.float64), where=count > 0)
            centered = np.where(finite, batch - batch_mean, 0.0)
            batch_m2 = np.sum(centered * centered, axis=0, dtype=np.float64)
            old_count = self.count.copy()
            combined = old_count + count
            delta = batch_mean - self.mean
            mean_delta = np.divide(delta * count, combined, out=np.zeros(self.width), where=combined > 0)
            cross = np.divide(delta * delta * old_count * count, combined,
                              out=np.zeros(self.width), where=combined > 0)
            merged_mean = self.mean + mean_delta
            merged_m2 = self.m2 + batch_m2 + cross
        has_values = count > 0
        self.mean[has_values] = merged_mean[has_values]
        self.m2[has_values] = merged_m2[has_values]
        self.count = combined
        self.missing += (~finite).sum(axis=0, dtype=np.int64)
        batch_min = np.min(np.where(finite, batch, np.inf), axis=0)
        batch_max = np.max(np.where(finite, batch, -np.inf), axis=0)
        np.minimum(self.minimum, batch_min, out=self.minimum)
        np.maximum(self.maximum, batch_max, out=self.maximum)
        self.zeros += np.sum(finite & (batch == 0.0), axis=0, dtype=np.int64)
        self.negatives += np.sum(finite & (batch < 0.0), axis=0, dtype=np.int64)
        self.minus_one += np.sum(finite & (batch == -1.0), axis=0, dtype=np.int64)
        categories = {
            "missing_token": self.missing_token,
            "nonnumeric": self.nonnumeric,
            "nonfinite": self.nonfinite,
            "positive_infinity": self.positive_infinity,
            "negative_infinity": self.negative_infinity,
            "negative_masked": self.negative_masked,
        }
        for cleaning in cleanings:
            for category, destination in categories.items():
                for feature, n in cleaning.get(category, {}).items():
                    destination[self._index(feature)] += int(n)

    def _index(self, feature_name: str) -> int:
        return self._feature_index[feature_name]  # assigned by owner

    def set_feature_order(self, feature_order: list[str]) -> None:
        self._feature_index = {name: i for i, name in enumerate(feature_order)}

    def rows(self, fold_id: str, scope: str, feature_order: list[str]) -> list[dict[str, Any]]:
        out = []
        for i, name in enumerate(feature_order):
            n = int(self.count[i])
            variance = float(self.m2[i] / n) if n else None
            mean = float(self.mean[i]) if n else None
            sd = math.sqrt(variance) if variance is not None and variance >= 0 else None
            out.append({
                "fold_id": fold_id, "scope": scope, "feature_index": i + 1, "feature": name,
                "total_cells_n": int(self.count[i] + self.missing[i]),
                "finite_n": n, "missing_n": int(self.missing[i]), "missing_token_n": int(self.missing_token[i]),
                "nonnumeric_to_missing_n": int(self.nonnumeric[i]),
                "nonfinite_n": int(self.nonfinite[i]), "positive_infinity_n": int(self.positive_infinity[i]),
                "negative_infinity_n": int(self.negative_infinity[i]), "negative_masked_n": int(self.negative_masked[i]),
                "zero_n": int(self.zeros[i]), "negative_n": int(self.negatives[i]),
                "initial_window_minus_one_n": int(self.minus_one[i]) if name in INITIAL_WINDOW_FEATURES else None,
                "minimum": float(self.minimum[i]) if n else None, "maximum": float(self.maximum[i]) if n else None,
                "mean": mean, "population_variance": variance,
                "near_constant_sd_flag": bool(sd <= NEAR_CONSTANT_TOLERANCE * max(1.0, abs(mean))) if sd is not None else None,
            })
        return out


class Phase6AuditCollector:
    """Fold-isolated streaming statistics collector; fixture-only by default."""

    def __init__(self, *, plan: Any, feature_order: list[str], config: dict[str, Any],
                 seed: int = SEEDS[0], capacities: dict[str, int] | None = None,
                 release_token: dict[str, Any] | None = None,
                 expected_fold2_schema_sha256: str = "", expected_fold2_evidence_sha256: str = "",
                 profile_metrics: dict[str, float] | None = None, synthetic_only: bool = True) -> None:
        if plan.protocol_id != "protocol_a_binary" or not plan.fold_id or not plan.manifest_id:
            raise Phase6AuditError("collector requires a frozen Protocol A binary plan")
        if len(feature_order) != 66 or len(set(feature_order)) != 66:
            raise Phase6AuditError("collector requires the exact 66-feature unique ordered schema")
        if config.get("protocol_id") != "protocol_a_binary" or feature_order != config.get("feature_allowlist"):
            raise Phase6AuditError("collector feature schema/config mismatch")
        if seed not in SEEDS:
            raise Phase6AuditError("only the two frozen Phase 6 audit seeds are permitted")
        self.plan, self.fold_id, self.feature_order, self.config, self.seed = plan, plan.fold_id, list(feature_order), config, seed
        self.interval_fingerprint = fingerprint_intervals(plan)
        self.capacity = {"natural": NATURAL_CAP, "attack": ATTACK_CAP, "label": max(RAW_LABEL_CAP, MI_PER_CLASS_CAP), **(capacities or {})}
        if self.fold_id.endswith("fold-3"):
            self.release_evidence = validate_fold3_release_token(
                release_token, expected_schema_sha256=expected_fold2_schema_sha256,
                expected_fold2_evidence_sha256=expected_fold2_evidence_sha256,
            )
        else:
            if release_token is not None:
                raise Phase6AuditError("Fold 3 release tokens are invalid for Fold 1/Fold 2 collection")
            self.release_evidence = None
        if not isinstance(synthetic_only, bool):
            raise Phase6AuditError("collector mode must be an explicit boolean")
        self._synthetic_only = synthetic_only
        self.profile_metrics = profile_metrics
        self.eligibility = EligibilityAccumulator()
        self.partition_counts: Counter[tuple[str, str]] = Counter()
        self.rate_duration_counts: Counter[tuple[str, str, str]] = Counter()
        self.raw_support: Counter[str] = Counter()
        self.class_support: Counter[str] = Counter()
        self.invalid_duration_rows = 0
        self.invalid_duration_by_support: Counter[tuple[str, str, str]] = Counter()
        self.total_rows = 0
        self.fit_rows = 0
        self.source_paths_seen: set[str] = set()
        self.moments: dict[str, _VectorMoments] = {}
        self.samplers: dict[int, dict[str, Any]] = {}
        for active_seed in SEEDS:
            self.samplers[active_seed] = {
                "natural": BottomKSampler(self.capacity["natural"], active_seed, self.fold_id, 66),
                "attack": BottomKSampler(self.capacity["attack"], active_seed, self.fold_id, 66),
                "raw_labels": {},
            }
        self.benign_census: list[np.ndarray] = []
        self.rows_by_scope = Counter()
        self._pending_vectors: list[np.ndarray] = []
        self._pending_labels: list[str] = []
        self._pending_targets: list[int] = []
        self._pending_cleanings: list[dict[str, dict[str, int]]] = []
        self._moment_batch_size = 2048
        self._finalized = False
        self._started_utc = datetime.now(timezone.utc)
        self._started_monotonic = time.perf_counter()

    def _moments_for(self, scope: str) -> _VectorMoments:
        if scope not in self.moments:
            agg = _VectorMoments(len(self.feature_order))
            agg.set_feature_order(self.feature_order)
            self.moments[scope] = agg
        return self.moments[scope]

    def observe(self, row: PreparedRow) -> None:
        if self._finalized:
            raise Phase6AuditError("cannot append rows after finalization")
        if self._synthetic_only and row.metadata.get("synthetic_fixture") is not True:
            raise Phase6AuditError("synthetic-only collector rejects rows without a synthetic-fixture marker")
        meta = row.metadata
        source_path = str(meta.get("source_relative_path", ""))
        _validate_source_relative_path(source_path)
        self.source_paths_seen.add(source_path.replace("\\", "/"))
        if meta.get("fold_id") != self.fold_id or meta.get("split_manifest_id") != self.plan.manifest_id:
            raise Phase6AuditError("row fold/manifest identity mismatch")
        if meta.get("split_intervals_sha256") != self.interval_fingerprint:
            raise Phase6AuditError("row interval fingerprint mismatch")
        if meta.get("eligibility_policy_version") != CONTAINMENT_POLICY_VERSION or meta.get("eligibility_policy_sha256") != CONTAINMENT_POLICY_SHA256:
            raise Phase6AuditError("row completed-flow policy fingerprint mismatch")
        self.total_rows += 1
        partition = str(meta.get("assigned_partition", row.partition))
        self.partition_counts[(partition, "assigned")] += 1
        if not row.eligible:
            self.partition_counts[(partition, "excluded")] += 1
            if row.exclusion_reason == "invalid_duration":
                self.invalid_duration_rows += 1
                binary_excluded = "BENIGN" if row.target == 0 else "ATTACK" if row.target == 1 else "UNKNOWN"
                self.invalid_duration_by_support[(partition, binary_excluded, row.raw_label)] += 1
        else:
            self.partition_counts[(partition, "eligible")] += 1
        if row.target not in (0, 1):
            raise Phase6AuditError("unknown labels fail closed, including in non-fit partitions")
        if row.exclusion_reason in {"invalid_timestamp", "unexpected_timestamp_date", "unknown_label"}:
            raise Phase6AuditError("malformed timestamps, unexpected dates and unknown labels fail closed")
        if not row.raw_label or (row.target == 0) != (row.raw_label.strip() == self.config["labels"]["benign_raw_label"]):
            raise Phase6AuditError("binary target and preserved raw label disagree")
        self.eligibility.record(row)
        if not (row.eligible and partition == "inner_fit"):
            # Crucially, never inspect validation/outer feature values or cleaning counters.
            return
        if list(row.values) != self.feature_order:
            raise Phase6AuditError("fit row does not contain exactly the frozen 66-feature schema")
        source_ordinal = meta.get("source_row_number")
        if not isinstance(source_ordinal, int) or source_ordinal < 2:
            raise Phase6AuditError("synthetic source row number must include a CSV header and data ordinal")
        row_ordinal = source_ordinal - 2
        # Do not retain Flow ID, IPs, timestamps, or raw label in sample-priority keys.
        vector = np.asarray([np.nan if row.values[name] is None else float(row.values[name]) for name in self.feature_order], dtype=np.float64)
        cleaning = row.cleaning_counts or {}
        self.fit_rows += 1
        label = row.raw_label
        binary = "BENIGN" if row.target == 0 else "ATTACK"
        self.raw_support[label] += 1
        self.class_support[binary] += 1
        self.rows_by_scope["all_fit"] += 1
        self.rows_by_scope[binary] += 1
        self.rows_by_scope[f"raw::{label}"] += 1
        self._pending_vectors.append(vector)
        self._pending_labels.append(label)
        self._pending_targets.append(row.target)
        self._pending_cleanings.append(cleaning)
        if len(self._pending_vectors) >= self._moment_batch_size:
            self._flush_pending_moments()
        duration = row.values["Flow Duration"]
        if duration is None or not math.isfinite(float(duration)) or float(duration) < 0:
            raise Phase6AuditError("eligible fit row has an invalid Flow Duration")
        duration_scope = f"{binary}|{label}"
        if float(duration) == 0.0:
            self.rate_duration_counts[(duration_scope, "Flow Duration", "zero_duration")] += 1
            for rate in RATE_FEATURES:
                value = row.values[rate]
                if value is None:
                    self.rate_duration_counts[(duration_scope, rate, "cleaned_missing_at_zero_duration")] += 1
                for category in ("missing_token", "missing", "nonnumeric", "nonfinite", "positive_infinity", "negative_infinity", "zero_duration_undefined"):
                    n = int(cleaning.get(category, {}).get(rate, 0))
                    if n:
                        self.rate_duration_counts[(duration_scope, rate, category)] += n
        if row.target == 0:
            self.benign_census.append(vector.copy())
        sampling_started = time.perf_counter() if self.profile_metrics is not None else 0.0
        for active_seed in SEEDS:
            sample_state = self.samplers[active_seed]
            stable_key = _source_key(active_seed, self.fold_id, source_path, row_ordinal)
            sample_state["natural"].add_with_key(vector, stable_key, label)
            if row.target == 1:
                sample_state["attack"].add_with_key(vector, stable_key)
                per_label = sample_state["raw_labels"].setdefault(
                    label, BottomKSampler(self.capacity["label"], active_seed, self.fold_id, 66))
                per_label.add_with_key(vector, stable_key)
        if self.profile_metrics is not None:
            self.profile_metrics["hashing_and_bottom_k_maintenance"] = self.profile_metrics.get("hashing_and_bottom_k_maintenance", 0.0) + time.perf_counter() - sampling_started

    def _flush_pending_moments(self) -> None:
        if not self._pending_vectors:
            return
        started = time.perf_counter() if self.profile_metrics is not None else 0.0
        matrix = np.vstack(self._pending_vectors)
        labels = np.asarray(self._pending_labels, dtype=object)
        targets = np.asarray(self._pending_targets, dtype=np.int8)
        cleanings = self._pending_cleanings
        self._moments_for("all_fit").add_batch(matrix, cleanings)
        for scope, mask in (("BENIGN", targets == 0), ("ATTACK", targets == 1)):
            if np.any(mask):
                self._moments_for(scope).add_batch(matrix[mask], [c for c, keep in zip(cleanings, mask) if keep])
        for label in sorted(set(labels.tolist()), key=lambda value: value.encode("utf-8")):
            mask = labels == label
            self._moments_for(f"raw::{label}").add_batch(matrix[mask], [c for c, keep in zip(cleanings, mask) if keep])
        if self.profile_metrics is not None:
            self.profile_metrics["exact_streaming_aggregation"] = self.profile_metrics.get("exact_streaming_aggregation", 0.0) + time.perf_counter() - started
        self._pending_vectors.clear()
        self._pending_labels.clear()
        self._pending_targets.clear()
        self._pending_cleanings.clear()

    def _sample_summaries(self, active_seed: int) -> dict[str, Any]:
        state = self.samplers[active_seed]
        return {"natural": state["natural"].matrix(), "attack": state["attack"].matrix(),
                "benign": np.vstack(self.benign_census) if self.benign_census else np.empty((0, 66)),
                "natural_labels": state["natural"].ordered_labels(),
                "raw_labels": {label: sampler.matrix() for label, sampler in state["raw_labels"].items()}}

    def _balanced_mi_sample(self, active_seed: int, medians: dict[str, float]) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
        if self.fold_id.endswith("fold-1"):
            return np.empty((0, 66)), np.empty(0, dtype=np.int64), {"status": "descriptive_fold1_no_selector"}
        if not isinstance(medians, dict) or set(medians) != set(self.feature_order):
            raise Phase6AuditError("MI requires medians for the exact 66-feature order")
        benign = np.vstack(self.benign_census) if self.benign_census else np.empty((0, 66))
        requested = len(benign)
        attack_n = min(requested, sum(v for k, v in self.raw_support.items() if k != self.config["labels"]["benign_raw_label"]))
        if attack_n > MI_PER_CLASS_CAP:
            raise Phase6AuditError("BENIGN census exceeds the prespecified MI per-class capacity; fail closed")
        attack_support = {label: n for label, n in self.raw_support.items() if label != self.config["labels"]["benign_raw_label"]}
        quotas = largest_remainder_attack_quotas(attack_support, attack_n)
        state = self.samplers[active_seed]["raw_labels"]
        pieces = []
        for label in sorted(quotas, key=lambda value: value.encode("utf-8")):
            candidate = state[label].matrix() if label in state else np.empty((0, 66))
            quota = quotas[label]
            if len(candidate) < quota:
                raise Phase6AuditError("independent MI bottom-k state cannot satisfy its label quota")
            pieces.append(candidate[:quota])
        attack = np.vstack(pieces) if pieces else np.empty((0, 66))
        chosen = np.vstack([benign, attack])
        y = np.concatenate([np.zeros(len(benign), dtype=np.int64), np.ones(len(attack), dtype=np.int64)])
        # MI is calculated after the existing fold-specific fit artifact imputation.
        for i, feature in enumerate(self.feature_order):
            if np.any(~np.isfinite(chosen[:, i])):
                median = float(medians[feature])
                if not math.isfinite(median):
                    raise Phase6AuditError(f"nonfinite approved imputation median for {feature}")
                chosen[~np.isfinite(chosen[:, i]), i] = median
        return chosen, y, {"status": "ready", "benign_n": len(benign), "attack_n": len(attack),
                           "attack_label_quotas": quotas, "seed": active_seed}

    def finalize(self, *, medians: dict[str, float] | None = None,
                 support_reference: dict[str, Any] | None = None,
                 preprocessing_artifact_identity: dict[str, Any] | None = None,
                 require_complete_primary_audit: bool = False) -> dict[str, Any]:
        if self._finalized:
            raise Phase6AuditError("collector can only be finalized once")
        self._finalized = True
        self._flush_pending_moments()
        if self.fit_rows == 0:
            raise Phase6AuditError("no eligible inner-fit synthetic rows")
        if self.partition_counts[("inner_fit", "assigned")] != (
            self.partition_counts[("inner_fit", "eligible")] + self.partition_counts[("inner_fit", "excluded")]
        ):
            raise Phase6AuditError("fit partition row conservation failed")
        eligibility = self.eligibility.provenance()
        support_check = None
        if support_reference is not None:
            support_check = verify_support_reference(eligibility, support_reference, fold_id=self.fold_id)
        artifact_identity = None
        if medians is not None:
            if self.fold_id.endswith("fold-1"):
                raise Phase6AuditError("Fold 1 is descriptive only and cannot receive an MI ranking")
            artifact_identity = validate_preprocessing_artifact_identity(
                preprocessing_artifact_identity, plan=self.plan,
                feature_order=self.feature_order, config=self.config)
        if require_complete_primary_audit and not self.fold_id.endswith("fold-1"):
            if support_reference is None or support_check is None or support_check.get("matched") is not True:
                raise Phase6AuditError("primary-fold audit requires a matching independent support reference")
            if medians is None or artifact_identity is None:
                raise Phase6AuditError("primary-fold MI requires medians and identity from the verified Phase 5 artifact")
            if artifact_identity.get("artifact_verification_mode") != "verified_phase5_artifact":
                raise Phase6AuditError("primary-fold audit refuses synthetic or caller-supplied artifact medians")
            expected_benign = 12_047 if self.fold_id.endswith("fold-2") else 16_830
            if self.class_support.get("BENIGN", 0) != expected_benign:
                raise Phase6AuditError("primary-fold BENIGN census differs from the frozen Phase 5 fit reference")
        exact = []
        for scope, agg in self.moments.items():
            exact.extend(agg.rows(self.fold_id, scope, self.feature_order))
        distributions, spearman_rows, mi_rows = [], [], []
        summaries_by_seed: dict[int, dict[str, Any]] = {}
        for active_seed in SEEDS:
            samples = self._sample_summaries(active_seed)
            summaries_by_seed[active_seed] = samples
            distribution_started = time.perf_counter() if self.profile_metrics is not None else 0.0
            for scope in ("natural", "benign", "attack"):
                matrix = samples[scope]
                population_n = {"natural": self.fit_rows,
                                "benign": int(self.class_support.get("BENIGN", 0)),
                                "attack": int(self.class_support.get("ATTACK", 0))}[scope]
                for i, feature in enumerate(self.feature_order):
                    vals = matrix[:, i]
                    finite = vals[np.isfinite(vals)]
                    q = {f"p{int(p*100):02d}": type7_quantile(finite, p) if len(finite) else None
                         for p in (0.01, 0.05, 0.25, 0.50, 0.75, 0.95, 0.99)}
                    q25, q75 = q["p25"], q["p75"]
                    exact_scope = {"natural": "all_fit", "benign": "BENIGN", "attack": "ATTACK"}[scope]
                    exact_agg = self.moments.get(exact_scope)
                    exact_n = int(exact_agg.count[i]) if exact_agg is not None else 0
                    exact_variance = float(exact_agg.m2[i] / exact_n) if exact_n else None
                    exact_mean = float(exact_agg.mean[i]) if exact_n else None
                    exact_sd = math.sqrt(exact_variance) if exact_variance is not None and exact_variance >= 0 else None
                    distributions.append({"fold_id": self.fold_id, "seed": active_seed, "scope": scope,
                        "feature_index": i + 1, "feature": feature, "eligible_population_n": population_n,
                        "sample_rows_n": int(len(matrix)), "sample_fraction": (len(matrix) / population_n if population_n else None),
                        "sample_n": int(len(finite)), **q, "adjusted_fisher_pearson_skewness": adjusted_fisher_pearson(finite),
                        "near_constant_sd_flag": bool(exact_sd <= NEAR_CONSTANT_TOLERANCE * max(1.0, abs(exact_mean))) if exact_sd is not None else None,
                        "sample_iqr_zero_flag": bool(q25 == q75) if q25 is not None else None})
            for label, raw_matrix in samples["raw_labels"].items():
                matrix = raw_matrix[:min(RAW_LABEL_CAP, len(raw_matrix))]
                support_n = int(self.raw_support[label])
                for i, feature in enumerate(self.feature_order):
                    finite = matrix[:, i][np.isfinite(matrix[:, i])]
                    q = {f"p{int(p*100):02d}": type7_quantile(finite, p) if len(finite) else None
                         for p in (0.01, 0.05, 0.25, 0.50, 0.75, 0.95, 0.99)}
                    q25, q75 = q["p25"], q["p75"]
                    exact_scope = f"raw::{label}"
                    exact_agg = self.moments.get(exact_scope)
                    exact_n = int(exact_agg.count[i]) if exact_agg is not None else 0
                    exact_variance = float(exact_agg.m2[i] / exact_n) if exact_n else None
                    exact_mean = float(exact_agg.mean[i]) if exact_n else None
                    exact_sd = math.sqrt(exact_variance) if exact_variance is not None and exact_variance >= 0 else None
                    distributions.append({"fold_id": self.fold_id, "seed": active_seed, "scope": f"raw::{label}",
                        "feature_index": i + 1, "feature": feature, "eligible_population_n": support_n,
                        "sample_rows_n": int(len(matrix)), "sample_fraction": (len(matrix) / support_n if support_n else None),
                        "sample_n": int(len(finite)), **q, "adjusted_fisher_pearson_skewness": adjusted_fisher_pearson(finite),
                        "near_constant_sd_flag": bool(exact_sd <= NEAR_CONSTANT_TOLERANCE * max(1.0, abs(exact_mean))) if exact_sd is not None else None,
                        "sample_iqr_zero_flag": bool(q25 == q75) if q25 is not None else None})
            if self.profile_metrics is not None:
                self.profile_metrics["distribution_quantiles_skew_and_flags"] = self.profile_metrics.get("distribution_quantiles_skew_and_flags", 0.0) + time.perf_counter() - distribution_started
            # Pairwise class-conditional correlation only; no mixed-class matrix.
            spearman_started = time.perf_counter() if self.profile_metrics is not None else 0.0
            for class_name in ("BENIGN", "ATTACK"):
                matrix = samples["benign"] if class_name == "BENIGN" else samples["attack"]
                for pair in spearman_pairwise(matrix, self.feature_order):
                    spearman_rows.append({"fold_id": self.fold_id, "seed": active_seed, "binary_class": class_name, **pair})
            if self.profile_metrics is not None:
                self.profile_metrics["pairwise_complete_spearman"] = self.profile_metrics.get("pairwise_complete_spearman", 0.0) + time.perf_counter() - spearman_started
            if medians is not None and not self.fold_id.endswith("fold-1"):
                mi_started = time.perf_counter() if self.profile_metrics is not None else 0.0
                balanced, y, sample_info = self._balanced_mi_sample(active_seed, medians)
                encoded_by_feature = []
                for i, feature in enumerate(self.feature_order):
                    encoded, encoder = encode_mi_feature(feature, balanced[:, i])
                    if encoded is None:
                        continue
                    score = mutual_information_from_codes(encoded, y)
                    encoded_by_feature.append({"feature": feature, **score, "encoding": encoder})
                ranked = rank_mi_scores(encoded_by_feature, self.feature_order)
                for row in ranked:
                    mi_rows.append({"fold_id": self.fold_id, "seed": active_seed, **sample_info, **row})
                if self.profile_metrics is not None:
                    self.profile_metrics["mutual_information_encoding_and_scoring"] = self.profile_metrics.get("mutual_information_encoding_and_scoring", 0.0) + time.perf_counter() - mi_started
        if medians is None and not self.fold_id.endswith("fold-1"):
            mi_status = "not_calculated_no_phase5_fit_artifact_medians_supplied"
        elif self.fold_id.endswith("fold-1"):
            mi_status = "descriptive_only_fold1"
        elif artifact_identity and artifact_identity.get("artifact_verification_mode") == "verified_phase5_artifact":
            mi_status = "calculated_from_verified_phase5_artifact"
        else:
            mi_status = "calculated_synthetic_fixture_only"
        sample_sizes = {}
        sample_composition = {}
        for active_seed, state in self.samplers.items():
            natural_labels = state["natural"].ordered_labels()
            natural_composition = Counter(label for label in natural_labels if label is not None)
            raw_state_sizes = {k: len(v._heap) for k, v in sorted(state["raw_labels"].items())}
            sample_sizes[str(active_seed)] = {
                "natural_population_n": state["natural"].seen,
                "natural_sample_n": len(state["natural"]._heap),
                "benign_census_n": len(self.benign_census),
                "attack_population_n": state["attack"].seen,
                "attack_sample_n": len(state["attack"]._heap),
                "raw_attack_label_population_n": {k: v.seen for k, v in sorted(state["raw_labels"].items())},
                "raw_attack_label_state_n": raw_state_sizes,
                "raw_attack_label_descriptive_sample_n": {k: min(RAW_LABEL_CAP, n) for k, n in raw_state_sizes.items()},
            }
            natural_n = len(natural_labels)
            sample_composition[str(active_seed)] = {
                "natural_total_rows_n": natural_n,
                "natural_binary_raw_label_counts": dict(sorted(natural_composition.items())),
                "natural_sample_fraction": natural_n / self.fit_rows if self.fit_rows else None,
                "attack_sample_rows_n": len(state["attack"]._heap),
                "attack_sample_fraction": len(state["attack"]._heap) / self.class_support.get("ATTACK", 1),
                "benign_sample_rows_n": len(self.benign_census),
                "benign_is_census": True,
                "raw_attack_label_descriptive": {
                    label: {"population_n": int(self.raw_support[label]), "sample_rows_n": min(RAW_LABEL_CAP, state["raw_labels"][label].seen),
                            "sample_fraction": min(RAW_LABEL_CAP, state["raw_labels"][label].seen) / self.raw_support[label]}
                    for label in sorted(state["raw_labels"], key=lambda x: x.encode("utf-8"))
                },
            }

        mi_sensitivity = _mi_seed_sensitivity(mi_rows)
        if require_complete_primary_audit and not self.fold_id.endswith("fold-1"):
            if mi_status != "calculated_from_verified_phase5_artifact" or len(mi_rows) != 130 or mi_sensitivity.get("status") != "measured":
                raise Phase6AuditError("primary-fold MI or two-seed sensitivity output is incomplete")
            if any(int(row["benign_n"]) != expected_benign or int(row["attack_n"]) != expected_benign for row in mi_rows):
                raise Phase6AuditError("primary-fold balanced MI sample support is unexpected")
        rate_rows = []
        benign_label = self.config["labels"]["benign_raw_label"]
        for label, label_n in sorted(self.raw_support.items()):
            binary = "BENIGN" if label == benign_label else "ATTACK"
            scope = f"{binary}|{label}"
            zero_n = self.rate_duration_counts.get((scope, "Flow Duration", "zero_duration"), 0)
            for feature in RATE_FEATURES:
                def count(counter: str) -> int:
                    return int(self.rate_duration_counts.get((scope, feature, counter), 0))
                rate_rows.append({
                    "fold_id": self.fold_id, "binary_class": binary, "raw_label": label,
                    "eligible_fit_rows": int(label_n), "feature": feature,
                    "zero_duration_rows": int(zero_n),
                    "cleaned_missing_at_zero_duration": count("cleaned_missing_at_zero_duration"),
                    "missing_token_at_zero_duration": count("missing_token"),
                    "nonnumeric_at_zero_duration": count("nonnumeric"),
                    "nonfinite_at_zero_duration": count("nonfinite"),
                    "positive_infinity_at_zero_duration": count("positive_infinity"),
                    "negative_infinity_at_zero_duration": count("negative_infinity"),
                    "finite_rate_made_undefined_by_zero_duration": count("zero_duration_undefined"),
                })
        finished_utc = datetime.now(timezone.utc)
        return {
            "fold_id": self.fold_id, "manifest_id": self.plan.manifest_id,
            "split_intervals_sha256": self.interval_fingerprint,
            "containment_policy_version": CONTAINMENT_POLICY_VERSION,
            "containment_policy_sha256": CONTAINMENT_POLICY_SHA256,
            "fit_rows": self.fit_rows, "all_rows": self.total_rows,
            "started_utc": self._started_utc.isoformat(), "finished_utc": finished_utc.isoformat(),
            "runtime_seconds": time.perf_counter() - self._started_monotonic,
            "source_paths_seen": sorted(self.source_paths_seen),
            "partition_counts": {f"{part}|{kind}": count for (part, kind), count in sorted(self.partition_counts.items())},
            "invalid_duration_excluded_rows": self.invalid_duration_rows,
            "invalid_duration_by_support": [{"partition": part, "binary_class": binary, "raw_label": raw, "rows": n}
                                            for (part, binary, raw), n in sorted(self.invalid_duration_by_support.items())],
            "rate_duration_audit": rate_rows,
            "class_support": dict(sorted(self.class_support.items())),
            "raw_label_support": dict(sorted(self.raw_support.items())),
            "eligibility": eligibility, "support_reference_check": support_check,
            "feature_quality_exact": exact, "feature_distribution_sampled": distributions,
            "spearman_pairwise": spearman_rows, "mi": mi_rows, "mi_status": mi_status,
            "mi_seed_sensitivity": mi_sensitivity,
            "fit_artifact_medians": dict(medians) if medians is not None else None,
            "counter_semantics": {
                "finite_n_and_missing_n": "post-cleaning feature values; missing_n includes every nonfinite or missing cleaned value",
                "missing_token_n": "pre-cleaning recognized blank/NA text tokens; overlaps post-cleaning missing_n",
                "nonnumeric_to_missing_n": "pre-cleaning parse conversion failures only; may overlap missing_n",
                "nonfinite_n_and_signed_infinity_n": "pre-cleaning nonfinite numeric values; may overlap missing_n",
                "negative_masked_n": "pre-cleaning Bwd Header Length values rejected by the approved negative mask; included in post-cleaning missing_n",
                "zero_duration_undefined_n": "finite Flow Bytes/s or Flow Packets/s values made missing by the approved zero-duration rule",
            },
            "sample_manifest": {
                "sampling": "BLAKE2b digest_size=8, unsigned big-endian priority; bottom-k",
                "key_serialization": "UTF-8 decimal_seed|fold_id|POSIX_relative_source_path|zero_based_data_record_ordinal",
                "priority_tie_break": "ascending (unsigned_priority, UTF-8 path bytes, integer row ordinal)",
                "hash_collision": "lexical path bytes then row ordinal; chunk independent",
                "seeds": list(SEEDS), "natural_cap": self.capacity["natural"],
                "class_attack_cap": self.capacity["attack"], "raw_attack_label_cap": RAW_LABEL_CAP,
                "mi_per_raw_label_state_cap": self.capacity["label"],
                "raw_label_sample_state": "one independent bottom-k sampler per raw label and seed; capacity is max(5000, maximum MI quota); descriptive cap is selected from this sampler and MI quotas use the full retained state",
                "sample_sizes_by_seed": sample_sizes,
                "sample_composition_by_seed": sample_composition,
                "mi_status": mi_status,
                "benign_is_census": True,
                "flow_id_ip_or_feature_values_in_priority": False,
            },
            "fold3_release": self.release_evidence,
            "preprocessing_artifact_identity": artifact_identity,
            "synthetic_only": self._synthetic_only,
        }


def write_aggregate_reports(report: dict[str, Any], output_dir: str | Path) -> Path:
    """Write allowlisted aggregate-only output under a new immutable run directory."""
    synthetic_only = report.get("synthetic_only")
    if not isinstance(synthetic_only, bool):
        raise Phase6AuditError("report must explicitly identify synthetic versus production mode")
    if not synthetic_only and (report.get("production_audit_complete") is not True
            or report.get("source_stability") != "stable_before_after"):
        raise Phase6AuditError("production output requires completed support gates and stable source snapshots")
    target = Path(output_dir)
    run_pattern = r"phase6_synthetic_[A-Za-z0-9_-]+_\d{3}" if synthetic_only else r"phase6_audit_[A-Za-z0-9_-]+_\d{3}"
    if not re.fullmatch(run_pattern, target.name):
        raise Phase6AuditError("report destination must use an immutable, mode-specific versioned run ID")
    target.mkdir(parents=True, exist_ok=False)
    # Explicit allowlist: metadata, sampled vectors, and identifiers are not serialized.
    allowed = {"fold_id", "manifest_id", "split_intervals_sha256", "containment_policy_version",
               "containment_policy_sha256", "fit_rows", "all_rows", "source_paths_seen", "partition_counts",
               "started_utc", "finished_utc", "runtime_seconds",
               "invalid_duration_excluded_rows", "invalid_duration_by_support", "rate_duration_audit", "class_support", "raw_label_support", "eligibility",
               "support_reference_check", "feature_quality_exact", "feature_distribution_sampled",
               "spearman_pairwise", "mi", "mi_status", "mi_seed_sensitivity", "fit_artifact_medians", "counter_semantics", "sample_manifest", "fold3_release",
               "preprocessing_artifact_identity", "synthetic_only", "source_traversal",
               "source_file_snapshots", "source_schema_fingerprint_sha256", "source_stability",
               "production_audit_complete"}
    if set(report) - allowed:
        raise Phase6AuditError("report contains non-allowlisted fields")
    output = target / ("synthetic_audit_aggregates.json" if synthetic_only else "phase6_audit_aggregates.json")
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
    eligibility_rows = report["eligibility"]["aggregate_rows"]
    _write_csv(target / "support_conservation.csv", eligibility_rows)
    _write_csv(target / "feature_quality_exact.csv", report["feature_quality_exact"])
    _write_csv(target / "rate_duration_audit.csv", report["rate_duration_audit"])
    _write_csv(target / "feature_distribution_sampled.csv", report["feature_distribution_sampled"])
    _write_csv(target / "spearman_pairwise.csv", report["spearman_pairwise"])
    _write_csv(target / "mi_balanced_fit_only.csv", report["mi"])
    (target / "mi_seed_sensitivity.json").write_text(json.dumps(report["mi_seed_sensitivity"], indent=2, sort_keys=True) + "\n", encoding="utf-8")
    sample_manifest = {**report["sample_manifest"], "fold_id": report["fold_id"],
                       "manifest_id": report["manifest_id"], "fit_rows": report["fit_rows"],
                       "source_paths_seen": report["source_paths_seen"]}
    (target / "sample_manifest.json").write_text(json.dumps(sample_manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    provenance = {
        "run_id": target.name, "status": "synthetic_fixture_only" if synthetic_only else "production_aggregate_audit_complete",
        "started_utc": report["started_utc"], "finished_utc": report["finished_utc"],
        "runtime_seconds": report["runtime_seconds"],
        "python": sys.version, "platform": platform.platform(), "pandas": pd.__version__, "numpy": np.__version__,
        "fold_id": report["fold_id"], "manifest_id": report["manifest_id"],
        "split_intervals_sha256": report["split_intervals_sha256"],
        "containment_policy_sha256": report["containment_policy_sha256"],
        "source_paths": report["source_paths_seen"],
        "source_stability": report.get("source_stability", "not measured: synthetic-only fixture; no real source was opened"),
        "source_traversal": report.get("source_traversal"),
        "source_file_snapshots": report.get("source_file_snapshots"),
        "source_schema_fingerprint_sha256": report.get("source_schema_fingerprint_sha256"),
        "execution_release_identity": report.get("execution_release_identity"),
        "real_source_csv_accessed": not synthetic_only, "private_row_samples_written": False,
        "synthetic_only": synthetic_only,
    }
    (target / "run_provenance.json").write_text(json.dumps(provenance, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (target / "AUDIT_INTERPRETATION.md").write_text(
        ("# Synthetic Phase 6.3 collector output\n\n"
         "This versioned output was generated from synthetic fixtures only. It is not evidence about CIC-DDoS2019 traffic, "
         "feature distributions, MI relevance, correlation, model performance, or HPC compatibility. No real source CSV was opened.\n"
         if synthetic_only else
         "# Protocol A Phase 6.3 aggregate audit\n\n"
         "This report contains aggregates only. It reconciles row, binary-class and raw-label support to the frozen independent references. "
         "Source stability is recorded in run_provenance.json. It is an audit, not feature selection, model evaluation, or evidence of statistical independence.\n"),
        encoding="utf-8")
    return output


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("status\nno_rows\n", encoding="utf-8")
        return
    columns = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        import csv
        writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(value, ensure_ascii=False, sort_keys=True) if isinstance(value, (dict, list)) else value
                             for key, value in row.items()})
