#!/usr/bin/env python3
"""Build the Phase 6.5 owner-review proposal from allowlisted aggregate evidence."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "reports/dataset/phase6"
AUDIT = BASE / "real_audit_analysis_20261218_002"
ASSESSMENT = BASE / "phase64_real_fold2_v2_analysis_001"
CONFIG = ROOT / "configs/data/protocol_a_binary.json"
METHODOLOGY = BASE / "PHASE6_5_FEATURE_SELECTION_METHODOLOGY.md"
CONFIG_SHA = "3f5b65ec55a4f3c12b6f35c6f1e015288aad174b01590fb6fa24cb9f7ebb4b39"
SEMANTICS = BASE / "feature_semantics_availability_inventory_v1.csv"
REGISTRY = BASE / "feature_engineering_candidate_registry_v1.csv"
FOLD = "coverage_priority_3fold-fold-2"
SEEDS = ("20261205", "20261206")
CLASSES = ("BENIGN", "ATTACK")
N = 6_473_810
SUPPORT = {
    "all_fit": N, "BENIGN": 12_047, "ATTACK": 6_461_763, "raw::BENIGN": 12_047,
    "raw::LDAP": 1_915_122, "raw::MSSQL": 702_184, "raw::NetBIOS": 3_657_497, "raw::Portmap": 186_960,
}
SAMPLES = {"natural": 100_000, "benign": 12_047, "attack": 25_000,
           **{label: 5000 for label in SUPPORT if label.startswith("raw::") and label != "raw::BENIGN"}}
PROPOSAL_ID = "protocol_a_binary_fold2_evidence_proposal_v1"
PAIRS = (
    ("Subflow Fwd Packets", "Total Fwd Packets", "aggregate_alias_candidate"),
    ("Subflow Bwd Packets", "Total Backward Packets", "aggregate_alias_candidate"),
    ("Subflow Fwd Bytes", "Total Length of Fwd Packets", "aggregate_alias_candidate"),
    ("Subflow Bwd Bytes", "Total Length of Bwd Packets", "aggregate_alias_candidate"),
    ("Avg Fwd Segment Size", "Fwd Packet Length Mean", "near_alias"),
    ("Avg Bwd Segment Size", "Bwd Packet Length Mean", "near_alias"),
    ("Packet Length Variance", "Packet Length Std", "proposed_algebraic_relationship"),
)
CANDIDATES = {
    "LOG-DURATION": ("propose_replacement", "Full input support, stable positive scale, strong tail compression and unchanged matched MI/rank."),
    "LOG-BWD-BYTES": ("defer_secondary_replacement", "Positive support 112/137 and scales 188/166 in natural samples; near-total zero concentration persists."),
    "SHARE-PACKETS": ("redundancy_review_no_append", "Full support but near inverse rank dependence on backward count, deterministic dependence on both counts and point mass near one."),
    "SHARE-BYTES": ("deferred", "Unequal class availability, near inverse rank dependence on backward bytes and lower matched MI than forward bytes."),
    "ASYM-PACKET-SIZE": ("deferred", "Very low coverage, class-skewed availability and only four matched ATTACK cases per seed."),
    "CV-IAT-FLOW": ("deferred", "Very low class-conditional availability and just 25/18 matched ATTACK cases."),
    "CV-IAT-FWD": ("support_screen_only", "Directional support screen; no transformed output or MI."),
    "CV-IAT-BWD": ("support_screen_only", "Directional support screen; no transformed output or MI."),
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def normalize(data):
    return data.replace(b"\r\n", b"\n")


def capture(path, provenance, expected=None):
    """Check original digest or its lossless Git newline representation."""
    data = normalize(path.read_bytes())
    variants = (data, data.replace(b"\n", b"\r\n"))
    if expected is not None:
        require(any(sha(value) == expected for value in variants), f"Evidence digest mismatch: {path.name}")
    provenance[path.relative_to(ROOT).as_posix()] = {
        "sha256_lf": sha(data), "upstream_sha256": expected,
    }
    return data


def read_rows(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")))


def by_keys(rows, fields):
    result = {tuple(row[field] for field in fields): row for row in rows}
    require(len(result) == len(rows), f"Duplicate evidence key: {fields}")
    return result


def approved_inputs():
    inputs = {}
    config = json.loads(capture(CONFIG, inputs, CONFIG_SHA))
    require(len(config["feature_allowlist"]) == len(set(config["feature_allowlist"])) == 66
            and len(set(config["excluded_features"])) == 16, "Frozen baseline size")
    require(not set(config["feature_allowlist"]) & set(config["excluded_features"]), "Baseline overlaps exclusions")
    audit = json.loads(capture(AUDIT / "analysis_provenance.json", inputs))
    accepted = json.loads(capture(ASSESSMENT / "verification.json", inputs))
    require(audit["analysis_id"] == AUDIT.name and accepted["run_id"] == "phase64_real_fold2_v2_001",
            "Accepted evidence identities")
    require(accepted["eligible_fit_raw_counts"] == {k[5:]: v for k, v in SUPPORT.items() if k.startswith("raw::")},
            "Accepted eligible support")
    def audited(name):
        return capture(AUDIT / name, inputs, audit["output_sha256"][name])
    def assessed(name):
        return capture(ASSESSMENT / name, inputs, accepted["analysis_output_sha256"][name])
    q = [r for r in read_rows(audited("feature_quality_by_scope.csv")) if r["fold_id"] == FOLD]
    d = [r for r in read_rows(audited("sampled_feature_distribution.csv")) if r["fold_id"] == FOLD]
    m = read_rows(audited("fold2_fit_only_mi_all_seeds.csv"))
    c = read_rows(audited("fold2_spearman_strong_pair_seed_evidence.csv"))
    screen = read_rows(assessed("candidate_quality_exact.csv"))
    candidate_mi = read_rows(assessed("candidate_mi_recomputed.csv"))
    candidate_summary = read_rows(assessed("candidate_distribution_sampled.csv"))
    scales = json.loads(assessed("candidate_scale_diagnostics.json"))
    refs = {
        "quality": AUDIT / "feature_quality_by_scope.csv", "distribution": AUDIT / "sampled_feature_distribution.csv",
        "mi": AUDIT / "fold2_fit_only_mi_all_seeds.csv",
        "correlation": AUDIT / "fold2_spearman_strong_pair_seed_evidence.csv",
        "phase64_quality": ASSESSMENT / "candidate_quality_exact.csv",
        "phase64_mi": ASSESSMENT / "candidate_mi_recomputed.csv",
        "phase64_distribution": ASSESSMENT / "candidate_distribution_sampled.csv",
        "phase64_scale": ASSESSMENT / "candidate_scale_diagnostics.json",
    }
    semantic = read_rows(capture(SEMANTICS, inputs))
    candidates = read_rows(capture(REGISTRY, inputs, accepted["release_identity"]["candidate_registry_sha256"]))
    capture(METHODOLOGY, inputs)
    # The Phase 6.3 tables also contain historical Fold 1 aggregates. Only the Fold 2 subset is returned.
    return config, q, d, m, c, semantic, screen, candidate_mi, candidate_summary, scales, candidates, accepted, inputs, {
        name: path.relative_to(ROOT).as_posix() for name, path in refs.items()
    }


def build_group_evidence(quality, mi, correlations):
    stages = []
    moments = ("finite_n", "missing_n", "zero_n", "minimum", "maximum", "mean", "population_variance")
    for i, (omission, representative, kind) in enumerate(PAIRS, 1):
        rows = [row for row in correlations if {row["feature_left"], row["feature_right"]} == {omission, representative}]
        require({(r["seed"], r["binary_class"]) for r in rows} ==
                {(seed, cls) for seed in SEEDS for cls in CLASSES} and len(rows) == 4, "Pair evidence grid")
        require(all(r["status"] == "measured" and int(r["pairwise_valid_n"]) >= 100 for r in rows),
                "Pair support")
        min_rho = min(float(r["spearman_rho"]) for r in rows)
        same = all(all(mi[omission, seed][key] == mi[representative, seed][key]
                       for key in ("contingency_table", "benign_n", "attack_n", "adjusted_mi_nats"))
                   for seed in SEEDS)
        same_encoding = all(mi[omission, seed]["encoding"] == mi[representative, seed]["encoding"] for seed in SEEDS)
        missing_equal = all(quality[omission, scope]["missing_n"] == quality[representative, scope]["missing_n"]
                            for scope in SUPPORT)
        require(min_rho >= .95 and same and missing_equal, "Proposal no longer supported by aggregate evidence")
        matches = sum(all(quality[omission, scope][field] == quality[representative, scope][field]
                          for field in moments) for scope in SUPPORT)
        stages.append({
            "group_id": f"R{i:02d}", "omission_candidate": omission, "proposed_representative": representative,
            "relationship": kind, "rowwise_identity_established": False, "min_signed_rho": min_rho,
            "all_four_abs_rho_ge_095": min_rho >= .95, "all_four_abs_rho_ge_099": min_rho >= .99,
            "all_four_abs_rho_ge_0999": min_rho >= .999, "class_seed_observations": len(rows),
            "matching_scope_summaries_of_8": matches, "missing_count_matches_all_8_scopes": missing_equal,
            "equal_mi_tables_both_seeds": same, "equal_mi_encoding_both_seeds": same_encoding,
            "representative_rationale": {
                "aggregate_alias_candidate": "Directional total is directly interpretable; subflow segmentation is exporter-dependent.",
                "near_alias": "Directional packet-length mean has a clearer documented unit and scope than the segment-size alias.",
                "proposed_algebraic_relationship": "Standard deviation preserves original packet-length units; exact historical squaring parity is unresolved.",
            }[kind],
        })
    return stages


def feature_review(config, q, d, m, c, semantic, ref):
    features = config["feature_allowlist"]
    seq = set(features)
    quality = by_keys(q, ("feature", "scope"))
    distro = by_keys(d, ("feature", "seed", "scope"))
    mi = by_keys(m, ("feature", "seed"))
    sem = by_keys(semantic, ("exact_feature_name",))
    require([r["exact_feature_name"] for r in semantic] == features, "Semantics feature order")
    require(set(quality) == {(feature, scope) for feature in features for scope in SUPPORT}
            and set(distro) == {(feature, seed, scope) for feature in features for seed in SEEDS for scope in SAMPLES}
            and set(mi) == {(feature, seed) for feature in seq - {"Inbound"} for seed in SEEDS}, "Evidence grid")
    require(all(r["fold_id"] == FOLD for r in (*m, *c)), "Fold 2-only statistical input")
    require(all(int(r["sample_rows_n"]) == SAMPLES[scope] and int(r["sample_n"]) <= SAMPLES[scope]
                for (_, _, scope), r in distro.items()), "Sample size by scope")
    require(all(r["status"] == "ready" and int(r["sample_n"]) == 24094 and
                int(r["benign_n"]) == int(r["attack_n"]) == 12047 for r in m), "Balanced MI support")
    for (feature, scope), row in quality.items():
        require(int(row["total_cells_n"]) == SUPPORT[scope] ==
                int(row["finite_n"]) + int(row["missing_n"]), "Exact fit support and quality")
        require(features[int(row["feature_index"]) - 1] == feature, "Quality feature order")
    require(sum(int(quality[f, "all_fit"]["missing_n"]) for f in features) == 454451, "Fit missing-cell total")
    groups = build_group_evidence(quality, mi, c)
    omitted = {r["omission_candidate"]: r for r in groups}
    retained = {r["proposed_representative"]: r for r in groups}
    neighbors = {feature: {cls: [] for cls in CLASSES} for feature in features}
    for row in c:
        a, b = row["feature_left"], row["feature_right"]
        if row["investigation_cue"] == "True":
            neighbors[a][row["binary_class"]].append((b, row))
            neighbors[b][row["binary_class"]].append((a, row))

    matrix, decisions = [], []
    next_position = 0
    for position, feature in enumerate(features, 1):
        status, name, reason = "retain", feature, (
            "Retain this behavioral input under existing cleaning. No documented mechanism and comparable evidence justify omission.")
        group = omitted.get(feature) or retained.get(feature)
        terminology = sem[feature,]
        exact = quality[feature, "all_fit"]
        if feature in omitted:
            status, name = "propose_omit", ""
            reason = f"Prefer {group['proposed_representative']}. {group['representative_rationale']} Corroborating pair evidence is in {group['group_id']}."
        elif feature == "Flow Duration":
            status, name = "propose_replace", "LOG-DURATION"
            reason = "Replace at the original relative position to compress the heavy tail. Full support, stable scale and preserved rank and matched MI."
        elif feature in retained:
            reason = f"Keep as representative of {group['group_id']}. {group['representative_rationale']}"
            if feature == "Total Length of Bwd Packets":
                reason += " Preserve original units here; the secondary log replacement is deferred."
        elif feature == "Inbound":
            reason = "Keep for comparability in the research proposal. Historical field semantics, MI eligibility and operational availability are unresolved."
        elif feature in {"Source Port", "Destination Port", "Protocol"}:
            reason = "Keep the inherited flow-key field as nominal. Capture/service shortcut and encoding review remains open; numeric correlation does not apply."
        elif int(exact["missing_n"]):
            reason = "Keep the behavioral field under the existing mask-and-impute rule. Class-dependent missingness alone does not establish redundancy or invalidity."
        elif feature.startswith("Init_Win_bytes_"):
            reason = "Retain the initial-window statistic and approved -1 treatment. Exact sentinel semantics and protocol applicability remain open."
        if name:
            next_position += 1
        decision = {
            "baseline_order": position, "baseline_feature": feature, "action_in_B": status, "output_feature": name,
            "output_position_in_B": next_position if name else "", "group_id": group["group_id"] if group else "",
            "reason": reason, "status": "proposed_for_owner_review",
        }
        decisions.append(decision)
        row = {
            **decision, "behavior_category": terminology["feature_category"],
            "interpretation": terminology["behavioral_interpretation"], "units": terminology["units"],
            "expected_domain": terminology["expected_valid_range_where_supported"],
            "statistical_type": terminology["statistical_type"], "cleaning": terminology["approved_baseline_cleaning_rule"],
            "earliest_plausible_availability": terminology["earliest_plausible_observation_time"],
            "completed_flow_availability": terminology["completed_flow_export_availability"],
            "deployment_availability": terminology["deployment_availability_status"],
            "semantic_confidence": terminology["confidence_level"],
            "open_semantics": terminology["unresolved_questions"],
            "capture_shortcut_risk": terminology["potential_scenario_capture_shortcut_risk"],
            "redundancy_hypothesis": terminology["potential_algebraic_redundancy_hypothesis"],
            "exact_fit_finite_n": exact["finite_n"], "exact_fit_missing_n": exact["missing_n"],
            "exact_fit_missing_fraction": int(exact["missing_n"]) / N,
            **{f"exact_{key}": exact[key] for key in (
                "missing_token_n", "nonnumeric_to_missing_n", "nonfinite_n", "negative_masked_n", "zero_n",
                "negative_n", "initial_window_minus_one_n", "minimum", "maximum", "mean", "population_variance",
                "near_constant_sd_flag")},
        }
        for scope in SUPPORT:
            if scope != "all_fit":
                row[f"{scope}_finite_n"] = quality[feature, scope]["finite_n"]
                row[f"{scope}_missing_n"] = quality[feature, scope]["missing_n"]
        for seed in SEEDS:
            natural = distro[feature, seed, "natural"]
            for key in ("sample_n", "p01", "p25", "p50", "p75", "p99", "sample_iqr_zero_flag",
                        "adjusted_fisher_pearson_skewness"):
                row[f"natural_{key}_{seed}"] = natural[key]
            measure = mi.get((feature, seed), {})
            for key in ("raw_mi_nats", "adjusted_mi_nats", "rank", "sample_n", "encoding"):
                row[f"mi_{key}_{seed}"] = measure.get(key, "")
        row["mi_status"] = "measured" if feature != "Inbound" else "not_screened_unverified_semantics"
        row["mi_rank_delta_seed2_minus_seed1"] = (int(float(row[f"mi_rank_{SEEDS[1]}"])) -
                                                  int(float(row[f"mi_rank_{SEEDS[0]}"]))) if feature != "Inbound" else ""
        for cls in CLASSES:
            hits = neighbors[feature][cls]
            unique = Counter(peer for peer, _ in hits)
            row[f"{cls}_strong_neighbors_unique_n"] = len(unique)
            row[f"{cls}_strong_pair_seed_n"] = len(hits)
            row[f"{cls}_strong_neighbors_both_seeds"] = " | ".join(f for f in features if unique[f] == 2)
            best = max(hits, key=lambda item: abs(float(item[1]["spearman_rho"])), default=("", {}))
            row[f"{cls}_strongest_neighbor"] = best[0]
            for key in ("spearman_rho", "pairwise_valid_n", "seed"):
                row[f"{cls}_strongest_{key}"] = best[1].get(key, "")
        row["quality_evidence"] = f"{ref['quality']}#feature={feature};scope=eligible_fit"
        row["distribution_evidence"] = f"{ref['distribution']}#feature={feature};seeds=20261205,20261206"
        row["mi_evidence"] = f"{ref['mi']}#feature={feature};seeds=20261205,20261206" if feature != "Inbound" else ""
        row["rank_pair_evidence"] = f"{ref['correlation']}#feature={feature}"
        row["semantics_evidence"] = f"{SEMANTICS.relative_to(ROOT).as_posix()}#feature_index={position}"
        matrix.append(row)
    return matrix, decisions, groups


def candidate_review(registry, screen, mi, distribution, scales, refs):
    rows = by_keys(registry, ("id",))
    require(set(rows) == {(key,) for key in CANDIDATES} and all(r["approval"] == "unapproved" for r in registry),
            "Candidate registry approval and scope")
    fit = {r["candidate"]: r for r in screen if r["scope"] == "all_fit"}
    require(set(fit) == set(CANDIDATES), "Candidate fit scope")
    result = []
    for design in registry:
        name = design["id"]
        action, reason = CANDIDATES[name]
        r = fit[name]
        valid = int(r["disposition_eligible"])
        require(int(r["rows"]) == N and 0 <= valid <= N, "Candidate coverage")
        diag = [m for m in mi if m["candidate"] == name and m["feature"] == name]
        distributions = [x for x in distribution if (x["candidate"], x["role"], x["scope"]) == (name, "after", "natural")]
        support = [{"seed": x["seed"], "comparator": x["comparator"], "benign": int(x["retained_benign"]),
                    "attack": int(x["retained_attack"]), "candidate_adjusted_mi_nats": float(x["recomputed_adjusted_mi_nats"])}
                   for x in diag]
        result.append({
            "candidate": name, "source_features": design["source_features"], "formula": design["formula"],
            "role": design["role"], "candidate_approval": design["approval"], "proposed_action": action,
            "measurement_scope": r["measurement_scope"], "eligible_or_supported_n": valid,
            "unavailable_or_unsupported_n": N - valid, "reason": reason,
            "natural_seed_summary": json.dumps([{k: x[k] for k in ("seed", "finite_n", "median",
                                                "adjusted_skewness", "largest_point_mass_fraction")}
                                               for x in distributions], separators=(",", ":")),
            "matched_mi_support": json.dumps(support, separators=(",", ":")),
            "fit_scale_evidence": json.dumps([{k: x[k] for k in ("seed", "positive_n", "value", "role")}
                                              for x in scales["scales"] if x["candidate"] == name], separators=(",", ":")),
            "limitations": design["exporter_limit"] + ". " + design["shortcut_risk"],
            "evidence": " | ".join(refs[key] for key in ("phase64_quality", "phase64_mi", "phase64_distribution",
                                                         "phase64_scale")) + f"#candidate={name}",
        })
    return result


def write_table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def build(output):
    config, q, d, m, c, sem, screen, candidate_mi, candidate_dist, scales, registry, accepted, inputs, refs = approved_inputs()
    matrix, decisions, groups = feature_review(config, q, d, m, c, sem, refs)
    candidates = candidate_review(registry, screen, candidate_mi, candidate_dist, scales, refs)
    baseline = config["feature_allowlist"]
    selected = [r["output_feature"] for r in decisions if r["output_feature"]]
    actions = dict(Counter(r["action_in_B"] for r in decisions))
    require(len(set(selected)) == len(selected) and len(selected) == len(baseline) - actions["propose_omit"],
            "Provisional ordered output")
    spec = {
        "specification_version": 1, "proposal_id": PROPOSAL_ID, "status": "proposed_for_owner_review",
        "executable": False, "approved": False, "frozen": False, "protocol": "protocol_a_binary",
        "fit_evidence_fold": FOLD, "fit_evidence_seeds": [int(seed) for seed in SEEDS],
        "split_intervals_sha256": accepted["split_intervals_sha256"],
        "containment_policy_sha256": accepted["containment_policy_sha256"],
        "baseline_config_path": CONFIG.relative_to(ROOT).as_posix(), "baseline_config_sha256_lf": CONFIG_SHA,
        "reference_A": {"count": len(baseline), "features": baseline, "preserved_exclusions": config["excluded_features"]},
        "proposal_B": {
            "count": len(selected), "features": selected, "baseline_actions": actions,
            "proposed_omissions": [r["baseline_feature"] for r in decisions if r["action_in_B"] == "propose_omit"],
            "proposed_replacements": [{"source": "Flow Duration", "output": "LOG-DURATION",
                                       "formula": "log1p(x / s)", "retain_source_for": ["routing", "containment", "cleaning"],
                                       "fit_only_scale": "Type-7 positive median, deterministic natural bottom-k reference seed 20261205; at least 100 positives",
                                       "insufficient_scale_support": "defer representation for that fold and seek owner review"}],
            "proposed_appends": [],
        },
        "fit_lifecycle_plan": ["apply unchanged routing and cleaning", "estimate scale within eligible fold fit only",
                              "apply transform before imputation", "fit medians independently on new schema",
                              "fit existing model-appropriate scaling profile on that fold's imputed fit rows",
                              "store versioned schema/split/policy/scale/median/scaler identities and apply frozen artifacts"],
        "reuse_phase5_artifacts_for_B": False,
        "holdout_policy": {"fold1": "descriptive_stress", "fold3_feature_statistics": "locked",
                           "validation_statistics_for_selection": "prohibited", "december": "locked", "protocol_b": "inactive"},
        "experiment_budget": {"core": 14, "optional": 2, "new_configurations_authorized": 0},
        "decision_rows": decisions, "candidate_registry": REGISTRY.relative_to(ROOT).as_posix(),
    }
    output = output.resolve()
    require(not any(output.is_relative_to(directory) for directory in (AUDIT, ASSESSMENT)),
            "Output must be separate from immutable upstream evidence")
    output.mkdir(parents=True, exist_ok=False)
    for name, rows in (
        ("baseline_feature_evidence.csv", matrix), ("provisional_feature_decisions.csv", decisions),
        ("redundancy_group_evidence.csv", groups), ("engineering_candidate_review.csv", candidates),
        ("fold2_class_and_label_exact_quality.csv", q), ("fold2_sampled_distribution_evidence.csv", d),
    ):
        write_table(output / name, rows)
    write_json(output / "proposed_representation_v1.json", spec)
    write_json(output / "provenance.json", {
        "proposal_id": PROPOSAL_ID, "scope": "eligible November Fold 2 fit aggregates only",
        "source_commits": {"phase64": "ba6e82893123bbf58f7918b2076971fe5f2f0dc5"},
        "builder_sha256_lf": sha(normalize(Path(__file__).read_bytes())),
        "input_digests": inputs,
        "output_sha256": {p.name: sha(p.read_bytes()) for p in sorted(output.iterdir()) if p.is_file()},
        "counts": {"baseline_features": len(baseline), "baseline_exclusions": 16, "proposal_features": len(selected),
                   "exact_quality_rows": len(q), "sample_distribution_rows": len(d),
                   "balanced_mi_rows": len(m), "signed_strong_pair_seed_rows": len(c),
                   "engineered_candidate_rows": len(candidates), **actions},
    })
    return len(baseline), len(selected)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    a, b = build(args.output)
    print(f"Prepared aggregate evidence for {a} baseline and {b} provisional features.")
