"""One-pass, aggregate-only Fold 3 confirmation. Public real access is closed."""
from __future__ import annotations

from collections import defaultdict

import numpy as np

from .containment import fingerprint_intervals
from .phase64_features import estimate_scale, evaluate
from .phase64_runtime import enforce_memory_limit
from .phase66_representation import DECISION_SHA256, SCHEMA_SHA256, _check_row
from .phase6_statistics import (
    ATTACK_CAP, NATURAL_CAP, RAW_LABEL_CAP, SEEDS, BottomKSampler, _source_key,
    adjusted_fisher_pearson, spearman_pairwise,
)

FOLD = "coverage_priority_3fold-fold-3"
PAIRS = (
    ("Subflow Fwd Packets", "Total Fwd Packets"), ("Subflow Bwd Packets", "Total Backward Packets"),
    ("Subflow Fwd Bytes", "Total Length of Fwd Packets"), ("Subflow Bwd Bytes", "Total Length of Bwd Packets"),
    ("Avg Fwd Segment Size", "Fwd Packet Length Mean"), ("Avg Bwd Segment Size", "Bwd Packet Length Mean"),
    ("Packet Length Variance", "Packet Length Std"),
)
LIMITS = ("aggregate_only", "no_mi_or_feature_selection", "no_prediction_or_generalization_claim",
          "insufficient_support_and_material_concerns_require_owner_review")


def refuse_real_confirmation(*_args, **_kwargs):
    raise PermissionError("Fold 3 confirmation source adapter is disabled before input access")


def _summaries(vector):
    n = len(vector)
    a = vector[np.isfinite(vector)]
    qs = np.quantile(a, (.01, .05, .25, .5, .75, .95, .99)) if len(a) else None
    if len(a):
        # Skew is invariant to positive scaling; scale only its inputs for numerical stability.
        magnitude = float(np.max(np.abs(a)))
        skew = adjusted_fisher_pearson(a / magnitude) if magnitude else None
        if skew is not None and not np.isfinite(skew):
            skew = None
    else:
        skew = None
    return {"sample_rows": n, "finite_n": len(a), "missing_n": n-len(a),
            "quantiles_type7": qs.tolist() if qs is not None else None, "zero_iqr": bool(qs[2] == qs[4]) if qs is not None else None,
            "zero_n": int(np.count_nonzero(a == 0)), "adjusted_fisher_pearson_skewness": skew}


