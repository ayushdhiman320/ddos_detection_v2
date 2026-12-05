# Experiment Plan

Status: Protocol A preprocessing prototype implemented; no training experiment has run. Fold 2 and Fold 3 real-data preprocessing artifacts and bounded previews are accepted under D046/D048; Fold 1 stress-fit remains pending. Phase 3 is accepted complete and Protocol A cleaning is approved. The 14 core configurations and two optional variants below are configurations, not individual classifier jobs. Protocol B taxonomy/split and any December source access remain gated by explicit approval. Follow the permanent [VISUALIZATION_PLAN.md](VISUALIZATION_PLAN.md) at every phase.

## Current Phase 5 result — 2026-12-05

The first real-data Protocol A binary Fold 2 preprocessing fit and bounded validation preview have been accepted for artifact readiness under D046. It processed 6,473,810 eligible fit rows across all 66 approved features, with exact support-reference parity, fit-only approximate reservoir medians, standard scaling, one fit source scan and a finite unchanged-artifact 5,000-row preview. No model training or feature selection occurred. See [the formal Fold 2 result report](reports/dataset/phase5/FOLD2_PREPROCESSING_RESULTS_20261205.md).

Fold 3 was subsequently accepted under D048 after matching archive/component checksums, artifact loading, frozen fingerprints, exact support parity and a finite unchanged-artifact 5,000-row preview. Its report is [FOLD3_PREPROCESSING_RESULTS_20261205.md](reports/dataset/phase5/FOLD3_PREPROCESSING_RESULTS_20261205.md). Fold 1 remains to be run as a separately reported low-data/unseen-attack stress evaluation; Folds 2–3 remain primary model-selection folds. Keep Protocol B and December sources locked. Preview extremes motivate Phase 6 diagnostics only; they do not authorize clipping or feature removal.

## Fold 1/Fold 3 preparation — 2026-12-05 (D047)

Independent support references are prepared from the saved completed-flow audit and match the frozen manifest IDs/fingerprints, class/raw-label support and unique exclusion reasons. Fold-specific PBS jobs reuse the successful Fold 2 implementation; all 66 features remain, and each fit uses its own eligible inner-fit rows. Fold 1's 5,144-row fit is below the configured exact median threshold; the existing implementation will use exact medians for features with observed values, handles zero variance with scale 1, and fails on all-missing features without fallback. No implementation method, split, containment policy or feature set changed.

Local synthetic verification passed 84 tests, the compatibility checker and compilation. Windows-local `bash -n` could not run: Git Bash failed during MSYS initialization with `NtCreateDirectoryObject ... 0xC0000022`, and WSL returned `Wsl/E_ACCESSDENIED`. Therefore the runbook requires `bash -n` on the target HPC after upload. No real CSV was read and neither job was submitted. See `reports/dataset/phase5/fold1_fold3_preprocessing_preparation_20261205.md` for exact tables, transfer and operator commands.

The Fold 3 real-data artifact and bounded preview are now accepted; see D048. The existing Fold 1 job remains prepared but unrun. The latest 84-test result is recorded as operator-reported; the target-HPC shell/storage verification should be supported by an actual current transcript before Fold 1 submission. No model has been trained.

## Evaluation protocols

**Protocol A (approved direction):** November-only development, the existing December temporal-generalization test, binary detection. Do not silently change the existing outer assignment. Freeze preprocessing, feature selection, model selection and evaluation decisions before opening December. The existing November validation tail remains intact (7,779 rows; all attack positives are Syn). The proposed 85/15 inner target was evaluated against existing five-minute blocks; the closest cutoff is 11:35 and leaves validation with only BENIGN and Syn. It is not frozen. Review a grouped temporal-block alternative before any dataset fit. The outer late validation tail remains a separate diagnostic, not the tuning set.

**Protocol B (pending approval):** main BAH-CNN-BiLSTM hierarchy experiment with separate capture-aware or temporal-block train/validation/test partitions across both groups, full supervised label hierarchy, and independent preprocessing artifacts. Do not use December sources or build this split until approved. If December is later used for development, its holdout status is consumed and a replacement final holdout is required.

## Phase 5 completed-flow support result (2026-12-04)

