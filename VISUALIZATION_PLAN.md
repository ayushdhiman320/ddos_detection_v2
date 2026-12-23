# Research Visualization and Result Logging Plan

Status: permanent project workflow policy, adopted 2026-12-02. Apply from the current Phase 5 planning work through publication and authorized deployment evaluation.

## Purpose and guardrails

Every meaningful numerical result from an approved development phase, data analysis, experiment or evaluation should be saved in reproducible numerical form and, when supported by evidence, represented in a research-ready figure or table during that phase. This requirement does not authorize reading additional source data, opening the December holdout, preprocessing, feature selection, model training, evaluation or HPC submission. Existing project scope approvals still control.

Never invent, interpolate or estimate measurements for visual completeness. Mark candidate split diagrams provisional; distinguish exploratory, pilot and final research outputs. A final figure is immutable: create a new versioned run instead of overwriting it. Exploratory and pilot outputs must be labeled as such in the filename, caption and index.

## Figure standards

- Use Matplotlib with the non-interactive `Agg` backend for repeatable local/HPC rendering. Seaborn is optional. Plotting is a separate command and optional to the success of data processing or training.
- Save important figures as PNG at 300 DPI minimum and PDF/SVG when vector output is appropriate. Use a white background, colorblind-friendly consistent palette, readable publication fonts, clear labels/units/legends, unclipped layouts, and dimensions suitable for single-column (about 3.5 in) or double-column (about 7.1 in) use.
- Use log scales for severe count imbalance and identify them explicitly. Use error bars/intervals only when computed from saved repeated measurements. Keep illustrative architecture diagrams visually distinct from measured results.
- Each figure must have machine-readable numerical input (CSV or JSON), a caption, source report references, a run/experiment ID, and a limitations note. Prefer saved reports and metrics over rescanning source datasets or rerunning models.
- Record software/library versions, configuration hash, dataset and partition IDs, random seed(s), script path and creation date in provenance. Plotting failure must not invalidate an otherwise successful data or training run; preserve metrics and provide a standalone rendering command.

## Naming, storage and index

Store outputs below `reports/figures/` using phase directories and versioned run IDs:

```text
reports/figures/
  FIGURE_INDEX.csv
  data/<run_id>/                 # CSV/JSON numbers and provenance
  phase1_dataset_profile/<run_id>/
  phase2_binary_split/<run_id>/
  phase3_eda/<run_id>/
  phase4_taxonomy/<run_id>/
  phase5_preprocessing/<run_id>/
  phase6_feature_engineering/<run_id>/
  phase7_ml_baselines/<run_id>/
  phase8_behavior_hierarchy/<run_id>/
  phase9_temporal_sequences/<run_id>/
  phase10_deep_learning/<run_id>/
  phase11_proposed_model/<run_id>/
  phase12_ablations/<run_id>/
  phase13_final_evaluation/<run_id>/
  phase14_realtime/<run_id>/
```

Use `phaseNN_<topic>_<run-id>_<slug>.<png|pdf|svg>` names. The non-overwritable-by-convention run directory and plotting command must refuse an existing output run ID. Keep final outputs versioned; mark replaced figures `superseded` in the index.

`FIGURE_INDEX.csv` columns: Figure ID, title, development phase, evaluation protocol, experiment/run ID, dataset partition, source report or metrics file, plotting script, figure paths, suggested paper caption, findings, limitations, status (`exploratory`, `pilot`, `final`, or `superseded`). Do not index an unrendered chart as completed; retain its numeric source in `reports/figures/data/` until rendering succeeds.

## Phase requirements

