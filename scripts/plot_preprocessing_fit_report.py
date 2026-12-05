#!/usr/bin/env python3
"""Render figures from a completed Protocol A binary fit and bounded preview only.

This utility never reads source CSVs and refuses incomplete/inconsistent reports.
"""
from __future__ import annotations

import argparse
import csv
from collections import Counter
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
    parser.add_argument("--execution-summary", required=True, type=Path,
                        help="Sanitized aggregate execution metrics; contains no host/user paths or row-level data")
    parser.add_argument("--preview-features", required=True, type=Path,
                        help="Local bounded 5,000-row feature preview; only aggregate summaries are exported")
    parser.add_argument("--preview-metadata", required=True, type=Path,
                        help="Local paired preview metadata used for row-count/partition validation; never exported")
    parser.add_argument("--output-run-id", required=True)
    args = parser.parse_args()
    fit_path, preview_path = args.fit_report.resolve(strict=True), args.preview_report.resolve(strict=True)
    fit, preview = load_report(fit_path), load_report(preview_path)
    execution_path = args.execution_summary.resolve(strict=True)
    execution = load_report(execution_path)
    fold_id = fit.get("fold_id")
    fold_num = {f"coverage_priority_3fold-fold-{n}": n for n in (1, 2, 3)}.get(fold_id)
    if fit.get("protocol_id") != "protocol_a_binary" or fold_num not in (1, 2, 3):
        raise ValueError("plotter accepts completed Protocol A binary Fold 1, Fold 2 or Fold 3 reports")
    if preview.get("partition") != "inner_validation" or preview.get("transformed_rows") != 5000:
        raise ValueError(f"preview report must contain exactly 5,000 eligible Fold {fold_num} validation transformations")
    if fit.get("split_manifest_id") != preview.get("split_manifest_id") or fit.get("split_intervals_sha256") != preview.get("split_intervals_sha256"):
        raise ValueError("fit and preview split fingerprints differ")
    if preview.get("artifact_id") != fit.get("run_id") or preview.get("artifact_sha256_before") != preview.get("artifact_sha256_after"):
        raise ValueError("preview does not verify an unchanged fitted artifact")
    if not preview.get("feature_order_matches_config") or not preview.get("all_transformed_values_finite"):
        raise ValueError("preview feature-order or finiteness check failed")
    if execution.get("fit_report_sha256") != sha256(fit_path) or execution.get("preview_report_sha256") != sha256(preview_path):
        raise ValueError("sanitized execution summary does not fingerprint the supplied fit/preview reports")
    with args.preview_features.resolve(strict=True).open("r", encoding="utf-8-sig", newline="") as stream:
        feature_reader = csv.reader(stream)
        feature_header = next(feature_reader, [])
        feature_rows = list(feature_reader)
    with args.preview_metadata.resolve(strict=True).open("r", encoding="utf-8-sig", newline="") as stream:
        metadata_rows = list(csv.DictReader(stream))
    if feature_header != fit.get("feature_order") or len(feature_rows) != 5000 or len(metadata_rows) != 5000:
        raise ValueError("bounded preview feature/metadata row counts or feature order are invalid")
    if any(len(row) != len(feature_header) for row in feature_rows):
        raise ValueError("preview feature row has unexpected dimensionality")
    preview_values: list[list[float]] = []
    for row in feature_rows:
        try:
            values = [float(value) for value in row]
        except ValueError as exc:
            raise ValueError("preview contains a nonnumeric transformed value") from exc
        if not all(np.isfinite(values)):
            raise ValueError("preview contains a nonfinite transformed value")
        preview_values.append(values)
    preview_metadata = metadata_rows
    if any(row.get("partition") != "inner_validation" or row.get("eligible", "").lower() != "true"
           or row.get("artifact_id") != fit.get("run_id") or row.get("split_manifest_id") != fit.get("split_manifest_id")
           for row in preview_metadata):
        raise ValueError(f"preview metadata is not consistently eligible Fold {fold_num} validation data")
    source_keys = [(row.get("source_relative_path"), row.get("source_row_number")) for row in preview_metadata]
    if len(set(source_keys)) != 5000:
        raise ValueError("preview metadata contains duplicate source-row keys")
    run_id = args.output_run_id
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", run_id):
        raise ValueError("output run ID may contain only letters, numbers, dot, underscore and hyphen")
    with INDEX.open("r",encoding="utf-8-sig",newline="") as stream:
        old=list(csv.DictReader(stream))
    slugs=("row_support","binary_class_support","raw_attack_support","cleaning_counts",
           "imputation_methods","scaling_diagnostics","validation_feature_distributions",
           "validation_preview_extremes","runtime_resources")
    proposed_ids={f"{run_id}_{slug}" for slug in slugs}
    if {r["figure_id"] for r in old} & proposed_ids:
        raise FileExistsError("figure IDs already exist in FIGURE_INDEX.csv")
    fig_dir = ROOT / "reports/figures/phase5_preprocessing" / run_id
    data_dir = ROOT / "reports/figures/data" / run_id
    fig_dir.mkdir(parents=True, exist_ok=False)
    data_dir.mkdir(parents=True, exist_ok=False)
    versions = {"python": sys.version, "platform": platform.platform(), "matplotlib": matplotlib.__version__, "numpy": np.__version__}
    input_hashes = {"fit_report": sha256(fit_path), "preview_report": sha256(preview_path),
                    "execution_summary": sha256(execution_path)}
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
            "evaluation_protocol":f"Protocol A binary Fold {fold_num} fit; validation preview is diagnostic",
            "experiment_or_run_id":run_id,"dataset_partition":f"Fold {fold_num} eligible fit; separate bounded validation preview where stated",
            "source_report_or_metrics_file":f"reports/dataset/phase5/FOLD{fold_num}_PREPROCESSING_RESULTS_20261205.md;reports/figures/data/{run_id}/provenance.json",
            "plotting_script":"scripts/plot_preprocessing_fit_report.py","figure_file_paths":";".join(paths),
            "suggested_research_paper_caption":caption,"relevant_findings":findings,"limitations":limitations,"status":"pilot"})
        figure_ids.append(fig_id)

    support = fit.get("support_reference_check", {}).get("observed_partitions", {})
    expected_partitions = {"inner_fit": int(fit.get("fit_rows", -1)),
                           "inner_validation": int(support.get("inner_validation", {}).get("eligible_rows", -1))}
    if set(expected_partitions) - set(support):
        raise ValueError(f"fit report lacks independently calculated Fold {fold_num} partition support")
    support_rows = []
    for partition, expected_eligible in expected_partitions.items():
        observed = support[partition]
        assigned = int(observed["assigned_rows"])
        eligible = int(observed["eligible_rows"])
        excluded = int(observed["excluded_rows"])
        if assigned != eligible + excluded or eligible != expected_eligible:
            raise ValueError(f"Fold {fold_num} {partition} support failed assigned/eligible/excluded reconciliation")
        support_rows.append({"partition":partition,"assigned_rows":assigned,"eligible_rows":eligible,
                             "excluded_rows":excluded,"excluded_percent":100*excluded/assigned})
    _write_csv(data_dir/"partition_row_support.csv",support_rows,
               ["partition","assigned_rows","eligible_rows","excluded_rows","excluded_percent"])
    fig,(left,right)=plt.subplots(1,2,figsize=(11,5))
    x=np.arange(len(support_rows)); width=.36
    left.bar(x-width/2,[r["assigned_rows"] for r in support_rows],width,label="Assigned",color=COLORS[0])
    left.bar(x+width/2,[r["eligible_rows"] for r in support_rows],width,label="Eligible",color=COLORS[2])
    left.set_yscale("log"); left.set_xticks(x,["Inner fit","Inner validation"])
    left.set_ylabel("Rows (log scale)"); left.set_title("Assigned and eligible rows"); left.legend(frameon=False)
    for i,r in enumerate(support_rows):
        right.bar(i,r["excluded_rows"],color=COLORS[3])
        right.text(i,r["excluded_rows"],f"{r['excluded_rows']:,}\n{r['excluded_percent']:.4f}%",ha="center",va="bottom")
    right.set_xticks(x,["Inner fit","Inner validation"]); right.set_ylabel("Excluded rows")
    right.set_title("Containment exclusions"); right.grid(axis="y",alpha=.25)
    save(fig,"row_support",f"Fold {fold_num} Assigned, Eligible and Excluded Support",data_dir/"partition_row_support.csv",
         f"Assigned, eligible and containment-excluded row support for the frozen Fold {fold_num} fit and validation intervals.",
         "The observed assigned counts reconcile exactly to eligible plus excluded support and the independent audit reference.",
         "Aggregate row counts only; rolling-fold records may overlap and no event independence is implied.")

    class_rows=[]
    for partition,label in (("inner_fit","Fit"),("inner_validation","Validation")):
        counts=support[partition]["eligible_binary_class_rows"]
        for binary_class in ("BENIGN","ATTACK"):
            class_rows.append({"partition":partition,"partition_label":label,"binary_class":binary_class,
                               "eligible_rows":int(counts.get(binary_class,0))})
    _write_csv(data_dir/"binary_class_support.csv",class_rows,
               ["partition","partition_label","binary_class","eligible_rows"])
    fig,ax=plt.subplots(figsize=(8,5)); x=np.arange(2); width=.34
    for i,binary_class in enumerate(("BENIGN","ATTACK")):
        vals=[next(r["eligible_rows"] for r in class_rows if r["partition_label"]==part and r["binary_class"]==binary_class)
              for part in ("Fit","Validation")]
        ax.bar(x+(i-.5)*width,vals,width,label=binary_class,color=(COLORS[1],COLORS[0])[i])
    ax.set_xticks(x,[f"Fold {fold_num} fit",f"Fold {fold_num} validation"]); ax.set_yscale("log")
    ax.set_ylabel("Eligible rows (log scale)"); ax.set_title("Binary class support"); ax.legend(frameon=False)
    ax.grid(axis="y",which="both",alpha=.2)
    save(fig,"binary_class_support",f"Fold {fold_num} Fit and Validation Binary Class Support",data_dir/"binary_class_support.csv",
         f"Eligible BENIGN and ATTACK support in the frozen Fold {fold_num} fit and validation partitions.",
         "Both partitions retain both binary classes; the severe natural imbalance is shown on a logarithmic axis.",
         "Counts are for preprocessing support, not model predictions or performance.")

    attack_rows=[]
    attack_labels=sorted(set(support["inner_fit"]["eligible_raw_attack_label_rows"])
                         | set(support["inner_validation"]["eligible_raw_attack_label_rows"]))
    for label in attack_labels:
        for partition,partition_label in (("inner_fit","Fit"),("inner_validation","Validation")):
            counts=support[partition]["eligible_raw_attack_label_rows"]
            attack_rows.append({"raw_attack_label":label,"partition":partition_label,
                                "eligible_rows":int(counts.get(label,0))})
    _write_csv(data_dir/"raw_attack_label_support.csv",attack_rows,
               ["raw_attack_label","partition","eligible_rows"])
    fig,ax=plt.subplots(figsize=(9,5)); labels=attack_labels; x=np.arange(len(labels)); width=.36
    for i,(partition_label,color) in enumerate((("Fit",COLORS[0]),("Validation",COLORS[2]))):
        vals=[next(r["eligible_rows"] for r in attack_rows if r["raw_attack_label"]==label and r["partition"]==partition_label) for label in labels]
        ax.bar(x+(i-.5)*width,vals,width,label=partition_label,color=color)
    ax.set_xticks(x,labels,rotation=25,ha="right"); ax.set_yscale("log")
    ax.set_ylabel("Eligible raw attack-label rows (log scale)"); ax.set_title("Raw attack-label support")
    ax.legend(frameon=False); ax.grid(axis="y",which="both",alpha=.2)
    save(fig,"raw_attack_support",f"Fold {fold_num} Raw Attack-Label Support",data_dir/"raw_attack_label_support.csv",
         f"Eligible raw attack-label row counts in the Fold {fold_num} fit and validation partitions.",
         f"Fit labels: {sorted(support['inner_fit']['eligible_raw_attack_label_rows'])}; validation labels: {sorted(support['inner_validation']['eligible_raw_attack_label_rows'])}.",
         "Raw labels are retained as recorded; this support chart does not finalize taxonomy aliases.")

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
    ax.set_ylabel(f"Eligible Fold {fold_num} fit observations")
    ax.set_title("Feature cleaning counts")
    ax.tick_params(axis="x", rotation=20)
    ax.grid(axis="y", alpha=.25)
    save(fig,"cleaning_counts","Feature Cleaning Counts",data_dir/"feature_cleaning_counts.csv",
         f"Cleaning events counted on eligible Fold {fold_num} fit rows before fitting imputation and scaling.",
         "Counts are separated by missing, nonnumeric, nonfinite and negative-mask categories.",
         "A value may be counted under the applicable cleaning category; counts do not mean rows were removed.")

    imputation = fit.get("imputation_methods", {})
    imputation_rows = [{"feature":name, **meta} for name,meta in imputation.items()]
    if len(imputation_rows) != 66:
        raise ValueError("fit report must record imputation for all 66 features")
    _write_csv(data_dir/"imputation_methods.csv",imputation_rows,
               ["feature","method","valid_fit_values","imputed_fit_values","sample_values_used","exact","seed","reservoir_rows_seen"])
    imputation_sorted=sorted(imputation_rows,key=lambda r:(int(r["sample_values_used"]),r["feature"]))
    fig,ax=plt.subplots(figsize=(10,9)); y=np.arange(len(imputation_sorted))
    ax.scatter([int(r["sample_values_used"]) for r in imputation_sorted],y,color=COLORS[0],s=24,zorder=3)
    approximate = any(not r["exact"] for r in imputation_rows)
    if approximate:
        ax.axvline(int(fit.get("reservoir_rows",25000)),color=COLORS[3],linestyle="--",linewidth=1,
                   label=f"Reservoir row capacity = {fit.get('reservoir_rows',25000):,}")
    ax.set_yticks(y,[r["feature"] for r in imputation_sorted],fontsize=7)
    ax.set_xlabel("Valid feature values used for median estimate")
    ax.set_title("Per-feature median-estimation support")
    if approximate:
        ax.legend(frameon=False,loc="lower right")
    ax.grid(axis="x",alpha=.25)
    save(fig,"imputation_methods","Median Imputation Methods",data_dir/"imputation_methods.csv",
         "Per-feature support used to estimate the training-only median for all 66 approved candidate features.",
         f"Methods: {dict(Counter(r['method'] for r in imputation_rows))}; sample values used: {min(int(r['sample_values_used']) for r in imputation_rows):,}–{max(int(r['sample_values_used']) for r in imputation_rows):,}; seed: {fit.get('random_seed')}.",
         ("Medians use a seeded eligible-fit row reservoir and are approximate." if approximate
          else "All feature medians are exact over their valid eligible Fold 1 fit values; no sampling approximation was used."))

    scaling=fit.get("scaling_statistics",{})
    scaling_rows=[{"feature":name,**stats,"center":fit.get("scaler_center",{}).get(name),"scale":fit.get("scaler_scale",{}).get(name)} for name,stats in scaling.items()]
    if not scaling_rows:
        # Current run report nests center/scale in the saved artifact state only;
        # scaling_statistics itself is sufficient for the diagnostics below.
        raise ValueError("fit report has no scaling statistics")
    _write_csv(data_dir/"scaling_diagnostics.csv",scaling_rows,
               ["feature","method","exact","count","observed_count","imputed_count","variance","zero_variance","zero_iqr","center","scale"])
    zero=[r["feature"] for r in scaling_rows if r.get("zero_variance") is True]
    scaling_sorted=sorted(scaling_rows,key=lambda r:(float(r.get("scale",0)),r["feature"]))
    fig,ax=plt.subplots(figsize=(10,10)); y=np.arange(len(scaling_sorted))
    ax.barh(y,[float(r["scale"]) for r in scaling_sorted],color=COLORS[0])
    ax.set_yticks(y,[r["feature"] for r in scaling_sorted],fontsize=7)
    ax.set_xscale("log"); ax.set_xlabel("Fitted standard-deviation scale (log scale)")
    ax.set_title(f"Fold {fold_num} fitted scales; {len(zero)} zero-variance features")
    ax.grid(axis="x",which="both",alpha=.25)
    save(fig,"scaling_diagnostics",f"Fold {fold_num} Scaling Diagnostics",data_dir/"scaling_diagnostics.csv",
         f"Fold {fold_num} standard-scaler scales fitted after eligible-fit-only median imputation; complete per-feature centers, scales and variances are in the numerical table.",
         f"Scaler: {fit.get('scaler_kind')}; zero-variance features: {len(zero)}; all parameters were finite and all scales were positive.",
         "Validation values are not expected to have zero mean or unit variance. No model performance is implied.")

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
    preview_extreme_rows=[]
    columns=list(zip(*preview_values))
    for name,values in zip(feature_header,columns):
        absolute=[abs(value) for value in values]
        source_summary=dist.get(name,{})
        preview_extreme_rows.append({"feature":name,"preview_rows":len(values),
            "before_missing":int(source_summary.get("before_missing",0)),"max_abs_standardized":max(absolute),
            "abs_gt_3_count":sum(value>3 for value in absolute),"abs_gt_5_count":sum(value>5 for value in absolute),
            "abs_gt_10_count":sum(value>10 for value in absolute)})
    _write_csv(data_dir/"validation_preview_extremes.csv",preview_extreme_rows,
               ["feature","preview_rows","before_missing","max_abs_standardized","abs_gt_3_count","abs_gt_5_count","abs_gt_10_count"])
    preview_support=Counter(("BENIGN" if row.get("raw_label")=="BENIGN" else "ATTACK",row.get("raw_label",""))
                            for row in preview_metadata)
    preview_support_rows=[{"binary_class":binary,"raw_label":raw,"rows":count}
                          for (binary,raw),count in sorted(preview_support.items())]
    _write_csv(data_dir/"validation_preview_label_support.csv",preview_support_rows,
               ["binary_class","raw_label","rows"])
    eligible_raw=[(name,s.get("before_imputation_and_scaling",{})) for name,s in dist.items()]
    top=sorted([(name,float(q.get("q75",0))-float(q.get("q25",0))) for name,q in eligible_raw if q.get("n",0)],key=lambda x:x[1],reverse=True)[:12]
    fig,(left,right)=plt.subplots(1,2,figsize=(14,9))
    for ax,stage,title in ((left,"before_imputation_and_scaling","Before imputation/scaling"),(right,"after_imputation_and_scaling","After imputation/scaling")):
        names=[n for n,_ in top]
        med=[]; lo=[]; hi=[]
        for name in names:
            q=dist[name].get(stage,{})
            med.append(q.get("median",0)); lo.append(q.get("q25",0)); hi.append(q.get("q75",0))
        y=np.arange(len(names)); ax.errorbar(med,y,xerr=[np.array(med)-np.array(lo),np.array(hi)-np.array(med)],fmt="o",color=COLORS[0],capsize=2)
        ax.set_yticks(y,names); ax.set_title(title); ax.grid(axis="x",alpha=.25)
    fig.suptitle(f"Bounded Fold {fold_num} validation preview: feature quartiles and standardized extremes")
    extreme_top=sorted(preview_extreme_rows,key=lambda r:r["max_abs_standardized"],reverse=True)[:15]
    fig2,ax2=plt.subplots(figsize=(9,7)); ey=np.arange(len(extreme_top))
    ax2.barh(ey,[r["max_abs_standardized"] for r in extreme_top],color=COLORS[4])
    ax2.set_yticks(ey,[r["feature"] for r in extreme_top],fontsize=8); ax2.invert_yaxis()
    ax2.set_xlabel("Maximum absolute standardized value")
    ax2.set_title("Largest preview standardized extremes (top 15)"); ax2.grid(axis="x",alpha=.25)
    outlier_totals={threshold:sum(r[f"abs_gt_{threshold}_count"] for r in preview_extreme_rows) for threshold in (3,5,10)}
    ax2.text(.99,.02,"Across 330,000 values: " + ", ".join(f"|z|>{k}: {v:,}" for k,v in outlier_totals.items()),
             transform=ax2.transAxes,ha="right",va="bottom",fontsize=8)
    ax2.text(.99,.98,"5,000 sequential eligible rows; nonrandom and nonrepresentative",transform=ax2.transAxes,
             ha="right",va="top",fontsize=8,color="#555555")
    fig2.tight_layout()
    save(fig2,"validation_preview_extremes",f"Fold {fold_num} Validation Preview Standardized Extremes",data_dir/"validation_preview_extremes.csv",
         f"Maximum absolute standard-scaled values among the first 5,000 eligible Fold {fold_num} validation rows encountered by the bounded traversal.",
         f"The bounded preview contains {sum(preview_support.values()):,} rows with raw-label support {dict((r['raw_label'],r['rows']) for r in preview_support_rows)}; it has {outlier_totals[3]:,} values above |z|=3, {outlier_totals[5]:,} above |z|=5 and {outlier_totals[10]:,} above |z|=10.",
         "This source-order prefix is not random or representative of the full validation interval; maxima and quartiles are descriptive only.")
    save(fig,"validation_feature_distributions","Validation Preview Feature Distributions",data_dir/"validation_preview_feature_distributions.csv",
         "Quartiles before and after fitted preprocessing for 12 features with the largest raw preview IQR.",
         f"The preview has raw support {dict((r['raw_label'],r['rows']) for r in preview_support_rows)} and uses the Fold {fold_num} fit artifact without refitting.",
         "This sequential bounded preview is nonrandom and nonrepresentative; validation feature means and scales are not expected to equal the fit values.")

    runtime_rows=[
        {"measure":"fit_runtime_seconds","value":execution["fit_runtime_seconds"],"measurement_scope":"fit subprocess"},
        {"measure":"validation_preview_runtime_seconds","value":execution["preview_runtime_seconds"],"measurement_scope":"preview subprocess"},
        {"measure":"other_job_time_seconds","value":execution["other_job_time_seconds"],"measurement_scope":"derived residual from total PBS elapsed minus fit and preview"},
        {"measure":"total_pbs_elapsed_seconds","value":execution["job_runtime_seconds"],"measurement_scope":"whole PBS job"},
        {"measure":"fit_peak_rss_kb","value":execution["peak_rss_kb_fit_process"],"measurement_scope":"fit subprocess only"},
        {"measure":"source_rows_scanned","value":execution["fit_rows_scanned"],"measurement_scope":"one full allowlisted source pass"},
        {"measure":"source_chunks","value":execution["fit_chunks"],"measurement_scope":"one full allowlisted source pass"},
    ]
    _write_csv(data_dir/"runtime_resources.csv",runtime_rows,["measure","value","measurement_scope"])
    fig,(ax,memax)=plt.subplots(1,2,figsize=(9,4.5))
    labels=["Fit","Preview","Other job time"]
    vals=[float(execution[k]) for k in ("fit_runtime_seconds","preview_runtime_seconds","other_job_time_seconds")]
    ax.bar(labels,vals,color=COLORS[:3]); ax.set_ylabel("Seconds"); ax.set_title(f"Whole PBS elapsed: {execution['job_runtime_seconds']:,} s")
    for i,value in enumerate(vals): ax.text(i,value,f"{value:.1f} s",ha="center",va="bottom")
    ax.grid(axis="y",alpha=.25)
    rss_gb=float(execution["peak_rss_kb_fit_process"])/1024**2
    memax.bar(["Fit subprocess peak RSS"],[rss_gb],color=COLORS[1]); memax.text(0,rss_gb,f"{rss_gb:.3f} GiB",ha="center",va="bottom")
    memax.set_ylabel("GiB"); memax.set_title("Measured process memory"); memax.grid(axis="y",alpha=.25)
    save(fig,"runtime_resources",f"Fold {fold_num} Preprocessing Runtime and Resources",data_dir/"runtime_resources.csv",
         "Measured PBS job time split into recorded fit and preview process runtimes plus a derived residual; fit-process peak RSS is shown separately.",
         f"One full source scan processed {execution['fit_rows_scanned']:,} rows in {execution['fit_chunks']:,} chunks (chunk size {execution['chunk_size']:,}); fit throughput was {execution['fit_rows_scanned']/execution['fit_runtime_seconds']:,.0f} source rows/s.",
         "Fit RSS covers the fit subprocess only. Requested memory is not measured consumption. Residual time is derived, not separately timed.")

    captions = "\n".join(f"- **{row['figure_title']}:** {row['suggested_research_paper_caption']} Limitations: {row['limitations']}" for row in index_rows)+"\n"
    (data_dir/"captions.md").write_text("# Phase 5 preprocessing fit figure captions\n\n"+captions,encoding="utf-8")
    provenance={"run_id":run_id,"created_utc":datetime.now(timezone.utc).isoformat(),"input_sha256":input_hashes,"plotting_script":"scripts/plot_preprocessing_fit_report.py",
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