The completed HPC aggregate audit supports the approved binary intervals' retained support: the conservative containment filter removes a small fraction of each assigned fit/validation population, while preserving BENIGN, ATTACK and every raw attack type that had positive support. Fold 1 remains a separate low-data/unseen-attack stress evaluation. Primary selection remains the unweighted arithmetic mean of Folds 2 and 3 validation macro-F1, with per-fold metrics and raw-label support diagnostics. The November outer tail remains a separate diagnostic and is not model-selection data.

This is not fit authorization. The shared loader and preprocessing path now enforce the audited two-scenario containment rule, and synthetic tests verify routing/eligibility, fit-only artifact application, chunk-size invariance and row/class/raw-label conservation. Owner review and explicit activation of the Phase 5 row-boundary gate are still required before a real-data fit. The target HPC compatibility probe remains pending. No December access, source fit, transformation, feature selection, model training or HPC run occurred. Details and exact counts are in `reports/dataset/phase5/completed_flow_support_50289.mgmt01/AUDIT_INTERPRETATION.md`; implementation evidence is in `reports/dataset/phase5/containment_implementation_checkpoint_20261204.md`.

## Phase 5 owner approval, frozen manifests and Fold 2 fit plan — 2026-12-04

The owner explicitly approved and froze the existing three-fold intervals for Protocol A binary tabular experiments and activated the Phase 5 row-boundary gate. Frozen standalone manifests and fingerprints are recorded in D045 and `configs/splits/approved_frozen/`. Phase 9 sequence and deployment availability gates remain false. Protocol B and December source data remain locked.

The first fit is prepared for Fold 2 only. A separate JSON reference from the completed-flow support audit defines expected assigned/eligible/excluded row, binary-class and raw attack-label counts. The runtime loader calculates observed values from a full source pass and refuses to create an artifact if any expected support differs. The fit uses all 66 approved features, fit-only median imputation and standard population scaling. Imputation and standard-scaling moments now share one chunked source scan; parallel-Welford merging adds the learned median values for missing observations, preserving population moments without rereading/recleaning the full CSV population. The robust scaler's preselected row reservoir is likewise filled in this pass and imputed after medians are finalized.

The dedicated one-CPU/8-GB/eight-hour PBS job is prepared but not submitted. It creates immutable versioned artifact and report directories, records source file identities and before/after stability, verifies artifact reload/checksums, and runs a separate preview that transforms exactly 5,000 eligible validation rows without refitting. The preview is a bounded output; it may scan until those eligible rows are found and is not counted as a full fit scan. The fit itself requires one full chunked pass over the seven November CSVs; schema verification reads only headers. No real data has been read by this local preparation work. HPC compatibility on the latest bundle remains an explicit pre-submission blocker.

## Preprocessing prototype status

Implemented reusable config-driven chunk pipeline: schema normalization, raw-label retention, 66-feature allowlist/16 exclusions, fixed feature ordering, partition assignment, target construction, metadata sidecar, invalid-value treatment, training-only imputation, optional scaling, quality assertions, and versioned artifacts. See `src/ddos_detection_v2/data/` and `scripts/prepare_dataset.py`. Protocol B is an inactive template; protocol configs and fitted artifacts will be separate.

For Protocol A, an approved frozen fold manifest is required before fitting. Each fold receives an independent preprocessing artifact; median imputation (and selected scaler) fits on that fold’s inner-fit rows only and transforms validation using saved parameters. Fold IDs are stored in artifacts; cross-fold reuse is rejected. Fold 2 and Fold 3 now have reviewed artifacts and bounded previews; Fold 1 stress preprocessing remains pending. No full cleaned dataset or model fitting has occurred.

**Scaling remains configurable.** The implementation supports `none`, standard and robust scaling; tests use all three. Choose and freeze a model-specific profile before training, then fit it only on inner-fit rows. Proposed baseline profiles in the Protocol A config do not add mandatory model experiments.

## Artifact versioning and storage

The immutable artifact writer stores resolved config and split manifest, schema fingerprint, feature order, cleaning policy, imputer/scaler parameters, fit class/label counts, software versions, method/seed metadata and quality checks under `artifacts/preprocessing/protocol_a/<config-version>/<run-id>/`. It refuses overwrites. The reviewed Fold 2 artifact is retained locally and excluded from the public repository; transform-preview saves metadata separately and is capped at 5,000 November rows.

