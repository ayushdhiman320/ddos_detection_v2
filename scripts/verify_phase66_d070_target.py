#!/usr/bin/env python3
"""Verify the immutable D070 target bundle without accessing source captures."""
import argparse
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys
import tarfile
import zipfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ddos_detection_v2.data.phase66_acquisition import load_frozen_scope
from ddos_detection_v2.data.phase66_fold3_confirmation import PAIRS
from ddos_detection_v2.data.phase66_representation import (
    DECISION_SHA256, SCHEMA_SHA256, _load_artifact, load_contract, sha256,
)
from ddos_detection_v2.data.containment import fingerprint_intervals

RESULT_SHA = "7b6e941104140fc987dbcacf3a6bce927532fcc470b254124e2eea8c8f813698"
REPORT_SHA = "9d8daeb5c59e0ad68e82d131cdece1bc3603636c477aeab1a9164f8aa65c6d9a"
ARTIFACT_SHA = "830d4355084d9e2384eed0efe9e523dc6bb265534e7ea467dad1c00e55e693c9"
FOLD3 = "generated_fold3_descriptive_confirmation"
FIT = "generated_representation_b_fit"
ARTIFACT = FIT + "/artifact/preprocessing_b.json"
FILES = {FOLD3 + "/confirmation.json", FOLD3 + "/verification.json", FIT + "/verification.json",
         ARTIFACT, ARTIFACT + ".sha256"}