| Phase | When evidence exists, create |
|---|---|
| 1 Dataset profiling | Overall binary imbalance, raw-label distribution, dataset-group distribution and class imbalance; describe December aggregates only with provenance and never use them to tune Protocol A. |
| 2 Splitting | Temporal attack-label and binary support, partition counts/boundaries, rolling-origin timeline, validation coverage and embargo intervals; add boundary-audit summaries after approved audit completion. |
| 3 EDA/data quality | Missing, infinite and negative-value counts; constant/duplicate summaries; feature distributions and correlations only when supported by saved statistics. Exclude the known invalid `min_seg_size_forward` backward-packet relationship. |
| 4 Taxonomy | Raw-label counts, candidate mappings, unknown/held-out support and hierarchy diagrams; identify proposed mappings as provisional. |
| 5 Preprocessing | Feature count before/after approved exclusions, invalid-value treatment, and before/after distributions only when actual transformed samples exist. |
| 6 Feature engineering/selection | Feature correlations and importance/rankings; selected count and performance trade-offs only after explicit approval and completed evaluation. |
| 7 ML baselines | Confusion matrices, normalized confusion matrices, ROC/PR, precision/recall/F1 and per-class metrics, runtime/latency when measured. |
| 8 Behavior hierarchy | Class behavioral profiles, inter-class distance, dendrogram, candidate groups, stability and validation performance. |
| 9 Temporal sequences | Window/sequence construction diagnostics, label/sequence support, boundary checks; no sequence diagram implies performance. |
| 10 Deep learning | Train/validation loss, accuracy, macro-F1, learning rate and early stopping where logged; confusion, ROC/PR when supported. |
| 11 Proposed model | Stage-wise and per-class metrics, conditional vs end-to-end results, routing errors, early exits and inference cost. |
| 12 Ablations | Component comparisons, uncertainty/seed variation and computation trade-offs for approved ablations only. |
| 13 Final evaluation | Overall/per-class and generalization metrics, FP/FN rates, timing, model size and variability; test-set results only after explicit holdout-unlock approval. |
| 14 Real-time | Average/p95/p99 latency, throughput, CPU/memory, detection delay, routing cost and performance only under authorized controlled traffic. |

Generate only plots supported by actual evidence. This list is not a reason to add unnecessary scans, metrics or experiments.

## Numerical experiment records

Before each authorized training run, define a versioned result schema and save enough compact values to regenerate plots without retraining: model/config, seeds, data/split/artifact IDs and hashes, software versions, train/validation history, aggregate and per-class metrics, confusion matrices, ROC/PR coordinates where used, runtime, measured inference latency, model size and resource usage. Save predictions/probabilities only when needed for later curves or error analysis; prefer efficient typed/compressed files. Failed/partial runs and limitations belong in the research log.

## Current implementation and command

`scripts/generate_research_figures.py` exports report-derived CSV/JSON under `reports/figures/data/<run_id>/` without opening source CSVs. Run `python scripts/generate_research_figures.py --data-only --run-id <unique-id>` when Matplotlib is unavailable. For figures, run the same command without `--data-only` in an environment where Matplotlib is installed. It uses `Agg`, exports PNG/PDF/SVG, creates phase/run directories, and adds rendered figures to `FIGURE_INDEX.csv`. At the 2026-12-02 checkpoint the default local Python lacked Matplotlib; numerical data had been exported pending a plotting environment. A plotting environment was subsequently verified and the dated run status below records rendered figures.

## Approved fold roles and pending gates (2026-12-02)

Fold 1 of `coverage_priority_3fold` is approved as the low-data/unseen-attack stress check. Folds 2 and 3 are the primary model-selection folds. Report all fold results; do not include Fold 1 in the primary score, and do not add a fourth fold. Candidate intervals remain provisional until the user reviews boundary-audit evidence and freezes the manifest.

The score aggregation proposal is the arithmetic mean of the same metric independently calculated on Folds 2 and 3. Freeze the metric, threshold/decision rule and aggregation before any training. Metric and threshold remain unresolved.

The audit was synthetically verified after fixes for one-time-per-chunk gap counting and pandas timestamp resolution. No actual dataset scan or HPC run took place. See `PHASE5_HPC_RUNBOOK.md` for manual commands. Continue to preserve raw datasets and keep December, Protocol B, and model training out of scope until their gates are explicitly satisfied.

## 2026-12-03 implementation status

The local plotting environment now has Matplotlib 3.11.2. Corrected boundary-audit run `20261203_boundary_002` is rendered as PNG (300 DPI), PDF and SVG; its numerical inputs and provenance are under `reports/figures/data/20261203_boundary_002/`, and the three figures are registered in `FIGURE_INDEX.csv`. It is reproducible from the saved audit JSON with `scripts/plot_boundary_audit.py` and a fresh run ID. Do not overwrite existing runs.

## 2026-12-04 completed-flow support audit visualization status

