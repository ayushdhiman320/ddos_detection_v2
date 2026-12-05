# Research Log

Chronological log. Entries distinguish verified reports from proposed work; no results are invented.

## 2026-11-25 — Phase 1 profile completed

- Objective: profile CIC-DDoS CSVs read-only on HPC.
- Script/job: `scripts/profile_dataset.py`; job `48670.mgmt01` (from user-provided log).
- Evidence: 18 files, 70,427,637 rows, 31,055,543,940 bytes, 88 columns, 113,828 BENIGN, 249,152 rows with any blank cell, zero timestamp parse failures.
- Limitations: chunk-local duplicate counts are lower bounds; no global duplicate or capture identity proof.
- Reports: `reports/dataset/phase1/run_20261125_001/`.

## 2026-11-26 — Approximate Flow ID overlap

- Objective: compare Flow ID values across files and timestamp ranges.
- Script/job: `scripts/inspect_capture_overlap.py`; job `48829.mgmt01` per user log.
- Findings: 63/153 pairs had shared bottom-k hashes; largest estimate DNS/SNMP about 588,634, Jaccard 0.0742. Approximate only.
- Source CSVs were not modified.
- Report: `reports/dataset/phase1/flow_overlap_20261126_001/`.

## 2026-11-26 — Exact sample audit, DNS/SNMP

- Objective: verify exact shared strings in bounded deterministic samples.
- Findings: 2,723 exact shared Flow ID strings among 20,000-ID samples; sampled matches occurred at separate times, median gap 66.49 minutes. Not a full-file intersection.
- Report: `reports/dataset/phase1/exact_flow_sample_dns_snmp_20261126_001/`.

## 2026-11-28 — Temporal label profile

- Objective: inspect 5-minute labels for November 3.
- Findings: 20,364,525 rows; 56,965 BENIGN and 20,307,560 ATTACK; all 101 buckets had both classes. Candidate late window from 15:55 UTC had 7,779 rows: 6,607 BENIGN and 1,172 ATTACK.
- Caveat: source timestamps lack offsets; UTC is parser convention.
- Report: `reports/dataset/phase1/temporal_labels_nov03_20261128_001/`.

## 2026-11-28 — Split assignment audit

- Objective: verify proposed date/cutoff row assignments without writing split datasets.
- Findings: train 20,356,746; validation 7,779; December 1 test 50,063,112; zero unassigned rows, timestamp errors, date mismatches or unresolved labels. Validation attack positives are Syn only.
- Source files unchanged; no split data created.
- Report: `reports/dataset/phase2/split_audit_binary_v1_20261128_001/`.

## 2026-11-30 — Revised blueprint and continuity docs

- Objective: synchronize project documentation to revised BAH-CNN-BiLSTM specification.
- Method: inspect existing docs/reports; create MASTER_BLUEPRINT.md, PROJECT_STATUS.md, EXPERIMENT_PLAN.md and this log; update Decision.md, flow.md and important_paper.md.
- No code execution, preprocessing or training performed.
- EDA status: revised specification says currently processing, but job state/output were not verified during this documentation task. Verify before acting; do not resubmit if running.

## 2026-12-01 — Phase 3 EDA verified and interpreted

- Objective: verify downloaded training-only EDA artifacts, prepare a complete feature-quality decision table, and identify only the evidence gaps that could change preprocessing decisions.
- Evidence: `reports/dataset/phase3/eda_binary_train_20261128_001/training_eda.json` and `training_feature_summary.csv`; 7/7 November-group CSVs scanned, 20,356,746 training rows (50,358 BENIGN; 20,306,388 ATTACK), 82 candidate features, counts exactly match Phase 2 split audit. Zero invalid/missing timestamps, date mismatches, or unresolved labels in scanned files. Validation not included in feature statistics; December test not read; sources unchanged; no transformed dataset written.
- Findings: 128 missing values in `Flow Bytes/s`; total rate infinities 1,614,782 across `Flow Bytes/s` and `Flow Packets/s` (sign/rowwise overlap not retained). `SimillarHTTP` has 1,530 nonnumeric values (1,521 BENIGN, 9 ATTACK); numeric values are 0. Six feature columns have negative values: forward/backward header length, `Fwd Header Length.1`, both initial-window byte features, and minimum forward segment size. Exact `-1` counts are unavailable; header/min-segment extreme negatives require investigation. Thirteen features are constant at numeric zero in each class; `SimillarHTTP` raw tokens are not constant due to nonnumeric entries. No features were constant in one class only or at different class constants.
- Limitations: infinity sign and unique affected-row overlap, duration-zero association, exact `-1` frequency, raw `SimillarHTTP` token distribution, and exact rowwise equality of duplicate-name candidate columns are not available in the existing report. Quantiles are sampled estimates. No cleaning or feature exclusion decision is final.
- Artifacts: `reports/dataset/phase3/eda_binary_train_20261128_001/EDA_INTERPRETATION.md`; complete 82-row `feature_decision_table.csv` with per-class counts/extrema and unavailable fields explicitly marked.
- Additional work at this checkpoint: proposed one targeted chunked read-only audit over the existing November training partition only; at that point it had not been created/submitted and awaited approval. This is superseded by the later same-day entry below, which records approval and local preparation. December remains a locked holdout.
- Taxonomy checkpoint: official CIC page describes reflection-based vs exploitation-based attack families and distinguishes dates/attack lists; reconcile this taxonomy with the project's manifests before label mapping. Candidate label normalization, `DrDoS_UDP` vs `UDP`, WebDDoS support, hierarchical split constraints and December restriction remain decisions, not implementation facts.
- Core target unchanged: BAH-CNN-BiLSTM, 14 core experimental configurations and two optional enhancements. No preprocessing, hierarchical split, or model training performed.

