#!/usr/bin/env python3
"""Reconcile and visualize the immutable Phase 6.3 Fold 1/2 aggregate audit.

This script reads only the downloaded aggregate CSV/JSON evidence. It never
opens source CSVs, fits preprocessing, or writes into the input directory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd

PHASE6 = Path("reports/dataset/phase6")
PARENT = PHASE6 / "real_audit_analysis_20261218_001"
CONFIG = Path("configs/data/protocol_a_binary.json")
SEEDS = (20261205, 20261206)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def verify_mi(mi: pd.DataFrame, feature_order: list[str], original: dict) -> dict:
    order = {name: index for index, name in enumerate(feature_order)}
    if set(mi.seed) != set(SEEDS):
        raise ValueError("unexpected MI seeds")
    ranked = {}
    for seed in SEEDS:
        sample = mi[mi.seed == seed].copy()
        if (set(sample.feature) != set(feature_order) or sample.feature.duplicated().any()
                or not np.isfinite(sample.adjusted_mi_nats).all()):
            raise ValueError(f"invalid MI feature scores for seed {seed}")
        sample["feature_order"] = sample.feature.map(order)
        sample = sample.sort_values(["adjusted_mi_nats", "feature_order"], ascending=[False, True])
        if sample["rank"].tolist() != list(range(1, len(sample) + 1)):
            raise ValueError(f"exported MI ranks violate V8 ordering for seed {seed}")
        ranked[seed] = sample.set_index("feature")["rank"]

    left, right = (ranked[seed] for seed in SEEDS)
    common = left.index.intersection(right.index)
    a, b = set(left.index[:10]), set(right.index[:10])
    # The complete, shared feature set has distinct ordinal rank positions.
    n = len(common)
    squared_delta = int(((left.loc[common] - right.loc[common]) ** 2).sum())
    calculated = {
        "seed_a": SEEDS[0], "seed_b": SEEDS[1], "common_feature_n": n,
        "rank_spearman": 1 - 6 * squared_delta / (n * (n**2 - 1)),
        "top10_intersection_n": len(a & b), "top10_union_n": len(a | b),
        "top10_jaccard": len(a & b) / len(a | b),
    }
    if original.get("status") != "measured" or original.get("rank_spearman_status") != "measured":
        raise ValueError("original MI sensitivity is not marked measured")
    if any(not np.isclose(value, original[key], rtol=0, atol=1e-12)
           for key, value in calculated.items()):
        raise ValueError("independent MI sensitivity disagrees with the original")
    return {"recomputed": calculated, "original": original, "matches_original": True,
            "method": "Descending adjusted MI with config order for exact ties; distinct ordinal "
                      "positions; Spearman via squared rank differences; top-10 set overlap."}


def correlation_matrix(pair_rows: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    matrix = pd.DataFrame(np.nan, index=features, columns=features)
    for row in pair_rows.itertuples(index=False):
        if row.status == "measured":
            matrix.loc[row.feature_left, row.feature_right] = row.spearman_rho
            matrix.loc[row.feature_right, row.feature_left] = row.spearman_rho
    for name in features:
        if matrix.loc[name].notna().any():
            matrix.loc[name, name] = 1.0
    return matrix


def verify_support(support: pd.DataFrame, reference: dict) -> None:
    keys = ["partition", "binary_class", "raw_label", "disposition", "exclusion_reason"]
    if support.duplicated(keys).any():
        raise ValueError("duplicate support keys")
    for part, expected in reference["partitions"].items():
        rows = support[support.partition == part]
        kept = rows[rows.disposition == "eligible"]
        rejected = rows[rows.disposition == "excluded"]
        if (int(rows.rows.sum()) != expected["assigned_rows"]
                or int(kept.rows.sum()) != expected["eligible_rows"]
                or int(rejected.rows.sum()) != expected["excluded_rows"]
                or kept.groupby("binary_class").rows.sum().to_dict() != expected["eligible_binary_class_rows"]
                or kept[kept.binary_class == "ATTACK"].groupby("raw_label").rows.sum().to_dict()
                != expected["eligible_raw_attack_label_rows"]):
            raise ValueError(f"support disagrees with frozen reference for {part}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    src, out = args.input.resolve(), args.output.resolve()
    if out == src or src in out.parents:
        ap.error("output must be outside the downloaded evidence tree")
    parent = json.loads((PARENT / "analysis_provenance.json").read_text(encoding="utf-8"))
    input_hashes = parent["aggregate_input_sha256"]
    if any(digest(src / path) != value for path, value in input_hashes.items()):
        raise ValueError("downloaded aggregate evidence differs from the reviewed analysis")
    inventory_path = PHASE6 / "feature_semantics_availability_inventory_v1.csv"
    inventory = pd.read_csv(inventory_path)
    feature_order = json.loads(CONFIG.read_text(encoding="utf-8"))["feature_allowlist"]
    if inventory.sort_values("feature_index").exact_feature_name.tolist() != feature_order:
        raise ValueError("semantics inventory differs from the ordered feature config")
    numeric = [name for name in feature_order
               if name not in {"Source Port", "Destination Port", "Protocol", "Inbound"}]
    out.mkdir(parents=True, exist_ok=False)
    figs = out / "figures"
    figs.mkdir()
    rows = []
    dist_frames = []
    support_frames = []
    exclusion_frames = []
    for fold in (1, 2):
        d = src / f"phase6_audit_fold{fold}_001"
        report = json.loads((d / "phase6_audit_aggregates.json").read_text(encoding="utf-8"))
        prov = json.loads((d / "run_provenance.json").read_text(encoding="utf-8"))
        quality = pd.read_csv(d / "feature_quality_exact.csv")
        dist = pd.read_csv(d / "feature_distribution_sampled.csv")
        rates = pd.read_csv(d / "rate_duration_audit.csv")
        mi = pd.read_csv(d / "mi_balanced_fit_only.csv")
        rho = pd.read_csv(d / "spearman_pairwise.csv")
        supp = pd.read_csv(d / "support_conservation.csv")
        reference = json.loads(Path(f"configs/splits/protocol_a_binary_fold{fold}_audit_reference_v1.json")
                               .read_text(encoding="utf-8"))
        verify_support(supp, reference)
        natural = dist[(dist.scope == "natural")]
        fitq = quality[quality.scope == "all_fit"]
        missing_cells = int(fitq.missing_n.sum())
        valid_cells = int(fitq.finite_n.sum())
        total_cells = int(fitq.total_cells_n.sum())
        if (fitq.feature.tolist() != feature_order or missing_cells + valid_cells != total_cells
                or total_cells != reference["partitions"]["inner_fit"]["eligible_rows"] * len(feature_order)):
            raise ValueError(f"Fold {fold} fit quality does not reconcile")
        all_fit_rates = rates
        # zero-duration count is repeated for each rate feature; calculate per raw label once.
        zby = all_fit_rates.drop_duplicates(["binary_class", "raw_label"])
        zero_duration = int(zby.zero_duration_rows.sum())
        fold_label = f"Fold {fold}"
        eligible = pd.DataFrame(report["eligibility"]["aggregate_rows"])
        pc = report["partition_counts"]
        part_names = sorted({key.rsplit("|", 1)[0] for key in pc})
        for part in part_names:
            assigned = int(pc.get(f"{part}|assigned", 0))
            eligible_n = int(pc.get(f"{part}|eligible", 0))
            excluded_n = int(pc.get(f"{part}|excluded", 0))
            obs = eligible[(eligible.partition == part) & (eligible.disposition == "eligible")]
            classes = obs.groupby("binary_class").rows.sum().to_dict()
            raw = obs[obs.raw_label != "BENIGN"].groupby("raw_label").rows.sum().to_dict()
            support_frames.append({"fold":fold_label,"partition":part,"assigned":assigned,"eligible":eligible_n,"excluded":excluded_n,"eligible_benign":int(classes.get("BENIGN",0)),"eligible_attack":int(classes.get("ATTACK",0)),"eligible_raw_attack_labels":"; ".join(f"{k}={int(v)}" for k,v in sorted(raw.items())),"assignment_conserves":assigned == eligible_n + excluded_n,"unique_source_population_rows_nonadditive":int(report["all_rows"])})
        excl = eligible[(eligible.disposition == "excluded") & eligible.partition.isin(["inner_fit", "inner_validation"]) & (eligible.exclusion_reason != "eligible")]
        if not excl.empty:
            ex = excl.groupby(["partition", "exclusion_reason", "raw_label"], as_index=False).rows.sum()
            ex["fold"] = fold_label
            exclusion_frames.append(ex)
        fit_support = eligible[(eligible.partition == "inner_fit") & (eligible.disposition == "eligible")]
        class_support = fit_support.groupby("binary_class").rows.sum().to_dict()
        raw_support = fit_support.groupby("raw_label").rows.sum().to_dict()
        rows.append({
            "fold": fold_label,
            "inner_fit_rows": int(sum(class_support.values())),
            "benign_fit_rows": int(class_support.get("BENIGN", 0)),
            "attack_fit_rows": int(class_support.get("ATTACK", 0)),
            "raw_attack_labels_fit": "; ".join(f"{k}={v}" for k,v in raw_support.items() if k != "BENIGN"),
            "missing_cells": missing_cells,
            "total_cells": total_cells,
            "missing_cell_fraction": missing_cells / total_cells,
            "zero_duration_rows": zero_duration,
            "sample_iqr_zero_features_seed_20261205": int(natural[natural.seed == 20261205].sample_iqr_zero_flag.sum()),
            "sample_iqr_zero_features_seed_20261206": int(natural[natural.seed == 20261206].sample_iqr_zero_flag.sum()),
            "mi_rows": int((mi.status == "ready").sum()),
            "spearman_measured_pairs_rows": int((rho.status == "measured").sum()),
            "support_conservation_all_match": bool(report["support_reference_check"]["matched"]),
            "all_source_rows_each_fold_overlap_do_not_sum": int(report["all_rows"]),
        })
        dist = dist.copy()
        dist["fold"] = fold_label
        dist_frames.append(dist)
        quality = quality.copy(); quality["fold"] = fold_label
        if fold == 1:
            quality_frames = [quality]
        else:
            quality_frames.append(quality)
    summary = pd.DataFrame(rows)
    summary.to_csv(out / "fold_summary.csv", index=False)
    pd.DataFrame(support_frames).to_csv(out / "partition_support_conservation.csv", index=False)
    pd.concat(exclusion_frames, ignore_index=True).to_csv(out / "containment_exclusions_by_reason.csv", index=False)
    dists = pd.concat(dist_frames, ignore_index=True)
    dists.to_csv(out / "sampled_feature_distribution.csv", index=False)
    pd.concat(quality_frames, ignore_index=True).to_csv(out / "feature_quality_by_scope.csv", index=False)
    rate_parts = []
    for fold in (1, 2):
        rd = pd.read_csv(src / f"phase6_audit_fold{fold}_001" / "rate_duration_audit.csv")
        rd = rd[rd.feature == "Flow Bytes/s"].copy()
        rd["fold"] = f"Fold {fold}"
        rate_parts.append(rd)
    pd.concat(rate_parts, ignore_index=True).to_csv(out / "zero_duration_by_raw_label.csv", index=False)

    # MI rank reconciliation (Fold 2 only; purely descriptive, fit-only sampled).
    f2 = src / "phase6_audit_fold2_001"
    mi = pd.read_csv(f2 / "mi_balanced_fit_only.csv")
    mi = mi[mi.status == "ready"].copy()
    mi.to_csv(out / "fold2_fit_only_mi_all_seeds.csv", index=False)
    original = json.loads((f2 / "mi_seed_sensitivity.json").read_text(encoding="utf-8"))
    write_json(out / "fold2_mi_seed_sensitivity.json",
               verify_mi(mi, [name for name in feature_order if name != "Inbound"], original))

    # Spearman high-correlation screen, reporting unique feature pairs per class
    # and seed replication, not a feature-selection rule.
    rho = pd.read_csv(f2 / "spearman_pairwise.csv")
    rho["pair"] = ["|".join(sorted((left, right)))
                   for left, right in zip(rho.feature_left, rho.feature_right)]
    expected_pairs = {"|".join(sorted((a, b))) for i, a in enumerate(numeric) for b in numeric[i + 1:]}
    if (len(numeric) != 62 or set(rho.seed) != set(SEEDS)
            or set(rho.binary_class) != {"BENIGN", "ATTACK"}
            or rho.duplicated(["binary_class", "seed", "pair"]).any()
            or any(set(group.pair) != expected_pairs for _, group in rho.groupby(["binary_class", "seed"]))
            or rho.groupby(["binary_class", "seed"]).ngroups != 4
            or not rho.spearman_rho.notna().eq(rho.status.eq("measured")).all()):
        raise ValueError("unexpected Fold 2 Spearman evidence")
    measured = rho[(rho.status == "measured") & rho.spearman_rho.notna()].copy()
    if not (measured.pairwise_valid_n.ge(100) & measured.spearman_rho.abs().le(1)).all():
        raise ValueError("measured Spearman evidence violates support or range")
    high = measured[measured.spearman_rho.abs() >= .95].copy()
    grouped = high.groupby(["binary_class", "pair"], as_index=False).agg(
        seeds_with_abs_rho_ge_095=("seed", "nunique"),
        minimum_abs_rho=("spearman_rho", lambda x: float(x.abs().min())),
        maximum_abs_rho=("spearman_rho", lambda x: float(x.abs().max())),
    )
    grouped.to_csv(out / "fold2_spearman_high_correlation_pairs.csv", index=False)
    # Retain the companion seed even when below threshold or undefined.
    rho.merge(grouped[["binary_class", "pair", "seeds_with_abs_rho_ge_095"]],
              on=["binary_class", "pair"]).to_csv(out / "fold2_spearman_strong_pair_seed_evidence.csv", index=False)
    (grouped.groupby("binary_class").agg(
        unique_pairs=("pair", "size"),
        qualifying_pair_seed_observations=("seeds_with_abs_rho_ge_095", "sum"),
        replicated_both_seeds=("seeds_with_abs_rho_ge_095", lambda x: int(x.eq(2).sum()))
    ).reindex(["BENIGN", "ATTACK"], fill_value=0).reset_index()
     .to_csv(out / "fold2_spearman_high_correlation_summary.csv", index=False))
    wide = grouped.pivot(index="pair", columns="binary_class", values="seeds_with_abs_rho_ge_095")
    wide.reindex(columns=["BENIGN", "ATTACK"]).dropna().to_csv(out / "fold2_spearman_pairs_both_classes.csv")

    # Independent rank agreement and raw/adjusted MI evidence.
    by_seed = {int(s): g.set_index("feature").sort_index() for s, g in mi.groupby("seed")}
    rank_compare = by_seed[min(by_seed)][["rank", "adjusted_mi_nats", "raw_mi_nats", "first_order_adjustment_nats"]].rename(
        columns={"rank":"rank_seed_20261205", "adjusted_mi_nats":"adjusted_mi_seed_20261205", "raw_mi_nats":"raw_mi_seed_20261205", "first_order_adjustment_nats":"adjustment_seed_20261205"})
    rank_compare = rank_compare.join(by_seed[max(by_seed)][["rank", "adjusted_mi_nats", "raw_mi_nats", "first_order_adjustment_nats"]].rename(
        columns={"rank":"rank_seed_20261206", "adjusted_mi_nats":"adjusted_mi_seed_20261206", "raw_mi_nats":"raw_mi_seed_20261206", "first_order_adjustment_nats":"adjustment_seed_20261206"}))
    rank_compare["rank_change_seed2_minus_seed1"] = rank_compare.rank_seed_20261206 - rank_compare.rank_seed_20261205
    rank_compare.to_csv(out / "fold2_mi_rank_comparison.csv", index_label="feature")
    rank_compare.reindex(rank_compare.rank_seed_20261205.sort_values().index).head(20).to_csv(out / "fold2_mi_top20.csv", index_label="feature")
    rank_compare.reindex(rank_compare.rank_seed_20261205.sort_values(ascending=False).index).head(15).to_csv(out / "fold2_mi_lowest15.csv", index_label="feature")

    # Pairwise finite correlation matrices preserve undefined values as NaN.
    for cls in ("BENIGN", "ATTACK"):
        cm = rho[(rho.binary_class == cls) & (rho.seed == SEEDS[0])]
        mat = correlation_matrix(cm, numeric)
        mat.to_csv(out / f"fold2_{cls.lower()}_spearman_matrix.csv", index_label="feature")
        fig, ax = plt.subplots(figsize=(16, 15))
        cmap = matplotlib.colormaps["coolwarm"].with_extremes(bad="#424242")
        im = ax.imshow(np.ma.masked_invalid(mat.to_numpy()), vmin=-1, vmax=1, cmap=cmap,
                       interpolation="nearest", aspect="equal")
        ax.set_xticks(range(len(numeric)), numeric, rotation=90, fontsize=7)
        ax.set_yticks(range(len(numeric)), numeric, fontsize=7)
        ax.set_title(f"Fold 2 {cls} fit-only Spearman | seed {SEEDS[0]}")
        ax.legend(handles=[Patch(facecolor="#424242", label="Undefined (NaN)")],
                  loc="upper left", bbox_to_anchor=(1.01, 1.05), frameon=False)
        fig.colorbar(im, ax=ax, label="Spearman rho", shrink=.75)
        fig.tight_layout(); fig.savefig(figs / f"phase6_3_fold2_{cls.lower()}_spearman.png", dpi=300, bbox_inches="tight"); fig.savefig(figs / f"phase6_3_fold2_{cls.lower()}_spearman.pdf", bbox_inches="tight"); plt.close(fig)

    # Merge all 66 ordered baseline features with measured fit-only evidence and semantics.
    f2q = pd.read_csv(f2 / "feature_quality_exact.csv").query("scope == 'all_fit'").set_index("feature")
    f2nat = pd.read_csv(f2 / "feature_distribution_sampled.csv").query("scope == 'natural' and seed == 20261205").set_index("feature")
    rate_rows = pd.read_csv(f2 / "rate_duration_audit.csv")
    rates = ["Flow Bytes/s", "Flow Packets/s"]
    duration_rows = int(summary.loc[summary.fold == "Fold 2", "zero_duration_rows"].iloc[0])
    at_zero = rate_rows.groupby("feature").cleaned_missing_at_zero_duration.sum()
    header_missing = int(f2q.loc["Bwd Header Length", "missing_n"])
    if (any(at_zero[name] != duration_rows or f2q.loc[name, "missing_n"] != duration_rows for name in rates)
            or f2q.missing_n.sum() != 2 * duration_rows + header_missing):
        raise ValueError("missing-row bound prerequisites do not reconcile")
    write_json(out / "fold2_missing_row_union_bounds.json", {
        "lower": duration_rows, "upper": duration_rows + header_missing, "exact": None,
        "scope": "Fold 2 eligible inner fit", "shared_rate_missing_rows": duration_rows,
        "backward_header_missing_rows_unknown_overlap": header_missing,
    })
    top_rank = rank_compare.rank_seed_20261205.to_dict()
    mi_score = rank_compare.adjusted_mi_seed_20261205.to_dict()
    integrated = []
    for r in inventory.sort_values("feature_index").itertuples(index=False):
        name = r.exact_feature_name
        q = f2q.loc[name] if name in f2q.index else None
        n = f2nat.loc[name] if name in f2nat.index else None
        incident = high[(high.feature_left == name) | (high.feature_right == name)]
        correlation_counts = {}
        for cls in ("BENIGN", "ATTACK"):
            pair_seeds = incident[incident.binary_class == cls].groupby("pair").seed.nunique()
            prefix = f"{cls.lower()}_abs_rho_ge_095"
            correlation_counts.update({
                f"{prefix}_unique_pairs": len(pair_seeds),
                f"{prefix}_pair_seed_observations": int(pair_seeds.sum()),
                f"{prefix}_pairs_replicated_both_seeds": int(pair_seeds.eq(2).sum()),
            })
        categories = []
        if name in ("Source Port", "Destination Port", "Protocol") or r.potential_scenario_capture_shortcut_risk != "Low": categories.append("Investigate shortcut risk")
        if not incident.empty: categories.append("Investigate redundancy")
        if n is not None and bool(n.sample_iqr_zero_flag): categories.append("Investigate distribution / transform")
        if str(r.deployment_availability_status).lower().startswith("unverified") or "unverified" in str(r.deployment_availability_status).lower(): categories.append("Unresolved semantics or availability")
        if not categories: categories.append("Retain for baseline; gather model-independent evidence")
        integrated.append({
            "feature_index":r.feature_index,"feature":name,"feature_family":r.feature_category,
            "meaning":r.behavioral_interpretation,"units":r.units,"deployment_availability":r.deployment_availability_status,
            "exact_fit_missing_n":int(q.missing_n) if q is not None else None,"exact_fit_finite_n":int(q.finite_n) if q is not None else None,
            "positive_infinity_n":int(q.positive_infinity_n) if q is not None else None,"negative_infinity_n":int(q.negative_infinity_n) if q is not None else None,
            "negative_masked_n":int(q.negative_masked_n) if q is not None else None,"initial_window_minus_one_n":int(q.initial_window_minus_one_n) if q is not None and pd.notna(q.initial_window_minus_one_n) else None,
            "minimum":q.minimum if q is not None else None,"maximum":q.maximum if q is not None else None,"mean":q["mean"] if q is not None else None,"population_variance":q.population_variance if q is not None else None,
            "sample_seed_20261205_p01":n.p01 if n is not None else None,"sample_seed_20261205_p25":n.p25 if n is not None else None,"sample_seed_20261205_median":n.p50 if n is not None else None,"sample_seed_20261205_p75":n.p75 if n is not None else None,"sample_seed_20261205_p99":n.p99 if n is not None else None,"sample_adjusted_skewness":n.adjusted_fisher_pearson_skewness if n is not None else None,
            "sample_iqr_zero_seed_20261205":bool(n.sample_iqr_zero_flag) if n is not None else None,
            "exact_near_constant_sd_flag":bool(q.near_constant_sd_flag) if q is not None else None,
            "sample_near_constant_sd_flag":bool(n.near_constant_sd_flag) if n is not None else None,
            **correlation_counts,
            "fold2_mi_adjusted_nats_seed_20261205":mi_score.get(name),"fold2_mi_rank_seed_20261205":top_rank.get(name),
            "mi_rank_seed_20261206":rank_compare.rank_seed_20261206.get(name),"potential_shortcut_risk":r.potential_scenario_capture_shortcut_risk,
            "potential_redundancy_hypothesis":r.potential_algebraic_redundancy_hypothesis,
            "potential_engineering_opportunity":r.candidate_transformation_eligibility,
            "semantic_confidence":r.confidence_level,"unresolved_semantics_questions":r.unresolved_questions,
            "provisional_investigation_recommendation":"; ".join(categories),
            "limitations":"Fit quality is exact for eligible inner-fit scope; distribution and MI are sampled; correlation is class-conditional pairwise screen; semantics/availability reflect inventory uncertainty; no final feature selection.",
            "evidence_source":"Fold 2 aggregate outputs; feature_semantics_availability_inventory_v1.csv; Phase 6.3 audit specification"
        })
    pd.DataFrame(integrated).to_csv(out / "provisional_66_feature_evidence.csv", index=False)

    # Sanitized scheduler/log metrics supplied with the immutable run evidence.
    file_metrics = pd.DataFrame([
        ("LDAP.csv",2113234,216.3,106),("MSSQL.csv",5775786,239.6,289),
        ("NetBIOS.csv",3455899,334.5,173),("Portmap.csv",191694,19.9,10),
        ("Syn.csv",4320541,145.5,217),("UDP.csv",3782206,138.8,190),
        ("UDPLag.csv",725165,24.7,37),
    ], columns=["file","rows","seconds","chunks"])
    file_metrics["rows_per_second"] = file_metrics.rows / file_metrics.seconds
    file_metrics.to_csv(out / "hpc_per_file_performance.csv", index=False)
    file_metrics.agg({"rows":"sum","seconds":"sum","chunks":"sum"}).to_frame("value").to_csv(out / "hpc_performance_totals.csv")
    total_rows = int(file_metrics.rows.sum()); file_seconds = float(file_metrics.seconds.sum())
    performance = {
        "total_source_rows":total_rows,"total_chunks":int(file_metrics.chunks.sum()),
        "reported_file_seconds_sum":file_seconds,"aggregate_stream_rows_per_second":total_rows/file_seconds,
        "application_elapsed_seconds":1152.9,"end_to_end_rows_per_second":total_rows/1152.9,
        "application_time_not_accounted_by_file_progress_seconds":1152.9-file_seconds,
        "scheduler_cpu_seconds":1142,"scheduler_cpu_percent":87,"scheduler_wall_seconds":1154,
        "requested_wall_seconds":28800,"walltime_allocation_fraction":1154/28800,
        "scheduler_memory_kib":932944,"scheduler_memory_gib":932944/1024/1024,
        "requested_memory_gib":8,"memory_to_request_fraction":932944/(8*1024*1024),
        "scheduler_vmem_kib":1240488,"scheduler_vmem_gib":1240488/1024/1024,
        "requested_cpus":1,"gpu_requested":False,
        "infrastructure_observations":{"stageout_status":1,"scheduler_exit_status":0,"application_exit_status":0,"completion_marker_present":True,"approximate_node_clock_discrepancy_minutes":11},
        "caveat":"The non-file-progress application interval is not isolated finalization time. Stageout status and clock discrepancy remain unresolved."
    }
    (out / "hpc_performance_summary.json").write_text(json.dumps(performance, indent=2)+"\n", encoding="utf-8")
    fig, ax = plt.subplots(figsize=(8,4.5))
    ax.barh(file_metrics.file, file_metrics.rows_per_second, color="#4472C4")
    ax.set_xlabel("Rows per second (reported per-file interval)"); ax.set_title("November audit file processing throughput")
    fig.tight_layout(); fig.savefig(figs/"phase6_3_hpc_per_file_throughput.png", dpi=300, bbox_inches="tight"); fig.savefig(figs/"phase6_3_hpc_per_file_throughput.pdf", bbox_inches="tight"); plt.close(fig)

    # Figure 1: fold sample missingness, natural sample IQR flags, and zero-duration support.
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.2))
    x = range(2)
    axes[0].bar(x, summary.missing_cell_fraction * 100, color=["#4472C4", "#ED7D31"])
    axes[0].set_xticks(list(x), summary.fold); axes[0].set_ylabel("Missing cells (%)"); axes[0].set_title("Exact fit-scope missingness")
    axes[1].bar([-.18, .82], summary.sample_iqr_zero_features_seed_20261205, width=.36, label="Seed 20261205", color="#4472C4")
    axes[1].bar([.18, 1.18], summary.sample_iqr_zero_features_seed_20261206, width=.36, label="Seed 20261206", color="#70AD47")
    axes[1].set_xticks(list(x), summary.fold); axes[1].set_ylabel("Features (of 66)"); axes[1].set_title("Zero IQR in natural samples"); axes[1].legend(frameon=False, fontsize=8)
    axes[2].bar(x, summary.zero_duration_rows, color=["#4472C4", "#ED7D31"])
    axes[2].set_xticks(list(x), summary.fold); axes[2].set_ylabel("Rows"); axes[2].set_title("Valid zero-duration rows")
    fig.suptitle("Phase 6.3 aggregate audit: fit-only quality summaries", y=1.02)
    fig.tight_layout()
    fig.savefig(figs / "phase6_3_fit_quality_summary.png", dpi=300, bbox_inches="tight")
    fig.savefig(figs / "phase6_3_fit_quality_summary.pdf", bbox_inches="tight")
    plt.close(fig)

    # Figure 2: Fold 2 adjusted MI top 15; seed sensitivity is shown, not used to select.
    pivot = mi[mi["rank"] <= 20].pivot(index="feature", columns="seed", values="adjusted_mi_nats")
    ranks = mi[mi.seed == mi.seed.min()].set_index("feature")["rank"]
    pivot = pivot.loc[sorted(pivot.index, key=lambda f: ranks.get(f, 999)), :]
    fig, ax = plt.subplots(figsize=(9, 7))
    pivot.plot(kind="barh", ax=ax, color=["#4472C4", "#70AD47"])
    ax.invert_yaxis(); ax.set_xlabel("Adjusted mutual information (nats)"); ax.set_ylabel("")
    ax.set_title("Fold 2 fit-only MI screen (top 20; two seeds)")
    ax.legend(title="Seed", labels=["20261205", "20261206"], frameon=False)
    fig.tight_layout(); fig.savefig(figs / "phase6_3_fold2_mi_screen.png", dpi=300, bbox_inches="tight"); fig.savefig(figs / "phase6_3_fold2_mi_screen.pdf", bbox_inches="tight"); plt.close(fig)

    (out / "FIGURE_CAPTIONS.md").write_text(
        "# Phase 6.3 corrected figure captions\n\n"
        "- **Fit quality.** Exact missing-cell proportions and zero-duration counts, with separately "
        "sampled zero-IQR indicators. The Phase 6 flag measures Q25 = Q75 in the pre-imputation natural "
        "sample. Backing data: fold_summary.csv.\n"
        "- **Fold 2 MI.** Top adjusted fit-only MI scores across the two balanced seeds. "
        "Scores are descriptive. Backing data: fold2_fit_only_mi_all_seeds.csv.\n"
        "- **Fold 2 BENIGN and ATTACK Spearman.** Signed pairwise finite rank correlations for "
        "seed 20261205, all 62 numeric inputs in config order. Gray is undefined. Measured zero is "
        "at the color scale midpoint. The diagonal is a guide where a feature has a measured pair. "
        "The minimum finite pair support is 100. Backing data: the two Spearman matrices and "
        "fold2_spearman_strong_pair_seed_evidence.csv.\n"
        "- **Throughput.** Rows divided by transcribed reported per-file elapsed seconds. "
        "Backing data: hpc_per_file_performance.csv. Timing scope differs from the end-to-end total.\n\n"
        "All five figures use saved aggregates. See analysis_provenance.json for hashes and versions.\n",
        encoding="utf-8")
    script_path = Path(__file__).resolve()
    (out / "analysis_provenance.json").write_text(json.dumps({
        "analysis_id": out.name,
        "parent_analysis_id": PARENT.name,
        "parent_analysis_provenance_sha256": digest(PARENT / "analysis_provenance.json"),
        "feature_config_sha256": digest(CONFIG),
        "output_sha256": {path.relative_to(out).as_posix(): digest(path)
                          for path in sorted(out.rglob("*")) if path.is_file()},
        "input_run_id": "phase6_audit_fold12_20261217_v8_001",
        "release_id": "phase6_3_real_audit_activation_v8_20261217",
        "reviewed_source_commit": "74eae7fe515755999269a6bf23cd725cde038976",
        "release_archive_sha256": "f7c760546c26804a08ebe023d2271bf7fcb6b1c83539df07ae1bde3b264fbf2b",
        "result_archive_sha256": "15753066a9c79cbcd933489a8d6142b057162b2ba3d07737fca79fee4287d948",
        "scope": "Fold 1 and Fold 2 aggregates only; no source CSVs, December data, preprocessing fit, feature selection, or model training",
        "hpc_performance_source": "Sanitized values transcribed from locally inspected owner-supplied HPC execution log and scheduler record; originals excluded from public repository.",
        "script": "scripts/analyze_phase6_real_audit_results.py",
        "script_sha256": hashlib.sha256(script_path.read_bytes()).hexdigest(),
        "python_version": sys.version.split()[0],
        "pandas_version": pd.__version__,
        "numpy_version": np.__version__,
        "matplotlib_version": matplotlib.__version__,
        "aggregate_input_sha256": input_hashes,
        "semantics_inventory_sha256": digest(inventory_path),
        "fold2_preprocessing_artifact_sha256": "ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1",
        "plot_backend": "Matplotlib Agg",
        "plot_dpi": 300,
    }, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
