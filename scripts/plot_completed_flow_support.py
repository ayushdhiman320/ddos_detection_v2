#!/usr/bin/env python3
"""Render evidence plots from a completed Phase 5 support audit only."""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--audit-dir", required=True)
    p.add_argument("--output-dir", required=True)
    p.add_argument("--figure-index", default="reports/figures/FIGURE_INDEX.csv")
    args = p.parse_args()
    audit = Path(args.audit_dir)
    summary = json.loads((audit / "audit_summary.json").read_text(encoding="utf-8"))
    if summary.get("status") != "complete" or not all(x.get("conserved") for x in summary.get("row_conservation_by_fold", {}).values()):
        raise SystemExit("refusing to plot an incomplete audit or failed conservation report")
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=False)
    with (audit / "partition_counts.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    selected = [r for r in rows if r["partition"] in {"inner_fit", "inner_validation"}]
    folds = sorted({r["fold_id"] for r in selected})
    labels = [f"{r['fold_id'].replace('coverage_priority_3fold-', '')}\n{r['partition'].replace('inner_', '')}" for r in selected]
    retained = [int(r["retained_model_rows"]) for r in selected]
    boundary = [int(r["excluded_boundary_containment_rows"]) for r in selected]
    invalid = [int(r["excluded_invalid_duration_rows"]) for r in selected]
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(labels, retained, label="Retained")
    ax.bar(labels, boundary, bottom=retained, label="Boundary excluded")
    bottoms = [a+b for a,b in zip(retained,boundary)]
    ax.bar(labels, invalid, bottom=bottoms, label="Invalid duration")
    ax.set_ylabel("Rows")
    ax.set_title("Protocol A support after completed-flow containment")
    ax.legend()
    fig.tight_layout()
    paths = [out / "completed_flow_support_counts.png", out / "completed_flow_support_counts.pdf", out / "completed_flow_support_counts.svg"]
    for path in paths:
        fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    index_path = Path(args.figure_index)
    index_path.parent.mkdir(parents=True, exist_ok=True)
    exists = index_path.exists()
    with index_path.open("a", newline="", encoding="utf-8-sig") as f:
        fields = ["figure_id", "figure_title", "development_phase", "evaluation_protocol", "experiment_or_run_id", "dataset_partition", "source_report_or_metrics_file", "plotting_script", "figure_file_paths", "suggested_research_paper_caption", "relevant_findings", "limitations", "status"]
        writer = csv.DictWriter(f, fieldnames=fields)
        if not exists:
            writer.writeheader()
        run_id = str(summary["run_id"])
        figure_paths = ";".join(str(path).replace("\\", "/") for path in paths)
        writer.writerow({"figure_id": f"{run_id}_completed_flow_support", "figure_title": "Protocol A Completed-Flow Support Audit", "development_phase": "phase5_completed_flow_row_boundary_audit", "evaluation_protocol": "Protocol A binary; outer diagnostic reported separately", "experiment_or_run_id": run_id, "dataset_partition": "November 3 fit, validation, and outer diagnostic", "source_report_or_metrics_file": f"{audit.as_posix()}/audit_summary.json;{audit.as_posix()}/partition_counts.csv", "plotting_script": "scripts/plot_completed_flow_support.py", "figure_file_paths": figure_paths, "suggested_research_paper_caption": "Retained and excluded row support after conservative completed-flow containment, reported by fold and partition.", "relevant_findings": "Measured support counts are read directly from the completed audit report.", "limitations": "; ".join(summary.get("limitations", [])), "status": "measured_audit"})
    print(f"Rendered figures from verified run {summary['run_id']} to {out}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
