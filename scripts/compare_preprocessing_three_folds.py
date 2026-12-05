#!/usr/bin/env python3
"""Render a compact three-fold comparison from saved, sanitized aggregates only."""
from __future__ import annotations

import csv, hashlib, json, sys
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
RUN="20261205_three_fold_comparison_007"
DATA=ROOT/"reports/figures/data"/RUN
FIG=ROOT/"reports/figures/phase5_preprocessing"/RUN
INDEX=ROOT/"reports/figures/FIGURE_INDEX.csv"
COLORS=["#0072B2","#E69F00","#009E73"]
AGG={1:ROOT/"reports/figures/data/20261205_fold1_results_001",
     2:ROOT/"reports/figures/data/20261205_fold2_results_001",
     3:ROOT/"reports/figures/data/20261205_fold3_results_001"}
RESULT={1:ROOT/"reports/dataset/phase5/fold1_results_20261205_001",
        2:ROOT/"reports/dataset/phase5/fold2_results_20261205_001",
        3:ROOT/"reports/dataset/phase5/fold3_results_20261205_001"}
EXEC={1:ROOT/"reports/dataset/phase5/fold1_results_20261205_001/execution_summary.json",
      2:ROOT/"reports/dataset/phase5/fold2_results_20261205_001/execution_summary.json",
      3:ROOT/"reports/dataset/phase5/fold3_results_20261205_001/execution_summary.json"}

def read(path):
    with path.open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))
