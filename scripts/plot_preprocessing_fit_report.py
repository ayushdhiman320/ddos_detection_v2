#!/usr/bin/env python3
"""Render figures from a completed Fold 2 fit report and bounded preview only.

This utility never reads source CSVs and refuses incomplete/inconsistent reports.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import re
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


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_report(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"report is not a JSON object: {path}")
    return data


def _write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fit-report", required=True, type=Path)
    parser.add_argument("--preview-report", required=True, type=Path)
    parser.add_argument("--output-run-id", required=True)
    args = parser.parse_args()
    fit_path, preview_path = args.fit_report.resolve(strict=True), args.preview_report.resolve(strict=True)
    fit, preview = load_report(fit_path), load_report(preview_path)
    if fit.get("protocol_id") != "protocol_a_binary" or fit.get("fold_id") != "coverage_priority_3fold-fold-2":
        raise ValueError("plotter accepts only a completed Protocol A binary Fold 2 report")
    if preview.get("partition") != "inner_validation" or preview.get("transformed_rows") != 5000:
        raise ValueError("preview report must contain exactly 5,000 eligible Fold 2 validation transformations")
    if fit.get("split_manifest_id") != preview.get("split_manifest_id") or fit.get("split_intervals_sha256") != preview.get("split_intervals_sha256"):
        raise ValueError("fit and preview split fingerprints differ")
    if preview.get("artifact_id") != fit.get("run_id") or preview.get("artifact_sha256_before") != preview.get("artifact_sha256_after"):
        raise ValueError("preview does not verify an unchanged fitted artifact")
    if not preview.get("feature_order_matches_config") or not preview.get("all_transformed_values_finite"):
        raise ValueError("preview feature-order or finiteness check failed")
    run_id = args.output_run_id
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", run_id):
        raise ValueError("output run ID may contain only letters, numbers, dot, underscore and hyphen")
    with INDEX.open("r",encoding="utf-8-sig",newline="") as stream:
        old=list(csv.DictReader(stream))
    proposed_ids={f"{run_id}_{slug}" for slug in ("cleaning_counts","imputation_methods","scaling_diagnostics","validation_feature_distributions","runtime_resources")}
    if {r["figure_id"] for r in old} & proposed_ids:
        raise FileExistsError("figure IDs already exist in FIGURE_INDEX.csv")
    fig_dir = ROOT / "reports/figures/phase5_preprocessing" / run_id
    data_dir = ROOT / "reports/figures/data" / run_id
    fig_dir.mkdir(parents=True, exist_ok=False)
    data_dir.mkdir(parents=True, exist_ok=False)
    versions = {"python": sys.version, "platform": platform.platform(), "matplotlib": matplotlib.__version__, "numpy": np.__version__}
    input_hashes = {"fit_report": sha256(fit_path), "preview_report": sha256(preview_path)}
    index_rows = []
    figure_ids = []

    def save(fig, slug: str, title: str, csv_path: Path, caption: str, findings: str, limitations: str) -> None:
        fig_id = f"{run_id}_{slug}"
        basename = f"phase05_preprocessing_{run_id}_{slug}"
        paths = []
        for ext in ("png", "pdf", "svg"):
            target = fig_dir / f"{basename}.{ext}"
            fig.savefig(target, dpi=300 if ext == "png" else None, bbox_inches="tight", facecolor="white")
            paths.append(target.relative_to(ROOT).as_posix())
        plt.close(fig)
        index_rows.append({"figure_id":fig_id,"figure_title":title,"development_phase":"phase5_preprocessing",
            "evaluation_protocol":"Protocol A binary Fold 2 fit; validation preview is diagnostic",
            "experiment_or_run_id":run_id,"dataset_partition":"Fold 2 eligible fit; separate 5,000-row validation preview where stated",
            "source_report_or_metrics_file":f"{fit_path.relative_to(ROOT).as_posix()};{preview_path.relative_to(ROOT).as_posix()}",
            "plotting_script":"scripts/plot_preprocessing_fit_report.py","figure_file_paths":";".join(paths),
            "suggested_research_paper_caption":caption,"relevant_findings":findings,"limitations":limitations,"status":"pilot"})
        figure_ids.append(fig_id)

    cleaning = fit.get("cleaning_counts", {})
    cleaning_rows = []
    for category, values in cleaning.items():
        for feature, count in values.items():
            cleaning_rows.append({"category":category,"feature":feature,"count":int(count)})
    if not cleaning_rows:
        raise ValueError("fit report has no cleaning counts")
    _write_csv(data_dir / "feature_cleaning_counts.csv", cleaning_rows, ["category","feature","count"])
    fig, ax = plt.subplots(figsize=(9, 5))
    categories = sorted({r["category"] for r in cleaning_rows})
    totals = [sum(r["count"] for r in cleaning_rows if r["category"] == cat) for cat in categories]
    ax.bar(categories, totals, color=COLORS[:len(categories)])
    ax.set_ylabel("Eligible Fold 2 fit observations")
    ax.set_title("Feature cleaning counts")
    ax.tick_params(axis="x", rotation=20)
    ax.grid(axis="y", alpha=.25)
    save(fig,"cleaning_counts","Feature Cleaning Counts",data_dir/"feature_cleaning_counts.csv",
         "Cleaning events counted on eligible Fold 2 fit rows before fitting imputation and scaling.",
         "Counts are separated by missing, nonnumeric, nonfinite and negative-mask categories.",
         "A value may be counted under the applicable cleaning category; counts do not mean rows were removed.")

    imputation = fit.get("imputation_methods", {})
    imputation_rows = [{"feature":name, **meta} for name,meta in imputation.items()]
    if len(imputation_rows) != 66:
        raise ValueError("fit report must record imputation for all 66 features")
    _write_csv(data_dir/"imputation_methods.csv",imputation_rows,
               ["feature","method","valid_fit_values","imputed_fit_values","sample_values_used","exact","seed","reservoir_rows_seen"])
    method_names=sorted({r["method"] for r in imputation_rows})
    counts=[sum(r["method"]==name for r in imputation_rows) for name in method_names]
    fig,ax=plt.subplots(figsize=(8,4.5)); ax.barh(method_names,counts,color=COLORS[:len(counts)])
    ax.set_xlabel("Feature count"); ax.set_title("Median imputation estimation methods")
    ax.grid(axis="x",alpha=.25)
    save(fig,"imputation_methods","Median Imputation Methods",data_dir/"imputation_methods.csv",
         "Imputation estimation method and support for each approved candidate feature.",
         "Methods and sample sizes are recorded per feature, with seeds and reservoir limits in the numerical table.",
         "Approximate reservoir medians are identified explicitly; this figure summarizes the fitted artifact.")

    scaling=fit.get("scaling_statistics",{})
    scaling_rows=[{"feature":name,**stats,"center":fit.get("scaler_center",{}).get(name),"scale":fit.get("scaler_scale",{}).get(name)} for name,stats in scaling.items()]
    if not scaling_rows:
        # Current run report nests center/scale in the saved artifact state only;
        # scaling_statistics itself is sufficient for the diagnostics below.
        raise ValueError("fit report has no scaling statistics")
    _write_csv(data_dir/"scaling_diagnostics.csv",scaling_rows,
               ["feature","method","exact","count","observed_count","imputed_count","variance","zero_variance","zero_iqr","center","scale"])
    zero=[r["feature"] for r in scaling_rows if r.get("zero_variance") is True]
    variances=[max(0,float(r.get("variance",0) or 0)) for r in scaling_rows]
    order=np.argsort(variances)[-20:]
    fig,ax=plt.subplots(figsize=(10,6)); ax.barh([scaling_rows[i]["feature"] for i in order],[variances[i] for i in order],color=COLORS[0])
    ax.set_xlabel("Population variance after median imputation"); ax.set_title("Largest Fold 2 fit variances (top 20)")
    ax.grid(axis="x",alpha=.25)
    save(fig,"scaling_diagnostics","Fold 2 Scaling Diagnostics",data_dir/"scaling_diagnostics.csv",
         "Population scaling diagnostics after training-only median imputation; zero-variance safeguards are recorded per feature.",
         f"Scaler: {fit.get('scaler_kind')}; zero-variance features: {len(zero)}.",
         "Feature variances are measured on the eligible fit population; no performance metric is implied.")

    dist=preview.get("feature_distribution_summaries",{})
    dist_rows=[]
    for feature,summary in dist.items():
        for phase,key in (("before_cleaned_unimputed","before_imputation_and_scaling"),("after_imputation_scaling","after_imputation_and_scaling")):
            q=summary.get(key,{})
            if q.get("n",0):
                dist_rows.append({"feature":feature,"stage":phase,"n":q["n"],"missing_before":summary.get("before_missing",0),
                                  "min":q.get("min"),"q25":q.get("q25"),"median":q.get("median"),"q75":q.get("q75"),"max":q.get("max")})
    if not dist_rows:
        raise ValueError("preview report has no feature distribution summaries")
    _write_csv(data_dir/"validation_preview_feature_distributions.csv",dist_rows,
               ["feature","stage","n","missing_before","min","q25","median","q75","max"])
    eligible_raw=[(name,s.get("before_imputation_and_scaling",{})) for name,s in dist.items()]
    top=sorted([(name,float(q.get("q75",0))-float(q.get("q25",0))) for name,q in eligible_raw if q.get("n",0)],key=lambda x:x[1],reverse=True)[:12]
    fig,(left,right)=plt.subplots(1,2,figsize=(14,6))
    for ax,stage,title in ((left,"before_imputation_and_scaling","Before imputation/scaling"),(right,"after_imputation_and_scaling","After imputation/scaling")):
        names=[n for n,_ in top]
        med=[]; lo=[]; hi=[]
        for name in names:
            q=dist[name].get(stage,{})
            med.append(q.get("median",0)); lo.append(q.get("q25",0)); hi.append(q.get("q75",0))
        y=np.arange(len(names)); ax.errorbar(med,y,xerr=[np.array(med)-np.array(lo),np.array(hi)-np.array(med)],fmt="o",color=COLORS[0],capsize=2)
        ax.set_yticks(y,names); ax.set_title(title); ax.grid(axis="x",alpha=.25)
    fig.suptitle("Feature quartiles in 5,000 eligible Fold 2 validation rows")
    save(fig,"validation_feature_distributions","Validation Preview Feature Distributions",data_dir/"validation_preview_feature_distributions.csv",
         "Quartiles before and after fitted preprocessing for 12 features with the largest raw preview IQR.",
         "The preview is limited to 5,000 eligible validation rows and uses the Fold 2 fit artifact without refitting.",
         "Validation preview only; these summaries are not fit statistics or model-selection results.")

    runtime_rows=[{"runtime_seconds":fit.get("runtime_seconds"),"peak_rss_kb":fit.get("peak_rss_kb"),"source_scan_count":fit.get("source_scan_count"),"chunk_size":fit.get("chunk_size"),"fit_rows":fit.get("fit_rows"),"free_storage_bytes_at_start":fit.get("free_storage_bytes_at_start")}]
    _write_csv(data_dir/"runtime_resources.csv",runtime_rows,list(runtime_rows[0]))
    fig,(ax,memax)=plt.subplots(1,2,figsize=(8,4)); seconds=float(fit["runtime_seconds"]); rss=fit.get("peak_rss_kb")
    ax.bar(["Fit runtime"],[seconds],color=COLORS[0]); ax.set_ylabel("Seconds"); ax.set_title("Runtime")
    ax.text(0,seconds,f"{seconds:.1f} s",ha="center",va="bottom"); ax.grid(axis="y",alpha=.25)
    if rss is not None:
        rss_gb=float(rss)/1024**2; memax.bar(["Peak RSS"],[rss_gb],color=COLORS[1]); memax.text(0,rss_gb,f"{rss_gb:.2f} GB",ha="center",va="bottom")
    memax.set_ylabel("GB"); memax.set_title("Peak resident memory"); memax.grid(axis="y",alpha=.25)
    save(fig,"runtime_resources","Fold 2 Preprocessing Runtime and Resources",data_dir/"runtime_resources.csv",
         "Measured fit runtime and peak resident memory for the recorded Fold 2 preprocessing run.",
         f"The run used {fit.get('source_scan_count')} full source scan(s), chunk size {fit.get('chunk_size'):,}.",
         "Single-run resource observation; not a runtime or resource guarantee for later runs.")

    captions = "\n".join(f"- **{row['figure_title']}:** {row['suggested_research_paper_caption']} Limitations: {row['limitations']}" for row in index_rows)+"\n"
    (data_dir/"captions.md").write_text("# Phase 5 preprocessing fit figure captions\n\n"+captions,encoding="utf-8")
    provenance={"run_id":run_id,"created_utc":datetime.now(timezone.utc).isoformat(),"fit_report":fit_path.relative_to(ROOT).as_posix(),
        "preview_report":preview_path.relative_to(ROOT).as_posix(),"input_sha256":input_hashes,"plotting_script":"scripts/plot_preprocessing_fit_report.py",
        "versions":versions,"split_manifest_id":fit["split_manifest_id"],"split_intervals_sha256":fit["split_intervals_sha256"],
        "containment_policy_version":fit["containment_policy_version"],"containment_policy_sha256":fit["containment_policy_sha256"],
        "seed":fit["random_seed"],"feature_count":fit["feature_count"],"limitations":"Aggregate fit metrics and a bounded validation preview only; no inference about model quality."}
    (data_dir/"provenance.json").write_text(json.dumps(provenance,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    fields=["figure_id","figure_title","development_phase","evaluation_protocol","experiment_or_run_id","dataset_partition","source_report_or_metrics_file","plotting_script","figure_file_paths","suggested_research_paper_caption","relevant_findings","limitations","status"]
    with INDEX.open("a",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=fields,extrasaction="ignore",lineterminator="\n")
        writer.writerows(index_rows)
    print(f"Rendered {len(index_rows)} figures into {fig_dir}; numerical provenance: {data_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
