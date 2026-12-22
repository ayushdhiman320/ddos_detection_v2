#!/usr/bin/env python3
"""Render the Phase 6.5 proposal and redundancy evidence without reading source data."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, ORANGE, GREEN, GRAY = "#0072B2", "#D55E00", "#008A68", "#526375"
FIGURES = {
    "proposal_overview": {
        "title": "Reference and provisional feature representations",
        "inputs": ["baseline_feature_evidence.csv", "provisional_feature_decisions.csv"],
        "caption": "The 66-feature reference is unchanged. Proposal B has seven audit nominations for omission and a "
                   "same-column duration replacement. The lower panel relates two-seed MI to the fit quality review.",
        "limitation": "MI is based on a balanced fit sample. Missingness is exact, IQR is sampled, and Inbound has no MI.",
    },
    "redundancy_review": {
        "title": "Redundancy evidence for the seven omission proposals",
        "inputs": ["redundancy_group_evidence.csv"],
        "caption": "Directional totals, packet means, and packet-length standard deviation are the proposed "
                   "representatives. The minimum signed rank correlation spans two classes and two seeds.",
        "limitation": "Matching aggregate summaries or contingency tables does not establish row-wise equality.",
    },
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def plot_overview(inputs):
    rows = inputs["baseline_feature_evidence.csv"]
    decision_rows = inputs["provisional_feature_decisions.csv"]
    fig, axes = plt.subplots(2, 1, figsize=(9.2, 6.6), height_ratios=(1, 2), layout="constrained")
    ax = axes[0]
    statuses = {key: sum(r["action_in_B"] == key for r in decision_rows)
                for key in ("retain", "propose_replace", "propose_omit")}
    ax.barh(0, len(rows), color=BLUE, height=.52)
    ax.text(len(rows) - 1, 0, "66 unchanged", ha="right", va="center", color="white")
    ax.barh(1, statuses["retain"], color=BLUE, height=.52, label="Original inputs")
    start = statuses["retain"]
    ax.barh(1, statuses["propose_replace"], left=start, color=GREEN, height=.52, label="Duration replacement")
    ax.barh(1, statuses["propose_omit"], left=start + statuses["propose_replace"], color="white",
            edgecolor=ORANGE, hatch="///", height=.52, label="Proposed omissions")
    ax.text(start - 1, 1, f"{start} unmodified + 1 replacement", ha="right", va="center", color="white")
    ax.set(yticks=[0, 1], yticklabels=["Reference A", "Proposal B"], xlabel="Count in original 66-feature scope", xlim=(0, 68))
    ax.invert_yaxis()
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1.01), ncols=3)

    ax = axes[1]
    styles = {"retain": (BLUE, "o", "Retain"), "propose_replace": (GREEN, "D", "Replace"),
              "propose_omit": (ORANGE, "x", "Omit in proposal")}
    for action, (color, marker, label) in styles.items():
        eligible = [r for r in rows if r["action_in_B"] == action and r["mi_status"] == "measured"]
        ax.scatter([float(r["mi_adjusted_mi_nats_20261205"]) for r in eligible],
                   [float(r["mi_adjusted_mi_nats_20261206"]) for r in eligible],
                   color=color, marker=marker, alpha=.8, label=label, zorder=3)
    for row in rows:
        if row["mi_status"] != "measured":
            continue
        x, y = (float(row[f"mi_adjusted_mi_nats_{seed}"]) for seed in ("20261205", "20261206"))
        if float(row["exact_fit_missing_fraction"]) > 0:
            ax.scatter(x, y, s=95, facecolors="none", edgecolors=GRAY, linewidths=1, zorder=2)
        if row["natural_sample_iqr_zero_flag_20261205"] == "True" and row["natural_sample_iqr_zero_flag_20261206"] == "True":
            ax.scatter(x, y, s=45, facecolors="none", edgecolors=GRAY, marker="s", linewidths=.55, zorder=2)
    ax.scatter([], [], s=95, facecolors="none", edgecolors=GRAY, label="Some missing fit values")
    ax.scatter([], [], s=45, facecolors="none", edgecolors=GRAY, marker="s", label="Zero sampled IQR in both seeds")
    ax.plot([0, .72], [0, .72], color="#ADB8C4", linestyle=":", linewidth=1)
    ax.set(xlim=(-.015, .72), ylim=(-.015, .72), xlabel="Adjusted MI, seed 20261205 (nats)",
           ylabel="Adjusted MI, seed 20261206 (nats)")
    ax.legend(frameon=False, loc="upper left", ncols=2, fontsize=8)
    ax.set_title("Phase 6.3 baseline MI by seed and proposed Phase 6.5 action")
    fig.suptitle(FIGURES["proposal_overview"]["title"])
    return fig


def plot_groups(inputs):
    rows = inputs["redundancy_group_evidence.csv"]
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.8), sharey=True, layout="constrained")
    labels = [f"{r['group_id']} · {r['omission_candidate']}\nkeep {r['proposed_representative']}" for r in rows]
    colors = {"aggregate_alias_candidate": BLUE, "near_alias": ORANGE, "proposed_algebraic_relationship": GREEN}
    colors_by_row = [colors[r["relationship"]] for r in rows]
    rho = [float(r["min_signed_rho"]) for r in rows]
    ax = axes[0]
    ax.scatter(rho, range(len(rows)), color=colors_by_row, s=44, zorder=3)
    for j, v in enumerate(rho):
        rho_label = "1.000000000" if v == 1 else f"{v:.9f}"
        ax.text(0.99999815, j, rho_label, ha="left", va="center", fontsize=8)
    ax.set(xlim=(0.9999978, 1.00000025), xlabel="Minimum signed Spearman rho (zoomed)",
           yticks=range(len(rows)), yticklabels=labels)
    ax.ticklabel_format(axis="x", style="plain", useOffset=False)
    ax.set_xticks([0.999998, 0.999999, 1], ["0.999998", "0.999999", "1.000000"])
    ax.grid(axis="y", color="#E6EAF0")
    ax.invert_yaxis()
    ax = axes[1]
    counts = [int(r["matching_scope_summaries_of_8"]) for r in rows]
    bars = ax.barh(range(len(rows)), counts, color=colors_by_row, height=.5)
    ax.bar_label(bars, labels=[f"{n}/8" for n in counts], padding=4)
    ax.set(xlim=(0, 9.2), xlabel="Scopes with matching quality and moment summaries", xticks=(0, 2, 4, 6, 8))
    for kind, color in colors.items():
        ax.scatter([], [], color=color, label=kind.replace("_", " "))
    ax.legend(frameon=False, bbox_to_anchor=(0, 1.04), loc="lower left", fontsize=8)
    fig.suptitle(FIGURES["redundancy_review"]["title"])
    return fig


def render(source, output):
    source, output = source.resolve(), output.resolve()
    if output.is_relative_to(source):
        raise ValueError("Output must be separate from numerical inputs")
    prov_data = (source / "provenance.json").read_bytes().replace(b"\r\n", b"\n")
    evidence = json.loads(prov_data)
    if evidence["proposal_id"] != "protocol_a_binary_fold2_evidence_proposal_v1":
        raise ValueError("Expected Phase 6.5 fit-only review evidence")
    inputs, hashes = {}, {}
    for name in sorted({name for fig in FIGURES.values() for name in fig["inputs"]}):
        data = (source / name).read_bytes().replace(b"\r\n", b"\n")
        hashes[name] = digest(data)
        if hashes[name] != evidence["output_sha256"][name]:
            raise ValueError(f"Numerical evidence does not match provenance: {name}")
        inputs[name] = list(csv.DictReader(io.StringIO(data.decode("utf-8"))))
    output.mkdir(parents=True, exist_ok=False)
    plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans", "axes.spines.top": False,
                         "axes.spines.right": False, "pdf.fonttype": 42})
    for name, renderer in (("proposal_overview", plot_overview), ("redundancy_review", plot_groups)):
        fig = renderer(inputs)
        for ext in ("png", "pdf", "svg"):
            fig.savefig(output / f"{name}.{ext}", dpi=300)
        plt.close(fig)
    result = {
        "proposal_id": evidence["proposal_id"], "scope": evidence["scope"], "prepared_date": "2026-12-22",
        "matplotlib_version": matplotlib.__version__, "seeds": [20261205, 20261206],
        "script": "scripts/plot_phase65_feature_review.py",
        "script_sha256_lf": digest(Path(__file__).read_bytes().replace(b"\r\n", b"\n")),
        "frozen_feature_config_sha256_lf": evidence["input_digests"]["configs/data/protocol_a_binary.json"]["sha256_lf"],
        "review_provenance_sha256_lf": digest(prov_data), "input_sha256": hashes, "figures": FIGURES,
        "output_sha256": {p.name: digest(p.read_bytes()) for p in sorted(output.iterdir())},
    }
    (output / "figure_provenance.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    render(args.input, args.output)
