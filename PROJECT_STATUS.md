# Project Status

Last updated: 2026-12-03
Project version: DDoS Detection V2.0

## Current checkpoint
Phase 3 EDA and focused feature-quality investigation are complete and accepted. The owner approved Protocol A binary cleaning: 16 exclusions from 82 candidates, leaving 66. The reusable partition-aware prototype and 29 synthetic tests are implemented; no source-data fit or transform has been run. Protocol A's outer split is unchanged. The single-cutoff 11:35 candidate is rejected. The three-fold coverage-priority candidate has passed a November-only boundary audit for complete-gap duration crossings under both timestamp conventions. Exact boundaries remain provisional; no frozen manifest or split approval exists. HPC compatibility is not yet established because the separate synthetic compatibility probe has not run. Protocol B remains pending, and no December source files were opened.

## Completed
- Phase 0 HPC/workspace inspection from user-provided evidence.
- Phase 1 read-only profile of 18 CSVs: 70,427,637 rows; 31,055,543,940 bytes; 88 ordered columns; 113,828 BENIGN; 249,152 rows with blank cells; zero timestamp parse failures.
- Flow ID approximate overlap and a bounded exact sample audit.
- Phase 2 split assignment audit: 18/18 files; zero unassigned rows; no source changes or split datasets.
- Phase 3 training-only EDA: 7/7 November-group files scanned; 20,356,746 rows (50,358 BENIGN; 20,306,388 ATTACK); 82 candidate features; counts match the split audit; zero timestamp/date mismatches and unresolved labels; validation excluded from feature statistics; December test not read; source unchanged and no transformed data written.

## Verified split audit
- Train: 20,356,746 rows (50,358 BENIGN; 20,306,388 ATTACK).
- Validation: 7,779 rows (6,607 BENIGN; 1,172 ATTACK; all attack labels Syn).
- Test: December 1, 50,063,112 rows (56,863 BENIGN; 50,006,249 ATTACK).
- Candidate boundary: 2018-11-03 15:55 UTC by parser convention. Source timestamps have no explicit timezone.
- December 1 test restriction remains active; do not access it for development.

## Phase 3 report artifacts
- `reports/dataset/phase3/eda_binary_train_20261128_001/training_eda.json`
- `reports/dataset/phase3/eda_binary_train_20261128_001/training_feature_summary.csv`
- `reports/dataset/phase3/eda_binary_train_20261128_001/EDA_INTERPRETATION.md`
- `reports/dataset/phase3/eda_binary_train_20261128_001/feature_decision_table.csv` (82 candidates; 16 exclusions proposed; 66 remain)

## Focused audit (completed; user-submitted job)
- Script: `scripts/audit_training_feature_quality.py`
- PBS wrapper: `hpc/jobs/phase3_feature_quality_audit.pbs`
- Output: `reports/dataset/phase3/feature_quality_audit_v1_20261201_001/`
- Scope: one chunked pass over the seven November-group files; timestamp route by the existing cutoff; statistics only for the 20,356,746-row binary training partition. No December access, validation statistics, source writes, cleaned data, feature selection or model training.
- Resource request: `workq`, one CPU, no GPU, using the same tested Pandas Python environment and 20,000-row chunks. Site-default walltime/memory remain subject to current PBS policy.
- Runtime: 690.3 seconds (11 minutes 30 seconds); observed row/class counts and infinity totals reconciled with Phase 2/3 reports.
- Limitation: the downloaded report attaches backward-packet buckets to `min_seg_size_forward`; its reported packet-count relationship for this forward feature is invalid. Counts, minima and protocol association remain valid. The local script’s direction mapping has since been corrected; no repeat scan was done because the feature is already proposed for binary exclusion based on invalid values.

## Existing scripts
`profile_dataset.py`, `inspect_capture_overlap.py`, `audit_flow_id_pair.py`, `profile_temporal_label_blocks.py`, `audit_binary_split.py`, `eda_training_split.py`, `audit_training_feature_quality.py`, `prepare_dataset.py`.
PBS wrappers are under `hpc/jobs/`. Reports are under `reports/dataset/phase1/` and `phase2/`.

Preprocessing package: `src/ddos_detection_v2/data/`; Protocol A config: `configs/data/protocol_a_binary.json`; synthetic checks: `tests/data_pipeline/`; split/prototype checkpoint: `reports/dataset/phase5/preprocessing_prototype_checkpoint.md`.

Visualization policy: `VISUALIZATION_PLAN.md`; policy is also in `AGENTS.md`. Thirteen report-derived figure-data CSVs plus provenance are exported under `reports/figures/data/20261202_001/`. Local plotting is currently deferred because Matplotlib is not installed; no figure render is claimed. `reports/figures/FIGURE_INDEX.csv` tracks figures after render.

