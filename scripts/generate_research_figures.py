"""Export report-derived figure data and render paper-ready research figures.

Default mode exports numerical CSVs then uses Matplotlib Agg to create PNG (300
DPI), PDF and SVG. --data-only works without plotting dependencies. This script
reads project reports only; it never opens source CSVs or trains a model.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata
import json
import math
import platform
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIG_ROOT = ROOT / "reports/figures"
PALETTE = {"BENIGN": "#0072B2", "ATTACK": "#D55E00", "Portmap": "#E69F00", "NetBIOS": "#56B4E9", "LDAP": "#009E73", "MSSQL": "#F0E442", "UDP": "#CC79A7", "UDPLag": "#332288", "Syn": "#882255"}
RAW_LABELS = ["Portmap", "NetBIOS", "LDAP", "MSSQL", "UDP", "UDPLag", "Syn"]
SOURCES = {
    "split": "reports/dataset/phase2/split_audit_binary_v1_20261128_001/binary_split_audit.json",
    "temporal": "reports/dataset/phase1/temporal_labels_nov03_20261128_001/temporal_label_blocks.csv",
    "eda": "reports/dataset/phase3/eda_binary_train_20261128_001/training_eda.json",
    "eda_features": "reports/dataset/phase3/eda_binary_train_20261128_001/training_feature_summary.csv",
    "quality": "reports/dataset/phase3/feature_quality_audit_v1_20261201_001/feature_quality_audit.json",
    "quality_features": "reports/dataset/phase3/feature_quality_audit_v1_20261201_001/feature_quality_summary.csv",
    "feature_decisions": "reports/dataset/phase3/eda_binary_train_20261128_001/feature_decision_table.csv",
    "rejected_cutoff": "reports/dataset/phase5/internal_split_candidate_20261202.json",
    "folds": "reports/dataset/phase5/rolling_origin_candidates_20261202/fold_candidates.json",
}


def read_json(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8-sig"))


def read_csv(rel: str) -> list[dict]:
    with (ROOT / rel).open("r", newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader(); writer.writerows(rows)


def export_data(run_id: str) -> tuple[Path, dict]:
    data_dir = FIG_ROOT / "data" / run_id
    if data_dir.exists():
        raise FileExistsError(f"Refusing to overwrite existing figure-data directory: {data_dir}")
    data_dir.mkdir(parents=True)
    split = read_json(SOURCES["split"])
    temporal = read_csv(SOURCES["temporal"])
    train_eda = read_json(SOURCES["eda"])
    quality_json = read_json(SOURCES["quality"])
    quality_rows = read_csv(SOURCES["quality_features"])
    feature_summary = read_csv(SOURCES["eda_features"])
    decision_rows = read_csv(SOURCES["feature_decisions"])
    rejected = read_json(SOURCES["rejected_cutoff"])
    folds = read_json(SOURCES["folds"])

    selected_temporal = [r for r in temporal if r["scope"] == "ALL" and r["bucket_start_utc"].startswith("2018-11-03") and r["bucket_start_utc"] < "2018-11-03 15:55:00"]
    temporal_rows = []
    for row in selected_temporal:
        counts = json.loads(row["raw_label_counts_json"])
        temporal_rows.append({"bucket_start_utc": row["bucket_start_utc"], "rows": int(row["rows_with_valid_timestamp"]), "benign": int(row["benign_rows"]), "attack": int(row["attack_rows"]), **{label: int(counts.get(label, 0)) for label in RAW_LABELS}})
    write_csv(data_dir / "november_temporal_counts.csv", ["bucket_start_utc", "rows", "benign", "attack", *RAW_LABELS], temporal_rows)

    split_rows = []
    raw_rows = []
    for split_id, item in split["splits"].items():
        raw = item.get("raw_label_counts", {})
        split_rows.append({"split": split_id, "rows": item["assigned_rows"], "benign": item["benign_rows"], "attack": item["attack_rows"], "unresolved": item["unresolved_label_rows"], "role": "descriptive locked holdout; never tuning" if split_id == "test" else "Protocol A development"})
        for label, count in raw.items():
            raw_rows.append({"split": split_id, "raw_label": label, "rows": count, "role": "descriptive locked holdout; never tuning" if split_id == "test" else "Protocol A development"})
    write_csv(data_dir / "binary_split_distribution.csv", ["split", "rows", "benign", "attack", "unresolved", "role"], split_rows)
    write_csv(data_dir / "raw_label_by_split.csv", ["split", "raw_label", "rows", "role"], raw_rows)
    group_counts = []
    for split_id in ("train", "validation", "test"):
        item = split["splits"][split_id]
        group = "November 3" if split_id != "test" else "December 1 (descriptive locked holdout)"
        group_counts.extend([{"dataset_group": group, "class": "BENIGN", "rows": item["benign_rows"]}, {"dataset_group": group, "class": "ATTACK", "rows": item["attack_rows"]}])
    write_csv(data_dir / "dataset_group_class_counts.csv", ["dataset_group", "class", "rows"], group_counts)

    cutoff = rejected["candidate"] if "candidate" in rejected else rejected
    rejected_rows = [{"candidate_cutoff_utc": "2018-11-03T11:35:00+00:00", "fit_rows": cutoff.get("fit_rows", 18602481), "validation_rows": cutoff.get("validation_rows", 1754265), "fit_fraction": cutoff.get("fit_fraction", 0.91382), "validation_fraction": cutoff.get("validation_fraction", 0.08618), "validation_raw_labels": "BENIGN;Syn", "status": "rejected; aggregate-only candidate"}]
    # The previous candidate report has varied schemas across revisions. Preserve its
    # authoritative exact counts if present, otherwise use the recorded Phase 5 values.
    cand = rejected.get("candidate", rejected)
    for key, field in (("fit", "fit_rows"), ("validation", "validation_rows")):
        if isinstance(cand.get(key), dict):
            rejected_rows[0][field] = cand[key].get("rows", rejected_rows[0][field])
    write_csv(data_dir / "rejected_1135_cutoff.csv", list(rejected_rows[0]), rejected_rows)

    fold_rows = []
    coverage_rows = []
    union_rows = []
    for candidate in folds["candidates"]:
        for fold in candidate["folds"]:
            fold_rows.append({
                "candidate_id": candidate["candidate_id"], "fold_id": fold["fold_id"],
                "fit_start_utc": fold["fit_interval_utc"]["start_inclusive"], "fit_end_utc": fold["fit_interval_utc"]["end_exclusive"],
                "fit_rows": fold["fit"]["rows"], "fit_benign": fold["fit"]["benign"], "fit_attack": fold["fit"]["attack"], "fit_pct_original_train": fold["fit"]["pct_of_original_november_train"],
                "embargo_start_utc": fold["embargo_interval_utc"]["start_inclusive"], "embargo_end_utc": fold["embargo_interval_utc"]["end_exclusive"], "embargo_rows": fold["embargo"]["rows"],
                "validation_start_utc": fold["validation_interval_utc"]["start_inclusive"], "validation_end_utc": fold["validation_interval_utc"]["end_exclusive"],
                "validation_rows": fold["validation"]["rows"], "validation_benign": fold["validation"]["benign"], "validation_attack": fold["validation"]["attack"], "validation_pct_original_train": fold["validation"]["pct_of_original_november_train"],
                "validation_only_attack_types": ";".join(fold["validation_only_attack_types"]), "attack_types_absent_from_validation": ";".join(fold["attack_types_absent_from_validation"]),
            })
            for label in RAW_LABELS:
                count = fold["validation"]["raw_label_counts"].get(label, 0)
                coverage_rows.append({"candidate_id": candidate["candidate_id"], "fold_id": fold["fold_id"], "raw_attack_label": label, "validation_rows": count, "present": int(count > 0)})
        for label in RAW_LABELS:
            union_rows.append({"candidate_id": candidate["candidate_id"], "raw_attack_label": label, "validation_rows": candidate["validation_union"]["raw_label_counts"].get(label, 0), "present": int(label in candidate["validation_union"]["attack_types_covered"])})
    write_csv(data_dir / "fold_summary.csv", list(fold_rows[0]), fold_rows)
    write_csv(data_dir / "fold_attack_coverage.csv", ["candidate_id", "fold_id", "raw_attack_label", "validation_rows", "present"], coverage_rows)
    write_csv(data_dir / "fold_union_attack_coverage.csv", ["candidate_id", "raw_attack_label", "validation_rows", "present"], union_rows)

    # Quality counts are streamed summaries already on disk; aggregate by feature.
    by_feature: dict[str, dict] = {}
    rate_rows = []
    negative_rows = []
    for row in quality_rows:
        feature = row["feature"].strip()
        klass = row["class"]
        if row.get("section") == "rate":
            infinities = int(row["positive_infinity_count"]) + int(row["negative_infinity_count"])
            rate_rows.append({"feature": feature, "class": klass, "positive_infinity": int(row["positive_infinity_count"]), "negative_infinity": int(row["negative_infinity_count"]), "total_infinite": infinities, "rows": int(row["rows"])})
        negatives = int(row.get("negative_finite_count", 0))
        negative_rows.append({"feature": feature, "class": klass, "negative_finite_count": negatives, "rows": int(row.get("rows", 0))})
    write_csv(data_dir / "rate_infinities.csv", ["feature", "class", "positive_infinity", "negative_infinity", "total_infinite", "rows"], rate_rows)
    write_csv(data_dir / "negative_values_by_feature.csv", ["feature", "class", "negative_finite_count", "rows"], negative_rows)
    write_csv(data_dir / "feature_quality_summary.csv", list(feature_summary[0]), feature_summary)

    # Feature counts are derived from the report's explicit candidate/status table.
    feature_names = {r.get("feature_name", "").strip() for r in decision_rows if r.get("feature_name", "").strip()}
    excluded = {r.get("feature_name", "").strip() for r in decision_rows if r.get("decision_status", "").startswith("Approved Protocol A exclusion")}
    before = len(feature_names)
    after = before - len(excluded)
    feature_reduction = [{"stage": "candidate features after metadata separation", "feature_count": before}, {"stage": "eligible Protocol A binary candidates after 16 approved exclusions", "feature_count": after}]
    write_csv(data_dir / "feature_count_reduction.csv", ["stage", "feature_count"], feature_reduction)
    structure_rows = []
    for row in decision_rows:
        compared = row.get("duplicate_rows_compared", "")
        if row.get("global_constancy", "").startswith("Yes") or compared not in ("", "0", "Not in focused audit"):
            structure_rows.append({
                "feature_name": row.get("feature_name", "").strip(),
                "global_constancy": row.get("global_constancy", ""),
                "decision_status": row.get("decision_status", ""),
                "duplicate_rows_compared": compared,
                "duplicate_exact_match_rows": row.get("duplicate_exact_match_rows", ""),
                "duplicate_mismatch_rows": row.get("duplicate_mismatch_rows", ""),
            })
    write_csv(data_dir / "constant_duplicate_feature_summary.csv", ["feature_name", "global_constancy", "decision_status", "duplicate_rows_compared", "duplicate_exact_match_rows", "duplicate_mismatch_rows"], structure_rows)

    render_config = {
        "backend": "Agg", "formats": ["png", "pdf", "svg"], "png_dpi": 300,
        "figure_size_policy": "per-figure explicit inches", "palette": PALETTE,
    }
    metadata = {
        "run_id": run_id, "source_reports": SOURCES,
        "created_at_local": datetime.now().astimezone().isoformat(),
        "python_version": platform.python_version(),
        "plotting_library_versions": {
            name: importlib.metadata.version(name)
            for name in ("matplotlib", "seaborn", "numpy", "pandas")
            if importlib.metadata.packages_distributions().get(name.replace("-", "_")) or name == "matplotlib"
            if any(dist.metadata.get("Name", "").lower() == name for dist in importlib.metadata.distributions())
        },
        "render_config": render_config,
        "render_config_sha256": hashlib.sha256(json.dumps(render_config, sort_keys=True).encode("utf-8")).hexdigest(),
        "dataset_partition_ids": ["protocol_a_binary_train_20261128_001", "protocol_a_binary_validation_20261128_001", "protocol_a_december_test_locked_descriptive"],
        "random_seeds": "not applicable; report-derived charts use no random sampling",
        "script_path": "scripts/generate_research_figures.py",
        "source_data_csvs_read": False, "december_source_accessed": False,
        "december_aggregate_use": "descriptive historical split totals only; excluded from Protocol A fold selection",
        "figure_data_exports": sorted(path.name for path in data_dir.glob("*.csv")),
        "plotting_dependency": "Matplotlib required for publication-format rendering; export still works without it",
        "feature_quality_limitations": ["Do not use the feature-quality audit's invalid min_seg_size_forward backward-packet association.", "Feature-level negative counts are diagnostics; no relationship is inferred from them."],
    }
    (data_dir / "provenance.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return data_dir, {"split": split, "temporal": temporal_rows, "folds": folds, "quality": quality_json, "quality_rows": quality_rows, "feature_summary": feature_summary, "reduction": feature_reduction, "rejected": rejected_rows}


def render(run_id: str, data_dir: Path, bundle: dict) -> int:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.colors import ListedColormap
    except ImportError as exc:
        raise RuntimeError("Matplotlib is unavailable. Numerical data were exported; rerun without --data-only in an environment with matplotlib.") from exc

    matplotlib.rcParams.update({"figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white", "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 11, "axes.labelsize": 9, "legend.fontsize": 8, "svg.fonttype": "none", "pdf.fonttype": 42})
    temporal = bundle["temporal"]
    fold_doc = bundle["folds"]
    specs = [
        ("phase1_dataset_profile", "dataset_class_imbalance", "Dataset class balance by partition", "Protocol A development counts and descriptive locked holdout counts"),
        ("phase1_dataset_profile", "raw_label_distribution", "Raw label distribution by partition", "Raw labels preserved; December values descriptive only"),
        ("phase1_dataset_profile", "dataset_group_distribution", "Dataset-group class distribution", "November development and descriptive December aggregate"),
        ("phase1_dataset_profile", "november_raw_labels_over_time", "November raw-label counts over time", "November 3, five-minute buckets; aggregate report"),
        ("phase2_binary_split", "november_binary_classes_over_time", "November BENIGN and ATTACK counts over time", "November 3 outer training window; five-minute buckets"),
        ("phase5_preprocessing", "rejected_1135_cutoff", "Rejected single-cutoff split at 11:35 UTC", "Cutoff rejected: validation contains only BENIGN and Syn"),
        ("phase5_preprocessing", "rolling_origin_fold_timelines", "Provisional rolling-origin fold timelines", "Intervals provisional; one-block embargo is not an independence guarantee"),
        ("phase5_preprocessing", "fold_binary_support", "Binary class support per provisional fold", "Aggregate rows; not a training result"),
        ("phase5_preprocessing", "raw_attack_coverage_heatmap", "Raw attack-label validation coverage", "Presence across candidate folds; blank support is not imputed"),
        ("phase5_preprocessing", "validation_union_coverage", "Raw attack labels in validation unions", "Unique rows across non-overlapping validation intervals"),
        ("phase3_eda", "constant_duplicate_feature_summary", "Constant and duplicate feature summary", "Training-only Phase 3 report; duplicate column audit"),
        ("phase3_eda", "feature_quality_invalid_counts", "Selected feature-quality counts", "Training-only Phase 3 report; invalid min_seg relationship excluded"),
        ("phase3_eda", "rate_infinities", "Infinite flow-rate values", "Exact Phase 3 training counts; no source reread"),
        ("phase3_eda", "negative_feature_values", "Negative finite values in audited features", "Diagnostic counts only; no causal relationship inferred"),
        ("phase5_preprocessing", "feature_count_reduction", "Protocol A candidate-feature reduction", "82 candidates to 66 eligible features after approved exclusions"),
    ]
    paths = []
    def save(fig, phase, slug, caption, finding, limitation):
        phase_dir = FIG_ROOT / phase / run_id
        phase_dir.mkdir(parents=True, exist_ok=True)
        base = phase_dir / f"{run_id}_{slug}"
        for ext in ("png", "pdf", "svg"):
            fig.savefig(str(base) + "." + ext, dpi=300 if ext == "png" else None, bbox_inches="tight")
        paths.append({"figure_id": f"{run_id}_{slug}", "figure_title": slug.replace("_", " ").title(), "development_phase": phase, "evaluation_protocol": "Protocol A / aggregate descriptive" if phase != "phase1_dataset_profile" else "Dataset profile; December descriptive only", "experiment_or_run_id": run_id, "dataset_partition": "existing aggregate reports", "source_report_or_metrics_file": ";".join(SOURCES.values()), "plotting_script": "scripts/generate_research_figures.py", "figure_file_paths": ";".join(str(base) + "." + ext for ext in ("png", "pdf", "svg")), "suggested_research_paper_caption": caption, "relevant_findings": finding, "limitations": limitation, "status": "exploratory"})
        plt.close(fig)

    # Dataset class imbalance (log counts retain the rare BENIGN bars visibly).
    split_doc = bundle["split"]["splits"]
    names = ["November train", "November validation", "December test\n(descriptive, locked)"]
    benign = [split_doc[k]["benign_rows"] for k in ("train", "validation", "test")]
    attack = [split_doc[k]["attack_rows"] for k in ("train", "validation", "test")]
    fig, ax = plt.subplots(figsize=(6.5, 3.4)); x = range(3); w = .36
    ax.bar([i-w/2 for i in x], benign, w, label="BENIGN", color=PALETTE["BENIGN"])
    ax.bar([i+w/2 for i in x], attack, w, label="ATTACK", color=PALETTE["ATTACK"])
    ax.set_yscale("log"); ax.set_xticks(list(x), names); ax.set_ylabel("Rows (log scale)"); ax.set_title("Binary class counts by partition"); ax.legend(frameon=False); ax.grid(axis="y", alpha=.2)
    save(fig, "phase1_dataset_profile", "dataset_class_imbalance", specs[0][3], "All reported partitions contain a strong class imbalance.", "December test counts are shown descriptively and were not used in fold design.")

    raw_by_split = {}
    # Reconstruct directly from the split report's raw-label maps.
    raw_map = {s: bundle["split"]["splits"][s]["raw_label_counts"] for s in ("train", "validation", "test")}
    all_labels = sorted(set().union(*(set(m) for m in raw_map.values())))
    fig, ax = plt.subplots(figsize=(7.2, 4.2)); y = list(range(len(all_labels))); height=.24
    for j, split_id in enumerate(("train", "validation", "test")):
        vals = [raw_map[split_id].get(label, 0) for label in all_labels]
        ax.barh([i+(j-1)*height for i in y], vals, height, label={"train":"Nov train", "validation":"Nov validation", "test":"Dec test (descriptive)"}[split_id])
    ax.set_xscale("log"); ax.set_yticks(y, all_labels); ax.invert_yaxis(); ax.set_xlabel("Rows (log scale)"); ax.set_title("Raw label counts by partition"); ax.legend(frameon=False); ax.grid(axis="x", alpha=.2)
    save(fig, "phase1_dataset_profile", "raw_label_distribution", specs[1][3], "Raw labels differ across November development and December evaluation captures.", "December is shown descriptively only; label aliases are not reconciled here.")

    group_rows=read_csv(f"reports/figures/data/{run_id}/dataset_group_class_counts.csv")
    group_counts=Counter()
    for row in group_rows: group_counts[(row["dataset_group"],row["class"])]+=int(row["rows"])
    group_names=["November 3", "December 1\n(descriptive, locked)"]
    fig,ax=plt.subplots(figsize=(6.5,3.4)); gx=range(2); gw=.36
    for j,klass in enumerate(("BENIGN","ATTACK")):
        vals=[group_counts[("November 3",klass)],group_counts[("December 1 (descriptive locked holdout)",klass)]]
        ax.bar([i+(j-.5)*gw for i in gx],vals,gw,label=klass,color=PALETTE[klass])
    ax.set_yscale("log"); ax.set_xticks(list(gx),group_names); ax.set_ylabel("Rows (log scale)"); ax.set_title("Class counts by capture group"); ax.legend(frameon=False); ax.grid(axis="y",alpha=.2)
    save(fig,"phase1_dataset_profile","dataset_group_distribution",specs[2][3],"November and December capture groups have distinct class totals.","December counts are descriptive only and were not used for Protocol A decisions.")

    xs = list(range(len(temporal))); times = [datetime.fromisoformat(r["bucket_start_utc"]).replace(tzinfo=None) for r in temporal]
    fig, ax = plt.subplots(figsize=(7.2, 4.1))
    for label in RAW_LABELS:
        vals = [r[label] for r in temporal]
        ax.plot(times, [v if v else math.nan for v in vals], label=label, color=PALETTE[label], linewidth=1.15)
    ax.set_yscale("log"); ax.set_ylabel("Rows per 5-minute block (log scale)"); ax.set_xlabel("Timestamp (parser convention UTC)"); ax.set_title("November raw-label counts over time"); ax.legend(ncol=4, frameon=False); ax.grid(alpha=.2); fig.autofmt_xdate()
    save(fig, "phase1_dataset_profile", "november_raw_labels_over_time", specs[3][3], "Attack labels occupy distinct temporal blocks, motivating grouped temporal validation.", "Counts are aggregate buckets; source timestamps carry no explicit timezone offset.")

    fig, ax = plt.subplots(figsize=(7.2, 3.6)); ax.plot(times, [r["benign"] if r["benign"] else math.nan for r in temporal], color=PALETTE["BENIGN"], label="BENIGN")
    ax.plot(times, [r["attack"] if r["attack"] else math.nan for r in temporal], color=PALETTE["ATTACK"], label="ATTACK")
    ax.set_yscale("log"); ax.set_ylabel("Rows per 5-minute block (log scale)"); ax.set_xlabel("Timestamp (parser convention UTC)"); ax.set_title("Binary class support over November time"); ax.legend(frameon=False); ax.grid(alpha=.2); fig.autofmt_xdate()
    save(fig, "phase2_binary_split", "november_binary_classes_over_time", specs[4][3], "Five-minute temporal buckets have sharply changing class support.", "Aggregated from the existing November report; not a row-level plot.")

    cut = datetime.fromisoformat("2018-11-03T11:35:00+00:00").replace(tzinfo=None)
    fig, ax = plt.subplots(figsize=(7.2,3.6)); ax.stackplot(times, [r["benign"] for r in temporal], [r["attack"] for r in temporal], labels=["BENIGN","ATTACK"], colors=[PALETTE["BENIGN"], PALETTE["ATTACK"]], alpha=.8)
    ax.axvline(cut, color="#111111", linestyle="--", linewidth=1.5, label="Rejected 11:35 cutoff"); ax.axvspan(cut, datetime.fromisoformat("2018-11-03T15:55:00+00:00").replace(tzinfo=None), color="#999999", alpha=.12, label="Candidate validation tail")
    ax.set_yscale("log"); ax.set_ylabel("Rows per 5-minute block (log scale)"); ax.set_xlabel("Timestamp (parser convention UTC)"); ax.set_title("Rejected single chronological cutoff at 11:35"); ax.legend(frameon=False,ncol=2); ax.grid(alpha=.2); fig.autofmt_xdate()
    save(fig, "phase5_preprocessing", "rejected_1135_cutoff", specs[5][3], "The 11:35 cutoff leaves a validation tail with only BENIGN and Syn.", "Candidate-derived from aggregates; cutoff rejected and not frozen.")

    candidate_colors = {"coverage_priority_3fold":"#0072B2", "larger_initial_fit_3fold":"#D55E00"}
    cands = fold_doc["candidates"]
    fig, axes = plt.subplots(len(cands), 1, figsize=(7.2, 2.4*len(cands)), sharex=True)
    if len(cands) == 1: axes=[axes]
    for ax,cand in zip(axes,cands):
        for i,fold in enumerate(cand["folds"]):
            fs=datetime.fromisoformat(fold["fit_interval_utc"]["start_inclusive"]).replace(tzinfo=None); fe=datetime.fromisoformat(fold["fit_interval_utc"]["end_exclusive"]).replace(tzinfo=None)
            es=datetime.fromisoformat(fold["embargo_interval_utc"]["start_inclusive"]).replace(tzinfo=None); ee=datetime.fromisoformat(fold["embargo_interval_utc"]["end_exclusive"]).replace(tzinfo=None)
            vs=datetime.fromisoformat(fold["validation_interval_utc"]["start_inclusive"]).replace(tzinfo=None); ve=datetime.fromisoformat(fold["validation_interval_utc"]["end_exclusive"]).replace(tzinfo=None)
            y=len(cand["folds"])-1-i
            ax.barh(y,(fe-fs).total_seconds()/86400,left=fs,height=.55,color="#0072B2",label="Fit" if i==0 else None)
            ax.barh(y,(ee-es).total_seconds()/86400,left=es,height=.55,color="#999999",label="5-minute minimum embargo" if i==0 else None)
            ax.barh(y,(ve-vs).total_seconds()/86400,left=vs,height=.55,color="#D55E00",label="Validation" if i==0 else None)
        role_names=["Fold 1 (stress)","Fold 2 (primary)","Fold 3 (primary)"]
        ax.set_yticks(range(len(cand["folds"])),role_names[:len(cand["folds"])]); ax.set_title(cand["candidate_id"].replace("_"," ")+" — provisional"); ax.grid(axis="x",alpha=.2)
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,frameon=False,ncol=3,loc="upper center",bbox_to_anchor=(.5,1.015))
    axes[-1].set_xlabel("November 3 timestamp (parser convention UTC)"); fig.tight_layout(rect=(0,0,1,.91))
    save(fig,"phase5_preprocessing","rolling_origin_fold_timelines",specs[6][3],"Three rolling-origin candidates retain chronological ordering and disjoint validation intervals.","All intervals provisional; the 5-minute embargo does not establish independence.")

    cand = cands[0]
    folds = cand["folds"]
    fig, ax = plt.subplots(figsize=(7.2,5.4)); rowlabels=[]; y0=0
    for i,fold in enumerate(folds):
        for part in ("fit","validation"):
            d=fold[part]
            for klass, color, count in (("BENIGN",PALETTE["BENIGN"],d["benign"]),("ATTACK",PALETTE["ATTACK"],d["attack"])):
                ax.barh(y0,count,height=.72,color=color,label=klass if y0==0 else None)
                role = "stress" if i == 0 else "primary"
                rowlabels.append(f"Fold {i+1} {part} · {klass} ({role})"); y0+=1
    ax.set_xscale("log"); ax.set_yticks(range(len(rowlabels)),rowlabels); ax.invert_yaxis(); ax.set_xlabel("Rows (log scale)"); ax.set_title("Binary support; Folds 2–3 are primary model-selection folds"); ax.legend(frameon=False); ax.grid(axis="x",alpha=.2)
    save(fig,"phase5_preprocessing","fold_binary_support",specs[7][3],"Both binary classes are present in each proposed fit and validation interval.","Fold 1 has only 5,167 fit rows and needs special interpretation.")

    cov_rows=[]
    for cand0 in cands:
        for fold in cand0["folds"]:
            for label in RAW_LABELS: cov_rows.append((cand0["candidate_id"],fold["fold_id"],label,int(fold["validation"]["raw_label_counts"].get(label,0))))
    names=[f"{c['candidate_id']} / F{i+1}" for c in cands for i in range(len(c["folds"]))]
    mat=[[next((n for cid,fid,l,n in cov_rows if cid==c["candidate_id"] and fid==fold["fold_id"] and l==label),0) for label in RAW_LABELS] for c in cands for fold in c["folds"]]
    binary=[[int(v>0) for v in row] for row in mat]
    fig,ax=plt.subplots(figsize=(7.2,4.8)); ax.imshow(binary,aspect="auto",cmap=ListedColormap(["#F0F0F0","#009E73"]),vmin=0,vmax=1)
    ax.set_xticks(range(len(RAW_LABELS)),RAW_LABELS); ax.set_yticks(range(len(names)),names); ax.set_title("Raw attack-label validation coverage (present / absent)")
    for i,row in enumerate(mat):
        for j,v in enumerate(row):
            if v: ax.text(j,i,f"{v:,}",ha="center",va="center",fontsize=7,color="#111111")
    save(fig,"phase5_preprocessing","raw_attack_coverage_heatmap",specs[8][3],"The coverage-priority candidate places all seven raw November attack labels in the validation union.","Label presence counts are aggregate report values; tiny counts may not support stable per-label metrics.")

    union = fold_doc["candidates"]
    fig,ax=plt.subplots(figsize=(7.2,4.0)); y=range(len(RAW_LABELS)); h=.34
    for k,cand0 in enumerate(union):
        counts=[cand0["validation_union"]["raw_label_counts"].get(l,0) for l in RAW_LABELS]
        ax.barh([i+(k-.5)*h for i in y],counts,h,label=cand0["candidate_id"].replace("_"," "))
    ax.set_xscale("log"); ax.set_yticks(list(y),RAW_LABELS); ax.invert_yaxis(); ax.set_xlabel("Unique validation rows across folds (log scale)"); ax.set_title("Raw-label support in validation unions"); ax.legend(frameon=False); ax.grid(axis="x",alpha=.2)
    save(fig,"phase5_preprocessing","validation_union_coverage",specs[9][3],"The coverage-priority design covers seven labels; the larger-fit alternative covers six and omits Portmap.","UDP-lag has very low support in the November aggregate; raw-label coverage is diagnostic in binary evaluation.")

    structure=read_csv(f"reports/figures/data/{run_id}/constant_duplicate_feature_summary.csv")
    constants=[row for row in structure if row["global_constancy"].startswith("Yes") and row["feature_name"]!="SimillarHTTP"]
    duplicates=[row for row in structure if row["duplicate_rows_compared"] not in ("", "0", "Not in focused audit")]
    fig,axes=plt.subplots(1,2,figsize=(8.5,4.6),gridspec_kw={"width_ratios":[1.2,1]})
    ax=axes[0]; ax.axis("off"); ax.set_title(f"{len(constants)} verified constant exclusions",pad=10)
    names=[r["feature_name"] for r in constants]
    split_at=(len(names)+1)//2
    ax.text(.02,.94,"\n".join(names[:split_at]),va="top",ha="left",fontsize=9,linespacing=1.5,transform=ax.transAxes)
    ax.text(.52,.94,"\n".join(names[split_at:]),va="top",ha="left",fontsize=9,linespacing=1.5,transform=ax.transAxes)
    ax=axes[1]; ax.axis("off"); ax.set_title("Exact duplicate-column audit",pad=10)
    if duplicates:
        r=duplicates[0]
        summary=(f"{r['feature_name']}\n\n"
                 f"Compared: {int(r['duplicate_rows_compared']):,} training rows\n"
                 f"Exact matches: {int(r['duplicate_exact_match_rows']):,}\n"
                 f"Mismatches: {int(r['duplicate_mismatch_rows']):,}")
    else:
        summary="No exact duplicate comparison is recorded."
    ax.text(.04,.92,summary,va="top",ha="left",fontsize=11,linespacing=1.7,transform=ax.transAxes)
    fig.suptitle("Protocol A training feature structure",y=.98); fig.tight_layout(rect=(0,0,1,.94))
    save(fig,"phase3_eda","constant_duplicate_feature_summary",specs[10][3],"Twelve approved constant exclusions are distinguished from the exact duplicate forward-header column.","SimillarHTTP is excluded separately; the duplicate comparison is limited to reported training rows.")

    qrows=bundle["quality_rows"]
    totals=Counter()
    for row in qrows:
        feat=row["feature"].strip()
        if feat=="min_seg_size_forward": continue  # avoid the invalid packet-direction relationship
        for fld in ("missing_count","positive_infinity_count","negative_infinity_count","negative_finite_count"):
            if fld in row: totals[(feat,fld)]+=int(row[fld])
    topneg=sorted(((feat,n) for (feat,fld),n in totals.items() if fld=="negative_finite_count" and n>0),key=lambda x:x[1],reverse=True)[:15]
    fig,ax=plt.subplots(figsize=(7.2,4.8)); ax.barh([x[0] for x in topneg[::-1]],[x[1] for x in topneg[::-1]],color="#CC79A7"); ax.set_xlabel("Negative finite values (BENIGN + ATTACK)" ); ax.set_title("Most frequent negative values in audited features"); ax.grid(axis="x",alpha=.2)
    save(fig,"phase3_eda","negative_feature_values",specs[13][3],"Negative counts vary substantially across audited training features.","min_seg_size_forward excluded from this association view; counts are diagnostics and not row-unique across features.")

    rate=[r for r in qrows if r.get("section")=="rate"]
    ratefeatures=sorted(set(r["feature"].strip() for r in rate))
    fig,ax=plt.subplots(figsize=(6.5,3.6)); x=range(len(ratefeatures)); w=.32
    for idx,klass in enumerate(("BENIGN","ATTACK")):
        vals=[]
        for feat in ratefeatures:
            vals.append(sum(int(r["positive_infinity_count"])+int(r["negative_infinity_count"]) for r in rate if r["feature"].strip()==feat and r["class"]==klass))
        ax.bar([i+(idx-.5)*w for i in x],vals,w,label=klass,color=PALETTE[klass])
    ax.set_xticks(list(x),ratefeatures); ax.set_yscale("log"); ax.set_ylabel("Infinite values (log scale)"); ax.set_title("Infinite values in flow-rate features"); ax.legend(frameon=False); ax.grid(axis="y",alpha=.2)
    save(fig,"phase3_eda","rate_infinities",specs[12][3],"Infinite flow-rate values are concentrated in ATTACK rows.","Counts are from the focused training-only quality audit; infinities are not equivalent to unique affected rows.")

    # Compact binary feature-quality count summary without claiming unlike counts are comparable.
    fig,ax=plt.subplots(figsize=(6.5,3.7)); cats=["Missing","Positive infinity","Negative infinity","Negative finite"]
    values=[]
    for cat,field in zip(cats,("missing_count","positive_infinity_count","negative_infinity_count","negative_finite_count")):
        values.append(sum(int(r.get(field,0)) for r in qrows if r["feature"].strip()!="min_seg_size_forward"))
    ax.bar(cats,values,color=["#56B4E9","#E69F00","#D55E00","#CC79A7"]); ax.set_yscale("log"); ax.set_ylabel("Feature/class counts (log scale)"); ax.set_title("Audited training feature-quality event counts"); ax.tick_params(axis="x",rotation=15); ax.grid(axis="y",alpha=.2)
    save(fig,"phase3_eda","feature_quality_invalid_counts",specs[11][3],"The quality audit records missing, infinite and negative feature observations.","Feature-level counts can count a row multiple times; min_seg_size_forward excluded from relationship-based interpretation.")

    red=bundle["reduction"]
    fig,ax=plt.subplots(figsize=(5.5,3.2)); ax.bar([r["stage"] for r in red],[r["feature_count"] for r in red],color=["#0072B2","#009E73"]); ax.set_ylabel("Feature count"); ax.set_ylim(0,90); ax.set_title("Protocol A candidate feature reduction"); ax.tick_params(axis="x",rotation=12); ax.grid(axis="y",alpha=.2)
    save(fig,"phase5_preprocessing","feature_count_reduction",specs[14][3],"Approved exclusions reduce the candidate feature set from 82 to 66.","The approved cleaning decisions apply only to Protocol A.")

    index_path=FIG_ROOT/"FIGURE_INDEX.csv"
    fields=["figure_id","figure_title","development_phase","evaluation_protocol","experiment_or_run_id","dataset_partition","source_report_or_metrics_file","plotting_script","figure_file_paths","suggested_research_paper_caption","relevant_findings","limitations","status"]
    existing=[]
    if index_path.exists():
        existing=read_csv(str(index_path.relative_to(ROOT)))
    known={r.get("figure_id") for r in existing}
    additions=[r for r in paths if r["figure_id"] not in known]
    index_path.parent.mkdir(parents=True,exist_ok=True)
    write_csv(index_path,fields,existing+additions)
    print(f"Rendered {len(paths)} figures; indexed {len(additions)} new entries in {index_path}")
    return len(paths)


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id",default=datetime.now().strftime("%Y%m%d_%H%M%S"),help="Unique versioned run ID; output is never overwritten")
    parser.add_argument("--data-only",action="store_true",help="Export reusable CSV/JSON numerical data without Matplotlib")
    args=parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+",args.run_id): parser.error("run-id may contain only letters, numbers, underscore and hyphen")
    data_dir,bundle=export_data(args.run_id)
    print(f"Exported report-derived numerical inputs to {data_dir}")
    if args.data_only:
        print("Plot rendering skipped by --data-only; no figure outputs are claimed.")
        return 0
    try:
        render(args.run_id,data_dir,bundle)
    except RuntimeError as exc:
        print(str(exc),file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