## 2026-12-01 — Focused binary feature-quality audit approved and prepared

- Authorization: the project owner approved one final focused data-quality audit, subject to training-only, read-only, single-pass constraints.
- Deliverables: `scripts/audit_training_feature_quality.py` and `hpc/jobs/phase3_feature_quality_audit.pbs`.
- Plan: enumerate only `CSV-03-11/03-11/*.csv`; read only timestamp, label, protocol, the two rates, flow duration and rate numerators, six suspicious negative fields, 13 constant candidates, and `SimillarHTTP`. Apply the existing 2018-11-03 15:55 UTC parser-convention cutoff; stream 20,000-row chunks; collect feature statistics only for rows earlier than the cutoff. One CPU, `workq`, no GPU, same Pandas 1.5.3 environment as earlier jobs. No unverified walltime/memory request added.
- Outputs planned: `reports/dataset/phase3/feature_quality_audit_v1_20261201_001/feature_quality_audit.json` and `feature_quality_summary.csv`.
- Scope controls: no December enumeration/open, no validation-tail feature statistics, no source writes, cleaned data, feature selection, or model training. `SimillarHTTP` raw tokens/hashes are never written; only safe aggregate categories and exact distinct-token count are reported.
- Focus: signed infinities/missing/nonnumeric values and unique row overlaps; zero/nonzero duration relations; formula reconstruction against finite rates using CICFlowMeter’s documented microsecond duration semantics and a stated tolerance; exact negative and -1 counts with protocol/packet-count context; exact paired-header comparison; constant-feature verification; aggregate-only `SimillarHTTP` review; reconcile attack-only vs all-class infinity field counts.
- Status: prepared locally, not uploaded/submitted/run. User will upload and submit. Final cleaning decisions remain pending until actual reports/logs are reviewed.
- Taxonomy correction: `PortScan` was mentioned only because the official CIC page includes it in the testing-day narrative; the verified local label inventory has `Portmap` and does not establish `PortScan` as an observed class. Do not introduce it as a project class without source evidence. Official page prose and its day table also disagree on which day contains the 12 vs 7 attack list, so preserve raw labels and resolve before hierarchical mapping.
- Research scope remains BAH-CNN-BiLSTM, 14 core experiment configurations and two optional enhancements. No training has begun.

## 2026-12-01 — Focused binary feature-quality audit results reviewed

- Evidence: downloaded `reports/dataset/phase3/feature_quality_audit_v1_20261201_001/feature_quality_audit.json` and `feature_quality_summary.csv`. Seven November-group files scanned in 690.3 seconds; 20,356,746 training rows, 50,358 BENIGN and 20,306,388 ATTACK; counts reconcile exactly; no timestamp errors/date mismatches/unresolved labels. Validation excluded from feature statistics; December not accessed; no source modifications, cleaned data, feature selection, or model training.
- Rates: 1,614,782 infinite field values total (all +Inf, zero -Inf): 1,613,624 attack-class + 1,158 benign-class. Distinct rows with any infinite rate: 807,455, all exactly zero-duration; 807,327 rows had both rates +Inf and 128 had only `Flow Packets/s` +Inf with `Flow Bytes/s` missing. The 128 byte-rate missing rows (42 benign; 86 attack) were all zero-duration; no rate nonfinites/missing values occurred at nonzero duration. The 128 byte numerators were not separately cross-tabulated; 0/0 remains plausible, not verified.
- Finite rate reconstruction: 19,549,291 positive-duration rows compared across both rates, 100% within rtol=1e-6/atol=1e-9; errors at floating-point noise scale. No correction/imputation performed.
- Duplicate: `Fwd Header Length` and `.1` raw tokens and numeric values match across all 20,356,746 training rows; zero mismatches/missingness mismatches, maximum difference 0. Recommend dropping `.1` from binary model inputs.
- Constants: 13 candidates verified numeric zero in both classes; 12 have no missing/nonnumeric/infinite variation. Recommend excluding those 12 from binary inputs, then revisit for hierarchical task. `SimillarHTTP` has all numeric zeros and 1,530 nonnumeric tokens (1,521 benign, 9 attack; 212 vs 3 distinct tokens); recommend excluding it and any missingness indicator from binary inputs, retaining only for audit.
- Negatives: forward header length 1,436,148 negative (824,804 <= -1e6); backward header length 46 negative (42 <= -1e6); duplicate forward header same; forward/backward initial-window features have 15,434,354 and 18,312,937 exact -1 values respectively; `min_seg_size_forward` has 1,456,334 negatives (631,530 exact -1; 824,804 <= -1e6). Header and min-segment negatives are concentrated on Protocol 17. Upstream CICFlowMeter history makes -1 a plausible old initial-window sentinel, but exact generation version is unknown.
- Audit limitation discovered: script attached backward-packet-count buckets to `min_seg_size_forward`; that packet-context result is invalid. Negative counts, extrema, and protocol counts are valid. No repeat scan was made because this feature is already proposed for binary exclusion and the missing relationship does not change that recommendation. Missing rate byte numerator cross-tab is also not available; no additional pass is currently justified.
- Corrected the local audit helper’s direction mapping for future use; the downloaded JSON remains an immutable record of the executed run and still carries the invalid `min_seg_size_forward` packet-context breakdown. No rerun was performed.
- Interpretation and the 82-row feature decision table were updated. Cleaning recommendations remain proposed; no preprocessing or training has occurred. December remains a locked final holdout.