The HPC aggregate audit completed and figures must be rendered only from `reports/dataset/phase5/completed_flow_support_50289.mgmt01/`; never rescan the source CSVs for plotting. `scripts/plot_completed_flow_support_results.py` is the output-driven renderer. The initial corrected-data layout run `20261204_support_audit_001` was visually reviewed, then superseded after label-overlap issues were found. The final layout run `20261204_support_audit_002` contains five figures as PNG (300 DPI), PDF and SVG under `reports/figures/phase5_preprocessing/20261204_support_audit_002/`, with numerical CSVs, captions and provenance under `reports/figures/data/20261204_support_audit_002/`. Its entries are indexed as pilot; `001` remains indexed as superseded. Figures were rendered from saved aggregate reports only.

### 2026-12-05 Fold 2 measured preprocessing figures

After the approved Fold 2 fit completed, `scripts/plot_preprocessing_fit_report.py` rendered nine figures from the saved fit report, verified artifact parameters and bounded validation preview. Run `20261205_fold2_results_001` is stored as PNG (300 DPI), PDF and SVG under `reports/figures/phase5_preprocessing/`; supporting aggregate CSVs, captions and sanitized provenance are under `reports/figures/data/`. All nine entries are in `FIGURE_INDEX.csv` as pilot. The preview charts explicitly describe a source-order prefix of 5,000 eligible validation rows and must not be generalized to full validation. No source CSV was accessed for visualization. Full interpretation: `reports/dataset/phase5/FOLD2_PREPROCESSING_RESULTS_20261205.md`.

### 2026-12-05 Fold 3 result and cross-fold comparison

The generalized `scripts/plot_preprocessing_fit_report.py` rendered the accepted Fold 3 fit/preview data without reading source CSVs. Corrected run `20261205_fold3_results_002` contains nine figures in PNG (300 DPI), PDF and SVG; run `001` is retained and marked superseded after its raw-label caption was corrected. Numerical CSVs, captions and sanitized provenance are under `reports/figures/data/20261205_fold3_results_002/`. A five-figure preliminary Fold 2/Fold 3 comparison is under run `20261205_fold2_fold3_comparison_001`, with backing numbers/provenance alongside it. All current figures are indexed as pilot. F3's source-order preview is entirely Syn and nonrepresentative. Full review and limitations: `reports/dataset/phase5/FOLD3_PREPROCESSING_RESULTS_20261205.md`.


### 2026-12-05 Phase 5 final preprocessing figures

Fold 1 scientific result figures are indexed as accepted under run `20261205_fold1_results_001` (nine plots, PNG at 300 DPI/PDF/SVG) with safe aggregate CSVs, captions and provenance under `reports/figures/data/20261205_fold1_results_001/`. The consolidated three-fold comparison is run `20261205_three_fold_comparison_007` (seven figures) with numerical tables and provenance alongside it. Figures cover support/class balance, raw attack-label coverage and containment, normalized cleaning counters, median estimation, fold-specific scaling and parameter differences, preview composition/extremes, and runtime/throughput/memory scopes. All were rendered from saved, sanitized reports and bounded previews; no source CSV or December source was opened. `FIGURE_INDEX.csv` is current. Full interpretation and figure links are in the Phase 5 final report.

### 2026-12-05 Phase 6.2 evidence-classification figure

Rendered `20261205_phase6_semantics_001_phase6_feature_semantics_inventory` from the completed 66-feature semantic inventory only. It shows feature-family counts and earliest-plausible-observation classifications. Numerical backing CSVs, caption and provenance are in `reports/figures/data/20261205_phase6_semantics_001/`; PNG (300 DPI), PDF and SVG are in `reports/figures/phase6_feature_engineering/20261205_phase6_semantics_001/`; the entry is registered in `FIGURE_INDEX.csv`. This is an evidence-classification inventory, not a traffic distribution, statistical result, or deployment validation. No source data was read. Measured Phase 6 plots remain prohibited until approved results exist.

## Phase 6.3 synthetic benchmark figure run — 2026-12-09

