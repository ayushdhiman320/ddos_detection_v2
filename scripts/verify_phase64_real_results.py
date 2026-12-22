#!/usr/bin/env python3
"""Verify the Phase 6.4 V2 result bundle and publish only aggregate evidence."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile

from verify_phase64_hpc_evidence import ACTIVE, DEFERRED, FILES, ROOT, require, sha, table, verify_statistics

RUN = "phase64_real_fold2_v2_001"
FOLD = "coverage_priority_3fold-fold-2"
BASE = ROOT / "reports/dataset/phase6"
RECEIPT = BASE / "PHASE6_4_ACTIVATION_RECEIPT_v2.json"
REFERENCE = ROOT / "configs/splits/protocol_a_binary_fold2_audit_reference_v1.json"
PARTITIONS = {"inner_fit": 6473835, "inner_validation": 5092330, "embargo": 2989932,
              "excluded": 5800649, "outer_validation": 7779}
REASONS = {
    "inner_fit": {"eligible": 6473810, "flow_start_scenario_completion_at_or_after_exclusive_end": 25},
    "inner_validation": {"eligible": 5091667, "flow_start_scenario_completion_at_or_after_exclusive_end": 633,
                         "flow_completion_scenario_start_before_inclusive_start": 30},
    "embargo": {"embargo": 2989932}, "excluded": {"outside_assigned_interval": 5800649},
    "outer_validation": {"outer_diagnostic_not_requested": 7779},
}
ALIASES = {"config": "feature_config", "manifest": "fold2_manifest",
           "support_reference": "fold2_support_reference", "candidate_registry": "candidate_registry"}


def read_json(path):
    return json.loads(path.read_bytes())


def verify_bundle(archive, sidecar, extracted):
    expected = sidecar.read_text(encoding="ascii").split()
    require(len(expected) == 2 and expected[1] == archive.name and re.fullmatch(r"[0-9a-f]{64}", expected[0]),
            "downloaded archive checksum sidecar")
    require(sha(archive.read_bytes()) == expected[0], "downloaded archive SHA256")
    files = {f"{RUN}/assessment/{name}" for name in FILES} | {
        f"{RUN}/application.log", f"{RUN}/exit_status", f"{RUN}.scheduler.txt"}
    dirs = {RUN, f"{RUN}/assessment"}
    with tarfile.open(archive, "r:gz") as bundle:
        seen = set()
        for member in bundle:
            path = PurePosixPath(member.name)
            name = path.as_posix()
            require(name not in seen and "\\" not in member.name, "duplicate or invalid archive member")
            seen.add(name)
            if member.isdir():
                require(name in dirs and (extracted / name).is_dir(), "unexpected directory")
            else:
                require(member.isfile() and name in files, "unexpected archive member or member type")
                require(bundle.extractfile(member).read() == (extracted / name).read_bytes(),
                        f"extracted evidence byte mismatch: {name}")
        require(seen == files | dirs, "complete evidence member inventory")
    require({p.relative_to(extracted).as_posix() for p in extracted.rglob("*")} == files | dirs,
            "complete extracted inventory")
    return expected[0], extracted / RUN / "assessment"


def verify_identity(path, prov):
    receipt = read_json(RECEIPT)
    ident = prov["release_identity"]
    identity_fields = {"release_id", "source_commit_sha", "archive_sha256", "manifest_sha256", "checksum_file_sha256",
                       *(f"{name}_sha256" for name in ALIASES.values())}
    require(set(ident) == identity_fields and all(receipt[k] == v for k, v in ident.items()), "activation receipt")
    require(set(prov["identities"]) == set(ALIASES), "frozen input identities")
    for key, alias in ALIASES.items():
        record = prov["identities"][key]
        expected = receipt[f"{alias}_sha256"]
        payload = (ROOT / record["path"]).read_bytes()
        require(record["file_sha256"] == record["lf_normalized_sha256"] == expected
                == sha(payload.replace(b"\r\n", b"\n")), f"frozen artifact {key}")
    manifest = read_json(ROOT / prov["identities"]["manifest"]["path"])
    require(prov["split_intervals_sha256"] == manifest["split_intervals_sha256"] and
            prov["containment_policy_sha256"] == manifest["containment_policy"]["sha256"], "frozen intervals and containment")
    implementation = prov["implementation_sha256"]
    require(set(implementation) == {"phase64_assessment.py", "phase64_features.py"}, "implementation inventory")
    for name, digest in implementation.items():
        blob = subprocess.check_output(["git", "show", f"{ident['source_commit_sha']}:src/ddos_detection_v2/data/{name}"],
                                       cwd=ROOT)
        require(sha(blob) == digest, f"release implementation {name}")
    require(set(prov["output_sha256"]) == FILES - {"assessment_provenance.json"}, "output hash inventory")
    for name, digest in prov["output_sha256"].items():
        require(sha((path / name).read_bytes()) == digest, f"assessment output {name}")
    require(prov["schema"] == "phase64-assessment-v2" and prov["status"] == "complete"
            and prov["scope"] == "real_fold2_fit_only" and prov["run_id"] == path.name == "assessment"
            and path.parent.name == RUN and prov["fold_id"] == FOLD and prov["real_execution_enabled"] is True
            and prov["contains_row_identifiers"] is False and prov["source_stable"] is True
            and prov["chunk_size"] == 20000, "assessment scope and nested run identity")
    reference = read_json(REFERENCE)
    require(prov["source_allowlist"] == [f"CSV-03-11/03-11/{name}" for name in reference["source_files"]],
            "November-only allowlist")
    require(prov["versions"] == {"python": "3.11.11", "pandas": "1.5.3", "numpy": "1.26.4"}, "target versions")
    auth = prov["authorization"]
    require(auth["schema"] == "phase64-owner-authorization-v2" and bool(auth["authorization_id"])
            and re.fullmatch(r"[0-9a-f]{64}", auth["record_sha256"]), "V2 authorization provenance")
    return ident


def verify_completion(path, extracted, ident):
    log = (path.parent / "application.log").read_text(encoding="utf-8")
    scheduler = (extracted / f"{RUN}.scheduler.txt").read_text(encoding="utf-8")
    job = re.search(r"^Job Id: (\S+)", scheduler, re.M)[1]
    fields = dict(re.findall(r"^\s*([\w.]+) = ([^\r\n]+)", scheduler, flags=re.M))
    expected = {"job_state": "F", "queue": "workq", "Exit_status": "0", "Stageout_status": "0", "run_count": "1",
                "Resource_List.select": "1:ncpus=1:mem=8gb", "Resource_List.ncpus": "1", "Resource_List.mem": "8gb",
                "Resource_List.walltime": "08:00:00", "resources_used.ncpus": "1",
                "resources_used.walltime": "00:11:57", "resources_used.cpupercent": "95"}
    require(job == "53392.mgmt01" and all(fields.get(k) == v for k, v in expected.items())
            and fields.get("Resource_List.ngpus", "0") == "0"
            and fields["exec_vnode"] == "(gpu01:ncpus=1:mem=8388608kb)", "completed PBS execution evidence")
    marker = "PHASE64_REAL_FOLD2_ASSESSMENT_COMPLETE"
    finish = re.search(r"^FINISHED_UTC=\S+ ELAPSED_SECONDS=([\d.]+) EXIT=0$", log, re.M)
    start = re.search(r"^STARTED_UTC=(\S+) PBS_JOB_ID=(\S+)$", log, re.M)
    require(start and start[2] == job and finish and log.splitlines().count(marker) == 1
            and (path.parent / "exit_status").read_text().strip() == "0"
            and "Storage preflight passed" in log and "Target versions: ('3.11.11', '1.5.3', '1.26.4')" in log
            and json.JSONDecoder().raw_decode(log[log.index("{"):])[0] == ident, "application completion evidence")
    perf = read_json(path / "performance.json")
    require(perf["scope"] == "real_fold2_fit_only" and perf["source_rows"] == sum(PARTITIONS.values())
            and perf["peak_rss_bytes"] == 722800640 and math.isclose(float(finish[1]), 717.191282698),
            "run performance identity")
    scheduler_start = datetime.strptime(fields["stime"], "%a %b %d %H:%M:%S %Y")
    delta = (datetime.fromisoformat(start[1].replace("Z", "+00:00")) -
             scheduler_start.replace(tzinfo=timezone(timedelta(hours=5, minutes=30)))).total_seconds()
    return {"state": "F", "scheduler_exit": 0, "stageout_status": 0, "run_count": 1, "application_exit": 0,
            "completion_marker": marker, "queue": "workq", "cpus": 1, "gpus": 0, "requested_gib": 8,
            "walltime_requested_hours": 8, "walltime_seconds": 717, "cpu_percent": 95,
            "wrapper_elapsed_seconds": float(finish[1]), "scheduler_memory_bytes": int(fields["resources_used.mem"][:-2])*1024,
            "application_minus_scheduler_start_seconds_if_ist": delta, "scheduler_clock_timezone_verified": False}


def verify_support(path, prov):
    frozen = read_json(REFERENCE)
    rows = table(path / "support.csv")
    route, support, labels = Counter(), Counter(), Counter()
    seen = set()
    for row in rows:
        part, label, cls, reason, status = (row[k] for k in (
            "partition", "raw_label", "binary_class", "exclusion_reason", "disposition"))
        key = part, label, reason
        n = int(row["rows"])
        require(key not in seen and row["fold_id"] == FOLD and n > 0 and part in PARTITIONS and
                reason in REASONS[part] and cls == ("BENIGN" if label == "BENIGN" else "ATTACK") and
                row["raw_attack_label"] == (label if cls == "ATTACK" else "") and
                status == ("eligible" if reason == "eligible" else "excluded"), "support disposition")
        seen.add(key)
        route[part, reason] += n
        support[part, status, cls] += n
        labels[part, status, label] += n
    require(route == Counter({(part, reason): count for part, reasons in REASONS.items()
                              for reason, count in reasons.items()}), "partition dispositions and reasons")
    require(sum(route.values()) == 20364525 and
            {part: sum(n for (p, _), n in route.items() if p == part) for part in PARTITIONS} == PARTITIONS,
            "source and assigned row totals")
    reconciliation = prov["support_reconciliation"]
    require(reconciliation["matched"] and reconciliation["reference_id"] == frozen["reference_id"]
            and reconciliation["observed_partitions"] == frozen["partitions"], "frozen reference identity")
    with (ROOT / frozen["source_report"]).open(encoding="utf-8-sig", newline="") as stream:
        prior = [row for row in csv.DictReader(stream) if row["fold_id"] == FOLD]
    for row in prior:
        part, name = row["partition"], row["label"]
        counts = support if row["support_type"] == "binary" else labels
        eligible, excluded = (counts[part, status, name] for status in ("eligible", "excluded"))
        require(int(row["before_rows"]) == eligible + excluded, f"Phase 5 Fold 2 assignment: {part}, {name}")
        if part in frozen["partitions"]:
            require(int(row["after_rows"]) == eligible, f"Phase 5 Fold 2 containment: {part}, {name}")
    for part, ref in frozen["partitions"].items():
        for kind, axis in (("eligible_binary_class_rows", support), ("eligible_raw_attack_label_rows", labels)):
            require({label: n for (p, state, label), n in axis.items() if p == part and state == "eligible"
                     and (axis is support or label != "BENIGN")} == ref[kind], "eligible class and attack-label support")
    return rows, {label: n for (part, status, label), n in labels.items()
                  if part == "inner_fit" and status == "eligible"}


def verify_quality(path, eligible):
    rows = table(path / "candidate_quality_exact.csv")
    for candidate in ACTIVE | DEFERRED:
        subset = [r for r in rows if r["candidate"] == candidate]
        by_key = {(r["scope"], r["raw_label"] or r["binary_class"]): r for r in subset}
        membership = {("all_fit", ""): list(eligible), ("binary_class", "BENIGN"): ["BENIGN"],
                      ("binary_class", "ATTACK"): [k for k in eligible if k != "BENIGN"]}
        membership.update({("raw_label", name): [name] for name in eligible})
        require(len(subset) == len(by_key) == len(membership) and set(by_key) == set(membership),
                "exact quality grid")
        for key, raw_labels in membership.items():
            row = by_key[key]
            n = int(row["rows"])
            fields = [k for k, v in row.items() if k.startswith(("disposition_", "flag_")) and v]
            require(n == sum(eligible[name] for name in raw_labels) and
                    all(0 <= int(row[k]) <= n and int(row[k]) ==
                        sum(int(by_key["raw_label", name][k]) for name in raw_labels) for k in fields)
                    and sum(int(row[k]) for k in fields if k.startswith("disposition_")) == n,
                    "quality class, labels and reasons conserve")
            screening = candidate.startswith("LOG-") or candidate in DEFERRED
            require(row["measurement_scope"] == ("input_support_screen" if screening else "exact_candidate_output")
                    and int(row["propagated_missing_n"]) == int(row["disposition_missing_input"]), "quality scope")
            if screening:
                require(not row["introduced_missing_n"], "screen is not exact output measurement")
            else:
                require(int(row["introduced_missing_n"]) == n - int(row["disposition_eligible"])
                        - int(row["propagated_missing_n"]), "exact output missingness")
            if candidate.startswith("LOG-"):
                require(sum(int(row[k]) for k in fields if k.startswith("flag_log_")) == n, "log input flags conserve")
    require(len(rows) == 8 * 8, "quality inventory")
    return rows


def verify_sampling(path, prov, eligible):
    scope_n = {"natural": 100000, "BENIGN": 12047, "ATTACK": 25000, "raw:BENIGN": 12047}
    scope_n.update({f"raw:{label}": 5000 for label in eligible if label != "BENIGN"})
    require(prov["seeds"] == [20261205, 20261206] and prov["sample_capacities"] ==
            {"natural": 100000, "benign": 12047, "attack": 25000, "raw_label_descriptive": 5000,
             "per_attack_label_heap": 12047}, "frozen seed and capacity declarations")
    attack = {label: n for label, n in eligible.items() if label != "BENIGN"}
    total = sum(attack.values())
    quotas = {label: 12047 * n // total for label, n in attack.items()}
    allocated = sorted(attack, key=lambda label: (-(12047 * attack[label] % total), label))
    for label in allocated[:12047 - sum(quotas.values())]:
        quotas[label] += 1
    require(prov["frozen_real_attack_quotas_verified"] == quotas, "largest-remainder quotas")
    for sample in prov["samples"]:
        hashes = sample["membership_sha256"]
        require(sample["balanced_mi_attack_quotas"] == quotas and sample["raw_label_descriptive_cap"] == 5000
                and set(hashes) == {"natural", "BENIGN", "ATTACK", "mi:BENIGN",
                                    *(f"raw:{k}" for k in attack), *(f"mi:{k}" for k in attack)}
                and hashes["BENIGN"] == hashes["mi:BENIGN"], "sampling membership fingerprints")
    mi = []
    counts = verify_statistics(path, prov, benign_count=12047, retained_vectors=185235, recomputed=mi)
    require(counts == {"distribution_rows": 384, "correlation_rows": 108, "mi_rows": 72, "sensitivity_rows": 1176},
            "exported statistics inventory")
    quality = table(path / "candidate_quality_exact.csv")
    updated = {(r["candidate"], r["scope"], r["raw_label"] or r["binary_class"]): r for r in quality}
    for row in table(path / "candidate_distribution_sampled.csv"):
        require(int(row["rows"]) == scope_n[row["scope"]], "distribution sample size by population")
        if row["role"] == "after" and row["scope"] in {"BENIGN", "raw:BENIGN"}:
            q = updated[row["candidate"], "binary_class", "BENIGN"]
            require(all(int(v) == int(q[key.removeprefix("sample_")]) for key, v in row.items()
                        if key.startswith("sample_disposition_")), "sample BENIGN census and exact counts")
    for row in table(path / "candidate_spearman.csv"):
        n = int(row["pairwise_valid_n"])
        require(n <= scope_n[row["scope"]] and (n >= 100 or row["status"] == "insufficient_pairwise_support"),
                "correlation scope/support/status")
    for row in mi:
        encoding = json.loads(row["encoding"])
        method = encoding["method"]
        levels = encoding["levels" if method == "observed_discrete_levels" else "bin_edges"]
        require(levels == sorted(set(levels)) and all(math.isfinite(v) for v in levels), "encoding ordering")
        k = int(row["effective_x_categories"])
        if method == "observed_discrete_levels":
            require(len(levels) == k <= 16, "discrete encoding categories")
        else:
            require(method == "type7_equal_frequency_bins" and encoding["maximum_bins"] == 16 and
                    encoding["effective_bins"] == k <= len(levels) - 1
                    and len(levels) + encoding["collapsed_edge_count"] == 17, "quantile encoding categories")
    return counts, mi, quotas


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("archive", "sidecar", "extracted-root", "output"):
        parser.add_argument(f"--{option}", required=True, type=Path)
    args = parser.parse_args()
    digest, path = verify_bundle(args.archive, args.sidecar, args.extracted_root)
    prov = read_json(path / "assessment_provenance.json")
    ident = verify_identity(path, prov)
    completion = verify_completion(path, args.extracted_root, ident)
    support, eligible = verify_support(path, prov)
    quality = verify_quality(path, eligible)
    statistics, mi, quotas = verify_sampling(path, prov, eligible)
    require(not args.output.resolve().is_relative_to(args.extracted_root.resolve()), "output overlaps private evidence")
    args.output.mkdir(parents=True, exist_ok=False)
    for name in ("candidate_quality_exact.csv", "candidate_distribution_sampled.csv", "candidate_spearman.csv",
                 "candidate_scale_diagnostics.json", "candidate_seed_sensitivity.csv", "support.csv", "performance.json"):
        (args.output / name).write_bytes((path / name).read_bytes())
    write_csv(args.output / "candidate_mi_recomputed.csv", mi)
    synthetic = read_json(ROOT / "reports/figures/data/20261219_phase64_hpc_synthetic_001/verification.json")
    real = read_json(path / "performance.json")
    write_csv(args.output / "runtime_memory.csv", [
        {"workload": "HPC generated synthetic verification", "source_rows": 260000, "wrapper_seconds": 37,
         "app_peak_rss_bytes": synthetic["memory_bytes"]["application_peak_rss"],
         "scheduler_memory_bytes": synthetic["memory_bytes"]["scheduler_mem"]},
        {"workload": "HPC real Fold 2 fit-only assessment", "source_rows": real["source_rows"],
         "wrapper_seconds": completion["wrapper_elapsed_seconds"], "app_peak_rss_bytes": real["peak_rss_bytes"],
         "scheduler_memory_bytes": completion["scheduler_memory_bytes"]},
    ])
    result = {
        "run_id": RUN, "nested_assessment_provenance_run_id": prov["run_id"], "archive_sha256": digest,
        "archive_regular_files": 13, "assessment_files": 10, "release_identity": ident,
        "versions": prov["versions"], "authorization_schema": prov["authorization"]["schema"],
        "provenance_sha256": sha((path / "assessment_provenance.json").read_bytes()),
        "verified_assessment_output_sha256": prov["output_sha256"],
        "split_intervals_sha256": prov["split_intervals_sha256"],
        "containment_policy_sha256": prov["containment_policy_sha256"], "source_rows": 20364525,
        "partition_assigned_counts": PARTITIONS, "eligible_fit_raw_counts": eligible,
        "balanced_mi_attack_quotas": quotas, "seeds": prov["seeds"], "sample_capacities": prov["sample_capacities"],
        "verification_counts": {"support_rows": len(support), "quality_rows": len(quality), **statistics},
        "completion": completion,
        "synthetic_comparison_input_sha256": sha((ROOT / "reports/figures/data/20261219_phase64_hpc_synthetic_001/verification.json").read_bytes()),
        "analysis_output_sha256": {p.name: sha(p.read_bytes()) for p in sorted(args.output.iterdir())},
    }
    (args.output / "verification.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["verification_counts"]))


if __name__ == "__main__":
    main()