## 2026-12-01 — Phase 3 closure and Phase 4 research checkpoint

- Phase 3 data-quality investigation closed based on the reviewed focused audit; no additional full scan. The 82-row feature inventory was checked directly: 16 proposed Protocol A exclusions leave 66 eligible binary candidates. Proposed rates, negative Bwd Header Length, initial-window -1, metadata and ports/protocol handling are recorded in the EDA interpretation and feature table; owner approval remains pending.
- Explicitly documented the invalid backward-packet context for `min_seg_size_forward`, preservation of the corrected local script, unchanged downloaded report, and missing PBS stdout/exit code. No rerun.
- Created `reports/dataset/phase4/phase4_taxonomy_split_checkpoint.md` and `taxonomy_label_inventory.csv` from official CIC references and existing Phase 2 per-split raw-label aggregates, with a November EDA cross-check. No December source CSV was accessed. Counts are grouped by dataset; raw labels remain preserved and mappings are candidates only.
- Compared Protocol A binary November train/validation plus locked December test against a proposed Protocol B full-label block split. Documented class-coverage gaps, Flow ID/capture correlation, sequence-boundary rules, holdout invalidation if December is used for development, and compute scope (at least another comparable 14-core matrix, with hierarchy/seed multipliers).
- Recommended next implementation after approvals: partition-aware Protocol A preprocessing/data-loader prototype on November training only; no model fitting.
- No preprocessing, feature selection, split creation, model training or additional HPC audit performed. Architecture remains BAH-CNN-BiLSTM, 14 core and two optional configurations.

## 2026-12-02 — Protocol A cleaning accepted; reusable pipeline design prepared

- The owner accepted Phase 3 as complete and approved the Protocol A binary cleaning policy: 16 exclusions from 82 candidates leave 66; undefined flow rates become NaN; preserve rows and valid zero durations; fit median imputation only on the training-fit partition; mask negative Bwd Header Length; preserve initial-window -1 provisionally; exclude metadata; ports/protocol remain provisional; no arbitrary clipping. Reassess all feature rules for Protocol B.
- Evaluation direction: Protocol A is November-only binary development with its existing outer split unchanged and December reserved for temporal generalization. Add an inner chronological validation block inside existing November training for model selection because the outer tail has only Syn attack positives. Protocol B remains pending approval; no December source access.
- Prepared a reusable config-driven preprocessing/data-loader design in `MASTER_BLUEPRINT.md` §13.4/§24 and `EXPERIMENT_PLAN.md`. Proposed inner split starts at approximately 85/15 chronological blocks; exact boundary remains to be frozen before fitting. Imputers and any selected scaler fit on inner-fit only. Scaling options remain configurable and experiment scaling is not decided.
- Proposed modules/configs, synthetic test fixtures, versioned artifact storage, metadata sidecar, small November-only smoke verification and conservative PBS requirements are documented. No implementation code, transformed full dataset, split file, additional EDA scan or model training was created.
- Status: waiting for owner review/approval of the implementation design before coding.

## 2026-12-02 — Protocol A preprocessing prototype implemented

- The owner approved implementation and confirmed that the current Protocol A outer split must remain unchanged, December remains locked, Protocol B stays pending, and no model training/HPC submission/full cleaned dataset is authorized.
- Added an 88-column strict schema and 66-input Protocol A JSON config; created reusable standard-library modules for chunked reading, label mapping, partitions/embargo, value cleaning, imputation/scaling, artifact persistence, split planning and source-row preparation. Added a CLI with candidate planning, fit gated on `approved_frozen` split manifests, bounded November transform preview and synthetic verification. Protocol B template is inactive.
- Fitting is inner-fit-only. Per-feature medians are exact when there are at most 25,000 valid fit values; otherwise the deterministic uniform row reservoir approximates them and records method/sample/seed. StandardScaler uses incremental float64 Welford on the cleaned/imputed fit representation. RobustScaler uses deterministic reservoir quantiles on that same representation. Zero variance/IQR uses scale 1.0. Artifacts are immutable and include the split definition, config, feature order, counts, statistics, versions and quality checks.
- Existing aggregate temporal blocks identify 2018-11-03 11:35 as the nearest 5-minute single-cutoff candidate to an 85% row-fit target. Actual split is 91.38% fit / 8.62% validation. Validation has 28,611 BENIGN and 1,725,654 Syn; six attack labels are missing. No flow-ID audit or split freeze; fit command blocks until an approved grouped/chronological manifest is supplied.
- Proposed rolling-origin contiguous 5-minute grouped folds with a one-block embargo, per-fold and union coverage reporting, and no event splitting solely to force label presence. Review this alternative; audit Flow ID overlap near boundaries before freezing.
- Verification: 25 synthetic tests passed locally with Python 3.14.6 and standard library only; compileall passed. Tests cover schema/labels, partition edges and embargo, grouped intervals, bounded Flow ID overlap screening, cleaning and zero-duration preservation, fit-only statistics and validation/test invariance, scaling, artifacts/no-overwrite and chunk independence. No source CSV contents were read, no December data accessed, no transformed dataset/artifact fitted, and no HPC job submitted.
- Updated PROJECT_STATUS, EXPERIMENT_PLAN, MASTER_BLUEPRINT and EDA feature table statuses. No model training or Protocol B processing.

