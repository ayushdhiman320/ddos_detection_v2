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
    paths = [out / "completed_flow_support_counts.png", out / "completed_flow_support_counts.pdf"]
    for path in paths:
        fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    index_path = Path(args.figure_index)
    index_path.parent.mkdir(parents=True, exist_ok=True)
    exists = index_path.exists()
    with index_path.open("a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["figure_id", "path", "format", "source_run_id", "description"])
        if not exists:
            writer.writeheader()
        for path in paths:
            writer.writerow({"figure_id": "phase5_completed_flow_support", "path": str(path).replace("\\", "/"), "format": path.suffix[1:], "source_run_id": summary["run_id"], "description": "Measured retained and excluded Protocol A flow support by fold and partition."})
    print(f"Rendered figures from verified run {summary['run_id']} to {out}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
