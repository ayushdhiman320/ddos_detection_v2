# Project Status

Last updated: 2026-12-04
Project version: DDoS Detection V2.0

## Current checkpoint
Phase 3 EDA and focused feature-quality investigation are complete and accepted. The owner approved Protocol A binary cleaning: 16 exclusions from 82 candidates, leaving 66. Phase 5 support audit `50289.mgmt01` and completed-flow containment are accepted for Protocol A binary. Three standalone fold manifests are now frozen with unchanged intervals and the Phase 5 row-boundary gate active; Phase 9 sequence and deployment availability gates remain false. HPC compatibility was operator-verified for commit `e0895e2`; this revision adds frozen manifests, support-reference checks and a single-pass fit optimization, so the updated package still needs its synthetic HPC probe before a real-data fit. No source-data fit or transform has been run. Timestamp semantics and Flow ID recurrence remain limitations. Protocol B is inactive and December source files remain unopened.

## Completed
- Phase 0 HPC/workspace inspection from user-provided evidence.
- Phase 1 read-only profile of 18 CSVs: 70,427,637 rows; 31,055,543,940 bytes; 88 ordered columns; 113,828 BENIGN; 249,152 rows with blank cells; zero timestamp parse failures.
- Flow ID approximate overlap and a bounded exact sample audit.
- Phase 2 split assignment audit: 18/18 files; zero unassigned rows; no source changes or split datasets.
- Phase 3 training-only EDA: 7/7 November-group files scanned; 20,356,746 rows (50,358 BENIGN; 20,306,388 ATTACK); 82 candidate features; counts match the split audit; zero timestamp/date mismatches and unresolved labels; validation excluded from feature statistics; December test not read; source unchanged and no transformed data written.

## Verified split audit
- Train: 20,356,746 rows (50,358 BENIGN; 20,306,388 ATTACK).
- Validation: 7,779 rows (6,607 BENIGN; 1,172 ATTACK; all attack labels Syn).

## Phase 5 completed-flow support audit — 2026-12-04

HPC audit `completed_flow_support_50289.mgmt01` completed successfully (PBS state F, exit 0). Seven allowlisted November files yielded 20,364,525 rows: the November development pool (20,356,746) plus the outer diagnostic tail (7,779). All eight reports are present; per-file size/mtime remained stable; malformed timestamps, unexpected dates, invalid durations and unknown labels were zero; row/class/raw-label conservation passed and support keys were unique. Containment excluded 33, 688 and 726 fit/validation rows in Folds 1–3 respectively. Both binary classes and every previously present raw-label class remain represented after containment. Fold 1 remains stress-only; Folds 2–3 primary. See `reports/dataset/phase5/completed_flow_support_50289.mgmt01/AUDIT_INTERPRETATION.md`.

**Phase 5 row-boundary gate: approved and active for Protocol A binary.** The owner explicitly approved it and the three versioned manifests are `approved_frozen`. Each retains the accepted intervals, half-open routing, completed-flow policy version/hash, per-fold interval fingerprint, and audit/approval references. Phase 9 sequence and deployment availability gates remain independently false. Current local synthetic suite: 80 tests pass; the compatibility fixture and compilation checks pass. Commit `ca101ff` corrected the PBS quota preflight to distinguish filesystem availability from per-user Lustre quota; the updated helper fails closed on unknown output and enforces 1 GiB under both applicable limits. Its actual output format and refreshed compatibility still require HPC verification before fit. No real-data fit, December read, model training, or HPC job occurred. Five saved-audit figures remain indexed. Raw HPC logs remain excluded because they contain the account path. See `reports/dataset/phase5/containment_implementation_checkpoint_20261204.md`, `reports/dataset/phase5/frozen_binary_split_and_fold2_fit_plan_20261204.md` and `reports/dataset/phase5/local_fold2_preparation_verification_20261204.md`.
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

Visualization policy: `VISUALIZATION_PLAN.md`; policy is also in `AGENTS.md`. The 13 report-derived figure-data CSVs are under `reports/figures/data/20261202_001/`. The corrected boundary figures are rendered and indexed under run `20261203_boundary_002` with numerical inputs/provenance; see the dated visualization status.