## 2026-12-02 — Rolling-origin candidates and permanent visualization workflow

- The owner approved three rolling-origin folds as the initial direction, at least one five-minute embargo, non-overlapping chronological validation intervals where practical, binary support per fold, and maximum raw-label coverage across their union. Exact intervals remain unapproved and unfrozen.
- Added `scripts/plan_temporal_folds.py`; it uses only the existing `temporal_label_blocks.csv`. The preferred provisional candidate covers all seven November attack types across 15,747,224 unique validation rows (77.356% of the 20,356,746-row original November training partition). Fit rows are 5,167 / 6,473,835 / 14,556,097; first fold contains 3,867 BENIGN and 1,300 ATTACK rows. The 5-minute embargo buckets contain 642 / 2,989,932 / 875,240 rows. The first fold is a low-data generalization case. Larger-fit alternative lacks Portmap validation and has only 96 NetBIOS validation rows. Three folds already cover all seven labels; no fourth proposed.
- Added one-pass bounded boundary audit script and PBS wrapper, not run/submitted. It reads four selected fields from seven November sources; evaluates both possible timestamp semantics with a 120-second neighborhood based on the existing Phase 3 max duration; treats hashed Flow ID recurrence as screening only. No December source access.
- Added fold-collection validation, minimum embargo enforcement, explicit fold IDs in preprocessing artifacts, and tests for disjoint fold validation, independent artifacts, cross-fold reuse rejection, embargo enforcement, validation/test fit isolation and a gated final-refit manifest role. **29 synthetic tests passed** locally; `py_compile` passed. At that 2026-12-02 checkpoint, HPC compatibility was unverified; the operator-reported successful check is recorded in the 2026-12-03 entry below.
- Adopted the permanent `VISUALIZATION_PLAN.md` and `AGENTS.md` workflow. Added `scripts/generate_research_figures.py` and exported 13 numerical CSVs plus provenance from existing reports to `reports/figures/data/20261202_001/`. Matplotlib and Seaborn are not installed locally; no figures are claimed as rendered. No source CSV, dataset preprocessing, feature selection, model training or HPC job was run.

## 2026-12-02 — Fold-role decision, audit compatibility, and plotted evidence

- The owner assigned Fold 1 the low-data/unseen-attack stress role and Folds 2–3 primary model-selection roles for the coverage-priority three-fold candidate. Results must be reported per fold; Fold 1 is excluded from the primary aggregate; no fourth fold is planned. Exact intervals are still provisional.
- Recorded the pre-training score gate: freeze metric, threshold/decision rule, and aggregation before training. Proposed aggregation is the arithmetic mean of the same metric computed separately on Folds 2 and 3, with both shown individually; Fold 1 is reported separately. Metric and threshold remain unresolved.
- Proposed a deterministic model-sample strategy: fit imputation/scaling on the full fit partition, then cap pilot model-fit materialization at 50,000 rows/fold (all 5,167 rows in Fold 1); retain up to 10,000 benign and a minimum 500 examples per available raw attack label, then allocate remaining slots iteratively by square-root stratum counts with capacity redistribution and stable hash row selection. Exact quota policy remains to be frozen. Folds 2–3 primary validation remains full and naturally distributed with chunked scoring.
- Boundary-audit review fixed gap-count multiplication, pandas microsecond-versus-nanosecond assumptions, floating-point UTC cutoff construction, and an unsupported PBS option. Synthetic seven-file fixture passed for long events spanning both sides of the full Fold 1 gap, repeated Flow ID recurrence around 09:55, and exact max duration; source CSVs were not read.
- Added a local isolated plotting environment (`.venv-plot`) with pinned `requirements-plotting.txt`. Rendered and inspected 15 exploratory report-derived figures as PNG/PDF/SVG under runs `20261202_004` and `20261202_005`; the final current input bundle and provenance are under `reports/figures/data/20261202_005/`. Run 004 is superseded after a legend layout adjustment. Existing reports supplied all values; no source data files were scanned. Updated the permanent figure index.
- Added `PHASE5_HPC_RUNBOOK.md` with PowerShell upload/download and HPC compatibility, submit, monitoring and output review commands. Job remains unsubmitted; the reported HPC Python environment is not yet verified.
- Local synthetic suite: 29 tests passed; compileall passed. No real-data preprocessing or training, December source access, or Protocol B execution.

## 2026-12-03 — HPC boundary audit completed and reviewed

- Downloaded and checked PBS job `50192.mgmt01`; its log records exit status 0, runtime 78.196 seconds, host `gpu01`, Python 3.11.11, pandas 1.5.3 and SQLite 3.45.3.
- The audit read four columns from each of the seven November 3 source files in one pass (20,364,525 rows total). It recorded zero timestamp parse failures, missing/nonfinite durations, negative durations, source writes, or December access. Maximum valid duration was 119,997,515 µs. The 1.49 GB temporary SQLite index was deleted after summarization.
- Every candidate complete gap (5, 5, 5, 10 and 5 minutes) had zero duration intervals spanning both edges under both possible Timestamp/Duration conventions. Boundary-local crossings were nonzero; the largest was 633/674 rows at 11:00. Hashed Flow ID groups on both sides peaked at 64,908 at 10:40 and 9,741 at 10:35. Recurrence does not establish duplicate events or leakage.
- Decision D037 records evidence only. `coverage_priority_3fold` remains provisional; no exact manifest was frozen. Source timezone/timestamp semantics and statistical independence remain unresolved. The successful audit is not the separate synthetic compatibility probe.
- Added the shareable interpretation report and three exploratory figures with numeric inputs/provenance. Run `20261203_boundary_001` is superseded because one inter-fold gap label was malformed; corrected run `20261203_boundary_002` is current.
- No source-data fit/transform, feature selection, December access, Protocol B work, or model training was performed.

