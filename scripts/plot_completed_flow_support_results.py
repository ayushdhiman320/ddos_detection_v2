#!/usr/bin/env python3
"""Render Phase 5 figures from completed aggregate audit reports only.

This plotting utility never reads source dataset files. It creates a new,
versioned figure run and refuses to overwrite existing output directories.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FIGURE_HEADERS = ["figure_id", "figure_title", "development_phase", "evaluation_protocol", "experiment_or_run_id", "dataset_partition", "source_report_or_metrics_file", "plotting_script", "figure_file_paths", "suggested_research_paper_caption", "relevant_findings", "limitations", "status"]
FOLDS = ["coverage_priority_3fold-fold-1", "coverage_priority_3fold-fold-2", "coverage_priority_3fold-fold-3"]
PARTS = ["inner_fit", "inner_validation", "outer_validation"]
FOLD_ROLES = {FOLDS[0]: "F1 stress", FOLDS[1]: "F2 primary", FOLDS[2]: "F3 primary"}
COLORS = {"before": "#8c8c8c", "after": "#0072B2", "benign": "#009E73", "attack": "#D55E00", "start": "#CC79A7", "end": "#0072B2", "both": "#E69F00"}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def save_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-dir", default="reports/dataset/phase5/completed_flow_support_50289.mgmt01")
    parser.add_argument("--run-id", default="20261204_support_audit_001")
    parser.add_argument("--log-a", default="logs/phase5_flow_support_50289.mgmt01.log")
    parser.add_argument("--log-b", default="logs/ddos_v2_flow_support.o50289")
    args = parser.parse_args()
    audit = Path(args.audit_dir).resolve()
    report_names = ["audit_output_schema_v1.json", "audit_summary.json", "exclusion_by_boundary.csv", "file_scan_summary.csv", "partition_counts.csv", "row_dispositions.csv", "support_before_after.csv", "unknown_labels.csv"]
    if any(not (audit / name).is_file() for name in report_names):
        raise SystemExit("audit report directory is incomplete; required report missing")
    summary = json.loads((audit / "audit_summary.json").read_text(encoding="utf-8"))
    if summary.get("status") != "complete" or summary.get("execution_status") != "successful":
        raise SystemExit("refusing to plot an incomplete or failed audit")
    if not all(fold.get("conserved") and all(fold.get("checks", {}).values()) for fold in summary.get("row_conservation_by_fold", {}).values()):
        raise SystemExit("refusing to plot failed conservation checks")
    files = read_csv(audit / "file_scan_summary.csv")
    if len(files) != 7 or not all(r.get("source_stat_unchanged") == "True" for r in files):
        raise SystemExit("expected seven unchanged November source-file records")
    parts = read_csv(audit / "partition_counts.csv")
    support = read_csv(audit / "support_before_after.csv")
    boundaries = read_csv(audit / "exclusion_by_boundary.csv")
    dispositions = read_csv(audit / "row_dispositions.csv")
    unknown = read_csv(audit / "unknown_labels.csv")
    keys = [(r["fold_id"], r["partition"], r["support_type"], r["label"]) for r in support]
    if len(keys) != len(set(keys)):
        raise SystemExit("duplicate support_before_after keys")
    if set(r["fold_id"] for r in parts) != set(FOLDS):
        raise SystemExit("unexpected fold collection")

    figure_root = ROOT / "reports/figures/phase5_preprocessing" / args.run_id
    data_root = ROOT / "reports/figures/data" / args.run_id
    if figure_root.exists() or data_root.exists():
        raise SystemExit(f"refusing to overwrite existing figure/data run {args.run_id}")
    figure_root.mkdir(parents=True)
    data_root.mkdir(parents=True)

    part_map = {(r["fold_id"], r["partition"]): r for r in parts}
    support_map = {(r["fold_id"], r["partition"], r["support_type"], r["label"]): r for r in support}
    row_data = []
    class_data = []
    imbalance_data = []
    boundary_data = []
    for fold in FOLDS:
        for part in PARTS:
            p = part_map[(fold, part)]
            before = int(p["assigned_rows"])
            after = int(p["retained_model_rows"] if part != "outer_validation" else p["diagnostic_contained_rows"])
            excluded = before - after
            row_data.append({"fold_id": fold, "fold_role": FOLD_ROLES[fold], "partition": part, "population_role": "outer_diagnostic_only" if part == "outer_validation" else "model_fit_validation", "rows_before": before, "rows_after_retained_or_diagnostic_contained": after, "unique_excluded_rows": excluded, "excluded_percent": 100.0 * excluded / before if before else 0.0})
            for label in ("BENIGN", "ATTACK"):
                r = support_map[(fold, part, "binary", label)]
                class_data.append({"fold_id": fold, "fold_role": FOLD_ROLES[fold], "partition": part, "population_role": "outer_diagnostic_only" if part == "outer_validation" else "model_fit_validation", "class": label, "before_rows": int(r["before_rows"]), "after_rows": int(r["after_rows"])})
        for part in ("inner_fit", "inner_validation", "outer_validation"):
            cls = {(r["class"]): r for r in class_data if r["fold_id"] == fold and r["partition"] == part}
            b, a = cls["BENIGN"], cls["ATTACK"]
            imbalance_data.append({"fold_id": fold, "fold_role": FOLD_ROLES[fold], "partition": part, "ratio_definition": "ATTACK rows / BENIGN rows", "ratio_before": b["before_rows"] and a["before_rows"] / b["before_rows"] or 0.0, "ratio_after": b["after_rows"] and a["after_rows"] / b["after_rows"] or 0.0})
    for r in boundaries:
        p = part_map[(r["fold_id"], r["partition"])]
        total = int(r["unique_crossing"])
        boundary_data.append({"fold_id": r["fold_id"], "fold_role": FOLD_ROLES[r["fold_id"]], "partition": r["partition"], "primary_boundary": r["primary_boundary"], "primary_reason": r["primary_reason"], "unique_crossing_rows": total, "partition_rows": int(p["assigned_rows"]), "excluded_percent_of_partition": 100.0 * total / int(p["assigned_rows"]) if int(p["assigned_rows"]) else 0.0, "start_scenario_failed_nonexclusive": int(r["start_failed_nonexclusive"]), "completion_scenario_failed_nonexclusive": int(r["completion_failed_nonexclusive"])})
    validation_raw = []
    labels = sorted({r["label"] for r in support if r["partition"] == "inner_validation" and r["support_type"] == "raw_attack" and int(r["before_rows"]) > 0})
    for fold in FOLDS:
        fit_labels = {r["label"] for r in support if r["fold_id"] == fold and r["partition"] == "inner_fit" and r["support_type"] == "raw_attack" and int(r["after_rows"]) > 0}
        for label in labels:
            r = support_map[(fold, "inner_validation", "raw_attack", label)]
            validation_raw.append({"fold_id": fold, "fold_role": FOLD_ROLES[fold], "label": label, "validation_only_relative_to_fit": int(r["after_rows"]) > 0 and label not in fit_labels, "before_rows": int(r["before_rows"]), "after_rows": int(r["after_rows"])})

    minority_retention = []
    for fold in FOLDS:
        for part in ("inner_fit", "inner_validation", "outer_validation"):
            support_rows = [r for r in class_data if r["fold_id"] == fold and r["partition"] == part]
            minority = min(support_rows, key=lambda r: r["before_rows"])
            before_n, after_n = minority["before_rows"], minority["after_rows"]
            minority_retention.append({
                "fold_id": fold, "fold_role": FOLD_ROLES[fold], "partition": part,
                "lower_support_class_before": minority["class"], "before_rows": before_n,
                "after_rows": after_n, "retained_percent": 100.0 * after_n / before_n if before_n else 0.0,
                "population_role": "outer_diagnostic_only" if part == "outer_validation" else "model_fit_validation",
            })

    save_csv(data_root / "row_support_before_after.csv", row_data, list(row_data[0]))
    save_csv(data_root / "binary_class_support_before_after.csv", class_data, list(class_data[0]))
    save_csv(data_root / "class_imbalance_before_after.csv", imbalance_data, list(imbalance_data[0]))
    save_csv(data_root / "boundary_exclusions.csv", boundary_data, list(boundary_data[0]) if boundary_data else ["fold_id", "fold_role", "partition", "primary_boundary", "primary_reason", "unique_crossing_rows", "partition_rows", "excluded_percent_of_partition", "start_scenario_failed_nonexclusive", "completion_scenario_failed_nonexclusive"])
    save_csv(data_root / "validation_raw_attack_coverage.csv", validation_raw, list(validation_raw[0]))
    save_csv(data_root / "minority_class_retention.csv", minority_retention, list(minority_retention[0]))
    save_csv(data_root / "row_dispositions.csv", dispositions, list(dispositions[0]))
    save_csv(data_root / "unknown_labels.csv", unknown, list(unknown[0]) if unknown else ["fold_id", "partition", "raw_label", "rows"])

    labels_x = [f"{fold.split('-')[-1].replace('fold', 'F')}\n{part.replace('inner_', '') if part.startswith('inner_') else 'outer diag'}" for fold in FOLDS for part in PARTS]
    x = np.arange(len(row_data))
    before = np.array([r["rows_before"] for r in row_data])
    after = np.array([r["rows_after_retained_or_diagnostic_contained"] for r in row_data])
    excluded_pct = np.array([r["excluded_percent"] for r in row_data])

    figures = []
    fig, (ax, axr) = plt.subplots(2, 1, figsize=(7.1, 6.0), height_ratios=[2.1, 1], sharex=True)
    width = 0.36
    ax.bar(x - width/2, before, width, color=COLORS["before"], label="Assigned before containment")
    ax.bar(x + width/2, after, width, color=COLORS["after"], label="Retained; outer = diagnostic contained")
    ax.set_yscale("log")
    ax.set_ylabel("Rows (log scale)")
    ax.set_title("Assigned and retained support by fold and partition")
    ax.legend(frameon=False, ncol=1, loc="upper left")
    ax.grid(axis="y", which="both", alpha=.2)
    axr.bar(x, excluded_pct, color="#D55E00")
    axr.set_ylabel("Excluded (%)")
    axr.set_xticks(x, labels_x, fontsize=7)
    axr.grid(axis="y", alpha=.2)
    for i, r in enumerate(row_data):
        axr.annotate(f"{r['unique_excluded_rows']:,}", (i, excluded_pct[i]), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=7)
    axr.set_xlabel("Fold role and partition; outer November tail is diagnostic only")
    fig.tight_layout()
    figures.append(("row_support", "Assigned and Retained Row Support", "Rows assigned to the approved fit, validation, and outer diagnostic partitions before containment and retained/contained afterward. The lower panel shows unique exclusions and their percentage of each assigned partition.", "Fit and validation losses are small in total; outer support is shown as a separate diagnostic population.", "Counts are aggregate report-derived values. Outer-tail containment is diagnostic only and is not model-selection support."))
    fig.savefig(figure_root / f"phase05_support_{args.run_id}_row_support.png", dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(figure_root / f"phase05_support_{args.run_id}_row_support.pdf", bbox_inches="tight", facecolor="white")
    fig.savefig(figure_root / f"phase05_support_{args.run_id}_row_support.svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)

    fig, axes = plt.subplots(3, 1, figsize=(7.1, 8.2), gridspec_kw={"height_ratios": [1, 1, .9]})
    for ax, label, color in ((axes[0], "BENIGN", COLORS["benign"]), (axes[1], "ATTACK", COLORS["attack"])):
        selected = [r for r in class_data if r["class"] == label]
        vals_before = [r["before_rows"] for r in selected]
        vals_after = [r["after_rows"] for r in selected]
        xx = np.arange(len(selected))
        ax.bar(xx - width/2, vals_before, width, color=COLORS["before"], label="Before")
        ax.bar(xx + width/2, vals_after, width, color=color, label="After")
        ax.set_yscale("log")
        ax.set_ylabel(f"{label} rows\n(log scale)")
        ax.set_xticks(xx, [f"{FOLD_ROLES[r['fold_id']]}\n{r['partition'].replace('inner_', '') if r['partition'].startswith('inner_') else 'outer diag'}" for r in selected], fontsize=7)
        ax.grid(axis="y", which="both", alpha=.2)
        ax.legend(frameon=False, ncol=2, loc="upper left")
    ratios_before = [r["ratio_before"] for r in imbalance_data]
    ratios_after = [r["ratio_after"] for r in imbalance_data]
    xx = np.arange(len(imbalance_data))
    for i, (rb, ra) in enumerate(zip(ratios_before, ratios_after)):
        axes[2].plot([i, i], [rb, ra], color="#555555", linewidth=1)
    axes[2].scatter(xx - .07, ratios_before, color=COLORS["before"], label="Before")
    axes[2].scatter(xx + .07, ratios_after, color=COLORS["attack"], label="After")
    axes[2].set_yscale("log")
    axes[2].set_ylabel("ATTACK / BENIGN\n(log scale)")
    axes[2].set_xticks(xx, [f"{FOLD_ROLES[r['fold_id']]}\n{r['partition'].replace('inner_', '') if r['partition'].startswith('inner_') else 'outer diag'}" for r in imbalance_data], fontsize=7)
    axes[2].grid(axis="y", which="both", alpha=.2)
    axes[2].legend(frameon=False, ncol=2)
    fig.suptitle("Binary class support and imbalance before and after containment", y=1.005)
    fig.tight_layout()
    figures.append(("class_support", "Binary Class Support and Imbalance", "BENIGN and ATTACK support by fold/partition before and after conservative containment, with the ATTACK-to-BENIGN ratio shown below.", "Both classes remain represented in all fit, validation, and outer diagnostic partitions; class ratio shifts are modest relative to the initial imbalance.", "Validation and fit distributions are highly imbalanced. Fold 1 is a stress evaluation; Folds 2 and 3 are primary model-selection folds. Outer diagnostic support is not used for model selection."))
    fig.savefig(figure_root / f"phase05_support_{args.run_id}_class_support.png", dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(figure_root / f"phase05_support_{args.run_id}_class_support.pdf", bbox_inches="tight", facecolor="white")
    fig.savefig(figure_root / f"phase05_support_{args.run_id}_class_support.svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)

    bkeys = [(fold, part) for fold in FOLDS for part in PARTS]
    start_counts, end_counts, both_counts, exclusion_rates = [], [], [], []
    for fold, part in bkeys:
        rr = [r for r in boundary_data if r["fold_id"] == fold and r["partition"] == part]
        start_counts.append(sum(r["unique_crossing_rows"] for r in rr if r["primary_boundary"] == "partition_start"))
        end_counts.append(sum(r["unique_crossing_rows"] for r in rr if r["primary_boundary"] == "partition_end"))
        both_counts.append(sum(r["unique_crossing_rows"] for r in rr if r["primary_boundary"] == "partition_start_and_end"))
        pp = part_map[(fold, part)]
        den = int(pp["assigned_rows"])
        exclusion_rates.append(100*(start_counts[-1]+end_counts[-1]+both_counts[-1])/den if den else 0)
    fig, ax = plt.subplots(figsize=(7.1, 4.6))
    yy = np.arange(len(bkeys))
    ax.barh(yy, end_counts, color=COLORS["end"], label="Partition end")
    ax.barh(yy, start_counts, left=end_counts, color=COLORS["start"], label="Partition start")
    ax.barh(yy, both_counts, left=np.array(end_counts)+np.array(start_counts), color=COLORS["both"], label="Both")
    ax.set_yticks(yy, [f"{FOLD_ROLES[f]} — {p.replace('inner_', '') if p.startswith('inner_') else 'outer diagnostic'}" for f,p in bkeys], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("Unique crossing rows (one primary reason per row)")
    ax.set_title("Boundary exclusions and share of assigned partition")
    ax.grid(axis="x", alpha=.2)
    ax.legend(frameon=False, ncol=3, loc="lower right")
    maxv=max(end_counts[i]+start_counts[i]+both_counts[i] for i in range(len(bkeys)))
    for i, rate in enumerate(exclusion_rates):
        total=end_counts[i]+start_counts[i]+both_counts[i]
        ax.text(maxv*.02 if maxv else 0.1, i, f"n={total:,}; {rate:.4f}%", va="center", fontsize=7, color="black", bbox={"facecolor":"white","alpha":.8,"edgecolor":"none","pad":1})
    fig.tight_layout()
    figures.append(("boundary_exclusions", "Unique Boundary Exclusions", "Unique row exclusions allocated once to a primary partition boundary; labels at right show each count and its share of that assigned partition.", "Primary exclusions occur at fit/validation starts or ends; no row is double-counted across scenario failures.", "The audit uses two candidate timestamp interpretations. Scenario-specific failure columns are nonexclusive and are not summed here."))
    fig.savefig(figure_root / f"phase05_support_{args.run_id}_boundary_exclusions.png", dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(figure_root / f"phase05_support_{args.run_id}_boundary_exclusions.pdf", bbox_inches="tight", facecolor="white")
    fig.savefig(figure_root / f"phase05_support_{args.run_id}_boundary_exclusions.svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)

    matrix = np.zeros((len(FOLDS), len(labels)), dtype=float)
    annotations = [["0" for _ in labels] for _ in FOLDS]
    for i, fold in enumerate(FOLDS):
        for j, label in enumerate(labels):
            r = support_map[(fold, "inner_validation", "raw_attack", label)]
            value = int(r["after_rows"])
            matrix[i, j] = np.log10(value + 1)
            annotations[i][j] = f"{value:,}" if value else "0"
    fig, ax = plt.subplots(figsize=(7.1, 3.2))
    im=ax.imshow(matrix, cmap="viridis", aspect="auto")
    ax.set_xticks(np.arange(len(labels)), [f"{x}*" if any(r["label"]==x and r["validation_only_relative_to_fit"] for r in validation_raw) else x for x in labels], rotation=35, ha="right")
    ax.set_yticks(np.arange(len(FOLDS)), [FOLD_ROLES[f] for f in FOLDS])
    ax.set_title("Retained raw attack-label validation support")
    for i in range(len(FOLDS)):
        for j in range(len(labels)):
            ax.text(j, i, annotations[i][j], ha="center", va="center", color="white" if matrix[i,j] < matrix.max()*.55 else "black", fontsize=8)
    cbar=fig.colorbar(im, ax=ax, pad=.02)
    cbar.set_label("log10(rows + 1)")
    ax.set_xlabel("*Label has validation support but no retained fit support in that fold")
    fig.tight_layout()
    figures.append(("validation_raw_label_coverage", "Validation Attack-Label Coverage", "Post-containment attack-label support in each fold's validation partition. Labels marked with an asterisk have validation support but no retained support in that fold's fit interval.", "Across all three validations, seven raw attack labels are represented; the primary model-selection folds (2 and 3) jointly cover MSSQL, UDP, Syn and UDPLag.", "Fold 1 is reported as a separate low-data/unseen-attack stress evaluation and is not included in the primary model-selection aggregate. Raw labels are not remapped here."))
    fig.savefig(figure_root / f"phase05_support_{args.run_id}_validation_raw_labels.png", dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(figure_root / f"phase05_support_{args.run_id}_validation_raw_labels.pdf", bbox_inches="tight", facecolor="white")
    fig.savefig(figure_root / f"phase05_support_{args.run_id}_validation_raw_labels.svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.1, 3.7))
    xx = np.arange(len(minority_retention))
    values = [r["retained_percent"] for r in minority_retention]
    palette = [COLORS["benign"] if r["lower_support_class_before"] == "BENIGN" else COLORS["attack"] for r in minority_retention]
    bars = ax.bar(xx, [v - 97.5 for v in values], bottom=97.5, color=palette, width=.72)
    ax.set_ylim(97.5, 100.8)
    ax.set_ylabel("Retained lower-support class (%)")
    ax.set_title("Retention of the lower-support binary class")
    ax.set_xticks(xx, [f"{r['fold_role'].split()[0]} {r['partition'].replace('inner_', '') if r['partition'].startswith('inner_') else 'outer'}\n{r['lower_support_class_before']}" for r in minority_retention], fontsize=7)
    ax.grid(axis="y", alpha=.22)
    for bar, row in zip(bars, minority_retention):
        ax.text(bar.get_x()+bar.get_width()/2, min(row["retained_percent"] - .1, 100.35), f"{row['retained_percent']:.2f}%", ha="center", va="top", fontsize=7, color="white", fontweight="bold")
    fig.tight_layout()
    figures.append(("minority_class_retention", "Lower-Support Binary Class Retention", "Retention of the less-supported binary class in each fold partition; the class is selected from before-containment counts, so it can differ by partition. Outer validation is diagnostic only.", "Both binary classes remain represented. Fold 1 fit has ATTACK as its lower-support class; BENIGN is the lower-support class in the other fit/validation partitions. Fold 3 validation retains 4,922/5,008 BENIGN rows (98.283%), a 1.717% reduction.", "The chart identifies the lower-support class descriptively and does not represent model-level performance or global unique rows. Fold partitions may overlap across rolling-origin folds."))
    fig.savefig(figure_root / f"phase05_support_{args.run_id}_minority_class_retention.png", dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(figure_root / f"phase05_support_{args.run_id}_minority_class_retention.pdf", bbox_inches="tight", facecolor="white")
    fig.savefig(figure_root / f"phase05_support_{args.run_id}_minority_class_retention.svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)

    source_hashes = {name: sha256(audit / name) for name in report_names}
    log_a, log_b = Path(args.log_a), Path(args.log_b)
    if log_a.is_file() and log_b.is_file():
        bytes_a, bytes_b = log_a.read_bytes(), log_b.read_bytes()
        log_provenance = {"input_logs": [log_a.as_posix(), log_b.as_posix()], "sha256": [hashlib.sha256(bytes_a).hexdigest(), hashlib.sha256(bytes_b).hexdigest()], "byte_identical": bytes_a == bytes_b, "bytes": [len(bytes_a), len(bytes_b)]}
        redacted = bytes_a.decode("utf-8", errors="replace").replace("/home/richa.kumari/ayushminor/ddos_detection_v2", "<HPC_PROJECT_ROOT>").replace("/home/soft/anaconda3/envs/pandas1.5.3/bin/python", "<HPC_PYTHON>").replace("gpu01", "<COMPUTE_NODE>")
        (audit / "execution_log_redacted.txt").write_text(redacted, encoding="utf-8")
    else:
        log_provenance = {"input_logs": [str(log_a), str(log_b)], "available": False}
    figure_index = ROOT / "reports/figures/FIGURE_INDEX.csv"
    with figure_index.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        index_fields = list(reader.fieldnames or [])
        existing_rows = list(reader)
    if index_fields != FIGURE_HEADERS:
        raise SystemExit("FIGURE_INDEX.csv headers differ from the permanent index schema")
    captions=[]; index_rows=[]
    for slug,title,caption,findings,limitations in figures:
        paths=[figure_root/f"phase05_support_{args.run_id}_{slug}.{ext}" for ext in ("png","pdf","svg")]
        figure_id=f"{args.run_id}_{slug}"
        if any(r.get("figure_id")==figure_id for r in existing_rows):
            raise SystemExit(f"figure index already contains {figure_id}")
        captions.append(f"## {title}\n\n{caption}\n\n**Findings:** {findings}\n\n**Limitations:** {limitations}\n")
        index_rows.append({"figure_id":figure_id,"figure_title":title,"development_phase":"phase5_preprocessing","evaluation_protocol":"Protocol A binary completed-flow support audit","experiment_or_run_id":args.run_id,"dataset_partition":"November 3; Folds 1–3; outer diagnostic separate","source_report_or_metrics_file":f"{audit.relative_to(ROOT).as_posix()}/audit_summary.json;{data_root.relative_to(ROOT).as_posix()}/row_support_before_after.csv;{data_root.relative_to(ROOT).as_posix()}/binary_class_support_before_after.csv;{data_root.relative_to(ROOT).as_posix()}/boundary_exclusions.csv;{data_root.relative_to(ROOT).as_posix()}/validation_raw_attack_coverage.csv;{data_root.relative_to(ROOT).as_posix()}/minority_class_retention.csv","plotting_script":"scripts/plot_completed_flow_support_results.py","figure_file_paths":";".join(q.relative_to(ROOT).as_posix() for q in paths),"suggested_research_paper_caption":caption,"relevant_findings":findings,"limitations":limitations,"status":"pilot"})
    with figure_index.open("a", encoding="utf-8-sig", newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=index_fields,extrasaction="ignore");writer.writerows(index_rows)
    (data_root/"captions.md").write_text("# Figure captions and limitations\n\n"+"\n".join(captions),encoding="utf-8")
    provenance={"run_id":args.run_id,"created_utc":datetime.now(timezone.utc).isoformat(),"script":"scripts/plot_completed_flow_support_results.py","audit_report_dir":audit.relative_to(ROOT).as_posix(),"audit_run_id":summary["run_id"],"report_sha256":source_hashes,"execution_log_provenance":log_provenance,"render_environment":{"python":sys.version.split()[0],"platform":platform.platform(),"matplotlib":matplotlib.__version__,"numpy":np.__version__},"rendering":{"backend":"Agg","png_dpi":300,"formats":["png","pdf","svg"],"figures":[r["figure_id"] for r in index_rows]},"data_policy":"Uses downloaded aggregate reports and logs only; no source dataset files opened or rescanned.","dataset_scope":"Seven November 3 source CSV aggregate reports; no December data.","limitations":summary["limitations"]}
    (data_root/"provenance.json").write_text(json.dumps(provenance,indent=2)+"\n",encoding="utf-8")
    print(f"Rendered {len(index_rows)} indexed figures to {figure_root}")
    print(f"Saved numeric data and provenance to {data_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
