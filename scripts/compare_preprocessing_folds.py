#!/usr/bin/env python3
"""Create evidence-only Fold 2 vs Fold 3 Protocol A preprocessing comparison."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "reports/figures/FIGURE_INDEX.csv"
COLORS = ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9"]


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fold2-dir", type=Path, default=ROOT / "reports/dataset/phase5/fold2_results_20261205_001")
    parser.add_argument("--fold3-dir", type=Path, default=ROOT / "reports/dataset/phase5/fold3_results_20261205_001")
    parser.add_argument("--run-id", default="20261205_fold2_fold3_comparison_001")
    args = parser.parse_args()
    f2, f3 = args.fold2_dir.resolve(strict=True), args.fold3_dir.resolve(strict=True)
    f2_figures = ROOT / "reports/figures/data/20261205_fold2_results_001"
    f3_figures = ROOT / "reports/figures/data/20261205_fold3_results_001"
    out = ROOT / "reports/figures/data" / args.run_id
    fig_dir = ROOT / "reports/figures/phase5_preprocessing" / args.run_id
    out.mkdir(parents=True, exist_ok=False)
    fig_dir.mkdir(parents=True, exist_ok=False)
    fields = ["figure_id", "figure_title", "development_phase", "evaluation_protocol", "experiment_or_run_id",
              "dataset_partition", "source_report_or_metrics_file", "plotting_script", "figure_file_paths",
              "suggested_research_paper_caption", "relevant_findings", "limitations", "status"]
    with INDEX.open(encoding="utf-8-sig", newline="") as stream:
        index_rows = list(csv.DictReader(stream))
    slugs = ["population", "cleaning_rates", "preprocessing_parameters", "preview_diagnostics", "computational_measurements"]
    ids = {f"{args.run_id}_{slug}" for slug in slugs}
    if ids & {r["figure_id"] for r in index_rows}:
        raise FileExistsError("comparison run ID already indexed")
    added = []

    def save(fig, slug, title, csv_name, caption, findings, limitations):
        paths = []
        stem = f"phase05_preprocessing_{args.run_id}_{slug}"
        for ext in ("png", "pdf", "svg"):
            path = fig_dir / f"{stem}.{ext}"
            fig.savefig(path, dpi=300 if ext == "png" else None, bbox_inches="tight", facecolor="white")
            paths.append(path.relative_to(ROOT).as_posix())
        plt.close(fig)
        added.append({"figure_id": f"{args.run_id}_{slug}", "figure_title": title,
            "development_phase": "phase5_preprocessing", "evaluation_protocol": "Protocol A binary; independent Fold 2 and Fold 3 fit artifacts",
            "experiment_or_run_id": args.run_id, "dataset_partition": "Frozen Fold 2 and Fold 3 fit/validation aggregates",
            "source_report_or_metrics_file": f"reports/dataset/phase5/FOLD2_PREPROCESSING_RESULTS_20261205.md;reports/dataset/phase5/FOLD3_PREPROCESSING_RESULTS_20261205.md;reports/figures/data/{args.run_id}/provenance.json",
            "plotting_script": "scripts/compare_preprocessing_folds.py", "figure_file_paths": ";".join(paths),
            "suggested_research_paper_caption": caption, "relevant_findings": findings, "limitations": limitations, "status": "pilot"})

    # Populations and class balance.
    pop = []
    for fold, folder in ((2, f2_figures), (3, f3_figures)):
        for row in read_csv(folder / "partition_row_support.csv"):
            pop.append({"fold": fold, **row})
    write_csv(out / "population_comparison.csv", pop,
        ["fold", "partition", "assigned_rows", "eligible_rows", "excluded_rows", "excluded_percent"])
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    x = np.arange(2); width = .34
    for i, partition in enumerate(("inner_fit", "inner_validation")):
        for j, metric in enumerate(("assigned_rows", "eligible_rows")):
            vals = [int(next(r[metric] for r in pop if r["fold"] == fold and r["partition"] == partition)) for fold in (2, 3)]
            axes[i].bar(x + (j - .5) * width, vals, width, color=(COLORS[0], COLORS[2])[j], label=metric.replace("_rows", "").title())
        excluded = [int(next(r["excluded_rows"] for r in pop if r["fold"] == fold and r["partition"] == partition)) for fold in (2, 3)]
        ax2 = axes[i].twinx(); ax2.plot(x, excluded, color=COLORS[3], marker="o", label="Excluded (right axis)")
        axes[i].set_xticks(x, ["Fold 2", "Fold 3"]); axes[i].set_title(partition.replace("_", " ").title()); axes[i].set_ylabel("Rows (log scale)"); axes[i].set_yscale("log")
        axes[i].grid(axis="y", which="both", alpha=.2)
    axes[0].legend(frameon=False, loc="upper left")
    save(fig, "population", "Fold 2 and Fold 3 Population Comparison", "population_comparison.csv",
         "Assigned, eligible and excluded support in the independently frozen Fold 2 and Fold 3 fit and validation partitions.",
         "Fold 3 has more eligible fit support; both folds reconcile their assignments against the completed-flow support reference.",
         "Folds are rolling-origin partitions and may share events; this is a support comparison, not an independence claim.")

    # Cleaning counters, including overlap-safe normalized rates.
    c2, c3 = read_csv(f2_figures / "feature_cleaning_counts.csv"), read_csv(f3 / "feature_cleaning_counts.csv")
    clean = []
    fit_n = {2: 6473810, 3: 14555464}
    for fold, rows in ((2, c2), (3, c3)):
        for row in rows:
            clean.append({"fold": fold, **row, "eligible_fit_rows": fit_n[fold],
                          "events_per_million_fit_rows": 1e6 * int(row["count"]) / fit_n[fold]})
    write_csv(out / "cleaning_comparison.csv", clean,
        ["fold", "category", "feature", "count", "eligible_fit_rows", "events_per_million_fit_rows"])
    cats = sorted({r["category"] for r in clean})
    fig, ax = plt.subplots(figsize=(9, 5))
    x = np.arange(len(cats)); width = .34
    for i, fold in enumerate((2, 3)):
        vals = [sum(float(r["events_per_million_fit_rows"]) for r in clean if r["fold"] == fold and r["category"] == cat) for cat in cats]
        ax.bar(x + (i - .5) * width, vals, width, color=(COLORS[0], COLORS[2])[i], label=f"Fold {fold}")
    ax.set_xticks(x, cats, rotation=15); ax.set_ylabel("Counter events per million eligible fit rows")
    ax.set_title("Cleaning counter rates by fold"); ax.legend(frameon=False); ax.grid(axis="y", alpha=.25)
    save(fig, "cleaning_rates", "Fold 2 and Fold 3 Cleaning Rates", "cleaning_comparison.csv",
         "Missing, nonfinite and invalid-negative counters normalized by eligible fit rows for each fold.",
         "Rates enable scale-aware comparison of logged counters across differently sized fit populations.",
         "Counter categories overlap: nonfinite-to-missing is included in missing; totals are events, not unique affected rows.")

    # Feature-wise fitted medians and scales are expected to differ across independent fit partitions.
    p2 = {r["feature"]: r for r in read_csv(f2 / "fit_parameters.csv")}
    p3 = {r["feature"]: r for r in read_csv(f3 / "fit_parameters.csv")}
    if set(p2) != set(p3) or len(p2) != 66:
        raise ValueError("fold feature parameter schemas differ")
    params = []
    for feature in p2:
        a, b = p2[feature], p3[feature]
        med2, med3 = float(a["median_imputation_value"]), float(b["median_imputation_value"])
        sc2, sc3 = float(a["scaler_scale"]), float(b["scaler_scale"])
        params.append({"feature": feature, "fold2_median": med2, "fold3_median": med3,
            "fold2_median_exact": a["median_exact"], "fold3_median_exact": b["median_exact"],
            "fold2_median_sample_values": int(a["sample_values_used"]), "fold3_median_sample_values": int(b["sample_values_used"]),
            "fold2_center": float(a["scaler_center"]), "fold3_center": float(b["scaler_center"]),
            "fold2_scale": sc2, "fold3_scale": sc3, "fold2_variance": float(a["variance"]), "fold3_variance": float(b["variance"]),
            "scale_ratio_fold3_over_fold2": sc3 / sc2, "absolute_log2_scale_ratio": abs(np.log2(sc3 / sc2)),
            "median_difference_fold3_minus_fold2": med3 - med2})
    write_csv(out / "feature_parameter_comparison.csv", params,
        ["feature", "fold2_median", "fold3_median", "fold2_median_exact", "fold3_median_exact", "fold2_median_sample_values", "fold3_median_sample_values", "fold2_center", "fold3_center", "fold2_scale", "fold3_scale", "fold2_variance", "fold3_variance", "scale_ratio_fold3_over_fold2", "absolute_log2_scale_ratio", "median_difference_fold3_minus_fold2"])
    largest = sorted(params, key=lambda r: r["absolute_log2_scale_ratio"], reverse=True)[:15]
    fig, ax = plt.subplots(figsize=(9, 7)); y = np.arange(len(largest))
    ax.barh(y, [r["scale_ratio_fold3_over_fold2"] for r in largest], color=COLORS[4])
    ax.axvline(1, color="#333333", linewidth=1); ax.set_xscale("log", base=2)
    ax.set_yticks(y, [r["feature"] for r in largest], fontsize=8); ax.invert_yaxis()
    ax.set_xlabel("Fold 3 / Fold 2 fitted scale (log₂ axis)"); ax.set_title("Largest fold-specific scale ratios")
    ax.grid(axis="x", which="both", alpha=.25)
    save(fig, "preprocessing_parameters", "Feature-specific Preprocessing Parameter Comparison", "feature_parameter_comparison.csv",
         "Comparison of independently fitted medians, centers and standard scales for the common ordered 66-feature schema.",
         "Feature-specific parameters differ between folds as expected from independent fit-only estimation; full values are provided in the CSV.",
         "The 15 displayed features are selected by largest absolute log₂ scale ratio for legibility. Differences are not defects and do not use validation to fit parameters.")

    # Preview composition/extremes: deterministic prefixes only.
    preview_rows = []
    for fold, folder in ((2, f2_figures), (3, f3_figures)):
        for row in read_csv(folder / "validation_preview_label_support.csv"):
            preview_rows.append({"fold": fold, "raw_label": row["raw_label"], "binary_class": row["binary_class"], "rows": int(row["rows"])})
    extrema = []
    for fold, folder in ((2, f2_figures), (3, f3_figures)):
        erows = read_csv(folder / "validation_preview_extremes.csv")
        extrema.append({"fold": fold, "preview_rows": int(erows[0]["preview_rows"]),
            "abs_gt_3_count": sum(int(r["abs_gt_3_count"]) for r in erows),
            "abs_gt_5_count": sum(int(r["abs_gt_5_count"]) for r in erows),
            "abs_gt_10_count": sum(int(r["abs_gt_10_count"]) for r in erows),
            "maximum_abs_standardized": max(float(r["max_abs_standardized"]) for r in erows)})
    write_csv(out / "preview_label_composition.csv", preview_rows, ["fold", "raw_label", "binary_class", "rows"])
    write_csv(out / "preview_extreme_summary.csv", extrema,
        ["fold", "preview_rows", "abs_gt_3_count", "abs_gt_5_count", "abs_gt_10_count", "maximum_abs_standardized"])
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    for i, fold in enumerate((2, 3)):
        rr = [r for r in preview_rows if r["fold"] == fold]
        axes[0].bar([f"F{fold}\n{r['raw_label']}" for r in rr], [r["rows"] for r in rr], color=COLORS[i])
    axes[0].set_yscale("log"); axes[0].set_ylabel("Preview rows (log scale)"); axes[0].set_title("Raw-label composition (prefixes)"); axes[0].tick_params(axis="x", rotation=50)
    ex_x = np.arange(2); width = .24
    for i, key in enumerate(("abs_gt_3_count", "abs_gt_5_count", "abs_gt_10_count")):
        axes[1].bar(ex_x + (i - 1) * width, [next(r[key] for r in extrema if r["fold"] == f) for f in (2, 3)], width, label=f"|z| > {key.split('_')[2]}", color=COLORS[i])
    axes[1].set_xticks(ex_x, ["Fold 2", "Fold 3"]); axes[1].set_ylabel("Standardized values across 330,000 values"); axes[1].set_title("Extreme standardized values"); axes[1].legend(frameon=False); axes[1].grid(axis="y", alpha=.25)
    save(fig, "preview_diagnostics", "Fold 2 and Fold 3 Bounded Preview Diagnostics", "preview_label_composition.csv",
         "Raw-label composition and extreme-value counts for each fold's first 5,000 eligible validation rows.",
         "Preview composition and standardized extremes vary by fold; these bounded source-order prefixes are descriptive diagnostics only.",
         "Neither preview is a representative random sample of its full validation partition. See preview_extreme_summary.csv for exact maximum values.")

    # Comparable computational measures; scopes explicitly retained.
    e2=json.loads((f2/"execution_summary.json").read_text()); e3=json.loads((f3/"execution_summary.json").read_text())
    computational=[]
    for fold, ex in ((2,e2),(3,e3)):
        computational.extend([
            {"fold":fold,"measure":"PBS elapsed seconds","value":ex["job_runtime_seconds"],"scope":"whole PBS job"},
            {"fold":fold,"measure":"Fit runtime seconds","value":ex["fit_runtime_seconds"],"scope":"fit subprocess"},
            {"fold":fold,"measure":"Preview runtime seconds","value":ex["preview_runtime_seconds"],"scope":"preview subprocess"},
            {"fold":fold,"measure":"Fit source rows scanned","value":ex["fit_rows_scanned"],"scope":"one full allowlisted pass"},
            {"fold":fold,"measure":"Fit source rows per second","value":ex["fit_rows_scanned"]/ex["fit_runtime_seconds"],"scope":"rows scanned / fit subprocess runtime"},
            {"fold":fold,"measure":"Fit-process peak RSS KiB","value":ex["peak_rss_kb_fit_process"],"scope":"fit subprocess only"},
            {"fold":fold,"measure":"PBS-reported memory KiB","value":ex.get("pbs_memory_kib", "not measured"),"scope":"PBS scheduler memory metric"},
            {"fold":fold,"measure":"Artifact bundle bytes","value":ex["extracted_artifact_output_bytes"] if "extracted_artifact_output_bytes" in ex else ex["artifact_bundle_bytes"],"scope":"extracted artifact files"},
            {"fold":fold,"measure":"Report and preview bundle bytes","value":ex["extracted_report_and_preview_output_bytes"] if "extracted_report_and_preview_output_bytes" in ex else ex["fit_report_bundle_bytes"]+ex["preview_bundle_bytes"],"scope":"extracted report and preview files"},
            {"fold":fold,"measure":"Downloaded archive bytes","value":ex["downloaded_archive_bytes"] if "downloaded_archive_bytes" in ex else ex["archive_bytes"],"scope":"compressed transferred archive"},
        ])
    write_csv(out / "computational_comparison.csv", computational, ["fold", "measure", "value", "scope"])
    shown=[r for r in computational if r["measure"] in ("PBS elapsed seconds","Fit runtime seconds","Preview runtime seconds","Fit source rows per second")]
    fig, (ax, rate_ax)=plt.subplots(1,2,figsize=(12,5))
    metrics=["PBS elapsed seconds","Fit runtime seconds","Preview runtime seconds"]; x=np.arange(len(metrics)); width=.34
    for i,fold in enumerate((2,3)):
        vals=[float(next(r["value"] for r in shown if r["fold"]==fold and r["measure"]==m)) for m in metrics]
        ax.bar(x+(i-.5)*width,vals,width,label=f"Fold {fold}",color=(COLORS[0],COLORS[2])[i])
    ax.set_xticks(x,["PBS total","Fit","Preview"],rotation=10); ax.set_ylabel("Seconds"); ax.set_title("Measured runtimes"); ax.legend(frameon=False); ax.grid(axis="y",alpha=.25)
    rates=[float(next(r["value"] for r in shown if r["fold"]==fold and r["measure"]=="Fit source rows per second")) for fold in (2,3)]
    rate_ax.bar(["Fold 2","Fold 3"],rates,color=[COLORS[0],COLORS[2]]); rate_ax.set_ylabel("Source rows / second"); rate_ax.set_title("Fit scan throughput"); rate_ax.grid(axis="y",alpha=.25)
    save(fig,"computational_measurements","Fold 2 and Fold 3 Computational Measurements","computational_comparison.csv",
        "Measured job, fit and preview runtimes and fit scan throughput for two independently executed folds.",
        "Fold 3 has greater eligible fit population and longer measured total runtime; fit rows/sec is calculated from recorded scan rows and fit runtime.",
        "Only two runs are available; do not infer linear scalability or constant memory complexity. Fit RSS and PBS memory have different scopes; compare values in the backing table, not as equivalent metrics.")

    captions="\n".join(f"- **{r['figure_title']}:** {r['suggested_research_paper_caption']} Limitations: {r['limitations']}" for r in added)+"\n"
    (out/"captions.md").write_text("# Fold 2 vs Fold 3 comparison figure captions\n\n"+captions,encoding="utf-8")
    prov={"run_id":args.run_id,"created_utc":datetime.now(timezone.utc).isoformat(),
        "inputs":{"fold2_execution_summary_sha256":digest(f2/"execution_summary.json"),"fold3_execution_summary_sha256":digest(f3/"execution_summary.json")},
        "script":"scripts/compare_preprocessing_folds.py","python":sys.version,"matplotlib":matplotlib.__version__,"numpy":np.__version__,
        "scope":"saved sanitized fold aggregates only; no source data or model results", "interpretation":"preliminary descriptive comparison; independent fit-only artifacts are expected to differ"}
    (out/"provenance.json").write_text(json.dumps(prov,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    with INDEX.open("a",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=fields,extrasaction="ignore",lineterminator="\n"); writer.writerows(added)
    print(f"Rendered {len(added)} comparison figures; numerical data: {out}")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