## 2026-12-03 — Operator-reported HPC compatibility and split-freeze review

- The operator reports the HPC compatibility checker explicitly passed on Python 3.11.11, pandas 1.5.3, NumPy 1.26.4 and SQLite 3.45.3, with all 29 synthetic preprocessing tests passing. This is operator-provided evidence; Codex did not rerun tests or inspect a raw checker transcript. It verifies the synthetic pipeline environment only, not full-source runtime, memory, GPU, or model libraries.
- Reviewed existing aggregate candidate and boundary reports without source CSV reads. The proposed three folds retain binary support, while validation attack composition shifts from LDAP/NetBIOS/Portmap (F1) to MSSQL/UDP (F2) to almost entirely Syn (F3). The proposed equal Fold 2/Fold 3 macro-F1 mean therefore summarizes two distinct temporal conditions, not IID or attack-type-balanced performance.
- Created `configs/splits/protocol_a_inner_coverage_priority_3fold_v1.proposed.json` with exact half-open boundaries, support, roles, gap evidence, independent artifact requirements, metric/threshold proposal, sequence safeguards and owner gates. It is not accepted by the current fit gate because it remains `proposed_unfrozen`; no `approved_frozen=true` status or fitted artifact was created.
- Created `reports/dataset/phase5/split_freeze_readiness_20261203.md` with the no-go recommendation and bounded future smoke plan, plus the operator verification provenance note. Corrected boundary run `20261203_boundary_002` and numeric evidence were confirmed present and registered; no figures were regenerated.
- No source data was opened, no December access, no preprocessing fit, no feature selection, no model training, and no HPC submission occurred.

## 2026-12-03 — Owner approval of Protocol A binary folds; freeze blocked on causality

- The owner accepted the exact three `coverage_priority_3fold` intervals, Fold 1 stress role, Folds 2–3 primary roles, binary macro-F1, the unweighted Fold 2/Fold 3 mean, diagnostics, fixed 0.5 score threshold where applicable, fit-only OOF calibration/alternate thresholds, the five-minute duration-supported gaps with limitations, fold-specific artifacts, fit-only preprocessing, outer November diagnostic and December lock. Scope is Protocol A binary only.
- Prepared three standalone consumer-shaped manifest candidates under `configs/splits/approved_candidates/` plus a parent decision record. Their owner/evidence checks are true, but `causal_sequence_boundary_reviewed` remains false and their state is `owner_approved_pending_causal_sequence_review`; no candidate is `approved_frozen`.
- Validated each candidate's required fields and interval arithmetic against `PartitionPlan` rules: fit precedes validation, the explicit five-minute embargo covers the gap, all intervals precede the existing outer cutoff, and the three validation intervals are disjoint. Direct `PartitionPlan.from_dict` attempts reject each candidate on the status gate, as intended. No approval flags were falsified in persisted manifests.
- Code review found current row routing uses timestamp intervals and preprocessing statistics use only rows labeled `inner_fit`; artifacts are tied to per-fold manifest IDs. There is no sequence/window implementation. Prediction-time causality remains unresolved because the prediction point (flow completion versus earlier) and timestamp semantics are not established, while several features summarize completed flows. This is the one explicit freeze blocker.
- Added the freeze gate report and updated the decision/status/experiment records. No source CSV, December file, fit, transform, feature selection, model training or HPC job was run. Existing figures and numerical provenance were retained unchanged.

## 2026-12-03 — Completed-flow causal contract and synthetic guard

- Read the owner-provided causal blocker resolution and current project requirements. Adopted completed-flow prediction as the Protocol A binary planning contract; documented flow start, completion, feature export availability, inference time, and the distinction between inference latency and total detection delay.
- Reviewed official CIC-DDoS2019 dataset documentation and current public CICFlowMeter BasicFlow/FlowFeature/FlowGenerator sources. Current code identifies Timestamp as the first-packet flow-start time and computes duration through last-seen; it does not prove the exact historical CICFlowMeter-V3 build/configuration used by these CSVs. Kept both timestamp conventions as offline scenarios and preserved all approved fold endpoints.
- Existing boundary aggregates show nonzero flow crossings at individual boundaries under both scenarios, although none spans both edges of a full five-minute embargo. Conservative containment would affect effective support. Because per-boundary counts overlap, exact unique exclusions and post-containment class/raw-label support remain unknown; no CSV was read and no support scan was run.
- Added `src/ddos_detection_v2/data/causality.py` and 12 synthetic-only tests covering both Timestamp interpretations, future and unavailable records, event ties, partition/fold/context isolation, embargo overlap, individual-boundary crossings and deterministic ordering. Targeted result: 12 passed. This helper validates proposed windows but is not a production builder or real-data proof.
- Added `CAUSAL_PREDICTION_CONTRACT.md`, the Phase 5 gate review, and 66-feature plus six-metadata availability inventory. All features remain unchanged. Added two conceptual 300-DPI PNG/PDF/SVG figures with saved illustrative input, captions, provenance and index rows under run `20261203_causal_002`; first draft `20261203_causal_001` is retained as superseded.
- The existing causal flag conflates scalar row-preprocessing boundary safety with Phase 9 sequence implementation review. Proposed separate Phase 5 row-boundary, Phase 9 sequence/real-data validation, and deployment availability gates for owner review. The row gate itself is still unsatisfied until timestamp/export handling and conservative containment/support evidence are reviewed. `PartitionPlan` and manifests remain unchanged and blocked.
- No source/December CSV, preprocessing fit/transform, feature selection, model training, or HPC job was run.