## Tests and HPC use

- Synthetic fixtures: whitespace-normalized headers and schema errors; raw-label preservation and target mapping; inclusive/exclusive partition boundaries; deterministic ordering; invalid ±Inf/missing rate and negative backward-header handling; retained zero-duration rows; imputer fitted only on the fit partition; validation transform consistency; no metadata/target leakage; scaler behavior; artifact round-trip/version/config fingerprint; chunk-size invariance.
- Twenty-nine synthetic tests passed locally under Python 3.14.6 using only the standard library; `py_compile` passed. Fold artifacts are bound to their own manifest IDs; a guarded `final_refit` role can fit the original November training interval only after explicit model-selection-lock and final-refit approvals, while routing the existing outer tail to a separate partition. No HPC job was submitted. The actual HPC environment has not yet rerun this expanded suite. If the separately approved-in-principle November-only smoke is later run after split/audit review, begin with one CPU/no GPU and 20,000-row chunks; record PBS logs, job ID, environment, runtime, output bytes and exit status. December remains inaccessible.

## Rolling-origin fold candidates (historical provisional state)

The report `reports/dataset/phase5/rolling_origin_candidates_20261202/fold_candidates.json` was computed only from the already verified five-minute temporal-label report. It does not read source CSVs. The single-cutoff 11:35 candidate remains rejected: 91.38% fit / 8.62% validation, with only BENIGN and Syn in validation.

The preferred provisional `coverage_priority_3fold` uses half-open UTC intervals and five-minute embargoes:

| Fold | Fit interval | Embargo | Validation interval | Fit rows (BENIGN / ATTACK) | Embargo rows | Validation rows (BENIGN / ATTACK) | Validation-only attacks |
|---|---|---|---|---:|---:|---:|---|
| 1 | 09:15–09:55 | 09:55–10:00 | 10:00–10:30 | 5,167 (3,867 / 1,300) | 642 | 5,764,656 (6,725 / 5,757,931) | LDAP, NetBIOS |
| 2 | 09:15–10:35 | 10:35–10:40 | 10:40–11:00 | 6,473,835 (12,053 / 6,461,782) | 2,989,932 | 5,092,330 (3,288 / 5,089,042) | UDP |
| 3 | 09:15–11:00 | 11:00–11:05 | 11:05–11:40 | 14,556,097 (16,841 / 14,539,256) | 875,240 | 4,890,238 (5,008 / 4,885,230) | Syn, UDPLag |

The three non-overlapping validation intervals cover **15,747,224 unique rows (77.356% of the original 20,356,746-row November training partition)** and all seven raw attack labels. Fold 1 has only 5,167 fit rows (0.025% of the original training partition), a deliberate early low-data generalization case; binary classes are present, but it is not representative of full-scale model training. Fold 2/3 fit 31.802%/71.505% of the original training partition. Full per-label counts, absent labels and intervals are in the JSON/CSV candidate report.

The `larger_initial_fit_3fold` alternative has 1,734,559 rows in Fold 1 (8.521%), but only 6/7 attack labels appear in its validation union: Portmap is absent and NetBIOS has only 96 validation rows. The coverage-priority candidate is recommended for boundary review; exact boundaries are not frozen. An optional fourth fold adds no union-label coverage beyond the preferred three and is not recommended.

The five-minute embargo is only a starting gap, not evidence of independence. Historical candidate-planning note: the audit script and PBS wrapper were then prepared but not yet submitted. The audit subsequently completed on 2026-12-03; its actual evidence and limitations are recorded in the dated results section below. Source timestamp timezone and CICFlowMeter start/completion semantics remain unconfirmed. Causal sequence boundaries require separate review.

## Bounded model pilot proposal (not authorized to run yet)

After split and audit approval, use one CPU-friendly representative classifier, one documented seed and the same three folds for any compared candidate. Limit fit materialization by deterministic class-stratified caps (up to 50,000 fit rows/fold; Fold 1 uses all 5,167) and use a fixed, stratified validation sample for pilot runtime/sanity metrics, clearly labeled pilot-only. Do not multiply the 14 core configurations by fold count; do not treat pilot results as final comparative performance. Select an estimator only after checking installed packages in the actual HPC environment. No training is authorized now.