Rendered six engineering figures from the checksum-verified HPC synthetic benchmark only. Source inputs are the preserved downloaded aggregate JSON/CSV and four worker JSON files; no dataset CSV or fitted artifact was read by the plotting command. Numerical backing files and provenance are in `reports/figures/data/20261209_phase6_3_synthetic_benchmark_51193_001/`; six PNG images (320 DPI), six PDF vectors, and captions are in `reports/figures/phase6_feature_engineering/20261209_phase6_3_synthetic_benchmark_51193_001/`. The renderer first validates the evidence archive SHA, extracted member identities, worker/summary equality, all 116 scalar CSV metrics, application records, scheduler result and support conservation. The run is indexed as pilot synthetic engineering evidence, not measured network traffic, feature relevance, model performance or production capacity.

The results report is `reports/dataset/phase6/PHASE6_SYNTHETIC_BENCHMARK_RESULTS_20261209.md`. Reproduce from the project root with `python scripts/prepare_phase6_3_benchmark_results.py` when `hpc/results/phase6/` holds the transferred evidence and Matplotlib is available. It refuses an existing run ID; it does not rerun the benchmark or open source datasets. Limitations include synthetic class/fold populations, two workload sizes, the unresolved stageout status and scheduler timestamp mismatch, separate PBS vs worker memory scopes, and inconsistent legacy collection timing field semantics.

## Phase 6.3 corrected aggregate figures

Version 002 replaces the five Phase 6.3 display entries with corrected pilot figures, keeps version 001 marked superseded, and retains numerical sources and lineage. Both Spearman heatmaps show 62 features with distinct NaN shading. The global index uses repository-relative figure paths and its documented status vocabulary. See reports/dataset/phase6/PHASE6_3_CLOSURE_CORRECTIONS.md. At the Phase 6.3 correction checkpoint, Phase 6.4 was design only.

## Phase 6.4 synthetic rendering preparation

The optional aggregate-only renderer writes 300-DPI PNG, PDF and SVG with numerical backing and provenance. It requires a completed synthetic assessment and labels the fixture explicitly. Synthetic figures in the local tests are temporary. This synthetic preparation produced no measured network-traffic figure. Matplotlib is optional for the assessment and HPC compatibility checks.

## Phase 6.4 target synthetic verification figures — 2026-12-19

Run 20261219_phase64_hpc_synthetic_001 plots the verified 260,000-row synthetic workload from saved aggregates. The three figures cover runtime components and local/HPC wall time, memory accounting relative to request, and sample saturation. The figures are 320-DPI PNG and vector PDF with source hashes, captions and numerical provenance. No synthetic MI or correlation is visualized as traffic evidence. The real assessment was still pending at this historical checkpoint.

## Phase 6.4 verified real Fold 2 figures — 2026-12-22

Version phase64_real_fold2_v2_analysis_001 records seven pilot figures in PNG (300 DPI), PDF and SVG. The inputs are verified public-safe aggregates from the authorized Fold 2 fit-only run. Panels cover exact validity and disposition, matched-population MI, signed Spearman dependence, seed sensitivity, finite quartiles and percentiles, log scale support, and synthetic versus real operating measurements with separate accounting scopes. Undefined rank correlations remain visually distinct. Numerical input hashes and captions are saved with the figures, with numerical paths in the global index. See reports/dataset/phase6/PHASE6_4_REAL_FOLD2_ASSESSMENT.md.

## Phase 6.5 provisional feature review figures — 2026-12-22

Version phase65_fold2_review_001 publishes two pilot figures in 300-DPI PNG, PDF and SVG. The representation overview shows the unchanged baseline and provisional alternative alongside seed-wise balanced-fit MI with exact missingness and sampled IQR cues. The redundancy figure shows measured signed-correlation support and the count of matching exact summary scopes for the seven omission proposals. The figures read only authorized versioned Fold 2 review aggregates and carry numerical provenance and explicit limits in the global index. See reports/dataset/phase6/PHASE6_5_FEATURE_REVIEW_PROPOSAL.md.

## D072 measured Fold 3 duration comparison

Run `d072_fold3_confirmation_v1` uses the paired natural-sample adjusted skew from both fixed seeds in Fold 2 and Fold 3. It creates 320-DPI PNG, PDF and SVG using `Agg`. The versioned aggregate input, lineage and caption are linked through the index. This is eligible-fit distribution evidence. No source CSVs, predictions or training measurements were used. See `reports/dataset/phase6/PHASE6_6_D072_FOLD3_AND_CPU_ACCEPTANCE.md`.
