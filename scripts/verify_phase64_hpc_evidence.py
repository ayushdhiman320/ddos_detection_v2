#!/usr/bin/env python3
"""Verify the private synthetic evidence and export only publication-safe summaries."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import tarfile

ROOT = Path(__file__).resolve().parents[1]
SEEDS = {20261205, 20261206}
RUN = "reports/dataset/phase6/phase64_target_preflight_001"
FILES = {
    "performance.json", "candidate_mi.csv", "candidate_seed_sensitivity.csv", "candidate_spearman.csv",
    "assessment_provenance.json", "candidate_distribution_sampled.csv", "ASSESSMENT_INTERPRETATION.md",
    "candidate_scale_diagnostics.json", "candidate_quality_exact.csv", "support.csv",
}
ACTIVE = {"LOG-DURATION", "LOG-BWD-BYTES", "SHARE-PACKETS", "SHARE-BYTES", "ASYM-PACKET-SIZE", "CV-IAT-FLOW"}
DEFERRED = {"CV-IAT-FWD", "CV-IAT-BWD"}
EXPECTED_ASSESSMENT_ROWS = {
    "inner_fit": (156000, 130000), "inner_validation": (26000, 26000),
    "outer_validation": (26000, 0), "embargo": (26000, 0), "excluded": (26000, 0),
}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def table(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def verify_archive(archive, extracted, expected_sha, scheduler):
    require(sha(archive.read_bytes()) == expected_sha, "downloaded archive SHA256")
    expected = {f"{RUN}/assessment/{name}" for name in FILES} | {
        f"{RUN}/application.log", f"{RUN}/exit_status", scheduler}
    with tarfile.open(archive, "r:gz") as tar:
        entries = tar.getmembers()
        require(len({m.name for m in entries}) == len(entries), "duplicate archive entries")
        require({m.name for m in entries if m.isfile()} == expected, "unexpected evidence members")
        require({m.name for m in entries if m.isdir()} == {RUN, f"{RUN}/assessment"}, "unexpected directories")
        require(len(entries) == len(expected) + 2, "unexpected non-regular entries")
        for item in entries:
            if item.isfile():
                require(tar.extractfile(item).read() == (extracted / item.name).read_bytes(),
                        "extracted evidence byte mismatch")
    assessment = extracted / RUN / "assessment"
    require({p.name for p in assessment.iterdir()} == FILES, "assessment inventory")
    return assessment


def verify_support_quality(path, prov):
    support = table(path / "support.csv")
    count = Counter()
    labels = Counter()
    kinds = Counter()
    keys = set()
    for row in support:
        key = tuple(row[k] for k in ("partition", "raw_label", "disposition", "exclusion_reason"))
        require(key not in keys and row["disposition"] in {"eligible", "excluded"}, "support schema")
        keys.add(key)
        part, raw = row["partition"], row["raw_label"]
        n = int(row["rows"])
        require(n > 0 and row["binary_class"] == ("BENIGN" if raw == "BENIGN" else "ATTACK"), "class support")
        count[part, "assigned"] += n
        if row["disposition"] == "eligible":
            count[part, "eligible"] += n
            labels[part, raw] += n
            kinds[part, row["binary_class"]] += n
    observed = prov["support_reconciliation"]["observed_partitions"]
    require(set(observed) == set(EXPECTED_ASSESSMENT_ROWS), "partition inventory")
    for part, (assigned, eligible) in EXPECTED_ASSESSMENT_ROWS.items():
        ref = observed[part]
        require((count[part, "assigned"], count[part, "eligible"]) == (assigned, eligible), "fixture support")
        require((ref["assigned_rows"], ref["eligible_rows"], ref["excluded_rows"]) ==
                (assigned, eligible, assigned - eligible), "partition evidence reconciliation")
        require(ref["eligible_binary_class_rows"] ==
                {kind: n for (p, kind), n in kinds.items() if p == part}, "eligible binary support")
        require(ref["eligible_raw_attack_label_rows"] ==
                {raw: n for (p, raw), n in labels.items() if p == part and raw != "BENIGN"}, "raw label support")
    require(labels["inner_fit", "BENIGN"] == 6500 and kinds["inner_fit", "ATTACK"] == 123500, "fit classes")
    quality = table(path / "candidate_quality_exact.csv")
    for row in quality:
        case = row["candidate"]
        scope = row["scope"]
        n = {"all_fit": 130000, "binary_class": kinds["inner_fit", row["binary_class"]],
             "raw_label": labels["inner_fit", row["raw_label"]]}[scope]
        require(int(row["rows"]) == n and
                sum(int(v) for k, v in row.items() if k.startswith("disposition_")) == n, "reason conservation")
        if case.startswith("LOG-"):
            require(sum(int(row[f"flag_log_{key}"]) for key in (
                "finite_positive", "zero", "cleaned_missing", "invalid_negative")) == n, "log input conservation")
        if row["measurement_scope"] == "exact_candidate_output":
            require(n == int(row["propagated_missing_n"]) + int(row["introduced_missing_n"])
                    + int(row["disposition_eligible"]), "missingness conservation")
        require(case in ACTIVE | DEFERRED, "quality candidate")
    require(len(quality) == 8 * 8, "quality scope inventory")
    return len(support), len(quality)


def recompute_contingency_mi(counts):
    """Compute plug-in MI and its approximate first-order correction in nats."""
    require(counts and all(len(line) == 2 and all(type(cell) is int and cell >= 0 for cell in line)
                           and sum(line) for line in counts), "nonnegative occupied MI cells")
    totals = [sum(column) for column in zip(*counts)]
    require(all(totals), "two occupied MI classes")
    n = sum(totals)
    raw = sum(cell / n * math.log(cell * n / (sum(line) * total))
              for line in counts for cell, total in zip(line, totals) if cell)
    adjustment = (len(counts) - 1) / (2 * n)
    return raw, adjustment, max(0, raw - adjustment)


def verify_statistics(path, prov, *, benign_count=6500, retained_vectors=179688, recomputed=None):
    samples = prov["samples"]
    require({s["seed"] for s in samples} == SEEDS and len(samples) == 2, "seed inventory")
    for s in samples:
        require(s["natural"] == 100000 and s["attack_selected"] == 25000 and s["benign"] == benign_count, "sample caps")
        require(s["per_attack_label_retained"] == dict.fromkeys(("LDAP", "MSSQL", "NetBIOS", "Portmap"), 12047)
                and sum(s["balanced_mi_attack_quotas"].values()) == benign_count, "label capacities")
        require(s["retained_vectors"] == retained_vectors and len(s["membership_sha256"]) == 12 and
                all(re.fullmatch(r"[0-9a-f]{64}", digest) for digest in s["membership_sha256"].values()), "membership provenance")
    scales = json.loads((path / "candidate_scale_diagnostics.json").read_bytes())
    require({(s["candidate"], s["seed"]) for s in scales["scales"]} ==
            {(k, seed) for k in ("LOG-DURATION", "LOG-BWD-BYTES") for seed in SEEDS}, "scale identities")
    for s in scales["scales"]:
        sample = next(x for x in samples if x["seed"] == s["seed"])
        require(100 <= s["positive_n"] <= 100000 and s["sample_n"] == 100000 and
                math.isfinite(s["value"]) and s["value"] > 0 and s["status"] == "ready" and
                s["sample_membership_sha256"] == sample["membership_sha256"]["natural"] and
                s["role"] == ("reference" if s["seed"] == 20261205 else "sensitivity_only") and
                s["fingerprints"] == prov["identities"], "scale eligibility and provenance")
    for candidate, row in scales["exact_log_range_checks"].items():
        scale = next(s["value"] for s in scales["scales"] if s["candidate"] == candidate and s["role"] == "reference")
        require(all(math.isclose(math.log1p(x / scale), y) for x, y in zip(
            row["exact_eligible_fit_valid_input_extrema"], row["monotonic_output_endpoints"])), "log endpoint check")

    distributions = table(path / "candidate_distribution_sampled.csv")
    correlations = table(path / "candidate_spearman.csv")
    mi = table(path / "candidate_mi.csv")
    sensitivity = table(path / "candidate_seed_sensitivity.csv")
    for row in distributions:
        n, finite, missing = (int(row[k]) for k in ("rows", "finite_n", "missing_n"))
        require(n == finite + missing and 0 <= int(row["zero_n"] or 0) <= finite, "distribution support")
        if finite:
            fields = ("minimum", "p01", "p25", "median", "p75", "p99", "maximum")
            q = [float(row[k]) for k in fields]
            require(all(math.isfinite(x) for x in q) and q == sorted(q), "distribution bounds")
            if row["role"] == "after":
                name = row["candidate"]
                require(q[0] >= (-1 if name == "ASYM-PACKET-SIZE" else 0), "formula lower domain")
                if name.startswith("SHARE") or name == "ASYM-PACKET-SIZE":
                    require(q[-1] <= 1, "formula upper domain")
        if row["role"] == "after":
            require(sum(int(v) for k, v in row.items() if k.startswith("sample_disposition_")) == n
                    and int(row["sample_disposition_eligible"]) == finite, "sampled dispositions")
    for row in correlations:
        n = int(row["pairwise_valid_n"])
        require(0 <= n <= 100000, "correlation finite support")
        if row["status"] == "measured":
            require(n >= 100 and abs(float(row["spearman_rho"])) <= 1 + 1e-12, "measured correlation")
        else:
            require(not row["spearman_rho"], "undefined correlation was replaced")
    pairs = {}
    for row in mi:
        key = tuple(row[k] for k in ("candidate", "comparator", "seed"))
        n, b, a = (int(row[k]) for k in ("retained_support", "retained_benign", "retained_attack"))
        require(n == a + b and 0 < a <= benign_count and 0 < b <= benign_count
                and row["population"] == "matched_pair_complete_case" and row["status"] == "measured"
                and [int(row[k]) for k in ("original_support", "original_benign", "original_attack")]
                == [2 * benign_count, benign_count, benign_count],
                "matched MI support")
        p = a / n
        require(math.isclose(float(row["attack_prevalence"]), p) and
                math.isclose(float(row["target_entropy_nats"]), -p * math.log(p) - (1-p) * math.log1p(-p)), "MI entropy")
        counts = json.loads(row["contingency_table"])
        raw, adjust, corrected = recompute_contingency_mi(counts)
        require([sum(x[0] for x in counts), sum(x[1] for x in counts)] == [b, a] and
                int(row["sample_n"]) == n and int(row["effective_x_categories"]) == len(counts)
                and int(row["effective_y_categories"]) == 2 and json.loads(row["encoding"])["method"], "MI contingency and bins")
        require(math.isclose(raw, float(row["raw_mi_nats"]), abs_tol=1e-12) and
                math.isclose(adjust, float(row["first_order_adjustment_nats"]), abs_tol=1e-12) and
                math.isclose(corrected, float(row["adjusted_mi_nats"]), abs_tol=1e-12), "MI calculation")
        pairs.setdefault(key, []).append((row["feature"], n, b, a))
        if recomputed is not None:
            recomputed.append({**row, "recomputed_raw_mi_nats": raw, "recomputed_adjustment_nats": adjust,
                               "recomputed_adjusted_mi_nats": corrected})
    for (candidate, comparator, _), pair in pairs.items():
        require(len(pair) == 2 and {r[0] for r in pair} == {candidate, comparator}
                and pair[0][1:] == pair[1][1:], "pairwise MI population consistency")

    schema = {
        "distribution": (distributions, ("candidate", "scope", "feature", "role")),
        "spearman": (correlations, ("candidate", "scope", "feature_left", "feature_right")),
        "mi": (mi, ("candidate", "comparator", "population", "feature")),
    }
    for kind, (rows, keys) in schema.items():
        require({r["candidate"] for r in rows} == ACTIVE and {int(r["seed"]) for r in rows} == SEEDS,
                f"{kind} scope")
        lookup = {tuple(row[k] for k in (*keys, "seed")): row for row in rows}
        require(len(lookup) == len(rows), f"{kind} duplicate row")
        for row in (r for r in sensitivity if r["analysis"] == kind):
            key = tuple(row[k] for k in keys)
            a, b = (lookup[key+(row[f"seed_{letter}"],)][row["metric"]] for letter in ("a", "b"))
            require((a, b) == (row["value_a"], row["value_b"]), "seed sensitivity input")
            require((not row["difference_b_minus_a"]) if not a or not b else
                    math.isclose(float(row["difference_b_minus_a"]), float(b)-float(a), abs_tol=1e-12),
                    "seed sensitivity delta")
    require(len(sensitivity) == (len(distributions)*5 + len(correlations)*2 + len(mi)*3)//2, "seed evidence inventory")
    return {"distribution_rows": len(distributions), "correlation_rows": len(correlations),
            "mi_rows": len(mi), "sensitivity_rows": len(sensitivity)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--archive", type=Path, required=True)
    ap.add_argument("--sha256", required=True)
    ap.add_argument("--extracted-root", type=Path, required=True)
    ap.add_argument("--scheduler-member", required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    require(re.fullmatch(r"transfer/[A-Za-z0-9_.-]+\.txt", args.scheduler_member), "scheduler member name")
    path = verify_archive(args.archive, args.extracted_root, args.sha256, args.scheduler_member)
    prov = json.loads((path / "assessment_provenance.json").read_bytes())
    receipt = json.loads((ROOT/"reports/dataset/phase6/PHASE6_4_RELEASE_RECEIPT_v1.json").read_bytes())
    log = (path.parent/"application.log").read_text(encoding="utf-8")
    scheduler = (args.extracted_root/args.scheduler_member).read_text(encoding="utf-8")
    fields = dict(re.findall(r"^\s*([\w.]+) = ([^\r\n]+)", scheduler, flags=re.M))
    logged_id, _ = json.JSONDecoder().raw_decode(log[log.index("{"):])
    require(all(receipt[k] == v for k, v in logged_id.items()), "receipt vs logged preflight release")
    require(len(logged_id) == 9, "incomplete logged release identity")
    for alias, critical in {"config": "feature_config", "manifest": "fold2_manifest",
                            "support_reference": "fold2_support_reference", "candidate_registry": "candidate_registry"}.items():
        require(prov["identities"][alias]["file_sha256"] == receipt[f"{critical}_sha256"], "exact input identity")
        require(prov["identities"][alias]["lf_normalized_sha256"] == receipt[f"{critical}_sha256"], "normalized input identity")
    require(set(prov["output_sha256"]) == FILES - {"assessment_provenance.json"}, "output hash inventory")
    for filename, digest in prov["output_sha256"].items():
        require(sha((path/filename).read_bytes()) == digest, "assessment hash mismatch")
    require(prov["schema"] == "phase64-assessment-v2" and prov["status"] == "complete" and
            prov["scope"] == "synthetic_only" and prov["chunk_size"] == 20000 and
            prov["real_execution_enabled"] is False and prov["contains_row_identifiers"] is False and
            prov["source_stable"] and prov["support_reconciliation"]["matched"] and
            prov["versions"] == {"python": "3.11.11", "pandas": "1.5.3", "numpy": "1.26.4"}, "assessment scope or versions")
    require(prov["frozen_real_attack_quotas_verified"] == {"LDAP": 3570, "MSSQL": 1309, "NetBIOS": 6819, "Portmap": 349},
            "recorded real-reference allocation")
    support, quality = verify_support_quality(path, prov)
    statistics = verify_statistics(path, prov)
    expected_scheduler = {"job_state": "F", "queue": "workq", "Exit_status": "0", "Stageout_status": "1",
                          "Resource_List.mem": "8gb", "Resource_List.ncpus": "1", "Resource_List.walltime": "08:00:00",
                          "resources_used.walltime": "00:00:37", "resources_used.cput": "00:00:34",
                          "resources_used.cpupercent": "72", "resources_used.mem": "644896kb",
                          "resources_used.vmem": "921632kb"}
    require(all(fields[k] == value for k, value in expected_scheduler.items()), "scheduler fields")
    require(fields.get("Resource_List.ngpus", "0") == "0" and "ngpus" not in fields["Resource_List.select"], "GPU request")
    require((path.parent/"exit_status").read_text().strip() == "0" and
            "PHASE64_SYNTHETIC_VERIFICATION_COMPLETE" in log and "real-data gate CLOSED" in log and
            "Ran 22 tests" in log and "OK (skipped=1)" in log and "skipped 'optional plotting dependency'" in log
            and "Target versions: ('3.11.11', '1.5.3', '1.26.4')" in log, "application verification")
    perf = json.loads((path/"performance.json").read_bytes())
    synth = re.search(r"Synthetic rows=(\d+) fixture_seconds=([\d.]+) elapsed_seconds=([\d.]+) "
                      r"collector_seconds=([\d.]+) peak_rss_bytes=(\d+)", log)
    start = re.search(r"STARTED_UTC=(\S+)", log).group(1)
    end, elapsed, exit_status = re.search(r"FINISHED_UTC=(\S+) ELAPSED_SECONDS=(\d+) EXIT=(\d+)", log).groups()
    require(int(elapsed) == 37 and exit_status == "0" and [int(synth[1]), int(synth[5])] ==
            [perf["source_rows"], perf["peak_rss_bytes"]] == [260000, 743153664] and
            [float(synth[i]) for i in (2,3,4)] == [8.984,31.636,22.345] and
            round(perf["elapsed_before_provenance_seconds"],3) == float(synth[4]), "performance reconciliation")
    local = json.loads((ROOT/"reports/dataset/phase6/phase64_preflight_synthetic_v1.json").read_bytes())
    local_elapsed = float(re.search(r"\belapsed_seconds=([\d.]+)", local["cli_summary"])[1])
    local_job_start = datetime.strptime(fields["stime"], "%a %b %d %H:%M:%S %Y")
    difference = (datetime.fromisoformat(start.replace("Z", "+00:00")) -
                  local_job_start.replace(tzinfo=timezone(timedelta(hours=5, minutes=30)))).total_seconds()
    result = {
        "scope": "synthetic_verification_only", "source_release": logged_id,
        "downloaded_evidence_sha256": args.sha256, "archive_regular_files": 13, "assessment_files": 10,
        "verified_output_sha256": prov["output_sha256"], "versions": prov["versions"],
        "tests": {"discovered": 22, "passed": 21, "skipped": 1, "failed": 0},
        "verification_counts": {"support_rows": support, "quality_rows": quality, **statistics},
        "support": EXPECTED_ASSESSMENT_ROWS, "eligible_fit_binary": {"BENIGN": 6500, "ATTACK": 123500},
        "runtime_seconds": {"scheduler": int(elapsed), "wrapper": int(elapsed), "fixture": float(synth[2]),
                            "synthetic_total": float(synth[3]), "collector": perf["elapsed_before_provenance_seconds"],
                            "stream_and_setup": perf["stream_and_setup_seconds"],
                            "finalization": perf["sample_finalization_seconds"], "local_synthetic_total": local_elapsed,
                            "scheduler_cpu": 34, "scheduler_cpu_percent": 72},
        "memory_bytes": {"allocation": 8*1024**3, "scheduler_mem": 644896*1024,
                         "scheduler_vmem": 921632*1024, "application_peak_rss": perf["peak_rss_bytes"],
                         "current_rss_after_finalization": perf["current_linux_rss_after_finalization_bytes"],
                         "local_peak_windows_working_set": local["performance"]["peak_working_set_bytes"]},
        "seeds": [{k: v for k, v in s.items() if k != "membership_sha256"} for s in prov["samples"]],
        "scheduler": {"queue": "workq", "ncpus": 1, "gpus": 0, "requested_walltime": "08:00:00",
                      "state": "F", "exit_status": 0, "stageout_status": 1, "cpu_percent": 72},
        "application": {"start_utc": start, "finish_utc": end, "exit_status": 0, "real_gate": "closed"},
        "clock": {"scheduler_start": local_job_start.isoformat(),
                  "scheduler_finish": datetime.strptime(fields["obittime"], "%a %b %d %H:%M:%S %Y").isoformat(),
                  "scheduler_timezone_confirmed": False, "application_minus_scheduler_start_seconds_if_ist": difference},
        "verifier_sha256": sha(Path(__file__).read_bytes()),
    }
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output/"verification.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["verification_counts"]))


if __name__ == "__main__":
    main()