## HPC compatibility and smoke plan

Historical local checks used Python 3.14.6 and passed the 29-test synthetic suite. On 2026-12-03 the operator reported successful HPC compatibility verification: Python 3.11.11, pandas 1.5.3, NumPy 1.26.4, SQLite 3.45.3, all 29 synthetic tests passed and the checker explicitly reported success. This is operator-provided evidence and was not independently rerun by Codex; see `reports/dataset/phase5/hpc_compatibility_20261203_operator_verified.md`. It verifies synthetic compatibility only, not full-data resource adequacy, model packages, or GPU support. The November smoke fit remains gated on causal review, frozen manifests and separate scope approval. No full cleaned dataset or model training.

## Core configurations (14)

| ID | Configuration |
|---|---|
| E01 | Logistic Regression binary baseline |
| E02 | Random Forest binary baseline |
| E03 | XGBoost binary baseline |
| E04 | Flat BiLSTM binary/attack classification baseline |
| E05 | Flat CNN-BiLSTM baseline |
| E06 | Mechanism-based hierarchical ML |
| E07 | Mechanism-based hierarchical CNN-BiLSTM |
| E08 | Manual service-based asymmetric hierarchical CNN-BiLSTM comparison |
| E09 | Behavior-driven BAH-CNN-BiLSTM, candidate 2 reflection groups |
| E10 | Behavior-driven BAH-CNN-BiLSTM, candidate 3 reflection groups |
| E11 | Behavior-driven BAH-CNN-BiLSTM, candidate 4 reflection groups |
| E12 | Selected behavior-driven hierarchy, end-to-end routed evaluation |
| E13 | Selected hierarchy with per-stage specialist performance analysis |
| E14 | Selected hierarchy with robustness/generalization evaluation under approved protocol |

Exact definitions and comparators must be reconciled with the complete blueprint before execution; rows E09-E14 are provisional decomposition to track the stated 14-configuration ceiling, not approval to train or access test data.

## Optional configurations (2)

- O01: stage-specific feature selection.
- O02: confidence-aware routing.

## Budgets and pilot strategy

Follow the blueprint's training sample budget and pilot rules. Start with small pilots after preprocessing and sequence validation. Scale only when runtime, memory, stability and metrics justify it. Never assume all rows or all models should be trained by default. Exact budget values must be copied from the reviewed authoritative specification before implementation.

## Evaluation and fairness

- Report macro-F1, per-class precision/recall/F1, confusion matrices, false-positive/false-negative rates, PR-AUC where appropriate, calibration/routing coverage, per-stage and end-to-end results, latency and resource use.
- Compare conditional specialist metrics separately from actual routed end-to-end performance; no oracle routing as headline result.
- Keep December 1 sealed for final testing unless the user explicitly approves a revised protocol.
- Fit transformations and feature selection on training data only; preserve natural validation/test prevalence.
- Use identical split, feature budget, tuning discipline and compute accounting for fair baselines.

## Reproducibility

Record experiment ID/configuration, data/label mapping version, split protocol, feature list, preprocessing artifacts, random seeds, software/hardware, PBS resources, job ID, logs, checkpoints, metrics and failures. No completed experiment is currently recorded.

## Decisions still open

- The owner-approved Protocol A binary intervals are recorded in three frozen per-fold manifests under `configs/splits/approved_frozen/`; the earlier pending candidates are historical and unchanged.
- Scaling profile for the model experiments (`none`, standard or robust).
- Final canonical attack taxonomy, Protocol B grouping/split and treatment of low-support WebDDoS.
- Approved project-owned artifact/scratch path and production output-retention policy before any full transformed data is written.

## Primary model-selection score and sampling (pre-training proposals)

The owner approved the exact `coverage_priority_3fold` intervals for Protocol A binary detection only. Fold 1 is a low-data/unseen-attack stress check; Folds 2–3 are primary model-selection folds. Report every fold independently, exclude Fold 1 from the primary aggregate, and do not add Fold 4.

