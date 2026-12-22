#!/usr/bin/env python3
"""Render versioned figures from verified, publication-safe Phase 6.4 aggregates."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

CANDIDATES = ("LOG-DURATION", "LOG-BWD-BYTES", "SHARE-PACKETS", "SHARE-BYTES", "ASYM-PACKET-SIZE", "CV-IAT-FLOW")
SEEDS = ("20261205", "20261206")
BLUE, ORANGE, GREEN = "#0072B2", "#D55E00", "#008A68"
SOURCES = {}


def read_rows(root, name):
    with (root / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def save(fig, out, name, caption, files):
    for extension in ("png", "pdf", "svg"):
        fig.savefig(out / f"{name}.{extension}", dpi=300)
    plt.close(fig)
    SOURCES[name] = {"caption": caption, "numerical_inputs": files}


def validity(root, out):
    source = "candidate_quality_exact.csv"
    rows = read_rows(root, source)
    by_group = {(r["candidate"], r["scope"], r["raw_label"] or r["binary_class"]): r for r in rows}
    groups = [("all_fit", ""), ("binary_class", "BENIGN"), ("binary_class", "ATTACK"),
              *(("raw_label", label) for label in ("LDAP", "MSSQL", "NetBIOS", "Portmap"))]
    fig, axes = plt.subplots(2, 1, figsize=(11, 6.3), layout="constrained", height_ratios=(4, 1))
    labels = ["All fit", "BENIGN", "ATTACK", "LDAP", "MSSQL", "NetBIOS", "Portmap"]
    matrix = [[int(by_group[c, s, g]["disposition_eligible"]) / int(by_group[c, s, g]["rows"])
               for s, g in groups] for c in CANDIDATES]
    ax = axes[0]
    ax.imshow(matrix, cmap="Blues", aspect="auto", vmin=0, vmax=1)
    ax.set(xticks=range(len(labels)), xticklabels=labels, yticks=range(6), yticklabels=CANDIDATES)
    for i, rates in enumerate(matrix):
        for j, value in enumerate(rates):
            label = f"{100*value:.3f}%" if value < .01 else f"{100*value:.2f}%"
            ax.text(j, i, label, ha="center", va="center", color="white" if value > .65 else "#172B40", fontsize=9)
    ax.set_title("Eligible output or log-domain support by Fold 2 fit population")
    ax = axes[1]
    reasons = ("zero_denominator", "one_sided", "insufficient_packets")
    colors = (BLUE, ORANGE, GREEN)
    for i, c in enumerate(CANDIDATES[3:]):
        r = by_group[c, "all_fit", ""]
        left = 0
        for reason, color in zip(reasons, colors):
            width = int(r[f"disposition_{reason}"]) / int(r["rows"])
            ax.barh(i, width, left=left, color=color, label=reason.replace("_", " ") if i == 0 else None)
            left += width
    ax.set(yticks=range(3), yticklabels=CANDIDATES[3:], xlim=(0, 1), xlabel="Fraction of full fit population with unavailable output")
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(loc="upper center", bbox_to_anchor=(.5, -.45), ncol=3, frameon=False)
    save(fig, out, "validity", "Exact fit quality. Log rows show domain support plus a separately verified finite endpoint check. "
         "Unavailable-output reasons are mutually exclusive. The SHARE-BYTES missing fraction is 0.0358%.", [source])


def paired_mi(root, out):
    source = "candidate_mi_recomputed.csv"
    rows = read_rows(root, source)
    fig, axes = plt.subplots(3, 2, figsize=(12.0, 10.2), layout="constrained")
    for c, ax in zip(CANDIDATES, axes.flat):
        subset = [r for r in rows if r["candidate"] == c]
        comparators = list(dict.fromkeys(r["comparator"] for r in subset))
        for i, seed in enumerate(SEEDS):
            for j, comparator in enumerate(comparators):
                pair = [r for r in subset if r["seed"] == seed and r["comparator"] == comparator]
                cand, base = (next(r for r in pair if r["feature"] == f) for f in (c, comparator))
                x, y = (float(r["recomputed_adjusted_mi_nats"]) for r in (cand, base))
                pos = j + (i-.5)*.30
                ax.hlines(pos, min(x, y), max(x, y), color="#A0A9B1", linewidth=1)
                ax.scatter(x, pos, marker=("o", "D")[i], s=34, color=BLUE, zorder=3)
                ax.scatter(y, pos, marker=("o", "D")[i], s=48, facecolors="none", edgecolors=ORANGE, zorder=4)
        a, b = (next(r for r in subset if r["seed"] == seed) for seed in SEEDS)
        ax.set_yticks(range(len(comparators)), comparators, fontsize=8)
        ax.set_xlabel("Adjusted MI (nats), panel-specific scale")
        ax.set_title(f"{c}  |  retained ATTACK {a['retained_attack']} / {b['retained_attack']}", fontsize=10)
        ax.grid(axis="x", alpha=.23)
        ax.set_xlim(left=0)
    fig.suptitle("Matched complete-case MI\nBlue filled: candidate · orange outline: baseline · circle: seed 20261205 · diamond: seed 20261206")
    save(fig, out, "matched_mi", "Within each comparator and seed, the candidate and baseline use identical retained rows and class support. "
         "Panels have different populations and scales. Compare within pairs only.", [source])


def dependence(root, out):
    source = "candidate_spearman.csv"
    rows = read_rows(root, source)
    groups = ("natural", "BENIGN", "ATTACK")
    fig, axes = plt.subplots(1, 3, sharey=True, figsize=(13, 9), layout="constrained")
    pairs = list(dict.fromkeys((r["candidate"], r["feature_right"]) for r in rows))
    for scope, ax in zip(groups, axes):
        for j, (candidate, comparator) in enumerate(pairs):
            matches = [r for r in rows if (r["candidate"], r["feature_right"], r["scope"]) ==
                       (candidate, comparator, scope)]
            for i, seed in enumerate(SEEDS):
                r = next(row for row in matches if row["seed"] == seed)
                y = j + (i-.5)*.27
                if r["spearman_rho"]:
                    ax.scatter(float(r["spearman_rho"]), y, color=(BLUE, ORANGE)[i], s=16)
                else:
                    ax.text(.98, y, f"NA ({r['pairwise_valid_n']})", va="center", ha="right", fontsize=7, color=(BLUE, ORANGE)[i])
        ax.set(xlim=(-1.08, 1.08), xlabel="Spearman ρ", title=scope)
        ax.axvline(0, color="#BEC4CB", linewidth=.8)
    axes[0].set_yticks(range(len(pairs)), [f"{a} / {b}" for a, b in pairs], fontsize=8)
    axes[0].invert_yaxis()
    fig.suptitle("Candidate–baseline rank dependence by population · blue: seed 20261205 · orange: seed 20261206")
    save(fig, out, "rank_dependence", "Signed paired Spearman by population and seed. NA includes its pairwise finite sample count "
         "and is kept separate from zero correlation.", [source])


def stability(root, out):
    source = "candidate_distribution_sampled.csv"
    rows = read_rows(root, source)
    fig, axes = plt.subplots(2, 1, figsize=(10, 7), layout="constrained", sharex=True)
    for i, seed in enumerate(SEEDS):
        for scope, symbol in (("natural", "o"), ("ATTACK", "^")):
            selected = {r["candidate"]: r for r in rows if (r["seed"], r["scope"], r["role"]) == (seed, scope, "after")}
            for j, c in enumerate(CANDIDATES):
                r = selected[c]
                x = j + (i-.5)*.35 + (-.065 if scope == "natural" else .065)
                label = f"{seed} · {scope}" if j == 0 else None
                axes[0].scatter(x, int(r["finite_n"])/int(r["rows"]), color=(BLUE, ORANGE)[i], marker=symbol, label=label)
                axes[1].scatter(x, float(r["largest_point_mass_fraction"]), color=(BLUE, ORANGE)[i], marker=symbol)
    axes[0].set_yscale("log")
    axes[0].set_ylabel("Finite sample fraction (log scale)")
    axes[0].legend(ncols=2, frameon=False)
    axes[1].set(ylabel="Largest exact point mass among finite outputs", ylim=(0, 1.07))
    axes[1].set_xticks(range(6), CANDIDATES, rotation=20, ha="right")
    fig.suptitle("Seed sensitivity of coverage and concentration")
    save(fig, out, "seed_sensitivity", "Natural samples contain 100,000 rows each. ATTACK-conditioned samples contain 25,000 rows each. "
         "Point masses use only the finite candidate outputs, which can be scarce.", [source])


def quantiles(root, out):
    source = "candidate_distribution_sampled.csv"
    rows = read_rows(root, source)
    fig, axes = plt.subplots(3, 2, figsize=(10, 9), layout="constrained")
    for c, ax in zip(CANDIDATES, axes.flat):
        order = [(seed, scope) for seed in SEEDS for scope in ("natural", "BENIGN", "ATTACK")]
        selected = {(r["seed"], r["scope"]): r for r in rows if r["candidate"] == c and r["role"] == "after"}
        for j, key in enumerate(order):
            r = selected[key]
            values = [float(r[k]) for k in ("p01", "p25", "median", "p75", "p99")]
            ax.hlines(j, values[0], values[-1], color="#98A7B6")
            ax.hlines(j, values[1], values[3], color=BLUE, linewidth=3)
            ax.scatter(values[2], j, marker="|", s=75, color=ORANGE)
        ax.set_yticks(range(len(order)), [f"{seed[-2:]} · {scope} (n={int(selected[seed, scope]['finite_n']):,})"
                                        for seed, scope in order], fontsize=8)
        ax.invert_yaxis()
        ax.set(title=c, xlabel="Dimensionless candidate value")
    fig.suptitle("Exported quantiles of finite outputs · p01–p99 line, IQR bar, median tick")
    save(fig, out, "quantiles", "Exported quantiles for each seed and population. Very small ATTACK-conditioned subsets make "
         "asymmetry and flow IAT quantiles unstable. These summaries do not reconstruct histograms.", [source])


def scales(root, out):
    source = "candidate_scale_diagnostics.json"
    rows = json.loads((root / source).read_bytes())["scales"]
    fig, axes = plt.subplots(1, 2, figsize=(9, 4), layout="constrained")
    for candidate, ax in zip(CANDIDATES[:2], axes):
        pair = [r for r in rows if r["candidate"] == candidate]
        bars = ax.bar([str(r["seed"]) for r in pair], [r["positive_n"] for r in pair], color=[BLUE, ORANGE])
        ax.bar_label(bars, labels=[f"{r['positive_n']:,}\ns = {r['value']:g}" for r in pair], padding=3)
        ax.axhline(100, color="#364A5E", linestyle=":", label="100 minimum")
        ax.set_ylim(0, max(r["positive_n"] for r in pair)*1.38)
        ax.set(title=f"{candidate}\nscale units: {pair[0]['units']}", ylabel="Positive finite rows of 100,000")
        ax.legend(frameon=False)
    fig.suptitle("Fit-only log scale support · blue reference, orange sensitivity only")
    save(fig, out, "scale_support", "Scales are positive-only Type-7 sample medians. Both outcomes use the same reference "
         "scale. Panel axes differ to make the scarce backward-byte positives visible.", [source])


def performance(root, out):
    source = "runtime_memory.csv"
    rows = read_rows(root, source)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5), layout="constrained")
    labels = ["Synthetic\n260,000 rows", "Real\n20,364,525 rows"]
    bars = axes[0].bar(labels, [float(r["wrapper_seconds"]) for r in rows], color=(BLUE, ORANGE))
    axes[0].bar_label(bars, fmt="%.1f", padding=3)
    axes[0].set(ylabel="Wrapper elapsed time (s)", ylim=(0, 825))
    for i, (field, label) in enumerate((("app_peak_rss_bytes", "Application peak RSS"),
                                       ("scheduler_memory_bytes", "Scheduler memory field"))):
        bars = axes[1].bar([j+(i-.5)*.33 for j in range(2)], [int(r[field])/2**20 for r in rows],
                           width=.31, color=(BLUE, GREEN)[i], label=label)
        axes[1].bar_label(bars, fmt="%.1f", padding=3)
    axes[1].set(xticks=range(2), xticklabels=labels, ylabel="Memory (MiB)", ylim=(0, 940))
    axes[1].legend(frameon=False, loc="upper center")
    fig.suptitle("HPC operating measurements from two different workloads")
    save(fig, out, "runtime_memory", "The synthetic wrapper includes fixture generation and checks. The real wrapper "
         "includes release/preflight and production routing. Scheduler memory and application peak RSS use distinct accounting.", [source])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    root, out = args.input.resolve(), args.output.resolve()
    verification = root / "verification.json"
    evidence = json.loads(verification.read_bytes())
    if out.is_relative_to(root) or evidence["run_id"] != "phase64_real_fold2_v2_001":
        parser.error("requires a verified versioned real-analysis directory and a separate output")
    digests = evidence["analysis_output_sha256"]
    for name in ("candidate_quality_exact.csv", "candidate_distribution_sampled.csv", "candidate_spearman.csv",
                 "candidate_mi_recomputed.csv", "candidate_scale_diagnostics.json", "runtime_memory.csv"):
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != digests[name]:
            parser.error(f"aggregate digest mismatch: {name}")
    out.mkdir(parents=True, exist_ok=False)
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                         "font.family": "DejaVu Sans", "pdf.fonttype": 42})
    for plot in (validity, paired_mi, dependence, stability, quantiles, scales, performance):
        plot(root, out)
    (out / "figure_provenance.json").write_text(json.dumps({
        "run_id": evidence["run_id"], "matplotlib_version": matplotlib.__version__,
        "verification_json_sha256": hashlib.sha256(verification.read_bytes()).hexdigest(),
        "renderer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "figures": SOURCES,
        "source_sha256": {name: digests[name] for name in sorted({
            name for figure in SOURCES.values() for name in figure["numerical_inputs"]})},
    }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
