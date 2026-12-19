#!/usr/bin/env python3
"""Optional aggregate-only Phase 6.4 figure renderer."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    source, out = args.input.resolve(), args.output.resolve()
    if out == source or source in out.parents:
        parser.error("output must be outside the immutable evidence directory")
    provenance_file = source / "assessment_provenance.json"
    provenance = json.loads(provenance_file.read_bytes())
    if (provenance.get("schema") not in {"phase64-assessment-v1", "phase64-assessment-v2"}
            or provenance.get("status") != "complete"
            or provenance.get("scope") != "synthetic_only"):
        parser.error("this renderer revision accepts completed synthetic assessments only")
    data = source / "candidate_distribution_sampled.csv"
    data_hash = hashlib.sha256(data.read_bytes()).hexdigest()
    if provenance["output_sha256"].get(data.name) != data_hash:
        parser.error("input aggregate digest differs from recorded output hash")
    with data.open(encoding="utf-8", newline="") as stream:
        rows = [row for row in csv.DictReader(stream)
                if row["role"] == "after" and row["scope"] == "natural"]
    if not rows:
        parser.error("no natural sample candidate summaries")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    seeds = sorted({row["seed"] for row in rows})
    candidates = list(dict.fromkeys(row["candidate"] for row in rows))
    if len(rows) != len(seeds) * len(candidates) or len(seeds) != 2:
        parser.error("incomplete candidate and seed grid")
    by_key = {(r["candidate"], r["seed"]): r for r in rows}
    out.mkdir(parents=True, exist_ok=False)
    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    for i, seed in enumerate(seeds):
        ypos = [j + (i - .5) * .32 for j in range(len(candidates))]
        ax.barh(ypos, [int(by_key[name, seed]["finite_n"]) / int(by_key[name, seed]["rows"])
                       if int(by_key[name, seed]["rows"]) else 0 for name in candidates],
                height=.3, label=f"Seed {seed}", color=("#0072B2", "#D55E00")[i])
    ax.set_yticks(range(len(candidates)), candidates)
    ax.set_xlim(0, 1)
    ax.set_xlabel("Finite fraction of the natural fit sample")
    ax.set_title("Synthetic fixture only | Phase 6.4 candidate validity")
    ax.legend(frameon=False, loc="lower right")
    for suffix in ("png", "pdf", "svg"):
        fig.savefig(out / f"synthetic_candidate_validity.{suffix}", dpi=300)
    plt.close(fig)
    with (out / "figure_data.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (out / "figure_provenance.json").write_text(json.dumps({
        "scope": "synthetic_only", "input_run_id": provenance["run_id"], "input_table_sha256": data_hash,
        "input_provenance_sha256": hashlib.sha256(provenance_file.read_bytes()).hexdigest(),
        "renderer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "matplotlib": matplotlib.__version__,
        "caption": "Finite-output fractions by candidate and seed in generated Fold 2 fit samples, "
                   "with reference-seed scales applied to both samples.",
        "limitation": "Generated fixture only. Fraction zero can include a deferred log candidate. "
                      "No network traffic or production feature availability is measured.",
    }, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
