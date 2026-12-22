"""Bounded Fold 2 feature assessment. Source access is restricted to synthetic fixtures."""
from __future__ import annotations

import csv
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import time

import numpy as np
import pandas as pd

from .containment import CONTAINMENT_POLICY_SHA256, fingerprint_intervals
from .eligibility import EligibilityAccumulator
from .partitions import PartitionPlan
from .phase64_release import EXPECTED_SUPPORT, FOLD_ID, NOVEMBER_RELATIVE, SOURCE_FILES, authorize, confirm_authorization
from .phase64_runtime import RSS_LIMIT_BYTES, enforce_memory_limit, peak_memory, require_fixture_root, snapshot
from .phase6_statistics import (
    ATTACK_CAP, NATURAL_CAP, RAW_LABEL_CAP, SEEDS, BottomKSampler, _source_key,
    adjusted_fisher_pearson, encode_mi_feature, largest_remainder_attack_quotas,
    mutual_information_from_codes, spearman_pairwise, type7_quantile,
)
from .phase64_features import ACTIVE, DEFERRED, INPUTS, LOG_UNITS, REASONS, estimate_scale, evaluate
from .pipeline import iter_prepared_rows, schema_fingerprint, source_files
from .support_reference import verify_support_reference

ROOT = Path(__file__).resolve().parents[3]
BENIGN_LIMIT = 12_047
COMPARATORS = {
    "LOG-DURATION": INPUTS["LOG-DURATION"],
    "LOG-BWD-BYTES": INPUTS["LOG-BWD-BYTES"],
    "SHARE-PACKETS": (*INPUTS["SHARE-PACKETS"], "Down/Up Ratio"),
    "SHARE-BYTES": (*INPUTS["SHARE-BYTES"], "Subflow Fwd Bytes", "Subflow Bwd Bytes"),
    "ASYM-PACKET-SIZE": (*INPUTS["ASYM-PACKET-SIZE"][:2], "Avg Fwd Segment Size", "Avg Bwd Segment Size"),
    "CV-IAT-FLOW": (*INPUTS["CV-IAT-FLOW"][:2], "Flow IAT Min", "Flow IAT Max", "Flow Duration"),
}
SOURCE_COLUMNS = tuple(dict.fromkeys(
    name for columns in (*INPUTS.values(), *COMPARATORS.values()) for name in columns))
PINNED = {
    "config": ("configs/data/protocol_a_binary.json", "3f5b65ec55a4f3c12b6f35c6f1e015288aad174b01590fb6fa24cb9f7ebb4b39"),
    "manifest": ("configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_2_v1_20261204.approved_frozen.json",
                 "23886cabcd1447ff1e0226fd09dd90e299d70436a350688e17674d63be985a02"),
    "support_reference": ("configs/splits/protocol_a_binary_fold2_audit_reference_v1.json",
                          "f1d8ea3c4448039fad15ed5e0b956f4636f7dafbf75e0da747b657938c2db417"),
    "candidate_registry": ("reports/dataset/phase6/feature_engineering_candidate_registry_v1.csv",
                           "379869b834fb327c55085b2d052d79a37df642a6b3496cbd457f89295ee618aa"),
}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_contract(root: Path = ROOT):
    actual = {}
    documents = {}
    for key, (relative, expected) in PINNED.items():
        data = (root / relative).read_bytes()
        if digest(data.replace(b"\r\n", b"\n")) != expected:
            raise ValueError(f"unapproved {key} identity")
        actual[key] = {"path": relative, "lf_normalized_sha256": expected, "file_sha256": digest(data)}
        if key != "candidate_registry":
            documents[key] = json.loads(data)
    config, reference = documents["config"], documents["support_reference"]
    if not set(SOURCE_COLUMNS) <= set(config["feature_allowlist"]):
        raise ValueError("candidate comparator is outside the approved baseline")
    plan = PartitionPlan.from_dict(documents["manifest"])
    support = reference["partitions"]["inner_fit"]
    attack = support["eligible_raw_attack_label_rows"]
    quotas = largest_remainder_attack_quotas(attack, BENIGN_LIMIT)
    if (plan.fold_id != FOLD_ID or plan.protocol_id != "protocol_a_binary"
            or reference["fold_id"] != FOLD_ID
            or documents["manifest"]["split_intervals_sha256"] != fingerprint_intervals(plan)
            or documents["manifest"]["containment_policy"]["sha256"] != CONTAINMENT_POLICY_SHA256
            or support["eligible_rows"] != 6_473_810
            or support["eligible_binary_class_rows"] != {"BENIGN": BENIGN_LIMIT, "ATTACK": 6_461_763}
            or attack != {"LDAP": 1_915_122, "MSSQL": 702_184, "NetBIOS": 3_657_497, "Portmap": 186_960}
            or quotas != {"LDAP": 3570, "MSSQL": 1309, "NetBIOS": 6819, "Portmap": 349}):
        raise ValueError("frozen support, policy or allocation mismatch")
    return config, plan, reference, actual, quotas