## 2026-12-04 — D042: Phase 5 row-boundary gate separation and audit preparation

Owner approved separating scalar completed-flow row-boundary review from future Phase 9 sequence implementation and deployment feature availability. Prepared a read-only, chunked Protocol A binary audit for the seven November 3 CSVs and only Timestamp, Flow Duration, Label. Both possible Timestamp interpretations must fit within the timestamp-assigned half-open fit/validation interval. Unique crossing exclusions are assigned one primary cause; scenario-specific failures are nonexclusive. The approved endpoints and embargoes are unchanged.

Added pure containment/routing helpers, an aggregate-only audit script and schema, synthetic fixtures, a CPU PBS wrapper, an output-driven plotter, and an operator runbook. Candidate manifests carry independent false row/sequence/deployment flags and remain pending row-boundary audit; no candidate was frozen. No real CSV was read; no fit, transform, feature selection, training, plot rendering, or HPC submission occurred. Local synthetic results are to be appended after verification. The audit output is pending HPC execution and owner review.

### 2026-12-04 implementation correction and transfer readiness

The initial Phase 5 audit draft was revised before execution on source data. Timestamp, duration and label parsing now occur once per chunk and the prepared arrays are routed with vectorized masks across folds. The scalar implementation is retained only as a synthetic reference. Support report keys are unique; non-applicable after-containment is encoded as `NA`; outer containment support is recorded as a separate diagnostic population. Final checks explicitly report quality counts, per-file size/mtime stability, required output presence, and row/class/raw-label conservation. A complete run remains owner-review evidence and does not approve a gate.

PBS logging now records job ID, hostname, start/finish, software versions, elapsed runtime, bounded chunk progress, and exit code. A synthetic-only Python 3.11/pandas compatibility probe and portable transfer archive are prepared. Local verification is recorded in `reports/dataset/phase5/synthetic_verification_20261204.json`; actual target-HPC compatibility still must be run before the real read-only audit is submitted. No dataset was opened, no job was submitted, and measured figures remain deferred.

### PBS submission compatibility note

The HPC rejected the wrapper's `#PBS -d` directive (`qsub: invalid option -- 'd'`). Removed that directive and preserved the explicit `cd "$PROJECT"` in the job body. Refreshed the operator runbook, transfer archive, and checksum. No audit processing or submission occurred.

### 2026-12-04 — completed-flow support audit results

Reviewed downloaded outputs from HPC job `50289.mgmt01`. The run completed (state F, exit 0); 7 November CSVs, 20,364,525 rows, 1,022 chunks, 184.56 s script elapsed; 187 s wall, 184 s CPU, 1 CPU, 136,840 KB RSS and 477,592 KB virtual memory. Source sizes/mtimes were unchanged. Timestamp/date/duration/unknown-label anomaly counts were zero. Row, binary-class and raw-label conservation passed; all 360 support keys were unique and report aggregates reconciled. No December source was accessed.

Containment exclusions from assigned fit+validation rows: F1 33/5,769,823 (0.000572%); F2 688/11,566,165 (0.00595%); F3 726/19,446,335 (0.003734%). Binary classes remain represented, no previously supported raw label disappears, and class distribution changes are small overall. The outer diagnostic is reported separately: 7,779 assigned, 7,774 contained and 5 excluded; it is not model-selection data. See `reports/dataset/phase5/completed_flow_support_50289.mgmt01/AUDIT_INTERPRETATION.md` for per-partition and raw-label values.

Gate remains closed: the active preprocessing loader still routes by timestamp alone, and `fit_preprocessor` trusts that partition label. It does not enforce the audit's dual-scenario containment. Before any fit, implement the shared predicate and eligibility diagnostics, keep fit-only artifacts, and verify exact boundaries, zero/invalid duration, routing, chunk invariance and conservation on synthetic fixtures. Owner review and explicit approval are still required. Timestamp semantics and Flow ID recurrence remain limitations; no independence or Flow ID-disjointness claim is made. Raw HPC logs are excluded from version control because they contain an account path. Local plotting was attempted but unavailable because the active Python has no NumPy/pandas/Matplotlib and PyPI could not be reached; no figures were fabricated. No preprocessing, training, December access, or new job occurred.

### 2026-12-04 implementation follow-up — completed-flow containment

The preceding entry records the status at the time it was written; it is superseded by this implementation follow-up. Added a shared integer-nanosecond containment predicate and timestamp parser, timestamp-first exact interval assignment, aggregate eligibility accounting, eligible-only fit/imputer/scaler passes, and guarded validation/outer diagnostic transformation. Artifacts now include policy/version/hash, interval fingerprint, and aggregate eligibility report provenance. No approval flag or manifest state changed.