The owner also approved binary validation macro-F1 and its unweighted arithmetic mean across Fold 2 and Fold 3, plus the required fold diagnostics and a fixed 0.5 ATTACK probability-like score threshold where applicable. Calibration or an alternate threshold must use fit-only temporal/grouped OOF data and never held-out fold-validation labels. These approvals do not extend to multiclass/Protocol B. `causal_sequence_boundary_reviewed` remains false for future Phase 9 sequence work; the separate Phase 5 row-boundary gate was approved and activated in D045, permitting binary tabular preprocessing under its frozen manifests.

For a first bounded pilot, the current sampling proposal fits preprocessing artifacts over every eligible inner-fit row, then samples the model input deterministically with a cap of 50,000 rows per fold (Fold 1 uses all 5,167). Protect up to 10,000 BENIGN examples and at least 500 examples for each available raw ATTACK label; allocate remaining capacity using a deterministic, pre-registered rule. Save source row keys, seed, available/selected counts and resulting binary/raw-label ratios. This is intended to retain meaningful benign support and attack diversity; exact allocation is not yet frozen. Score primary validation on every natural-prevalence row in Folds 2 and 3, streaming predictions by chunks. A sampled validation subset is permitted only for a pilot runtime check and must never replace the primary metric.

## HPC handoff

`PHASE5_HPC_RUNBOOK.md` preserves the PowerShell upload/download and historical PBS commands. The boundary audit completed on 2026-12-03. Fold 2 preprocessing ran and was accepted under D046; any additional fit requires owner review and authorization. No source data was read locally during the Fold 2 result review.

## Actual boundary audit result — 2026-12-03

Downloaded PBS job `50192.mgmt01` succeeded (exit status 0; 78.196 seconds) on the reported HPC Python 3.11.11/pandas 1.5.3 environment. It scanned 20,364,525 rows across the seven November 3 CSVs, with four columns and one pass. All five candidate gaps (three fit-to-validation gaps of 5 minutes, one validation-to-validation gap of 10 minutes, and one of 5 minutes) had zero complete-gap crossings under both timestamp conventions. The maximum observed duration was 119,997,515 µs; no timestamp parse or duration validity failures were reported.

Boundary-local duration crossings and hashed Flow ID groups occur near the boundaries; the largest groups-on-both-sides counts are 64,908 at 10:40 and 9,741 at 10:35. They are screening evidence only and do not establish same-event identity or leakage. The audit report itself was evidence-only; the owner subsequently accepted the five-minute gaps with these limitations. Timestamp timezone/semantics remain unknown. The operator separately reports that the synthetic HPC compatibility probe passed; Codex did not rerun it, as recorded in `reports/dataset/phase5/hpc_compatibility_20261203_operator_verified.md`. See `reports/dataset/phase5/boundary_audit_20261203T093921Z_50192.mgmt01/boundary_audit_interpretation.md`. No manifest was frozen, no source-data fit/transform was run, and no model training occurred.

## Split-freeze readiness review — 2026-12-03

See `reports/dataset/phase5/split_freeze_readiness_20261203.md` for the full fold-support tables, shifting attack composition, boundary limitations, metrics and smoke-test gate. At the time of that report, the proposed primary score was validation binary macro-F1, aggregated as the unweighted Fold 2/Fold 3 mean; both values and Fold 1 stress performance were to be reported separately. The initial threshold proposal was 0.5 on usable ATTACK probability-like scores, with calibration/alternate threshold choices from training-fit-only temporal/grouped OOF predictions. D040 subsequently approved these choices for Protocol A binary only; causal review still blocks freeze.

The operator reports successful HPC synthetic compatibility verification; record it as operator-provided, not independently rerun. No source-data fit/transform, training, or threshold tuning has occurred. At the time of the readiness report, the fold collection remained `proposed_unfrozen`; D040 later recorded owner approval, while the causal freeze gate remains blocked.

## Owner-approved Protocol A binary policy and freeze gate — 2026-12-03

The exact intervals and score policy in D040 are owner-approved for Protocol A binary only. The per-fold candidates are under `configs/splits/approved_candidates/`. `causal_sequence_boundary_reviewed` remains false: the sequence builder and prediction-time feature availability policy do not exist for review. The current fit gate rejects the files because they are not `approved_frozen` and this required check is false. Resolve this blocker before any preprocessing fit. The timestamp timezone/event semantics remain a declared limitation. No approval applies to Protocol B or hierarchical/multiclass experiments. See the gate report for detailed compatibility analysis.