def feature_columns(matrix: np.ndarray) -> dict[str, np.ndarray]:
    return {name: matrix[:, i] for i, name in enumerate(SOURCE_COLUMNS)}


def summarize(values: np.ndarray) -> dict:
    finite = values[np.isfinite(values)]
    n = len(finite)
    result = {"rows": len(values), "finite_n": n, "missing_n": len(values) - n}
    if not n:
        return {**result, **dict.fromkeys(
            ("minimum", "maximum", "p01", "p25", "median", "p75", "p99", "adjusted_skewness",
             "zero_n", "zero_fraction", "largest_point_mass_fraction", "sample_zero_iqr"))}
    low, high = float(finite.min()), float(finite.max())
    scaled = finite / max(abs(low), abs(high)) if low != high else finite
    skew = adjusted_fisher_pearson(scaled) if low != high else None
    zero = int(np.count_nonzero(finite == 0))
    q = [type7_quantile(finite, p) for p in (.01, .25, .5, .75, .99)]
    return {**result, "minimum": low, "maximum": high, "p01": q[0], "p25": q[1],
            "median": q[2], "p75": q[3], "p99": q[4],
            "adjusted_skewness": skew if skew is not None and np.isfinite(skew) else None,
            "zero_n": zero, "zero_fraction": zero / n,
            "largest_point_mass_fraction": int(np.unique(finite, return_counts=True)[1].max()) / n,
            "sample_zero_iqr": q[1] == q[3]}


def matched_mi(candidate: str, output: np.ndarray, originals: dict[str, np.ndarray],
               targets: np.ndarray, seed: int) -> list[dict]:
    """Use one complete-case population per candidate/comparator pair."""
    return [row for name, values in originals.items()
            for row in _pair_mi(candidate, output, name, values, targets, seed)]


def _pair_mi(candidate, output, comparator, original, targets, seed):
    mask = np.isfinite(output) & np.isfinite(original)
    retained = targets[mask]
    n = len(retained)
    attack = int(np.count_nonzero(retained))
    benign = n - attack
    prevalence = attack / n if n else None
    entropy = None if not n else (0.0 if not attack or not benign else
                                   float(-prevalence * np.log(prevalence) - (1 - prevalence) * np.log1p(-prevalence)))
    shared = {
        "candidate": candidate, "comparator": comparator, "seed": seed, "population": "matched_pair_complete_case",
        "original_benign": int(np.count_nonzero(targets == 0)), "original_attack": int(np.count_nonzero(targets == 1)),
        "original_support": len(targets), "retained_support": n,
        "retained_benign": benign, "retained_attack": attack, "attack_prevalence": prevalence,
        "target_entropy_nats": entropy,
    }
    comparisons = []
    for name, values in ((candidate, output), (comparator, original)):
        if not benign or not attack:
            comparisons.append({**shared, "feature": name, "status": "insufficient_class_support",
                                "encoding": None, "raw_mi_nats": None, "first_order_adjustment_nats": None,
                                "adjusted_mi_nats": None, "effective_x_categories": None,
                                "effective_y_categories": None, "contingency_table": None})
            continue
        codes, encoding = encode_mi_feature(name, values[mask])
        comparisons.append({**shared, "feature": name, "status": "measured", "encoding": encoding,
                            **mutual_information_from_codes(codes, retained)})
    return comparisons


