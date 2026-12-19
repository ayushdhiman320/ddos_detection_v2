#!/usr/bin/env python3
"""Render only sanitized Phase 6.4 synthetic verification summaries."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RUN = "20261219_phase64_hpc_synthetic_001"
DATA = Path("reports/figures/data") / RUN
OUT = Path("reports/figures/phase6_feature_engineering") / RUN
REPORT = "reports/dataset/phase6/PHASE6_4_HPC_SYNTHETIC_VERIFICATION_RESULTS_20261219.md"
INDEX = Path("reports/figures/FIGURE_INDEX.csv")
SCRIPT = "scripts/plot_phase64_hpc_verification.py"


def put(fig, title, slug, findings, limitations, fields, entries):
    prefix = OUT / f"phase06_hpc_verification_{RUN}_{slug}"
    png, pdf = prefix.with_suffix(".png"), prefix.with_suffix(".pdf")
    fig.savefig(png, dpi=320, facecolor="white")
    fig.savefig(pdf, facecolor="white")
    plt.close(fig)
    entries.append(dict(zip(fields, [
        f"{RUN}_{slug}", title, "6.4", "Protocol A | synthetic verification", RUN,
        "Generated Fold 2 fixture", f"{DATA.as_posix()}/verification.json;{REPORT}", SCRIPT,
        f"{png.as_posix()};{pdf.as_posix()}", title, findings, limitations, "pilot",
    ])))


def main():
    evidence_file = DATA / "verification.json"
    data = json.loads(evidence_file.read_bytes())
    if data["scope"] != "synthetic_verification_only" or OUT.exists():
        raise ValueError("requires verified synthetic evidence and a new figure directory")
    with INDEX.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        index = list(reader)
        fields = reader.fieldnames
    if any(r["experiment_or_run_id"] == RUN for r in index):
        raise ValueError("figure run already indexed")
    OUT.mkdir(parents=True)
    blue, orange, gray = "#0072B2", "#D55E00", "#60656D"
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "pdf.fonttype": 42})
    runtime = data["runtime_seconds"]
    fig, (left, right) = plt.subplots(1, 2, figsize=(8.7, 3.6), layout="constrained",
                                      gridspec_kw={"width_ratios": [1.4, 1]})
    fig.suptitle("Synthetic verification • 260,000 generated rows", fontsize=13, fontweight="bold")
    vals = [runtime[k] for k in ("fixture", "stream_and_setup", "finalization")]
    other_collector = runtime["collector"] - sum(vals[1:])
    other_driver = runtime["synthetic_total"] - vals[0] - runtime["collector"]
    parts = [*vals, other_collector, other_driver]
    labels = ["Fixture generation", "Stream + setup", "Sample finalization", "Collector residual", "Driver residual"]
    bars = left.barh(labels, parts, color=[orange, blue, "#56B4E9", gray, gray])
    left.bar_label(bars, fmt="%.2f", padding=3)
    left.invert_yaxis()
    left.set_title("HPC Python runtime breakdown", loc="left")
    left.set_xlim(0, 17)
    left.set_xlabel("Elapsed seconds")
    bars = right.barh(["HPC Linux", "Local Windows"],
                      [runtime["synthetic_total"], runtime["local_synthetic_total"]], color=[blue, orange])
    right.bar_label(bars, fmt="%.2f", padding=3)
    right.set_xlim(0, 73)
    right.set_title("Python workload, end to end", loc="left")
    right.set_xlabel("Elapsed seconds")
    items = []
    put(fig, "Synthetic verification runtime components and environment comparison", "runtime",
        "HPC Python driver 31.636 s, including fixture generation and collector work.",
        "Nested timings are separated into nonoverlapping components. Two single observations in different environments do not estimate speedup.",
        fields, items)

    mem = data["memory_bytes"]
    options = [("Scheduler mem", "scheduler_mem"), ("Scheduler vmem", "scheduler_vmem"),
               ("Process peak RSS", "application_peak_rss"), ("Post-finalization RSS", "current_rss_after_finalization")]
    fig, ax = plt.subplots(figsize=(7.3, 3.3), layout="constrained")
    bars = ax.barh([label for label, _ in options], [100*mem[k]/mem["allocation"] for _, k in options],
                   color=[orange, orange, blue, blue])
    ax.bar_label(bars, fmt="%.1f%%", padding=3)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of the 8 GiB allocation (%)")
    ax.set_title("Synthetic verification • HPC memory accounting", loc="left", fontweight="bold")
    put(fig, "Synthetic verification memory measurements relative to requested allocation", "memory",
        "HPC process peak RSS about 709 MiB; scheduler physical and virtual accounting are shown separately.",
        "Virtual allocation, scheduler mem and process resident measurements are different quantities.",
        fields, items)

    groups = ["Natural sample", "ATTACK sample", "LDAP heap", "MSSQL heap", "NetBIOS heap", "Portmap heap"]
    labels = ("LDAP", "MSSQL", "NetBIOS", "Portmap")
    fig, ax = plt.subplots(figsize=(8.4, 3.5), layout="constrained")
    capacities = [100000, 25000, 12047, 12047, 12047, 12047]
    for j, seed in enumerate(data["seeds"]):
        values = [seed["natural"], seed["attack_selected"], *(seed["per_attack_label_retained"][k] for k in labels)]
        pos = [i + (j-.5)*.31 for i in range(6)]
        ax.barh(pos, [100*a/b for a,b in zip(values, capacities)], height=.27,
                label=str(seed["seed"]), color=[blue, orange][j])
    ax.set_yticks(range(6), [f"{name} ({cap:,})" for name, cap in zip(groups, capacities)])
    ax.set_xlim(0, 110)
    ax.axvline(100, color=gray, linestyle=":", linewidth=1)
    ax.set_xlabel("Retained count relative to capacity (%)")
    ax.invert_yaxis()
    ax.legend(loc="upper center", bbox_to_anchor=(.5, -.16), ncol=2, frameon=False)
    ax.set_title("Synthetic verification • sample capacity by seed", loc="left", fontweight="bold")
    put(fig, "Synthetic verification sample-capacity saturation", "saturation",
        "Both seeds saturated the natural and ATTACK samples and all four per-attack-label heaps.",
        "Heap capacities are separate from 6,500 BENIGN census rows and paired MI support.",
        fields, items)
    (DATA / "figure_provenance.json").write_text(json.dumps({
        "scope": "synthetic_verification_only", "run_id": RUN, "evidence_sha256": hashlib.sha256(evidence_file.read_bytes()).hexdigest(),
        "matplotlib": matplotlib.__version__, "renderer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "captions": [{k: row[k] for k in ("figure_id", "suggested_research_paper_caption", "relevant_findings", "limitations")}
                     for row in items],
    }, indent=2) + "\n", encoding="utf-8")
    with INDEX.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(index + items)


if __name__ == "__main__":
    main()