def write(name,rows,fields):
    with (DATA/name).open("x",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore",lineterminator="\n"); w.writeheader(); w.writerows(rows)
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    DATA.mkdir(parents=True,exist_ok=False); FIG.mkdir(parents=True,exist_ok=False)
    with INDEX.open(encoding="utf-8-sig",newline="") as f: index=list(csv.DictReader(f)); fields=list(index[0])
    figs=[]
    def save(fig,slug,title,backing,caption,finding,limits):
        paths=[]; stem=f"phase05_preprocessing_{RUN}_{slug}"
        for ext in ("png","pdf","svg"):
            p=FIG/f"{stem}.{ext}"; fig.savefig(p,dpi=300 if ext=="png" else None,bbox_inches="tight",facecolor="white"); paths.append(p.relative_to(ROOT).as_posix())
        plt.close(fig)
        figs.append({"figure_id":f"{RUN}_{slug}","figure_title":title,"development_phase":"phase5_preprocessing",
          "evaluation_protocol":"Protocol A binary; frozen rolling-origin folds 1–3","experiment_or_run_id":RUN,
          "dataset_partition":"Fold-specific fit and validation aggregate evidence","source_report_or_metrics_file":f"reports/dataset/phase5/PHASE5_PREPROCESSING_FINAL_REPORT_20261205.md;reports/figures/data/{RUN}/provenance.json",
          "plotting_script":"scripts/compare_preprocessing_three_folds.py","figure_file_paths":";".join(paths),
          "suggested_research_paper_caption":caption,"relevant_findings":finding,"limitations":limits,"status":"accepted"})
    # Assignment, eligibility, class and raw-label counts in one readable multi-panel.
    rows=[]
    for f in (1,2,3):
        for r in read(AGG[f]/"partition_row_support.csv"): rows.append({"fold":f,**r})
    write("partition_support.csv",rows,["fold","partition","assigned_rows","eligible_rows","excluded_rows","excluded_percent"])
    b=[]; raw=[]
    for f in (1,2,3):
        b += [{"fold":f,**r} for r in read(AGG[f]/"binary_class_support.csv")]
        raw += [{"fold":f,**r} for r in read(AGG[f]/"raw_attack_label_support.csv")]
    write("binary_support.csv",b,["fold","partition","partition_label","binary_class","eligible_rows"])
    write("raw_attack_support.csv",raw,["fold","partition","partition_label","raw_attack_label","eligible_rows"])
    fig,axs=plt.subplots(1,3,figsize=(15,5.4)); xs=np.arange(3); width=.35
    for i,part in enumerate(("inner_fit","inner_validation")):
        for j,metric in enumerate(("assigned_rows","eligible_rows")):
            vals=[int(next(r[metric] for r in rows if r["fold"]==f and r["partition"]==part)) for f in (1,2,3)]
            axs[i].bar(xs+(j-.5)*width,vals,width,label=metric.replace("_rows","").title(),color=("#56B4E9","#0072B2")[j])
        exc=[float(next(r["excluded_percent"] for r in rows if r["fold"]==f and r["partition"]==part)) for f in (1,2,3)]
        axs[i].set_xticks(xs,["F1 stress","F2 primary","F3 primary"]); axs[i].set_yscale("log"); axs[i].set_title(part.replace("_"," ").title()); axs[i].set_ylabel("Rows (log scale)"); axs[i].grid(axis="y",which="both",alpha=.2)
    axs[0].legend(frameon=False)
    vals={}
    for f in (1,2,3):
        for part in ("inner_fit","inner_validation"):
            vals[(f,part)]=[int(next(r["eligible_rows"] for r in b if r["fold"]==f and r["partition"]==part and r["binary_class"]==c)) for c in ("BENIGN","ATTACK")]
    ax=axs[2]; xx=np.arange(6); ax.bar(xx,[vals[(f,p)][0] for f in (1,2,3) for p in ("inner_fit","inner_validation")],color="#E69F00",label="BENIGN"); ax.bar(xx,[vals[(f,p)][1] for f in (1,2,3) for p in ("inner_fit","inner_validation")],bottom=[vals[(f,p)][0] for f in (1,2,3) for p in ("inner_fit","inner_validation")],color="#0072B2",label="ATTACK"); ax.set_yscale("log"); ax.set_xticks(xx,["F1 fit","F1 val","F2 fit","F2 val","F3 fit","F3 val"],rotation=35,ha="right"); ax.set_title("Binary class support"); ax.legend(frameon=False,fontsize=8); ax.grid(axis="y",which="both",alpha=.2)
    save(fig,"support_and_classes","Three-fold Partition and Binary Support","partition_support.csv","Assigned, eligible, excluded and binary class support in each frozen fold.","Fold populations differ substantially; Fold 1 is a low-data stress fold and Folds 2–3 are primary selection folds.","Rolling-origin partitions can overlap in source events. Counts across folds are not unique-flow totals; no model scores are shown.")
    # Raw labels, fit/validation shifts, and per-partition exclusion rates.
    rawsum=[]
    for f in (1,2,3):
        for r in raw:
            if r["fold"]==f:
                p="inner_fit" if r["partition"]=="Fit" else "inner_validation"
                rawsum.append({"fold":f,"partition":p,"raw_label":r["raw_attack_label"],"rows":int(r["eligible_rows"])})
    write("raw_attack_support_long.csv",rawsum,["fold","partition","raw_label","rows"])
    ex=[]
    for f in (1,2,3):
        for r in rows: 
            if r["fold"]==f: ex.append({"fold":f,"partition":r["partition"],"excluded_rows":int(r["excluded_rows"]),"assigned_rows":int(r["assigned_rows"]),"excluded_percent":float(r["excluded_percent"])})
    write("containment_exclusion_rates.csv",ex,["fold","partition","excluded_rows","assigned_rows","excluded_percent"])
    fig,axs=plt.subplots(1,2,figsize=(13,5.5)); labels=sorted({r["raw_label"] for r in rawsum}); x=np.arange(len(labels)); w=.24
    for i,f in enumerate((1,2,3)):
        actual=[sum(r["rows"] for r in rawsum if r["fold"]==f and r["partition"]=="inner_validation" and r["raw_label"]==lab) for lab in labels]
        heights=[v if v>0 else 0.7 for v in actual]
        bars=axs[0].bar(x+(i-1)*w,heights,w,label=f"Fold {f}",color=COLORS[i])
        for bar,value in zip(bars,actual):
            if value==0: axs[0].text(bar.get_x()+bar.get_width()/2,0.8,"0",ha="center",va="bottom",fontsize=7,rotation=90)
    axs[0].set_xticks(x,labels,rotation=50,ha="right"); axs[0].set_yscale("log"); axs[0].set_ylabel("Eligible validation attack rows (log scale)"); axs[0].set_title("Raw attack-label validation coverage"); axs[0].legend(frameon=False); axs[0].grid(axis="y",which="both",alpha=.2)
    xx=np.arange(6); labs=[]; rates=[]
    for f in (1,2,3):
        for p in ("inner_fit","inner_validation"):
            e=next(r for r in ex if r["fold"]==f and r["partition"]==p); labs.append(f"F{f} {'fit' if p=='inner_fit' else 'val'}"); rates.append(e["excluded_percent"])
    axs[1].bar(xx,rates,color=[COLORS[f-1] for f in (1,1,2,2,3,3)]); axs[1].set_xticks(xx,labs,rotation=35,ha="right"); axs[1].set_ylabel("Containment exclusions (%)"); axs[1].set_title("Completed-flow boundary exclusions"); axs[1].grid(axis="y",alpha=.2)
    save(fig,"label_coverage_containment","Raw-label Coverage and Containment","raw_attack_support_long.csv","Validation attack-label support and completed-flow containment exclusion rates by rolling-origin fold.","Fold 1 validation includes LDAP and NetBIOS labels absent from its fit; labels remain raw and distinct.","Raw aliases are not resolved here; the folds are not independent and counts are not model generalization evidence.")
    # Cleaning rates in expected per-million units; include overlap caveat.
    clean=[]
    for f in (1,2,3):
        n=int(json.loads(EXEC[f].read_text())["fit_rows_eligible"])
        for r in read(AGG[f]/"feature_cleaning_counts.csv"):
            clean.append({"fold":f,**r,"eligible_fit_rows":n,"events_per_million_fit_rows":1e6*int(r["count"])/n})
    write("cleaning_rates_per_million.csv",clean,["fold","category","feature","count","eligible_fit_rows","events_per_million_fit_rows"])
    cats=sorted({r["category"] for r in clean}); fig,ax=plt.subplots(figsize=(9,5)); x=np.arange(len(cats)); w=.24
    for i,f in enumerate((1,2,3)):
        ax.bar(x+(i-1)*w,[sum(r["events_per_million_fit_rows"] for r in clean if r["fold"]==f and r["category"]==c) for c in cats],w,label=f"Fold {f}",color=COLORS[i])
    ax.set_xticks(x,cats,rotation=15); ax.set_ylabel("Cleaning counter events per million fit rows"); ax.set_title("Cleaning counter rates (category totals overlap)"); ax.legend(frameon=False); ax.grid(axis="y",alpha=.25)
    save(fig,"cleaning_rates","Normalized Feature Cleaning Counters","cleaning_rates_per_million.csv","Per-feature cleaning counters normalized by eligible fit rows.","Fold 2 and Fold 3 missing-feature-cell rates are approximately 70,198.4 and 64,356.6 per million eligible fit rows.","Counter categories can overlap; counts are feature cells/events, not unique affected rows.")
    # Imputation/scaling overview and per-feature rows; exactness, zero variance and scales.
    params=[]
    for f in (1,2,3):
        for r in read(RESULT[f]/"fit_parameters.csv"): params.append({"fold":f,**r})
    write("fold_feature_parameters.csv",params,["fold","feature","median_imputation_value","median_method","median_exact","sample_values_used","valid_fit_values","imputed_fit_values","scaler_center","scaler_scale","variance","zero_variance","scaling_method","scaling_exact"])
    med=[]; zeros=[]
    for f in (1,2,3):
        rs=[r for r in params if r["fold"]==f]; med.append({"fold":f,"features":len(rs),"exact_medians":sum(str(r["median_exact"]).lower()=="true" for r in rs),"approximate_medians":sum(str(r["median_exact"]).lower()!="true" for r in rs),"zero_variance_features":sum(str(r["zero_variance"]).lower()=="true" for r in rs),"min_scale":min(float(r["scaler_scale"]) for r in rs),"max_scale":max(float(r["scaler_scale"]) for r in rs)})
    write("imputation_scaling_summary.csv",med,["fold","features","exact_medians","approximate_medians","zero_variance_features","min_scale","max_scale"])
    fig,axs=plt.subplots(1,2,figsize=(11,4.8)); xx=np.arange(3)
    axs[0].bar(xx,[r["exact_medians"] for r in med],color=COLORS[0],label="Exact"); axs[0].bar(xx,[r["approximate_medians"] for r in med],bottom=[r["exact_medians"] for r in med],color=COLORS[1],label="Approximate"); axs[0].set_xticks(xx,["Fold 1","Fold 2","Fold 3"]); axs[0].set_ylabel("Features of 66"); axs[0].set_title("Median estimation method"); axs[0].legend(frameon=False); axs[0].grid(axis="y",alpha=.2)
    for i,f in enumerate((1,2,3)):
        rs=[r for r in params if r["fold"]==f]; axs[1].scatter([float(r["scaler_scale"]) for r in rs],[i]*len(rs),s=13,alpha=.7,color=COLORS[i],label=f"Fold {f}")
    axs[1].set_xscale("log"); axs[1].set_yticks([0,1,2],["Fold 1","Fold 2","Fold 3"]); axs[1].set_xlabel("Fitted standard scale (log scale)"); axs[1].set_title("Fold-specific scales; zero-variance counts: 0 / 0 / 0"); axs[1].grid(axis="x",which="both",alpha=.2)
    save(fig,"imputation_scaling","Median Estimation and Fold-specific Scaling","imputation_scaling_summary.csv","Median method and fitted standard-scale distributions across independently fit folds.","Fold 1 medians are exact where values exist; primary folds use approximate reservoir medians. Fold-specific scales preserve fit partition provenance.","No fold-specific feature is removed from the common 66-feature schema. Numerical per-feature parameters are supplied in fold_feature_parameters.csv.")
    pivot={f:{r["feature"]:float(r["scaler_scale"]) for r in params if r["fold"]==f} for f in (1,2,3)}
    ranges=[{"feature":name,"fold1_scale":pivot[1][name],"fold2_scale":pivot[2][name],"fold3_scale":pivot[3][name],"max_min_scale_ratio":max(pivot[f][name] for f in (1,2,3))/min(pivot[f][name] for f in (1,2,3))} for name in pivot[1]]
    write("largest_scale_differences.csv",sorted(ranges,key=lambda r:r["max_min_scale_ratio"],reverse=True),["feature","fold1_scale","fold2_scale","fold3_scale","max_min_scale_ratio"])
    top=sorted(ranges,key=lambda r:r["max_min_scale_ratio"],reverse=True)[:15]
    fig,ax=plt.subplots(figsize=(9,7)); y=np.arange(len(top)); ax.barh(y,[r["max_min_scale_ratio"] for r in top],color="#CC79A7"); ax.set_yticks(y,[r["feature"] for r in top],fontsize=8); ax.invert_yaxis(); ax.set_xscale("log"); ax.set_xlabel("Largest / smallest fold-specific scale (log scale)"); ax.set_title("Features with largest scale differences across folds"); ax.grid(axis="x",which="both",alpha=.2)
    save(fig,"scale_differences","Largest Fold-specific Scaling Differences","largest_scale_differences.csv","Fifteen features with the largest range ratio in independently fitted standard scales across the three folds.","The complete per-feature scaling values are retained in fold_feature_parameters.csv; fold-specific fit distributions naturally produce distinct scales.","Ranked by largest-to-smallest scale ratio for display only; this does not select or remove features.")
    # Validation preview diagnostics from existing per-fold summaries.
    prev=[]
    for f in (1,2,3):
        for r in read(AGG[f]/"validation_preview_label_support.csv"): prev.append({"fold":f,**r})
    ext=[]
    for f in (1,2,3):
        for r in read(AGG[f]/"validation_preview_extremes.csv"):
            ext.append({"fold":f,**r})
    write("preview_label_composition.csv",prev,["fold","binary_class","raw_label","rows"])
    write("preview_feature_extremes.csv",ext,["fold","feature","preview_rows","abs_gt_3_count","abs_gt_5_count","abs_gt_10_count","max_abs_standardized"])
    summary=[]
    for f in (1,2,3):
        rs=[r for r in ext if r["fold"]==f]; summary.append({"fold":f,"preview_rows":int(rs[0]["preview_rows"]),"values_gt_3":sum(int(r["abs_gt_3_count"]) for r in rs),"values_gt_5":sum(int(r["abs_gt_5_count"]) for r in rs),"values_gt_10":sum(int(r["abs_gt_10_count"]) for r in rs),"maximum_abs_standardized":max(float(r["max_abs_standardized"]) for r in rs)})
    write("preview_extreme_summary.csv",summary,["fold","preview_rows","values_gt_3","values_gt_5","values_gt_10","maximum_abs_standardized"])
    fig,axs=plt.subplots(1,2,figsize=(12,4.8)); axs[0].bar(np.arange(3),[r["preview_rows"] for r in summary],color=COLORS); axs[0].set_xticks(np.arange(3),["Fold 1","Fold 2","Fold 3"]); axs[0].set_title("Bounded validation preview size"); axs[0].set_ylabel("Rows"); axs[0].grid(axis="y",alpha=.2)
    xx=np.arange(3); w=.24
    for i,key in enumerate(("values_gt_3","values_gt_5","values_gt_10")): axs[1].bar(xx+(i-1)*w,[r[key] for r in summary],w,label=f"|z| > {key.split('_')[2]}",color=("#56B4E9","#E69F00","#D55E00")[i])
    axs[1].set_xticks(xx,["Fold 1","Fold 2","Fold 3"]); axs[1].set_ylabel("Transformed preview values"); axs[1].set_title("Standardized extreme-value counts"); axs[1].legend(frameon=False); axs[1].grid(axis="y",alpha=.2)
    save(fig,"preview_extremes","Bounded Preview Composition and Extremes","preview_extreme_summary.csv","Composition and standardized-value diagnostics in deterministic 5,000-row validation preview prefixes.","Fold 3's preview is overwhelmingly Syn, consistent with its early validation traversal order; preview extremes are fold-specific.","Prefixes are not representative random samples; counts cover 330,000 transformed feature values per fold, not full validation partitions.")
    # Computational comparison, with metric scopes in the table.
    comp=[]
    for f in (1,2,3):
        e=json.loads(EXEC[f].read_text())
        for name,val,scope in [("PBS elapsed seconds",e["job_runtime_seconds"],"entire scheduled job"),("Fit runtime seconds",e["fit_runtime_seconds"],"fit subprocess"),("Preview runtime seconds",e["preview_runtime_seconds"],"preview subprocess"),("Fit scan rows",e["fit_rows_scanned"],"logged full scan"),("Fit rows per second",e["fit_rows_scanned"]/e["fit_runtime_seconds"],"scan rows / fit runtime"),("Fit process peak RSS KiB",e.get("peak_rss_kb_fit_process", "not measured"),"fit process RSS"),("PBS reported memory KiB",e.get("pbs_memory_kib", "not available in retained summary"),"scheduler memory metric"),("Compressed archive bytes",e.get("archive_bytes",e.get("downloaded_archive_bytes","not available")),"downloaded bundle")]: comp.append({"fold":f,"measure":name,"value":val,"scope":scope})
    write("computational_comparison.csv",comp,["fold","measure","value","scope"])
    fig,axs=plt.subplots(1,3,figsize=(16,4.8)); metrics=["PBS elapsed seconds","Fit runtime seconds","Preview runtime seconds"]; xx=np.arange(3); w=.24
    for i,f in enumerate((1,2,3)): axs[0].bar(xx+(i-1)*w,[float(next(r["value"] for r in comp if r["fold"]==f and r["measure"]==m)) for m in metrics],w,label=f"Fold {f}",color=COLORS[i])
    axs[0].set_xticks(xx,["PBS total","Fit","Preview"]); axs[0].set_ylabel("Seconds"); axs[0].set_title("Observed runtimes"); axs[0].legend(frameon=False); axs[0].grid(axis="y",alpha=.2)
    axs[1].bar(["Fold 1","Fold 2","Fold 3"],[float(next(r["value"] for r in comp if r["fold"]==f and r["measure"]=="Fit rows per second")) for f in (1,2,3)],color=COLORS); axs[1].set_ylabel("Logged rows per fit second"); axs[1].set_title("Observed scan throughput"); axs[1].grid(axis="y",alpha=.2)
    fit_rss=[float(next(r["value"] for r in comp if r["fold"]==f and r["measure"]=="Fit process peak RSS KiB"))/1024 for f in (1,2,3)]
    pbs_mem=[]
    for f in (1,2,3):
        v=next(r["value"] for r in comp if r["fold"]==f and r["measure"]=="PBS reported memory KiB")
        pbs_mem.append(float(str(v).lower().replace("kb", ""))/1024 if str(v).lower().endswith("kb") else np.nan)
    xx=np.arange(3); w=.34
    axs[2].bar(xx-w/2,fit_rss,w,label="Fit-process peak RSS",color="#0072B2")
    axs[2].bar(xx+w/2,np.nan_to_num(pbs_mem,nan=0),w,label="PBS reported",color="#E69F00")
    for i,v in enumerate(pbs_mem):
        if np.isnan(v): axs[2].text(i+w/2,2,"n/a",ha="center",va="bottom",rotation=90,fontsize=8)
    axs[2].set_xticks(xx,["Fold 1","Fold 2","Fold 3"]); axs[2].set_ylabel("Memory (MiB)"); axs[2].set_title("Memory scopes (not interchangeable)"); axs[2].legend(frameon=False,fontsize=8); axs[2].grid(axis="y",alpha=.2)
    save(fig,"computational","Runtime Throughput and Memory Scopes","computational_comparison.csv","Observed whole-job and subprocess runtimes, scan throughput, and separate memory metrics.","Combined PBS elapsed time is 2,823 seconds; fit RSS and PBS-reported memory remain separately scoped.","Three runs do not establish linear scalability or constant memory complexity. Excludes queue waiting, previous audits, development, transfer and review.")
    captions="\n".join(f"- **{r['figure_title']}:** {r['suggested_research_paper_caption']} Limitations: {r['limitations']}" for r in figs)
    (DATA/"captions.md").write_text("# Consolidated three-fold figure captions\n\n"+captions+"\n",encoding="utf-8")
    inputs={str(p.relative_to(ROOT)):digest(p) for p in [*EXEC.values(),*(AGG[f]/"partition_row_support.csv" for f in (1,2,3))]}
    (DATA/"provenance.json").write_text(json.dumps({"run_id":RUN,"created_utc":datetime.now(timezone.utc).isoformat(),"input_sha256":inputs,"scope":"saved sanitized aggregates and bounded preview summaries only; no source CSVs","python":sys.version,"numpy":np.__version__,"matplotlib":matplotlib.__version__},indent=2,sort_keys=True)+"\n",encoding="utf-8")
    with INDEX.open("a",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore",lineterminator="\n"); w.writerows(figs)
    print(f"Rendered {len(figs)} consolidated figures in {FIG}; backing CSVs and provenance in {DATA}")
if __name__=="__main__": main()