class FitAssessment:
    """Keep a bounded batch and two seed-indexed sets of sampled vectors in memory."""

    def __init__(self, batch_size: int = 20_000):
        if not 1 <= batch_size <= 20_000:
            raise ValueError("assessment batch size must be in [1, 20000]")
        self.batch = np.empty((batch_size, len(SOURCE_COLUMNS)), dtype=np.float64)
        self.labels: list[str] = []
        self.cleaned_nonfinite = np.zeros(self.batch.shape, dtype=bool)
        self.width = len(SOURCE_COLUMNS)
        self.fit_rows = Counter()
        self.quality = {}
        self.log_extrema = {}
        self.samples = {
            seed: {"natural": BottomKSampler(NATURAL_CAP, seed, FOLD_ID, self.width),
                   "BENIGN": BottomKSampler(BENIGN_LIMIT, seed, FOLD_ID, self.width),
                   "ATTACK": BottomKSampler(ATTACK_CAP, seed, FOLD_ID, self.width),
                   "labels": {}}
            for seed in SEEDS
        }
        self.compute_wall = Counter()

    def observe(self, row) -> None:
        if row.metadata.get("fold_id") != FOLD_ID:
            raise ValueError("assessment accepts Fold 2 rows only")
        if not row.eligible or row.partition != "inner_fit":
            return
        if row.raw_label not in {"BENIGN", "LDAP", "MSSQL", "NetBIOS", "Portmap"}:
            raise ValueError("unexpected Fold 2 fit label")
        if row.target != int(row.raw_label != "BENIGN"):
            raise ValueError("raw label and binary target disagree")
        source_number = row.metadata.get("source_row_number")
        if not isinstance(source_number, int) or source_number < 2:
            raise ValueError("missing original source row number")
        i = len(self.labels)
        self.labels.append(row.raw_label)
        self.fit_rows[row.raw_label] += 1
        if self.fit_rows["BENIGN"] > BENIGN_LIMIT:
            raise ValueError("BENIGN census capacity exceeded")
        vector = self.batch[i]
        vector[:] = [np.nan if row.values[name] is None else row.values[name] for name in SOURCE_COLUMNS]
        self.cleaned_nonfinite[i] = [bool(row.cleaning_counts.get("nonfinite", {}).get(name)) for name in SOURCE_COLUMNS]
        for seed, states in self.samples.items():
            key = _source_key(seed, FOLD_ID, row.metadata["source_relative_path"], source_number - 2)
            states["natural"].add_with_key(vector, key, row.raw_label)
            if row.target == 0:
                states["BENIGN"].add_with_key(vector, key, row.raw_label)
            else:
                states["ATTACK"].add_with_key(vector, key, row.raw_label)
                labels = states["labels"]
                if row.raw_label not in labels:
                    labels[row.raw_label] = BottomKSampler(BENIGN_LIMIT, seed, FOLD_ID, self.width)
                labels[row.raw_label].add_with_key(vector, key, row.raw_label)
        if len(self.labels) == len(self.batch):
            self.flush()

    def flush(self) -> None:
        if not self.labels:
            return
        labels = np.asarray(self.labels)
        columns = feature_columns(self.batch[:len(labels)])
        provenance_nonfinite = feature_columns(self.cleaned_nonfinite[:len(labels)])
        for candidate in (*ACTIVE, *DEFERRED):
            started = time.perf_counter()
            screen = candidate in LOG_UNITS or candidate in DEFERRED
            evaluation = evaluate(candidate, columns, fold_id=FOLD_ID, screen_only=screen)
            flags = dict(evaluation.flags)
            flags["nonfinite_removed_by_cleaning"] = np.logical_or.reduce([
                provenance_nonfinite[name] for name in INPUTS[candidate]
            ])
            if candidate in LOG_UNITS:
                x = columns[INPUTS[candidate][0]]
                finite = np.isfinite(x)
                flags.update({"log_finite_positive": finite & (x > 0), "log_zero": finite & (x == 0),
                              "log_cleaned_missing": np.isnan(x), "log_invalid_negative": finite & (x < 0)})
                good = x[finite & (x >= 0)]
                if len(good):
                    lo, hi = self.log_extrema.get(candidate, (np.inf, -np.inf))
                    self.log_extrema[candidate] = (min(lo, float(good.min())), max(hi, float(good.max())))
            for raw_label in np.unique(labels):
                selected = labels == raw_label
                counter = self.quality.setdefault((candidate, str(raw_label)), Counter())
                counts = np.bincount(evaluation.reason[selected], minlength=len(REASONS))
                counter["rows"] += int(selected.sum())
                for name, count in zip(REASONS, counts):
                    counter[f"disposition_{name}"] += int(count)
                for name, flag in flags.items():
                    counter[f"flag_{name}"] += int(flag[selected].sum())
            self.compute_wall[candidate] += time.perf_counter() - started
        self.labels.clear()

    def finalize(self, identities: dict) -> tuple[dict, dict]:
        self.flush()
        quotas = largest_remainder_attack_quotas(
            {name: count for name, count in self.fit_rows.items() if name != "BENIGN"},
            min(self.fit_rows["BENIGN"], sum(n for label, n in self.fit_rows.items() if label != "BENIGN")),
        )
        scales = {}
        scale_report = []
        sample_report = []
        for seed, states in self.samples.items():
            enforce_memory_limit()
            sample = states["natural"].matrix()
            cols = feature_columns(sample)
            for candidate, units in LOG_UNITS.items():
                scale = estimate_scale(candidate, cols[INPUTS[candidate][0]], FOLD_ID, seed)
                scales[seed, candidate] = scale
                scale_report.append({**asdict(scale), "units": units,
                                     "estimator": "Type-7 median of positive finite natural-sample values",
                                     "status": "ready" if scale.value is not None else "deferred",
                                     "role": "reference" if seed == SEEDS[0] else "sensitivity_only",
                                     "sample_sha256": digest(sample.astype("<f8", copy=False).tobytes()),
                                     "sample_membership_sha256": states["natural"].membership_sha256(),
                                     "sample_scope": "natural", "source_columns": SOURCE_COLUMNS,
                                     "fingerprints": identities})
            sample_report.append({
                "seed": seed, "natural": len(sample), "benign": states["BENIGN"].seen,
                "attack_selected": min(ATTACK_CAP, states["ATTACK"].seen),
                "per_attack_label_retained": {name: len(sampler._heap) for name, sampler in states["labels"].items()},
                "retained_vectors": sum(len(s._heap) for s in (states["natural"], states["BENIGN"],
                                                              states["ATTACK"], *states["labels"].values())),
                "raw_label_descriptive_cap": RAW_LABEL_CAP, "balanced_mi_attack_quotas": quotas,
                "membership_sha256": {
                    scope: states[scope].membership_sha256() for scope in ("natural", "BENIGN", "ATTACK")
                } | {
                    f"raw:{name}": sampler.membership_sha256(RAW_LABEL_CAP)
                    for name, sampler in states["labels"].items()
                } | {
                    f"mi:{name}": states["labels"][name].membership_sha256(count)
                    for name, count in quotas.items()
                } | {"mi:BENIGN": states["BENIGN"].membership_sha256(sum(quotas.values()))},
            })
        extrema = {}
        for candidate, endpoints in self.log_extrema.items():
            scale = scales[SEEDS[0], candidate]
            checked = evaluate(candidate, {INPUTS[candidate][0]: endpoints}, fold_id=FOLD_ID, scale=scale)
            extrema[candidate] = {
                "exact_eligible_fit_valid_input_extrema": endpoints,
                "monotonic_output_endpoints": checked.values.tolist() if np.isfinite(checked.values).all() else None,
                "status": "finite_endpoint_check" if np.isfinite(checked.values).all() else "scale_deferred",
            }
        grouped_quality = {}
        for (candidate, raw), counter in sorted(self.quality.items()):
            binary = "BENIGN" if raw == "BENIGN" else "ATTACK"
            grouped_quality.setdefault((candidate, "all_fit", "", ""), Counter()).update(counter)
            grouped_quality.setdefault((candidate, "binary_class", binary, ""), Counter()).update(counter)
            grouped_quality[candidate, "raw_label", binary, raw] = counter
        exact = []
        for (candidate, scope, binary, raw), counter in sorted(grouped_quality.items()):
            if sum(counter[f"disposition_{reason}"] for reason in REASONS) != counter["rows"]:
                raise ValueError("candidate disposition conservation failed")
            screened = candidate in DEFERRED or candidate in LOG_UNITS
            propagated = counter["disposition_missing_input"]
            exact.append({
                "candidate": candidate, "scope": scope, "raw_label": raw,
                "binary_class": binary,
                "measurement_scope": "input_support_screen" if screened else "exact_candidate_output",
                "propagated_missing_n": propagated,
                "introduced_missing_n": None if screened else counter["rows"] - propagated - counter["disposition_eligible"],
                **counter,
            })
        distributions, correlations, mi = [], [], []
        compute_sample = Counter()
        for seed, states in self.samples.items():
            enforce_memory_limit()
            benign = states["BENIGN"].matrix()
            label_matrices = {key: sampler.matrix() for key, sampler in states["labels"].items()}
            attack = np.concatenate([label_matrices[key][:count] for key, count in quotas.items() if count]
                                    or [np.empty((0, self.width))])
            balanced_n = sum(quotas.values())
            scopes = {"natural": states["natural"].matrix(), "BENIGN": benign, "ATTACK": states["ATTACK"].matrix(),
                      **{f"raw:{key}": matrix[:RAW_LABEL_CAP] for key, matrix in label_matrices.items()}}
            scopes["raw:BENIGN"] = benign
            if len(attack) != balanced_n or len(benign) < balanced_n:
                raise ValueError("balanced sample cannot meet deterministic quotas")
            balanced = feature_columns(np.concatenate((benign[:balanced_n], attack)))
            targets = np.repeat([0, 1], balanced_n)
            for candidate in ACTIVE:
                enforce_memory_limit()
                started = time.perf_counter()
                scale = scales.get((SEEDS[0], candidate))
                for scope, matrix in scopes.items():
                    cols = feature_columns(matrix)
                    output = evaluate(candidate, cols, fold_id=FOLD_ID, scale=scale)
                    context = {"candidate": candidate, "seed": seed, "scope": scope}
                    distributions.append({**context, "feature": candidate, "role": "after",
                                          "scale_status": "deferred" if scale is not None and scale.value is None else "available",
                                          **{f"sample_disposition_{reason}": int(np.count_nonzero(output.reason == i))
                                             for i, reason in enumerate(REASONS)},
                                          **summarize(output.values)})
                    for name in COMPARATORS[candidate]:
                        original = cols[name]
                        distributions.append({**context, "feature": name, "role": "before_on_candidate_finite",
                                              **summarize(np.where(np.isfinite(output.values), original, np.nan))})
                        if scope in {"natural", "BENIGN", "ATTACK"}:
                            pair = np.column_stack((output.values, original))
                            correlations.extend({**context, **record} for record in
                                                spearman_pairwise(pair, [candidate, name]))
                output = evaluate(candidate, balanced, fold_id=FOLD_ID, scale=scale).values
                mi.extend(matched_mi(candidate, output, {name: balanced[name] for name in COMPARATORS[candidate]},
                                     targets, seed))
                compute_sample[candidate] += time.perf_counter() - started
        sensitivity = compare_seeds(distributions, correlations, mi)
        return {"candidate_quality_exact.csv": exact, "candidate_distribution_sampled.csv": distributions,
                "candidate_spearman.csv": correlations, "candidate_mi.csv": mi,
                "candidate_seed_sensitivity.csv": sensitivity}, {
                    "samples": sample_report, "scales": scale_report, "log_extrema": extrema,
                    "exact_candidate_compute_seconds": dict(self.compute_wall),
                    "sample_candidate_compute_seconds": dict(compute_sample),
                }