## Completed-flow causal review — 2026-12-03

The operational planning contract is now completed-flow classification: only a finalized and exported flow record may be scored. Current public CICFlowMeter code treats Timestamp as a flow-start timestamp, but the precise historical extractor build for these files is unconfirmed; retain start-time and completion-time scenarios and leave approved fold endpoints unchanged. Export availability is a separate event and is not measured in the dataset. Inference latency and total start-to-alert detection delay must be reported separately if deployment is later evaluated.

The approved 66-feature allowlist remains unchanged. See `reports/dataset/phase5/causal_review_20261203/feature_availability_inventory.csv` and `.json`. Three flow-key fields are observable after the first packet in principle, 62 features are full completed-flow statistics, and `Inbound` needs deployment verification; all 66 require exact-exporter parity validation. Six metadata/target columns stay outside model input.

The minimal guard `src/ddos_detection_v2/data/causality.py` passed 12 targeted synthetic tests recorded at `reports/dataset/phase5/causal_review_20261203/synthetic_test.log`. It does not build production sequences or validate source data. Existing aggregate audit counts show nonzero crossing flows at individual boundaries under both timestamp scenarios. Conservative interval containment would change effective fold support; the unique excluded count and resulting class support are unknown. The user has not authorized a source-data support scan in this request, so none was run.

**Gate state:** no manifest activation or fit. The current causal check couples scalar row preprocessing to future sequence safety. For owner review, propose separate Phase 5 completed-flow row-boundary, Phase 9 sequence implementation/real-data validation, and deployment feature-availability checks. Keep `PartitionPlan` unchanged and closed until the gate redesign is approved and row-boundary evidence exists. The sequence builder, context grouping/window policy validation, and real-data sequence checks remain mandatory Phase 9 work. See `reports/dataset/phase5/causal_review_20261203/causal_gate_review.md` and `CAUSAL_PREDICTION_CONTRACT.md`.

## Phase 5 completed-flow support audit (prepared 2026-12-04)

Scope is Protocol A binary only. Preserve the approved `coverage_priority_3fold` interval endpoints and five-minute embargoes. On the HPC, scan exactly the seven November 3 group files using chunked reads of `Timestamp`, `Flow Duration`, and `Label`. Route each timestamp using manifest priority first. For fit/validation, retain a record only if both candidate flow intervals are contained within its assigned half-open partition; completion exactly at the exclusive end is rejected. Zero-duration records at an inclusive start are eligible when timestamp routing assigns them there. Exclude crossings and invalid durations from the candidate support; preserve raw label counts and report unknown labels separately. Count unique geometric crossing rows once by primary boundary/reason and report scenario failure counts as nonexclusive.

Verify fold/partition counts, before/after BENIGN/ATTACK and raw attack-label support, malformed timestamps, invalid durations, unknown labels, date anomalies, row conservation, and source size/mtime stability. Generate aggregate CSV/JSON only; no rows, identifiers, copies, or fitted artifacts. The optional plotter refuses incomplete reports. Do not render measured plots until an actual complete HPC audit exists. A successful audit does not automatically activate manifests: report review and explicit owner activation are required. No training or preprocessing fit is part of this audit.

HPC execution requires only one CPU, 8 GB memory, up to 8 hours, the approved pandas environment, project source/manifests, and read access to the existing dataset. PBS submission is intentionally left to the owner after reviewing the prepared runbook. Phase 9 sequence validation and deployment exporter/availability checks remain separate gates.

### 2026-12-04 pre-submission implementation corrections

The audit now parses each chunk once and uses vectorized routing/containment for all folds. Synthetic parity compares the vector path against the retained scalar reference at exact boundaries. Output support keys are unique; non-applicable support is `NA`; outer contained binary/raw-label support is separate diagnostic evidence. Completion checks cover malformed timestamps, unexpected dates, invalid durations, unknown labels, source-file size/mtime stability, and row/class/raw-label conservation. Success is explicitly distinguished from gate approval. A synthetic-only target-HPC compatibility probe is required before submission. The PBS wrapper records software versions, progress, elapsed time, and exit status. The transfer bundle excludes datasets, caches, environments, and models; visualization outputs remain unrendered until measured results exist.