## Pending decisions / dependencies
- Review the grouped rolling-origin temporal fold proposal, embargo width, number/size of folds and raw-label coverage criteria.
- Freeze an internal split manifest and audit Flow ID overlap near its boundaries before any real-data fit; preserve the current outer assignment unchanged.
- Select model-experiment scaling profile; the prototype supports none/standard/robust and verification covered all three.
- Approve whether to run a small November-only PBS smoke fit after split freeze. No HPC job has been submitted.
- Keep the `min_seg_size_forward` forward-packet association unavailable due to the audit reporting defect; it is not needed for the proposed exclusion. Avoid another full scan unless this association becomes necessary to the research decision.
- Review `reports/dataset/phase4/phase4_taxonomy_split_checkpoint.md` and `taxonomy_label_inventory.csv`; taxonomy mappings and Protocol B remain proposals.
- December 1 remains locked for final testing.
- Protocol B label mappings/split and December access remain pending; full taxonomy is not finalized.
- Real-data preprocessing fit/transform, feature selection, sequences, model implementation/training, evaluation and deployment are not done. The preprocessing prototype alone is implemented.

## Immediate next action
Review `reports/dataset/phase5/boundary_audit_20261203T093921Z_50192.mgmt01/boundary_audit_interpretation.md`, especially Flow ID recurrence near 10:35–10:40, timestamp provenance, and the low-data Fold 1 role. Then explicitly freeze or revise the exact fold manifest and score rules. Run the synthetic HPC compatibility probe before any real-data fit. Do not access December, create a full cleaned dataset or train models.

## Phase completion criteria
- Phase 0: environment/path/resource facts recorded with evidence.
- Phase 1: source inventory/profile reviewed and limitations recorded.
- Phase 2: assignment audit reconciled; no row-level data is implied by count audit.
- Phase 3: verified training-only EDA and focused quality investigation; 16 binary exclusions and cleaning method owner-approved.
- Phase 5 prototype: implemented and 29 synthetic tests pass; candidate folds generated from aggregate reports; boundary evidence collected, but split approval/frozen manifest and dataset-level fit/transform remain pending.
- Later phases: complete only after their approved artifacts, validation and reports exist.

No preprocessing, feature selection or model training has been completed.

## Phase 5 boundary audit update — 2026-12-03

PBS job `50192.mgmt01` completed with exit status 0 in 78.196 seconds on `gpu01` using Python 3.11.11, pandas 1.5.3 and SQLite 3.45.3. It scanned 20,364,525 rows in the seven November 3 capture files, using four columns in one pass. No parse failures, invalid durations, source writes or December access were reported. All five candidate gaps had zero duration intervals spanning both edges under both timestamp conventions; maximum observed duration was 119,997,515 µs. This is boundary evidence only: timestamp timezone/semantics and statistical independence remain unresolved, Flow ID recurrence is not proof of duplicates/leakage, and the exact candidate remains unfrozen. Full report: `reports/dataset/phase5/boundary_audit_20261203T093921Z_50192.mgmt01/boundary_audit_interpretation.md`. Figures are exploratory under run `20261203_boundary_002`.

## Phase 5 status update — 2026-12-02

**Approved roles, not frozen intervals:** `coverage_priority_3fold` proceeds to boundary review. Fold 1 is a low-data/unseen-attack stress fold; Folds 2–3 are primary model-selection folds. Report every fold individually; Fold 1 does not receive equal weight in the primary score; no fourth fold is planned. The exact boundary manifest remains provisional.

**Before training:** select and document the metric, decision threshold and aggregation. Current proposal: arithmetic mean of one preselected fold metric on Folds 2 and 3 only, while also presenting their individual scores and Fold 1 separately. The metric and threshold are unresolved. No training is authorized or performed.

**Audit:** corrected gap counters to count once per source chunk; normalized Pandas datetime resolution; removed float-based epoch conversion; corrected the PBS option; and added the exit-status line. A synthetic-only seven-file fixture passed, including long flow crossing counts and repeated Flow ID screening. It did not read the real dataset. The PBS audit has not been submitted.

**Figures:** 15 exploratory report-derived figures were rendered as PNG/PDF/SVG under `reports/figures/phase*/20261202_005/`, with numerical inputs and provenance under `reports/figures/data/20261202_005/`. They use saved aggregate reports only. The dedicated plotting environment is isolated in `.venv-plot`; pinned dependencies are in `requirements-plotting.txt`.

**Verification:** 29 synthetic project tests passed locally under Python 3.14.6; `compileall` passed. These checks do not verify the HPC Python 3.11.11/pandas 1.5.3 environment. Follow `PHASE5_HPC_RUNBOOK.md` to upload only the audit files, run the HPC compatibility check, then manually submit after review.



