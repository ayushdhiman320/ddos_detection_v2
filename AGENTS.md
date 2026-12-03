# Project Instructions — DDoS Detection V2.0

Before changing project files, consult `MASTER_BLUEPRINT.md`, `PROJECT_STATUS.md`, `Decision.md`, and `VISUALIZATION_PLAN.md` for the active phase, approved scope, and permanent result-logging workflow. Follow the user's latest explicit directions and approval gates.

## Scientific and data-safety requirements

- Do not modify source datasets or unrelated projects. All generated data, artifacts, reports and figures must go to project-owned paths outside source dataset directories.
- The December 1 source holdout is locked. Do not read December source CSVs for development or tuning. December aggregate reports may be visualized descriptively only, with provenance, and cannot inform Protocol A choices.
- Protocol B is inactive until explicitly approved. Do not train models, run source-data preprocessing, generate a full cleaned dataset, run feature selection, or submit HPC jobs unless the current user authorization permits that exact action.
- Preserve Protocol A's existing outer assignment. Require a reviewed and frozen inner-fold manifest plus a reviewed boundary audit before any source-data fit. Do not infer final fold boundaries from provisional reports.
- Preserve raw labels and distinguish binary support from raw-attack-type coverage. Treat recurring Flow IDs as screening evidence, not proof of duplicate events or leakage. Do not use the invalid `min_seg_size_forward` backward-packet relationship.
- Use chunked, memory-aware processing. Report limitations and failed/partial runs; do not imply that an aggregate count audit inspected row-level data.

## Reproducible research outputs

- Apply `VISUALIZATION_PLAN.md` at each phase. Save numerical results and provenance alongside evidence-based plots during the phase that produced them; never fabricate missing measurements.
- Use Matplotlib `Agg` for paper-ready figures where available. Plotting must be optional to successful processing/training; retain numerical outputs if plotting dependencies are unavailable.
- Version output directories and never overwrite final figures or fitted artifacts. Keep `reports/figures/FIGURE_INDEX.csv` current when plots are rendered.
- For every future training run, save enough configuration, split/artifact IDs, seeds, software versions, history, metrics, curves, timing and resource data to reproduce figures without retraining.
- Do not claim HPC compatibility until the target environment has run the synthetic verification and compatibility probe.

## GitHub version-control workflow

- The project remote is `https://github.com/ayushdhiman320/ddos_detection_v2.git` on branch `main`.
- Commit and push each completed project change, including new code, documentation, reports and figures, so the GitHub copy stays current for collaborators and ChatGPT.
- Never commit source dataset files, credentials, local virtual environments, caches or unrelated projects. Keep generated research outputs versioned and preserve provenance/phase guardrails.
- If authentication or network access prevents a push, retain the local commit, report the exact blocker, and push it once access is restored. Never ask the user to paste a password, token, or device code into chat.