DIRS = {FOLD3, FIT, FIT + "/artifact"}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify(archive, sidecar, extracted, release_zip):
    source = json.loads((ROOT / "reports/dataset/phase6/PHASE6_6_D070_SYNTHETIC_RELEASE_RECEIPT_v1.json").read_bytes())
    need(sha256(release_zip.read_bytes()) == source["archive_sha256"], "release ZIP")
    prefix = source["release_id"] + "/"
    with zipfile.ZipFile(release_zip) as bundle:
        manifest = bundle.read(prefix + "phase6_release_manifest.json")
        index = bundle.read(prefix + "phase6_release.sha256")
        need(sha256(manifest) == source["manifest_sha256"] and sha256(index) == source["file_index_sha256"],
             "release manifest/index")
        spec = json.loads(manifest)
        need(spec["source_commit_sha"] == source["source_commit_sha"] and bundle.testzip() is None,
             "release source and CRC")
        need(len(bundle.namelist()) == source["member_count"] and set(bundle.namelist()) ==
             {prefix + entry["path"] for entry in spec["files"]} |
             {prefix + "phase6_release_manifest.json", prefix + "phase6_release.sha256"}, "release inventory")
        for entry in spec["files"]:
            name = entry["path"]
            git_bytes = subprocess.check_output(["git", "show", f"{source['source_commit_sha']}:{name}"], cwd=ROOT)
            need(bundle.read(prefix + name) == git_bytes and sha256(git_bytes) == entry["sha256"], name)
    need(sha256(archive.read_bytes()) == RESULT_SHA and sidecar.read_text().split() == [RESULT_SHA, archive.name],
         "results archive checksum")
    with tarfile.open(archive, "r:gz") as bundle:
        entries = bundle.getmembers()
        need(len(entries) == 8 and {m.name for m in entries if m.isfile()} == FILES
             and {m.name for m in entries if m.isdir()} == DIRS, "result archive inventory")
        need({p.relative_to(extracted).as_posix() for p in extracted.rglob("*")} == FILES | DIRS,
             "extracted inventory")
        for member in entries:
            local = extracted / member.name
            need(not local.is_symlink(), "unexpected extracted symlink")
            if member.isfile():
                need(bundle.extractfile(member).read() == local.read_bytes(), "extracted file differs")
    get = lambda name: json.loads((extracted / name).read_bytes())
    report = get(FOLD3 + "/confirmation.json")
    confirm, fit = get(FOLD3 + "/verification.json"), get(FIT + "/verification.json")
    for item, operation, passes, elapsed, rss in (
        (confirm, "fold3_descriptive_confirmation", 1, 0.38269403018057346, 102760448),
        (fit, "representation_b_fit", 2, 0.357934826053679, 103809024),
    ):
        need(item["scope"] == "generated_synthetic_only" and item["real_execution_enabled"] is False
             and item["operation"] == operation and item["source_passes"] == passes
             and item["fixture_rows"] == 3000 and item["chunk_size"] == 137
             and item["elapsed_seconds"] == elapsed and item["peak_memory_bytes"] == rss,
             "generated operation identity")
    need(sha256((extracted / (FOLD3 + "/confirmation.json")).read_bytes()) == confirm["report_sha256"] == REPORT_SHA,
         "confirmation report checksum")
    contract, (plan3, _) = load_contract(ROOT), load_frozen_scope(ROOT, 3)
    need(report["decision_sha256"] == DECISION_SHA256 and report["representation_sha256"] == SCHEMA_SHA256
         and report["fold_id"] == plan3.fold_id == confirm["fold_id"]
         and report["split_intervals_sha256"] == fingerprint_intervals(plan3)
         and report["source_traversals"] == 1 and report["scope"] == "generated_synthetic_only"
         and report["owner_review_required"] is True, "confirmation bindings")
    support = report["support_report"]
    rows = support["aggregate_rows"]
    need(support["total_rows"] == sum(r["rows"] for r in rows) == 3000
         and all(r["fold_id"] == plan3.fold_id and r["rows"] > 0 for r in rows), "confirmation support")
    eligible = lambda label: sum(r["rows"] for r in rows if r["partition"] == "inner_fit"
                                 and r["disposition"] == "eligible" and r["raw_label"] == label)
    need([eligible(label) for label in ("BENIGN", "LDAP", "Portmap")] == [300, 400, 200], "fixture raw-label support")
    grid = {(r["seed"], r["scope"], r["feature_left"], r["feature_right"]) for r in report["redundancy_pair_seed"]}
    need(len(report["redundancy_pair_seed"]) == len(grid) == confirm["pair_observations"] == 28
         and grid == {(s, c, a, b) for s in (20261205, 20261206) for c in ("BENIGN", "ATTACK") for a, b in PAIRS}
         and report["classification"] == confirm["classification"] == "corroborated", "confirmation pair grid")
    for row in report["redundancy_pair_seed"]:
        need(row["status"] == "measured" and row["pairwise_valid_n"] == (300 if row["scope"] == "BENIGN" else 600)
             and math.isclose(row["spearman_rho"], 1) and row["classification"] == "corroborated", "constructed aliases")
    quality = report["feature_quality_exact"]
    expected_n = {"all_fit":900, "BENIGN":300, "ATTACK":600, "raw:BENIGN":300, "raw:LDAP":400, "raw:Portmap":200}
    need(len(quality) == 59 * len(expected_n) and {(r["scope"],r["feature"]) for r in quality} ==
         {(scope, feature) for scope in expected_n for feature in contract.output_order}, "quality grid")
    for row in quality:
        need(row["rows"] == expected_n[row["scope"]] == row["finite_n"] + row["unavailable_n"]
             and 0 <= row["zero_n"] <= row["finite_n"], "quality conservation")
    positive = [i + 1 for i in range(3000) if i % 10 in (0, 1)]
    ref = statistics.median(positive)
    diagnostics = report["log_duration_diagnostics"]
    need(len(positive) == fit["reference_positive_n"] == 600 and ref == fit["reference_scale"] == 1496.5
         and diagnostics["fit_input_extrema"] == [0.0, float(max(positive))]
         and all(math.isclose(a, b) for a, b in zip(diagnostics["finite_output_endpoints"],
                                                     [0.0, math.log1p(max(positive) / ref)])), "fixture exact scale and endpoint")
    need(diagnostics["scale_estimates"] ==
         [{"seed": seed, "sample_n": 900, "positive_n": len(positive), "value": ref,
           "operational_reference": seed == 20261205} for seed in (20261205, 20261206)], "scale diagnostics")
    by_scope = {key: [] for key in ("natural","BENIGN","ATTACK","raw:LDAP","raw:Portmap")}
    for i in range(3000):
        if i % 10 not in (0,1,2):
            continue
        x = i + 1 if i % 10 != 2 else 0
        by_scope["natural"].append(x)
        if (i // 10) % 3 == 0:
            by_scope["BENIGN"].append(x)
        else:
            by_scope["ATTACK"].append(x)
            by_scope["raw:Portmap" if i % 2 else "raw:LDAP"].append(x)
    probability = (.01,.05,.25,.5,.75,.95,.99)
    distribution = report["candidate_distribution_sampled"]
    need(len(distribution) == 2 * 5 * 60, "sampled distribution grid")
    matched = {(r["seed"],r["scope"],r["feature"]):r for r in distribution}
    need(len(matched) == len(distribution), "duplicate distribution rows")
    for scope, vectors in by_scope.items():
        for seed in (20261205,20261206):
            for feature, values in (("Flow Duration on paired rows", vectors),
                                    ("LOG-DURATION", np.log1p(np.asarray(vectors) / ref))):
                row = matched[seed,scope,feature]
                need(row["sample_rows"] == row["finite_n"] == len(vectors) and row["missing_n"] == 0
                     and row["zero_n"] == vectors.count(0)
                     and np.allclose(row["quantiles_type7"], np.quantile(values, probability), rtol=1e-12, atol=1e-12),
                     "paired generated Type-7 distributions")
    need(sha256((extracted / ARTIFACT).read_bytes()) == fit["artifact_sha256"] == ARTIFACT_SHA, "artifact checksum")
    artifact = get(ARTIFACT)
    plan2, _ = load_frozen_scope(ROOT, 2)
    doc, state, scale = _load_artifact(extracted / ARTIFACT, contract, plan2, "Logistic Regression",
                                       artifact["source_inventory_sha256"])
    need(doc["software"] == {"python":"3.11.11", "pandas":"1.5.3", "numpy":"1.26.4"}
         and fit["fold_id"] == plan2.fold_id and state.fit_row_count == fit["fit_rows"] == 900
         and state.fit_target_counts == {"BENIGN":300,"ATTACK":600}
         and state.fit_raw_label_counts == {"BENIGN":300,"LDAP":400,"Portmap":200}
         and state.scaler_kind == "standard" and scale.positive_n == 600 and scale.value == ref, "loaded B state")
    return {
        "decision": "D072", "accepted_target_synthetic_compatibility": True, "release": source,
        "results_archive_sha256": RESULT_SHA, "exact_regular_members": sorted(FILES),
        "independent": {"archive_extract_and_release_git_bytes_matched": True, "loader_accepted": True,
                        "fixture_support_scale_and_correlations_verified": True,
                        "target_software_from_fitted_artifact": doc["software"]},
        "owner_terminal": {"tests_passed":22,"test_seconds":2.551,"no_skips":True,
                           "both_cli_and_adapter_gates_closed":True,"both_real_requests_rejected":True,
                           "pre_post_release_checks":True,"marker":"D070_TARGET_SYNTHETIC_VERIFICATION=PASS",
                           "independently_rerun_on_target":False},
        "confirmation_summary": confirm, "acquisition_summary": fit, "real_activation_approved": False,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("archive", "sidecar", "extracted", "release-zip", "output"):
        cli.add_argument("--" + key, required=True, type=Path)
    args = cli.parse_args()
    receipt = verify(args.archive, args.sidecar, args.extracted, args.release_zip)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(receipt, stream, indent=2)
        stream.write("\n")