The 63-test synthetic suite and `scripts/check_phase5_hpc_compatibility.py` pass in the local `.venv-plot` environment (Python 3.14.6, pandas 3.1.2, NumPy 2.5.5); the checker includes an audit fixture and the complete data-pipeline tests. This is not a target-HPC compatibility result: Python 3.11/pandas 1.5.3/NumPy 1.26.4 must still be checked on HPC before source-data fitting. No real CSV was opened and no fit, model training, December read, or HPC job occurred.

Five aggregate-only plots were rendered from saved audit reports under `reports/figures/phase5_preprocessing/20261204_support_audit_002/`, with inputs, captions and provenance under `reports/figures/data/20261204_support_audit_002/`. The earlier layout run `20261204_support_audit_001` is retained and marked superseded in the index. See `reports/dataset/phase5/containment_implementation_checkpoint_20261204.md` for review status and the next required approval.

### 2026-12-04 — D045: owner approval, manifest freeze, and Fold 2 job preparation

The owner explicitly approved the completed-flow Phase 5 row gate and froze standalone Protocol A binary manifests for all three accepted folds. Exact endpoints, threshold, primary metric/aggregation, Fold 1 stress role and outer diagnostic remain unchanged. New manifests carry independent IDs/fingerprints and current containment policy references. Sequence and deployment gates remain false; Protocol B is inactive.

Operator-provided HPC evidence for commit `e0895e2` reports 63 synthetic tests passed and compileall passed under Python 3.11.11/pandas 1.5.3/NumPy 1.26.4. The supplied archive hash is recorded without asserting equality to a local archive. The newest code changes require uploading the refreshed archive and rerunning the synthetic compatibility probe before a source fit.

To reduce full-data runtime without changing fit statistics, medians, eligible-row aggregation and standard-scaler moments are accumulated during a single full source pass. Missing values are added to online Welford moments as a group of the learned per-feature median; robust mode stores the seeded eligible-row reservoir in the first pass, then imputes it after medians are known. Synthetic tests verify one row-factory pass and population variance with median imputation. The Fold 2 PBS wrapper is prepared with one CPU, no GPU, 8 GB, an 8-hour ceiling, support-reference reconciliation, source-stability checks, immutable artifact output and an exactly 5,000-eligible-validation-row transform preview. No job was submitted and no dataset CSV was opened locally.

Local suite after these changes: 70 tests passed; the synthetic compatibility checker, compileall and plotting CLI load passed. The measured fit plotter was added but deliberately not run before actual fit results exist. The local Git Bash executable failed before parsing the PBS script due to an MSYS access error; the runbook requires `bash -n` on HPC before submission. See `reports/dataset/phase5/local_fold2_preparation_verification_20261204.md` and `reports/dataset/phase5/frozen_binary_split_and_fold2_fit_plan_20261204.md`.

## 2026-12-04 — Fold 2 Lustre quota preflight correction

Review of commit `ca101ff82331c0c4434fbbec4a2f99e4e3bbe856` found the fit job parsed `quota -s` with assumed column positions. Replaced that with raw, read-only `df -Pk --output=avail` and `lfs quota -u <current-user> /home` probes plus a strict parser for labeled numeric KiB output. The preflight distinguishes filesystem free space from per-user soft/hard quota headroom, requires 1 GiB under both, and fails closed for unsupported output, soft quota at/over limit, expired/unknown grace, and inadequate space. Added 10 synthetic quota tests. The full suite now passes 80 tests; the compatibility checker, compileall, and synthetic storage CLI pass locally. Local Git Bash again failed before parsing the PBS script with the MSYS `NtCreateDirectoryObject ... 0xC0000022` error, so `bash -n` remains an HPC pre-submission check. Resources and all data-processing/split logic are unchanged. No dataset CSV was read and no fit or job was run. See the updated runbook, checkpoint, frozen-fold plan and local verification report.

## 2026-12-04 — GNU `df` option correction

The operator review identified that GNU `df` rejects combining `-P` with `--output`. Replaced `df -Pk --output=avail` with `df -k --output=avail` in the PBS wrapper, runbook and HPC verification commands. The quota parser continues to read the same `Avail` KiB output; all data/split logic and PBS resources are unchanged. The archive is versioned as `quota_v3`. No real source data or HPC job was accessed.

## 2026-12-05 — D046: Fold 2 real-data preprocessing result review

Reviewed the user-downloaded Fold 2 results bundle without reading/rescanning any source CSV. The supplied archive SHA256 matched; artifact, report and preview component checksums passed; the project artifact loader accepted the fitted state and all quality flags; fit/preview fingerprints matched the approved frozen Fold 2 config, manifest, intervals and containment policy. Independent support counts matched exactly: fit 6,473,835 assigned / 25 excluded / 6,473,810 eligible (12,047 BENIGN, 6,461,763 ATTACK); validation 5,092,330 / 663 / 5,091,667 (3,275 BENIGN, 5,088,392 ATTACK). Exclusion reason and raw-label counts reconcile as reported in the formal review.

The artifact retains all 66 approved candidates. Missing counters include 227,217 each for Flow Bytes/s and Flow Packets/s, and 17 for Bwd Header Length; nonfinite counters overlap the final missing counts. All medians are approximate, seeded 20261202 reservoir estimates with 24,078–25,000 valid sample values per feature. Standard scaler parameters are finite, all scales positive, and zero zero-variance features were found. The preview is exactly 5,000 × 66, finite, ordered correctly, and left artifact/eligibility fingerprints unchanged. Its source-order label mix (4,997 MSSQL, 3 BENIGN) and extreme standardized values are explicitly treated as nonrepresentative diagnostic evidence.

