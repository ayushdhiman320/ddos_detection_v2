#!/usr/bin/env python3
"""Verify the two named D072 downloads and export only authorized aggregates."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ddos_detection_v2.data.containment import CONTAINMENT_POLICY_SHA256, fingerprint_intervals
from ddos_detection_v2.data.phase66_acquisition import load_frozen_scope
from ddos_detection_v2.data.phase66_representation import (
    DECISION_PATH, DECISION_SHA256, SCHEMA_SHA256, load_contract, _pinned, _strict_json,
)
from ddos_detection_v2.data.support_reference import verify_support_reference

REPORTS = ROOT / "reports/dataset/phase6"
DOWNLOADS = ROOT / "hpc/results/phase6"
FOLD3 = "phase66_real_fold3_confirmation_001"
CPU = "binary_ddos_env_cpu_verification_001"
RESULT_SHA = "07b4cd06217525c89664778c6f1749e3d0057aad8ea39763effe7660c929ff2e"
SEEDS = (20261205, 20261206)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verified_download(run, names):
    archive = DOWNLOADS / f"{run}.tar.gz"
    expected, *_ = (DOWNLOADS / f"{run}.tar.gz.sha256").read_text().split()
    require(sha(archive.read_bytes()) == expected, f"{run}: archive checksum mismatch")
    with tarfile.open(archive, "r:gz") as bundle:
        members = bundle.getmembers()
        require(len(members) == len(names) and all(m.isfile() and m.size < 2**20 for m in members)
                and {m.name for m in members} == set(names), f"{run}: unexpected member inventory")
        contents = {m.name: bundle.extractfile(m).read() for m in members}
    for name, raw in contents.items():
        require((DOWNLOADS / f"{run}_verified" / name).read_bytes() == raw,
                f"{run}: extracted member differs: {name}")
    return contents, expected


def verify_package(receipt):
    release = receipt["release_id"]
    package = ROOT / "hpc/transfers" / release
    for name, key in ((f"{release}.zip", "archive_sha256"),
                      ("phase6_release_manifest.json", "manifest_sha256"), ("phase6_release.sha256", "file_index_sha256")):
        require(sha((package / name).read_bytes()) == receipt[key], f"{release}: local reviewed package digest differs")


def read_csv(name):
    with (REPORTS / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def inventory(rows, keys, expected, label):
    indexed = {tuple(row[key] for key in keys): row for row in rows}
    require(len(indexed) == len(rows) and indexed.keys() == set(expected), f"{label}: inventory differs")
    return indexed


def verify_fold3():
    evidence, archive_sha = verified_download(FOLD3, ("confirmation.json", "verification.json", "exit_status"))
    result = _strict_json(evidence["confirmation.json"])
    execution = _strict_json(evidence["verification.json"])
    release = _strict_json((REPORTS / "PHASE6_6_D072_FOLD3_ACTIVATION_RECEIPT_v1.json").read_bytes())
    verify_package(release)
    plan, reference = load_frozen_scope(ROOT, 3)
    _, fold2 = load_frozen_scope(ROOT, 2)
    decision = _pinned(ROOT, DECISION_PATH, DECISION_SHA256)
    accepted = decision["accepted_derived_evidence"]
    for binding in (accepted["baseline_feature_evidence.csv"], accepted["redundancy_group_evidence.csv"],
                    *(entry for name, entry in decision["source_aggregate_and_provenance_bindings"].items()
                      if name.endswith(("/candidate_distribution_sampled.csv", "/candidate_scale_diagnostics.json")))):
        require(sha((ROOT / binding["path"]).read_bytes().replace(b"\r\n", b"\n")) == binding["sha256_lf"],
                "locked Fold 2 comparison evidence differs")
    require(execution["status"] == "complete" and execution["run_id"] == FOLD3
            and evidence["exit_status"].strip() == b"0" and execution["software"] == release["target_versions"]
            and execution["scope"] == result["scope"] == "real_november_fold3_eligible_fit_descriptive_only"
            and execution["source_traversals"] == result["source_traversals"] == 1,
            "execution scope, status or versions differ")
    require(execution["result_sha256"] == sha(evidence["confirmation.json"]) == RESULT_SHA
            and all(release[key] == value for key, value in execution["release"].items())
            and len(execution["release"]) == 5, "result or activation release digest differs")
    for doc, schema_key in ((execution, "schema_sha256"), (result, "representation_sha256")):
        require(doc["decision_sha256"] == DECISION_SHA256 and doc[schema_key] == SCHEMA_SHA256
                and doc["fold_id"] == plan.fold_id and doc["split_intervals_sha256"] == fingerprint_intervals(plan),
                "D068, schema or frozen Fold 3 binding differs")
    support = result["support_report"]
    rows = support["aggregate_rows"]
    require(sum(r["rows"] for r in rows) == support["total_rows"] == execution["source_rows"] == 20_364_525
            and all(r["rows"] > 0 and r["fold_id"] == plan.fold_id for r in rows)
            and len({tuple((key, value) for key, value in sorted(r.items()) if key != "rows") for r in rows}) == len(rows)
            and sha(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()) == support["aggregate_sha256"]
            and execution["containment_sha256"] == support["policy_sha256"] == CONTAINMENT_POLICY_SHA256
            and support["contains_row_identifiers"] is False and all(support["conservation_checks"].values()),
            "aggregate conservation or containment differs")
    verify_support_reference(support, reference, fold_id=plan.fold_id)
    fit = reference["partitions"]["inner_fit"]
    classes = fit["eligible_binary_class_rows"]
    labels = {"BENIGN": classes["BENIGN"], **fit["eligible_raw_attack_label_rows"]}
    scopes = {"all_fit": fit["eligible_rows"], **classes, **{f"raw:{k}": n for k, n in labels.items()}}
    features = load_contract(ROOT).output_order
    quality = inventory(result["feature_quality_exact"], ("scope", "feature"),
                        ((scope, feature) for scope in scopes for feature in features), "quality")
    for (scope, _), row in quality.items():
        require(row["rows"] == scopes[scope] == row["finite_n"] + row["unavailable_n"]
                and 0 <= row["zero_n"] <= row["finite_n"] and row["finite_n"] > 0
                and row["invalid_after_cleaning_n"] == 0 and row["classification"] == "corroborated",
                "feature availability contradiction")
    for feature in features:
        for field in ("rows", "finite_n", "unavailable_n", "zero_n", "negative_masked_n", "nonfinite_removed_n"):
            require(sum(quality[(c, feature)][field] for c in classes) == quality[("all_fit", feature)][field]
                    == sum(quality[(f"raw:{label}", feature)][field] for label in labels), "quality totals differ")

    fold2_groups = read_csv("phase65_fold2_review_001/redundancy_group_evidence.csv")
    pairs = [(r["omission_candidate"], r["proposed_representative"]) for r in fold2_groups]
    locked_pairs = [(r["feature"], r["approved_representative"]) for r in decision["representation_B"]["approved_omissions"]]
    require(pairs == locked_pairs and len(pairs) == 7, "D068 pair list differs")
    rank_rows = inventory(result["redundancy_pair_seed"], ("seed", "scope", "feature_left", "feature_right"),
                          ((s, c, *pair) for s in SEEDS for c in classes for pair in pairs), "redundancy")
    rank_comparison = []
    for (s, c, left, right), row in rank_rows.items():
        rho = row["spearman_rho"]
        require(row["pairwise_valid_n"] == min(classes[c], 16830 if c == "BENIGN" else 25000)
                and .95 <= rho <= 1 and row["status"] == "measured" and row["classification"] == "corroborated"
                and row["passes_099"] == (rho >= .99) and row["passes_0999"] == (rho >= .999), "rank evidence differs")
        group = fold2_groups[pairs.index((left, right))]
        rank_comparison.append({**row, "group_id": group["group_id"], "fold2_min_signed_rho": float(group["min_signed_rho"])})

    checks = result["log_duration_diagnostics"]
    fold2_scales = _strict_json((REPORTS / "phase64_real_fold2_v2_analysis_001/candidate_scale_diagnostics.json").read_bytes())
    f2 = {r["seed"]: r for r in fold2_scales["scales"] if r["candidate"] == "LOG-DURATION"}
    scales = {r["seed"]: r for r in checks["scale_estimates"]}
    require(set(scales) == set(f2) == set(SEEDS), "scale seed inventory differs")
    value = scales[SEEDS[0]]["value"]
    require(value > 0 and checks["fit_input_extrema"][0] == checks["finite_output_endpoints"][0] == 0
            and math.isclose(math.log1p(checks["fit_input_extrema"][1] / value), checks["finite_output_endpoints"][1], rel_tol=1e-12),
            "invalid reference scale or endpoint")
    sampled = {k: v for k, v in scopes.items() if k not in ("all_fit", "raw:BENIGN")}
    sampled["natural"] = fit["eligible_rows"]
    keys = [(s, c) for s in SEEDS for c in sampled]
    provenance = inventory(result["sample_provenance"], ("seed", "scope"), keys, "sample provenance")
    duration_names = ("Flow Duration on paired rows", "LOG-DURATION")
    distribution = inventory(result["candidate_distribution_sampled"], ("seed", "scope", "feature"),
                             ((s, c, name) for s, c in keys for name in (*features, duration_names[0])), "distributions")
    for s, c in keys:
        n = min(sampled[c], {"natural": 100000, "BENIGN": 16830, "ATTACK": 25000}.get(c, 5000))
        sample = provenance[(s, c)]
        before, after = (distribution[(s, c, name)] for name in duration_names)
        log_rank = sample["log_rank_agreement"]
        require(sample["population_seen_n"] == sampled[c] and re.fullmatch(r"[0-9a-f]{64}", sample["membership_sha256"])
                and before["finite_n"] == after["finite_n"] == before["sample_rows"] == after["sample_rows"]
                == log_rank["pairwise_valid_n"] == n and before["zero_n"] == after["zero_n"]
                and log_rank["status"] == "measured" and math.isclose(log_rank["spearman_rho"], 1, abs_tol=1e-12),
                "paired duration support or rank differs")
        if c == "natural":
            scale = scales[s]
            require(scale["sample_n"] == n and scale["positive_n"] == n - before["zero_n"] >= 100
                    and math.isfinite(scale["value"]) and scale["value"] > 0
                    and scale["operational_reference"] is (s == SEEDS[0]), "positive scale support differs")

    duration = []
    fold2_samples = read_csv("phase64_real_fold2_v2_analysis_001/candidate_distribution_sampled.csv")
    for s in SEEDS:
        for kind, name in zip(("original", "log"), duration_names):
            original = next(r for r in fold2_samples if r["candidate"] == "LOG-DURATION" and r["seed"] == str(s)
                            and r["scope"] == "natural" and r["role"] == ("after" if kind == "log" else "before_on_candidate_finite"))
            r = distribution[(s, "natural", name)]
            for fold, n, zero, quantiles, skew, scale in (
                (2, int(original["finite_n"]), int(original["zero_n"]), [float(original[q]) for q in ("p01", "p25", "median", "p75", "p99")], float(original["adjusted_skewness"]), f2[s]),
                (3, r["finite_n"], r["zero_n"], [r["quantiles_type7"][i] for i in (0, 2, 3, 4, 6)], r["adjusted_fisher_pearson_skewness"], scales[s]),
            ):
                duration.append(dict(fold=fold, seed=s, variant=kind, finite_n=n, zero_n=zero,
                                     **dict(zip(("p01", "q1", "median", "q3", "p99"), quantiles)),
                                     adjusted_skewness=skew, scale_estimate=scale["value"], positive_sample_n=scale["positive_n"]))
    require(result["classification"] == "corroborated" and result["owner_review_required"] is True, "collector disposition differs")
    f2_quality = {r["output_feature"]: r for r in read_csv("phase65_fold2_review_001/baseline_feature_evidence.csv") if r["output_feature"]}
    availability = [{**row, "fold2_source_finite_n": f2_quality[feature]["exact_fit_finite_n"] if scope == "all_fit" else "",
                     "fold2_source_missing_n": f2_quality[feature]["exact_fit_missing_n"] if scope == "all_fit" else ""}
                    for (scope, feature), row in quality.items()]
    bindings = {key: execution[key] for key in ("decision_sha256", "schema_sha256", "split_intervals_sha256", "containment_sha256", "software")}
    receipt = {"archive_sha256": archive_sha, "result_sha256": RESULT_SHA, "release": execution["release"], **bindings,
               "elapsed_seconds": execution["elapsed_seconds"], "peak_memory_bytes": execution["peak_memory_bytes"],
               "source_rows": execution["source_rows"], "source_traversals": 1, "application_exit": 0,
               "fit_fold2": fold2["partitions"]["inner_fit"], "fit_fold3": fit,
               "routing_rows": {p: sum(r["rows"] for r in rows if r["partition"] == p) for p in sorted({r["partition"] for r in rows})},
               "log_duration_diagnostics": checks, "classification": "corroborated"}
    return receipt, rank_comparison, availability, duration


def verify_cpu():
    evidence, archive_sha = verified_download(CPU, ("cpu/verification.json", "cpu-tests.log"))
    receipt = _strict_json((REPORTS / "PHASE7_D072_DDOS_ENV_COMPATIBILITY_RECEIPT_v1.json").read_bytes())
    verify_package(receipt)
    target = _strict_json(evidence["cpu/verification.json"])
    local = receipt["local_generated_cross_environment_evidence"]
    require(target["scope"] == local["scope"] and target["local_cpu_build"] is False
            and target["versions"] == {**local["versions"], "torch": "2.5.1+cu121"}
            and target["bridge"] == local["bridge"] and sum(x["vectors_compared"] for x in target["bridge"].values()) == 48
            and all(x["max_absolute_error"] == 0 for x in target["bridge"].values())
            and target["models"].keys() == local["models"].keys() and all(x["status"] == "complete" for x in target["models"].values()),
            "target CPU scope, stack, bridge or model completion differs")
    log = evidence["cpu-tests.log"].decode().splitlines()
    tests = {x.split()[0] for x in log if x.startswith("test_")}
    inline_ok = sum(x.startswith("test_") and x.endswith(" ... ok") for x in log)
    require(len(tests) == 11 and inline_ok == 10 and log.count("ok") == 1 and log[-1] == "OK"
            and not any("skipped" in x.lower() for x in log) and "test_schema_and_closed_runner" in tests
            and any("real binary model and temporal source execution are disabled" in x for x in log), "target regression log differs")
    elapsed = next(re.fullmatch(r"Ran 11 tests in (\d+\.\d+)s", line) for line in log if line.startswith("Ran 11 tests in "))
    return {"archive_sha256": archive_sha, "verification_sha256": sha(evidence["cpu/verification.json"]),
            "tests_log_sha256": sha(evidence["cpu-tests.log"]), "reviewed_release_archive_sha256": receipt["archive_sha256"],
            "downloaded_tests_passed": 11, "seconds": float(elapsed[1]), "target": target,
            "target_release_before_after_and_scheduler_provenance": "owner_reported"}


def write_table(output, name, rows):
    with (output / name).open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    require(not args.output.exists(), "verification output must be a new directory")
    fold3, pairs, quality, duration = verify_fold3()
    cpu = verify_cpu()
    args.output.mkdir(exist_ok=False)
    with (args.output / "verification.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump({"fold3": fold3, "cpu": cpu}, stream, allow_nan=False, indent=2)
        stream.write("\n")
    write_table(args.output, "pair_seed_comparison.csv", pairs)
    write_table(args.output, "feature_availability.csv", quality)
    write_table(args.output, "duration_comparison.csv", duration)
    print("D072 downloaded Fold 3 and CPU aggregate evidence verified")
