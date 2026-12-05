"""Render the data-free Phase 6.2 feature classification inventory.

Reads only the completed semantic CSV; it does not read source observations.
Each run ID is immutable and the script refuses to overwrite it.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "reports/dataset/phase6/feature_semantics_availability_inventory_v1.csv"
INDEX = ROOT / "reports/figures/FIGURE_INDEX.csv"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    if not args.run_id.startswith("20261205_phase6_semantics_"):
        raise SystemExit("run ID must use the 20261205_phase6_semantics_ prefix")
    with SOURCE.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 66 or len({r["exact_feature_name"] for r in rows}) != 66:
        raise SystemExit("semantic inventory must contain 66 unique features")

    category_counts = Counter(r["feature_category"] for r in rows)
    availability_counts = Counter()
    for row in rows:
        if row["exact_feature_name"] == "Inbound":
            label = "Unresolved: capture direction"
        elif row["exact_feature_name"] in {"Source Port", "Destination Port", "Protocol"}:
            label = "Flow-key observable in principle"
        else:
            label = "Completed-flow statistic"
        availability_counts[label] += 1

    data_dir = ROOT / "reports/figures/data" / args.run_id
    figure_dir = ROOT / "reports/figures/phase6_feature_engineering" / args.run_id
    if data_dir.exists() or figure_dir.exists():
        raise SystemExit(f"refusing to overwrite existing run ID: {args.run_id}")
    data_dir.mkdir(parents=True)
    figure_dir.mkdir(parents=True)

    with (data_dir / "feature_inventory_category_counts.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["feature_category", "feature_count"])
        writer.writerows(category_counts.items())
    with (data_dir / "feature_availability_classification_counts.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["earliest_plausible_availability", "feature_count"])
        writer.writerows(availability_counts.items())
    provenance = {
        "run_id": args.run_id,
        "source": "reports/dataset/phase6/feature_semantics_availability_inventory_v1.csv",
        "source_rows": len(rows),
        "source_config": "configs/data/protocol_a_binary.json (order validated when inventory was built)",
        "purpose": "Evidence-classification inventory; not traffic measurements or deployment validation.",
        "availability_note": "Three flow-key fields are observable in principle; 62 are completed-flow statistics; Inbound remains unresolved. The project model contract still consumes completed-flow records.",
        "created_by": "scripts/plot_feature_semantics_inventory.py",
    }
    (data_dir / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")

    order = list(category_counts)
    fig, (ax_cat, ax_av) = plt.subplots(1, 2, figsize=(14, 8), gridspec_kw={"width_ratios": [1.7, 1]})
    labels = order[::-1]
    values = [category_counts[x] for x in labels]
    bars = ax_cat.barh(labels, values, color="#356A9A")
    ax_cat.bar_label(bars, padding=3, fontsize=9)
    ax_cat.set_xlim(0, max(values) * 1.2)
    ax_cat.set_xlabel("Retained features")
    ax_cat.set_title("Feature families (n = 66)", loc="left", fontweight="bold")
    ax_cat.grid(axis="x", alpha=0.2)
    ax_cat.set_axisbelow(True)

    av_labels = ["Unresolved: capture direction", "Completed-flow statistic", "Flow-key observable in principle"]
    av_values = [availability_counts[x] for x in av_labels]
    av_colors = ["#A66A2C", "#557F70", "#6A83A5"]
    bars = ax_av.barh(av_labels, av_values, color=av_colors)
    ax_av.bar_label(bars, padding=3, fontsize=10)
    ax_av.set_xlim(0, 70)
    ax_av.set_xlabel("Retained features")
    ax_av.set_title("Earliest plausible observation", loc="left", fontweight="bold")
    ax_av.grid(axis="x", alpha=0.2)
    ax_av.set_axisbelow(True)
    fig.suptitle("Phase 6.2 feature classification inventory", fontsize=16, fontweight="bold", x=0.04, ha="left")
    fig.text(0.04, 0.935, "Evidence classification only — not measured traffic distributions or deployment validation.", fontsize=10, color="#444444")
    fig.text(0.04, 0.025, "Under the current project contract, even flow-key fields are model inputs only after completed-flow export. Historical exporter timing remains unverified.", fontsize=9, color="#444444")
    fig.tight_layout(rect=[0.02, 0.06, 0.99, 0.91])
    paths = {
        "png": figure_dir / f"{args.run_id}_phase6_feature_semantics_inventory.png",
        "pdf": figure_dir / f"{args.run_id}_phase6_feature_semantics_inventory.pdf",
        "svg": figure_dir / f"{args.run_id}_phase6_feature_semantics_inventory.svg",
    }
    fig.savefig(paths["png"], dpi=300, bbox_inches="tight")
    fig.savefig(paths["pdf"], bbox_inches="tight")
    fig.savefig(paths["svg"], bbox_inches="tight")
    plt.close(fig)

    caption = "Classification of the 66 retained Protocol A binary features by semantic family and earliest plausible observation. This is an evidence inventory, not a measured traffic distribution or deployment validation; all model inputs remain governed by the completed-flow prediction contract."
    with (data_dir / "captions.md").open("w", encoding="utf-8") as stream:
        stream.write(caption + "\n")
    if not INDEX.exists():
        raise SystemExit(f"figure index missing: {INDEX}")
    with INDEX.open(encoding="utf-8-sig", newline="") as stream:
        index_rows = list(csv.DictReader(stream))
        columns = list(index_rows[0])
    figure_id = f"{args.run_id}_phase6_feature_semantics_inventory"
    if any(r.get("figure_id") == figure_id for r in index_rows):
        raise SystemExit(f"figure index already contains {figure_id}")
    record = {
        "figure_id": figure_id,
        "figure_title": "Phase 6.2 Feature Semantics Inventory",
        "development_phase": "phase6_feature_engineering",
        "evaluation_protocol": "Protocol A binary; evidence classification only",
        "experiment_or_run_id": args.run_id,
        "dataset_partition": "frozen 66-feature schema; no observation data",
        "source_report_or_metrics_file": "reports/dataset/phase6/feature_semantics_availability_inventory_v1.csv",
        "plotting_script": "scripts/plot_feature_semantics_inventory.py",
        "figure_file_paths": ";".join(str(p.relative_to(ROOT)).replace("\\", "/") for p in paths.values()),
        "suggested_research_paper_caption": caption,
        "relevant_findings": "66 features classified in 13 semantic families; 3 are flow-key observable in principle, 62 are completed-flow statistics and Inbound is unresolved.",
        "limitations": "No traffic measurements; historical CICFlowMeter-V3 exporter parity and operational/deployment availability are not verified.",
        "status": "exploratory",
    }
    with INDEX.open("a", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writerow(record)
    print(f"wrote {len(paths)} figure formats and numeric backing data for {args.run_id}")


if __name__ == "__main__":
    main()