Whole PBS elapsed 915 s; fit 795.44 s; preview 112.97 s; one fit scan of 20,364,525 rows / 1,022 chunks; fit-process peak RSS 431,960 KiB. CPU use was not measured; memory request is not consumption. Nine figures with aggregate CSVs/captions/provenance were generated from saved outputs only. Added sanitized aggregate review and per-feature parameter table, updated project status/decision/plan/visualization records, and excluded downloaded private bundle, raw previews, artifact and logs from Git. Recommendation: PASS for Fold 2 artifact and bounded preview only; Fold 1/Fold 3 require owner review/approval before jobs. No feature selection, training, December access or remaining-fold job occurred.

## 2026-12-05 — D047: Fold 1 and Fold 3 preprocessing job preparation

The owner approved Fold 2 results and authorized preparation of independent Protocol A binary Fold 1 and Fold 3 fits only. Derived fold-specific support-reference JSONs exclusively from the saved completed-flow audit (no source scan). Their assigned/excluded/eligible rows, BENIGN/ATTACK counts, raw attack-label support, primary unique exclusion reasons, frozen manifest IDs and interval fingerprints reconcile exactly with the supplied expected counts. Added unique one-CPU/8-GiB/eight-hour/no-GPU PBS wrappers for each fold using the Fold 2 implementation and safeguards. Both references retain the seven-file November allowlist.

Fold 1 has 5,144 eligible fit rows, below the existing exact-median cutoff. Existing code uses exact medians where features have valid values, handles zero variance with scale 1, and fails closed for an all-missing feature; no fallback/drop/implementation change was made. Added synthetic audit/reference tests and a 5,144-row exact-median/zero-variance fixture, reference parity/wrong-fold tests, and PBS fold/resource/path isolation checks. All 84 data-pipeline tests pass; compatibility checker and compileall pass locally on Python 3.14.6/pandas 3.1.2/NumPy 2.5.5. Local shell parsing was unavailable: Git Bash failed at MSYS startup (`NtCreateDirectoryObject ... 0xC0000022`) and WSL returned `Wsl/E_ACCESSDENIED`; target HPC `bash -n` is in the required pre-submission verification. Created a versioned transfer package and sidecar. No source CSV was read; no Fold 2 rerun, Fold 1/Fold 3 fit, qsub, December access, feature selection or model training occurred. Proposed order: after explicit execution approval, run Fold 3 first and review it; obtain approval before Fold 1. Full support and commands are in `reports/dataset/phase5/fold1_fold3_preprocessing_preparation_20261205.md`.

## 2026-12-05 — D048: Fold 3 artifact acceptance and research visualization

Reviewed the downloaded Fold 3 run using only its archive, checksummed artifact/report/preview, execution log and PBS record plus accepted Fold 2 aggregates. Archive SHA256 matched `12c02619ca0ef6525ba16ba9142b955f8b3e58be54ddd998d3ffe8f6d5b45a46`; all six component checksum entries passed. The project loader accepted the local artifact; manifest/config/schema/interval/containment fingerprints and independent support reference matched. Fit and validation assigned/excluded/eligible, binary class, and raw-label counts reconcile exactly. The fit used 14,555,464 eligible rows and all 66 approved features with independent fit-only approximate reservoir medians and standard scaling. The finite 5,000 × 66 preview left the artifact/eligibility hash unchanged and had 5,000 unique metadata source-row keys.

Fold 3 fit omits Syn and UDPLag, while its validation support contains those labels; this is an attack-label shift for future binary generalization measurement and not evidence of model performance. The deterministic preview contains only Syn. It has 43,109, 42,919 and 40,130 transformed values above |z| 3, 5 and 10 respectively; these bounded-prefix counts do not generalize to full validation and did not cause clipping or feature deletion. Timestamp semantics, Flow ID recurrence and source content-hash limitations remain.

Scheduler/PBS measurements: 1,459 s total; fit 1,203.257 s; preview 249.351 s; 20,364,525 source rows over 1,022 chunks in one fit pass; 16,925 fit rows/s; fit-process peak RSS 427,656 KiB; PBS memory 433,116 KiB; CPU 93% and 00:23:41; one CPU/8 GiB/no GPU requested. Compute and management clocks differ, although both elapsed values are 1,459 s. PBS reports `Stageout_status = 1` with PBS and application exit 0 and verified expected outputs; no cause was inferred.

Generated sanitized Fold 3 aggregate tables and nine 300-DPI PNG/PDF/SVG figures under `20261205_fold3_results_002`; the previous rendering is preserved as superseded. Generated five preliminary Fold 2/Fold 3 comparison figures and numerical CSVs under `20261205_fold2_fold3_comparison_001`. All entries are indexed as pilot. Local artifact verification and rendering passed. The 84-test result is operator-provided in the preparation record; no raw latest target-HPC transcript is present with this result bundle. No source CSV, December source, Fold 1 job, model fit or training was run.

Recommendation: Fold 3 artifact and bounded preview PASS. Fold 1 remains prepared but should be submitted only after current target-HPC shell/compatibility/storage evidence is verified and the owner explicitly approves execution. Phase 5 remains open; no training is authorized by this result.