def compare_seeds(distributions: list[dict], correlations: list[dict], mi: list[dict]) -> list[dict]:
    specs = [
        ("distribution", distributions, ("candidate", "scope", "feature", "role"),
         ("finite_n", "median", "adjusted_skewness", "zero_fraction", "largest_point_mass_fraction")),
        ("spearman", correlations, ("candidate", "scope", "feature_left", "feature_right"),
         ("spearman_rho", "pairwise_valid_n")),
        ("mi", mi, ("candidate", "comparator", "population", "feature"), ("adjusted_mi_nats", "retained_support", "attack_prevalence")),
    ]
    records = []
    for kind, rows, keys, metrics in specs:
        joined = {}
        for row in rows:
            key = tuple(row[k] for k in keys)
            joined.setdefault(key, {})[row["seed"]] = row
        for key, seeds in joined.items():
            a, b = (seeds[seed] for seed in SEEDS)
            for metric in metrics:
                x, y = a[metric], b[metric]
                delta = None if x is None or y is None else y - x
                records.append({"analysis": kind, **dict(zip(keys, key)), "metric": metric,
                                "seed_a": SEEDS[0], "seed_b": SEEDS[1], "value_a": x,
                                "value_b": y, "difference_b_minus_a": delta,
                                "status_a": a.get("status"), "status_b": b.get("status")})
    return records


