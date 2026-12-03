"""Render conceptual causal-contract diagrams from saved JSON (no data scan)."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle


ROOT = Path(__file__).resolve().parents[1]
INDEX_FIELDS = [
    "figure_id", "figure_title", "development_phase", "evaluation_protocol",
    "experiment_or_run_id", "dataset_partition", "source_report_or_metrics_file",
    "plotting_script", "figure_file_paths", "suggested_research_paper_caption",
    "relevant_findings", "limitations", "status",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def draw_timing(out: Path, data: dict) -> list[Path]:
    spec = data["timing_diagram"]
    fig, ax = plt.subplots(figsize=(7.1, 3.4), constrained_layout=True)
    ax.set_xlim(-0.2, 3.2)
    ax.set_ylim(-0.7, 1.35)
    ax.axis("off")
    positions = spec["layout_positions"]
    colors = ["#355C7D", "#2A9D8F", "#E9C46A", "#6A4C93"]
    for x, label, color in zip(positions, spec["stages"], colors):
        ax.scatter([x], [0.35], s=180, color=color, zorder=3, edgecolor="white", linewidth=1.2)
        ax.text(x, 0.08, label, ha="center", va="top", fontsize=9, weight="bold", wrap=True)
    for i, interval in enumerate(spec["intervals"]):
        x0 = positions[i] + 0.1
        x1 = positions[i + 1] - 0.1
        ax.add_patch(FancyArrowPatch((x0, 0.35), (x1, 0.35), arrowstyle="-|>",
                                     mutation_scale=12, color="#4A5568", linewidth=1.5))
        ax.text((x0 + x1) / 2, 0.83, interval["label"], ha="center", va="center",
                fontsize=8.5, color="#263238", wrap=True)
    ax.text(1.5, -0.52, "Conceptual order only — not to scale; no timing or performance values",
            ha="center", va="center", fontsize=8, color="#9B2226", style="italic")
    ax.set_title("Completed-flow prediction has distinct timing stages", fontsize=12, pad=8)
    return _save_triplet(fig, out, f"{data['run_id']}_completed_flow_timing")


def draw_windows(out: Path, data: dict) -> list[Path]:
    fig, ax = plt.subplots(figsize=(7.1, 4.0), constrained_layout=True)
    ax.set_xlim(-0.1, 10.6)
    ax.set_ylim(-0.3, 3.5)
    ax.axis("off")
    blocks = [(0, 4.2, "Fit partition", "#DDEBF7"),
              (4.2, 5.1, "Embargo", "#F4CCCC"),
              (5.1, 10.2, "Validation partition", "#E2F0D9")]
    for x0, x1, label, color in blocks:
        ax.add_patch(Rectangle((x0, 0.0), x1 - x0, 2.7, facecolor=color,
                               edgecolor="#53616B", linewidth=1.0))
        ax.text((x0 + x1) / 2, 2.38, label, ha="center", va="center", fontsize=9, weight="bold")
    fit_x = [0.8, 1.9, 3.0]
    fit_labels = ["history 2", "history 1", "current fit"]
    for x, label in zip(fit_x, fit_labels):
        ax.scatter([x], [1.35], s=100, color="#355C7D", zorder=3)
        ax.text(x, 0.98, label, ha="center", va="top", fontsize=8)
    ax.add_patch(FancyArrowPatch((0.8, 1.35), (3.0, 1.35), arrowstyle="-|>",
                                 mutation_scale=12, color="#355C7D", linewidth=2))
    ax.text(1.9, 1.75, "Fit-only window", ha="center", fontsize=8, color="#23415A")
    val_x = [6.2, 8.0]
    for x, label in zip(val_x, ["history val", "current val"]):
        ax.scatter([x], [1.35], s=100, color="#2A7F62", zorder=3)
        ax.text(x, 0.98, label, ha="center", va="top", fontsize=8)
    ax.add_patch(FancyArrowPatch((6.2, 1.35), (8.0, 1.35), arrowstyle="-|>",
                                 mutation_scale=12, color="#2A7F62", linewidth=2))
    ax.text(7.1, 1.75, "Validation-local window", ha="center", fontsize=8, color="#1F5B47")
    ax.add_patch(FancyArrowPatch((3.0, 0.52), (6.2, 0.52), arrowstyle="-|>",
                                 mutation_scale=12, color="#B42318", linewidth=1.7,
                                 linestyle="--"))
    ax.text(4.6, 0.28, "FORBIDDEN: cross-boundary context", ha="center", va="top",
            fontsize=8, color="#9B2226", weight="bold")
    ax.text(5.05, 3.08, "Windows stay inside one fold, partition and reviewed context",
            ha="center", fontsize=9, weight="bold")
    ax.text(5.05, -0.15, "Conceptual illustration only — no real rows, window counts or model results",
            ha="center", fontsize=8, color="#9B2226", style="italic")
    ax.set_title("Historical windows are partition-local", fontsize=12, pad=8)
    return _save_triplet(fig, out, f"{data['run_id']}_partition_local_windows")


def _save_triplet(fig, out: Path, stem: str) -> list[Path]:
    paths = []
    for ext in ("png", "pdf", "svg"):
        path = out / f"{stem}.{ext}"
        fig.savefig(path, dpi=300, facecolor="white", bbox_inches="tight")
        paths.append(path)
    plt.close(fig)
    return paths


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="20261203_causal_001")
    args = parser.parse_args()
    data_dir = ROOT / "reports" / "figures" / "data" / args.run_id
    figure_dir = ROOT / "reports" / "figures" / "phase5_preprocessing" / args.run_id
    if not data_dir.is_dir():
        parser.error(f"saved conceptual input directory does not exist: {data_dir}")
    if figure_dir.exists():
        parser.error(f"refusing to overwrite existing figure run: {figure_dir}")
    figure_dir.mkdir(parents=True)
    input_path = data_dir / "causal_illustrations.json"
    data = json.loads(input_path.read_text(encoding="utf-8"))
    if data["run_id"] != args.run_id:
        parser.error("input run ID does not match --run-id")
    figures = [("completed_flow_timing", "Completed-flow Prediction Timing",
                draw_timing(figure_dir, data), data["captions"]["timing"],
                "Shows flow start, completion, export availability and inference as distinct conceptual events."),
               ("partition_local_windows", "Partition-local Historical Windows",
                draw_windows(figure_dir, data), data["captions"]["windows"],
                "Shows separate fit and validation windows with an embargo and forbidden crossing.")]
    limitations = "Conceptual only; no source rows, timings, latency, detection delay, model results, or window support measured. Timestamp semantics and deployment availability remain unverified."
    with (ROOT / "reports" / "figures" / "FIGURE_INDEX.csv").open("a", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=INDEX_FIELDS)
        for slug, title, paths, caption, finding in figures:
            writer.writerow({
                "figure_id": f"{args.run_id}_{slug}",
                "figure_title": title,
                "development_phase": "Phase 5 causal contract review",
                "evaluation_protocol": "Protocol A binary; conceptual design only",
                "experiment_or_run_id": args.run_id,
                "dataset_partition": "No dataset rows; illustrative",
                "source_report_or_metrics_file": str(input_path.relative_to(ROOT)),
                "plotting_script": "scripts/plot_causal_contract.py",
                "figure_file_paths": ";".join(str(path) for path in paths),
                "suggested_research_paper_caption": caption,
                "relevant_findings": finding,
                "limitations": limitations,
                "status": "exploratory",
            })
    provenance = {
        "run_id": args.run_id,
        "purpose": "conceptual illustration; not measured research results",
        "input_json": str(input_path.relative_to(ROOT)),
        "input_sha256": sha256(input_path),
        "plotting_script": "scripts/plot_causal_contract.py",
        "plotting_script_sha256": sha256(Path(__file__)),
        "matplotlib_version": matplotlib.__version__,
        "backend": matplotlib.get_backend(),
        "formats": ["PNG 300 DPI", "PDF", "SVG"],
        "figures": [str(p.relative_to(ROOT)) for item in figures for p in item[2]],
        "source_csv_accessed": False,
        "measured_timing_or_performance": False,
        "limitations": ["Conceptual layout coordinates are not measurements.",
                        "Timestamp semantics, exporter availability, latency and detection delay are unverified."],
    }
    (data_dir / "plot_provenance.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    print(f"Rendered {len(figures)} conceptual figures under {figure_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