## Pending decisions / dependencies
- Upload the current versioned archive, verify its local and HPC archive checksum independently, extract it, and rerun the synthetic compatibility probe on Python 3.11.11/pandas 1.5.3/NumPy 1.26.4.
- Review the prepared Fold 2 PBS job and runbook; submission remains an operator action after the updated compatibility probe passes.
- Keep Phase 9 temporal-sequence implementation/validation and deployment feature-availability gates independent and false.
- Select model-experiment scaling profile; the prototype supports none/standard/robust and verification covered all three.
- After updated HPC compatibility passes, submit only the prepared full eligible Fold 2 fit plus bounded 5,000-row validation preview. No preprocessing fit has been submitted.
- Keep the `min_seg_size_forward` forward-packet association unavailable due to the audit reporting defect; it is not needed for the proposed exclusion. Avoid another full scan unless this association becomes necessary to the research decision.
- Review `reports/dataset/phase4/phase4_taxonomy_split_checkpoint.md` and `taxonomy_label_inventory.csv`; taxonomy mappings and Protocol B remain proposals.
- December 1 remains locked for final testing.
- Protocol B label mappings/split and December access remain pending; full taxonomy is not finalized.
- Real-data preprocessing fit/transform, feature selection, sequences, model implementation/training, evaluation and deployment are not done. The preprocessing prototype alone is implemented.

## Immediate next action
Upload and verify `hpc/transfer/phase5_preprocessing_fold2_quota_v3_20261204.tar.gz`, run the refreshed synthetic HPC compatibility check and read-only `df`/Lustre quota parser, then review the logged quota output before considering `hpc/jobs/phase5_preprocessing_fit_fold2.pbs`. The positional `quota -s` check and incompatible `df -P --output` combination have been corrected; no fit job has been submitted. No December access, complete cleaned dataset, or model training.

## Phase completion criteria
- Phase 0: environment/path/resource facts recorded with evidence.
- Phase 1: source inventory/profile reviewed and limitations recorded.
- Phase 2: assignment audit reconciled; no row-level data is implied by count audit.
- Phase 3: verified training-only EDA and focused quality investigation; 16 binary exclusions and cleaning method owner-approved.
- Phase 5 binary split and row-boundary gate: owner-approved and frozen for tabular binary experiments. Updated HPC compatibility of the latest revision and the first Fold 2 real-data preprocessing fit remain pending.
- Later phases: complete only after their approved artifacts, validation and reports exist.

No preprocessing, feature selection or model training has been completed.

## Phase 5 completed-flow causal review — 2026-12-03

The completed-flow prediction contract is in `CAUSAL_PREDICTION_CONTRACT.md`. Current public CICFlowMeter source writes Timestamp from its flow-start field, but this does not prove the exact historical CICFlowMeter-V3 build used for the dataset; preserve both start-time and completion-time scenarios. The saved boundary report has nonzero event crossings at individual boundaries under both conventions, despite zero events spanning both edges of the complete five-minute fit/validation gaps. Conservative containment would change effective support; the exact unique exclusions and resulting class/raw-label support are unknown because the aggregate counts overlap.

Added `src/ddos_detection_v2/data/causality.py` and `tests/data_pipeline/test_causality.py`; 12 targeted synthetic checks pass. These verify the narrow helper only, not production sequences or the dataset. Added `reports/dataset/phase5/causal_review_20261203/causal_gate_review.md`, feature inventory CSV/JSON, and two conceptual figures with numeric/config provenance under run `20261203_causal_002`; earlier draft run `20261203_causal_001` is marked superseded. No source CSV, December source, preprocessing, feature selection, model training, or HPC job was accessed/run.

The current `PartitionPlan` remains unchanged and blocks fit. Owner review is needed for proposed separation of the Phase 5 completed-flow row-boundary gate, mandatory Phase 9 sequence implementation/real-data validation, and deployment feature-availability gate. Any source support audit requires separate authorization. Do not activate the approved fold manifests.

## Phase 5 boundary audit update — 2026-12-03

PBS job `50192.mgmt01` completed with exit status 0 in 78.196 seconds on `gpu01` using Python 3.11.11, pandas 1.5.3 and SQLite 3.45.3. It scanned 20,364,525 rows in the seven November 3 capture files, using four columns in one pass. No parse failures, invalid durations, source writes or December access were reported. All five candidate gaps had zero duration intervals spanning both edges under both timestamp conventions; maximum observed duration was 119,997,515 µs. This is boundary evidence only: timestamp timezone/semantics and statistical independence remain unresolved, Flow ID recurrence is not proof of duplicates/leakage, and the exact candidate remains unfrozen. Full report: `reports/dataset/phase5/boundary_audit_20261203T093921Z_50192.mgmt01/boundary_audit_interpretation.md`. Figures are exploratory under run `20261203_boundary_002`.

## Phase 5 status update — 2026-12-02

**Approved roles, not frozen intervals:** `coverage_priority_3fold` proceeds to boundary review. Fold 1 is a low-data/unseen-attack stress fold; Folds 2–3 are primary model-selection folds. Report every fold individually; Fold 1 does not receive equal weight in the primary score; no fourth fold is planned. The exact boundary manifest remains provisional.