def write_json(path: Path, content: dict) -> None:
    path.write_text(json.dumps(content, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def write_csv(path: Path, rows: list[dict]) -> None:
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows({k: json.dumps(v, allow_nan=False) if isinstance(v, (list, dict)) else v
                          for k, v in row.items()} for row in rows)


def collect_source(dataset_root, output_dir, *, synthetic_fixture: bool = False, chunk_size: int = 20_000,
                   synthetic_reference: dict | None = None, authorization_file=None,
                   archive_path=None, commit=None, approved_record_sha256=None) -> dict:
    """Authorize the actual source adapter before inventory, headers or chunks are accessed."""
    real = synthetic_fixture is not True
    if real and synthetic_reference is not None:
        raise PermissionError("real assessment refuses synthetic support references")
    release = approval = None
    if real:
        # Only non-source, pinned contract files may be inspected before authorization.
        from .phase64_release import REAL_DATA_EXECUTION_ENABLED
        if not REAL_DATA_EXECUTION_ENABLED:
            raise PermissionError("Phase 6.4 real-data execution is disabled")
    start = time.perf_counter()
    config, plan, frozen_reference, identities, approved_quotas = load_contract()
    if real:
        release, approval = authorize(
            authorization_file=authorization_file, code_root=ROOT, archive_path=archive_path, commit=commit,
            dataset_root=dataset_root, output_dir=output_dir, chunk_size=chunk_size,
            interval_sha=fingerprint_intervals(plan), containment_sha=CONTAINMENT_POLICY_SHA256)
        if approved_record_sha256 is not None and approval["record_sha256"] != approved_record_sha256:
            raise PermissionError("run authorization changed between CLI and source adapter")
        root = Path(dataset_root).resolve()
        reference = frozen_reference
    else:
        if any(value is not None for value in (authorization_file, archive_path, commit, approved_record_sha256)):
            raise PermissionError("synthetic mode does not accept real authorization context")
        root = require_fixture_root(dataset_root)
        if synthetic_reference is None or synthetic_reference.get("reference_id") != "phase64_generated_fixture":
            raise ValueError("independent constructed synthetic support is required")
        reference = synthetic_reference
    out = Path(output_dir).resolve()
    source_groups = {"csv-01-12", "csv-03-11"}
    if out == root or root in out.parents or source_groups.intersection(part.casefold() for part in out.parts):
        raise ValueError("output directory must be outside source trees")
    eligibility = EligibilityAccumulator()
    stage = "run_claim"
    claimed = False
    scope = "real_fold2_fit_only" if real else "synthetic_only"
    execution = {"started_at_utc": datetime.now(timezone.utc).isoformat()} if real else {}

    try:
        if real:
            # This leaf mkdir is atomic on PBS shared storage. Even a failed
            # claimed run keeps its directory, so a retry needs new approval.
            out.mkdir(parents=True, exist_ok=False)
            claimed = True
            confirm_authorization(authorization_file, approval["record_sha256"])
            if any((root / name).exists() for name in (
                    ".phase64_synthetic_fixture.json", ".phase6_synthetic_fixture.json")):
                raise PermissionError("real assessment refuses synthetic fixture roots")
        stage = "source_inventory"
        paths = source_files(root, config)
        expected = {f"{NOVEMBER_RELATIVE}/{name}" for name in SOURCE_FILES}
        if ({path.relative_to(root).as_posix() for path in paths} != expected
                or any(path != path.resolve() for path in paths)):
            raise ValueError("source inventory differs from the exact November allowlist")
        before = snapshot(paths, root)
        assessment = FitAssessment(chunk_size)
        if not real:
            out.mkdir(parents=True, exist_ok=False)
            claimed = True
        stage = "source_schema"
        enforce_memory_limit()
        source_schema = schema_fingerprint(paths)
        stage = "source_traversal"
        for index, row in enumerate(iter_prepared_rows(
                root, config, plan, chunk_size=chunk_size, only_paths=paths,
                feature_partitions={"inner_fit"}, eligibility_report=eligibility)):
            if index % 1024 == 0:
                enforce_memory_limit()
            assessment.observe(row)
        if snapshot(paths, root) != before:
            raise ValueError("source metadata changed during traversal")
        observed = eligibility.provenance()
        if real and (observed["total_rows"] != EXPECTED_SUPPORT["source_rows"]
                     or any(r["binary_class"] == "UNKNOWN" or r["exclusion_reason"] in {
                         "unexpected_timestamp_date", "invalid_timestamp", "invalid_duration"}
                            for r in observed["aggregate_rows"])):
            raise ValueError("real source support or source-wide quality differs from frozen expectations")
        if not real and {row["partition"] for row in observed["aggregate_rows"]} != set(reference["partitions"]):
            raise ValueError("synthetic partition inventory did not reconcile")
        reconciled = verify_support_reference(observed, reference, fold_id=FOLD_ID)
        elapsed_stream = time.perf_counter() - start
        stage = "sample_finalization"
        enforce_memory_limit()
        finalize_start = time.perf_counter()
        tables, final = assessment.finalize(identities)
        finalization_elapsed = time.perf_counter() - finalize_start
        tables["support.csv"] = observed["aggregate_rows"]
        current_rss = enforce_memory_limit()
        stage = "aggregate_publication"
        for name, content in tables.items():
            write_csv(out / name, content)
        write_json(out / "candidate_scale_diagnostics.json", {"scales": final["scales"],
                                                               "exact_log_range_checks": final["log_extrema"]})
        peak, peak_method = peak_memory()
        performance = {
            "scope": scope, "source_rows": observed["total_rows"],
            "stream_and_setup_seconds": elapsed_stream,
            "sample_finalization_seconds": finalization_elapsed,
            "candidate_screen_seconds": final["exact_candidate_compute_seconds"],
            "candidate_sample_seconds": final["sample_candidate_compute_seconds"],
            "elapsed_before_provenance_seconds": time.perf_counter() - start,
            "peak_rss_bytes": peak if peak_method != "Windows peak working set" else None,
            "peak_working_set_bytes": peak if peak_method == "Windows peak working set" else None,
            "peak_memory_method": peak_method, "current_linux_rss_after_finalization_bytes": current_rss,
            "current_linux_rss_guard_bytes": RSS_LIMIT_BYTES,
        }
        write_json(out / "performance.json", performance)
        (out / "ASSESSMENT_INTERPRETATION.md").write_text(
            f"# Phase 6.4 assessment — {scope}\n\n"
            "This is a candidate assessment with no feature approval. Log exact counters describe input eligibility. "
            "Directional IAT rows describe support only. MI uses matched complete-case rows. "
            "No candidate has been approved for model use.\n", encoding="utf-8")
        provenance = {
            "schema": "phase64-assessment-v2", "status": "complete", "scope": scope,
            "run_id": out.name, "real_execution_enabled": real, "fold_id": FOLD_ID,
            "split_intervals_sha256": fingerprint_intervals(plan),
            "containment_policy_sha256": CONTAINMENT_POLICY_SHA256, "identities": identities,
            "implementation_sha256": {name: digest(Path(__file__).with_name(name).read_bytes())
                                       for name in ("phase64_assessment.py", "phase64_features.py")},
            "support_reconciliation": reconciled, "release_identity": release,
            "frozen_real_attack_quotas_verified": approved_quotas,
            "source_allowlist": sorted(before), "source_stable": True, "seeds": SEEDS,
            "source_schema_sha256": source_schema,
            "sample_capacities": {"natural": NATURAL_CAP, "benign": BENIGN_LIMIT, "attack": ATTACK_CAP,
                                  "raw_label_descriptive": RAW_LABEL_CAP, "per_attack_label_heap": BENIGN_LIMIT},
            "chunk_size": chunk_size, "samples": final["samples"],
            "versions": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__},
            "output_sha256": {p.name: digest(p.read_bytes()) for p in sorted(out.iterdir())},
            "contains_row_identifiers": False,
        }
        if real:
            provenance.update(authorization=approval, execution={
                **execution, "finished_at_utc": datetime.now(timezone.utc).isoformat(),
            })
        write_json(out / "assessment_provenance.json", provenance)
        return performance
    except (Exception, KeyboardInterrupt) as exc:
        if claimed:
            failure = {
                "schema": "phase64-assessment-v2", "status": "failed", "scope": scope,
                "stage": stage, "error_type": type(exc).__name__,
                "routed_rows": eligibility.provenance()["total_rows"],
                "partial_files": sorted(path.name for path in out.iterdir()),
            }
            if real:
                failure.update(authorization=approval, execution={
                    **execution, "finished_at_utc": datetime.now(timezone.utc).isoformat(),
                })
            write_json(out / "assessment_provenance.json", failure)
        raise