class _Confirmation:
    def __init__(self, contract, plan, reference):
        if plan.fold_id != FOLD:
            raise ValueError("confirmation requires the frozen Fold 3 plan")
        self.order = contract.input_order
        self.estimator = contract.output_order
        self.plan = plan
        self.interval_sha = fingerprint_intervals(plan)
        self.indices = {f: i for i, f in enumerate(self.order)}
        self.counts = defaultdict(lambda: np.zeros((6, len(self.order)), dtype=np.int64))
        self.duration_min = None
        self.duration_max = None
        self.batch = []
        fit_ref = reference["partitions"]["inner_fit"]
        benign = fit_ref["eligible_binary_class_rows"].get("BENIGN", 0)
        if not 0 < benign <= 16830:
            raise ValueError("BENIGN census capacity or support differs")
        raw = fit_ref["eligible_raw_attack_label_rows"]
        self.labels = set(raw) | {"BENIGN"}
        self.samplers = {
            seed: {scope: BottomKSampler(cap, seed, FOLD, len(self.order))
                   for scope, cap in {"natural": NATURAL_CAP, "BENIGN": benign, "ATTACK": ATTACK_CAP,
                                      **{f"raw:{label}": RAW_LABEL_CAP for label in raw}}.items()}
            for seed in SEEDS
        }

    def observe(self, row):
        if row.partition != "inner_fit" or not row.eligible:
            return
        _check_row(row, self.plan, interval_sha=self.interval_sha)
        if (tuple(row.values) != self.order or row.raw_label not in self.labels
                or row.target != int(row.raw_label != "BENIGN")):
            raise ValueError("eligible feature order, raw label or binary target differs")
        vector = np.fromiter((np.nan if x is None else x for x in row.values.values()), dtype=np.float64, count=len(self.order))
        masked = row.cleaning_counts.get("negative_masked", {})
        removed = row.cleaning_counts.get("nonfinite", {})
        self.batch.append((vector, row.raw_label, masked, removed))
        scopes = ("natural", "BENIGN") if not row.target else ("natural", "ATTACK", f"raw:{row.raw_label}")
        duration = vector[self.indices["Flow Duration"]]
        if np.isfinite(duration) and duration >= 0:
            self.duration_min = duration if self.duration_min is None else min(self.duration_min, duration)
            self.duration_max = duration if self.duration_max is None else max(self.duration_max, duration)
        for seed, samplers in self.samplers.items():
            key = _source_key(seed, FOLD, row.metadata["source_relative_path"], row.metadata["source_row_number"] - 2)
            for scope in scopes:
                samplers[scope].add_with_key(vector, key)
        if len(self.batch) == 4096:
            self.flush()

    def flush(self):
        if not self.batch:
            return
        matrix = np.vstack([r[0] for r in self.batch])
        labels = np.asarray([r[1] for r in self.batch])
        finite = np.isfinite(matrix)
        masked = np.asarray([[r[2].get(f, 0) for f in self.order] for r in self.batch], dtype=np.int64)
        removed = np.asarray([[r[3].get(f, 0) for f in self.order] for r in self.batch], dtype=np.int64)
        invalid = np.isinf(matrix)
        invalid[:, self.indices["Flow Duration"]] |= matrix[:, self.indices["Flow Duration"]] < 0
        selectors = {"all_fit": np.ones(len(matrix), dtype=bool), "BENIGN": labels == "BENIGN",
                     "ATTACK": labels != "BENIGN", **{f"raw:{label}": labels == label for label in self.labels}}
        for key, mask in selectors.items():
            valid = finite[mask] & ~invalid[mask]
            self.counts[key] += np.vstack((np.full(len(self.order), int(mask.sum())), valid.sum(axis=0),
                                          ((matrix[mask] == 0) & valid).sum(axis=0), invalid[mask].sum(axis=0),
                                          masked[mask].sum(axis=0), removed[mask].sum(axis=0)))
        self.batch.clear()

    def finalize(self):
        self.flush()
        duration = self.indices["Flow Duration"]
        models = {}
        for seed in SEEDS:
            natural = self.samplers[seed]["natural"].matrix()
            models[seed] = estimate_scale("LOG-DURATION", natural[:, duration], FOLD, seed)
        ref = models[SEEDS[0]]
        endpoints = None if self.duration_min is None else [float(self.duration_min), float(self.duration_max)]
        checked = (evaluate("LOG-DURATION", {"Flow Duration": endpoints}, fold_id=FOLD, scale=ref).values
                   if endpoints is not None else None)
        if checked is not None and not np.isfinite(checked).all():
            checked = None
        quality, distribution, pairs, diagnostics = [], [], [], []
        for scope in sorted(self.counts):
            values = self.counts[scope]
            for feature in self.estimator:
                original = "Flow Duration" if feature == "LOG-DURATION" else feature
                rows, finite, zero, invalid, masked, removed = map(int, values[:, self.indices[original]])
                if feature == "LOG-DURATION" and checked is None:
                    finite, zero = 0, 0
                quality.append({"scope": scope, "feature": feature, "rows": rows, "finite_n": finite,
                                "unavailable_n": rows-finite, "zero_n": zero, "invalid_after_cleaning_n": invalid,
                                "negative_masked_n": masked, "nonfinite_removed_n": removed,
                                "classification": "indeterminate" if not rows else "material_concern" if not finite or invalid else "corroborated"})
        for seed in SEEDS:
            for scope, sampler in self.samplers[seed].items():
                enforce_memory_limit()
                matrix = sampler.matrix()
                vals = matrix[:, duration]
                derived = evaluate("LOG-DURATION", {"Flow Duration": vals}, fold_id=FOLD, scale=ref).values
                paired = np.isfinite(derived)
                diagnostics.append({"seed": seed, "scope": scope, "population_seen_n": sampler.seen,
                                    "membership_sha256": sampler.membership_sha256(),
                                    "log_rank_agreement": spearman_pairwise(np.column_stack((vals, derived)),
                                                                           ["Flow Duration", "LOG-DURATION"])[0]})
                distribution.extend([
                    {"seed": seed, "scope": scope, "feature": feature, **_summaries(vector)}
                    for feature, vector in [("Flow Duration on paired rows", np.where(paired, vals, np.nan)),
                                            ("LOG-DURATION", derived)] +
                    [(name, matrix[:,self.indices[name]]) for name in self.estimator if name != "LOG-DURATION"]
                ])
                if scope in {"BENIGN", "ATTACK"}:
                    for left, right in PAIRS:
                        metrics, = spearman_pairwise(matrix[:,[self.indices[left],self.indices[right]]], [left,right])
                        rho = metrics["spearman_rho"]
                        pairs.append({"seed": seed,"scope": scope,**metrics,
                                      "classification": "indeterminate" if rho is None else "material_concern" if rho < .95 else "corroborated",
                                      "passes_099": rho is not None and rho >= .99,
                                      "passes_0999": rho is not None and rho >= .999})
        has_concern = (checked is None or any(r["classification"] == "material_concern" for r in (*quality,*pairs)))
        has_indeterminate = any(r["classification"] == "indeterminate" for r in (*quality,*pairs))
        return {
            "feature_quality_exact": quality, "candidate_distribution_sampled": distribution, "redundancy_pair_seed": pairs,
            "log_duration_diagnostics": {"fit_input_extrema": endpoints, "finite_output_endpoints": checked.tolist() if checked is not None else None,
                                         "scale_estimates": [{"seed": seed,"sample_n": scale.sample_n,"positive_n": scale.positive_n,
                                                              "value": scale.value, "operational_reference": seed == SEEDS[0]}
                                                             for seed,scale in models.items()]},
            "sample_provenance": diagnostics,
            "classification": "material_concern" if has_concern else "indeterminate" if has_indeterminate else "corroborated",
            "owner_review_required": True,
        }


def _confirm_bound_generated(contract, plan, replay):
    collector = _Confirmation(contract, plan, replay.support)
    for row in replay():
        collector.observe(row)
    result = collector.finalize()
    expected = replay.support["partitions"]["inner_fit"]["eligible_rows"]
    if (replay.passes != 1 or not all(s["population_seen_n"] == expected
            for s in result["sample_provenance"] if s["scope"] == "natural")
            or sum(r["rows"] for r in result["feature_quality_exact"] if r["scope"] == "all_fit") != 59 * expected):
        raise ValueError("Fold 3 confirmation support did not reconcile")
    return {"scope":"generated_synthetic_only", "decision_sha256":DECISION_SHA256,"representation_sha256":SCHEMA_SHA256,
            "fold_id":FOLD,"split_intervals_sha256":collector.interval_sha, "source_inventory_sha256":replay.inventory,
            "support_report":replay.report,"source_traversals":1,"limitations":LIMITS,**result}