**Before training:** select and document the metric, decision threshold and aggregation. Current proposal: arithmetic mean of one preselected fold metric on Folds 2 and 3 only, while also presenting their individual scores and Fold 1 separately. The metric and threshold are unresolved. No training is authorized or performed.

**Audit:** corrected gap counters to count once per source chunk; normalized Pandas datetime resolution; removed float-based epoch conversion; corrected the PBS option; and added the exit-status line. A synthetic-only seven-file fixture passed, including long flow crossing counts and repeated Flow ID screening. It did not read the real dataset. The PBS audit has not been submitted.

**Figures:** 15 exploratory report-derived figures were rendered as PNG/PDF/SVG under `reports/figures/phase*/20261202_005/`, with numerical inputs and provenance under `reports/figures/data/20261202_005/`. They use saved aggregate reports only. The dedicated plotting environment is isolated in `.venv-plot`; pinned dependencies are in `requirements-plotting.txt`.

**Historical verification (2026-12-02):** 29 synthetic project tests passed locally under Python 3.14.6; `compileall` passed. Operator-reported HPC compatibility verification was completed on 2026-12-03 as recorded in the dated readiness addendum. No source-data fit or training has occurred.

## Phase 5 readiness review — 2026-12-03

The operator reports successful HPC synthetic compatibility verification on Python 3.11.11/pandas 1.5.3/NumPy 1.26.4/SQLite 3.45.3: all 29 synthetic preprocessing tests passed and the checker explicitly reported success. This was not independently rerun by Codex. The owner subsequently approved the Protocol A binary intervals and scoring policy. See `reports/dataset/phase5/split_freeze_gate_report_20261203.md`: the causal sequence/prediction-time check remains false, so the three standalone candidates are approved but not frozen and fit checks remain closed. No real-data fit, transform, model training, December source access, or Protocol B work occurred.

## Owner-approved split and remaining freeze blocker — 2026-12-03

The owner has approved the exact three fold intervals and Protocol A binary score/threshold methodology. Fold 1 is the separate stress result; Folds 2–3 form the unweighted primary macro-F1 mean. The three standalone candidates are in `configs/splits/approved_candidates/`. They are intentionally not `approved_frozen`: no sequence-window code or prediction-time policy exists to verify causal timing, so `causal_sequence_boundary_reviewed=false` remains the blocker. `PartitionPlan` rejects each candidate at the status gate, and no source-data fit is permitted. See `reports/dataset/phase5/split_freeze_gate_report_20261203.md`.

## 2026-12-04 Phase 5 preparation status — superseded by D045

- Owner approved separate Phase 5 completed-flow row-boundary, Phase 9 sequence, and deployment availability gates.
- The conservative two-timestamp-scenario support audit is implemented as a chunked, aggregate-only script with synthetic fixtures. It is restricted to the seven November 3 CSVs and columns Timestamp, Flow Duration, Label.
- Candidate manifests now carry three independent false flags and status `owner_approved_pending_row_boundary_audit`. No candidate is frozen and the Protocol A fit gate remains closed.
- Prepared one-CPU PBS wrapper, output schema, optional report-driven plotter, and operator upload/submission runbook. No HPC job was submitted and no real-data operation was run locally.
- At the first preparation checkpoint, synthetic verification and transfer remained pending. The 2026-12-04 correction/status section below supersedes that checkpoint: local synthetic verification passed, the transfer archive is prepared, and target-HPC compatibility must still pass before owner submission. Review actual support/conservation/source-stat results and obtain explicit owner activation before any preprocessing fit. Phase 9 and deployment gates remain independent and closed.

## 2026-12-04 final pre-submission correction status

The first audit draft was corrected before any HPC submission. Chunk-level timestamps/durations/labels are parsed once and routed through folds with vectorized masks; a scalar reference remains for synthetic parity. `support_before_after.csv` now has unique fold/partition/type/label keys and explicit NA for non-applicable containment. Outer contained class/raw-label support is captured as outer diagnostic only. Completion requires explicit quality totals, per-file stability, required reports, and row/class/raw-label conservation; a complete run is still review evidence, not gate approval. The PBS wrapper now reports job/host/timing/software/progress/exit status. Full tests, compatibility probe, and transfer archive are documented in the updated runbook.

### PBS `-d` site incompatibility correction

The HPC rejected `#PBS -d /home/richa.kumari/ayushminor/ddos_detection_v2` as an unsupported qsub directive. Removed `-d`; the wrapper retains its explicit `cd "$PROJECT"`. The transfer archive and checksum were regenerated. No audit job was submitted.
