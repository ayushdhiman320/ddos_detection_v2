# DDoS Detection V2.0 — Codex Project Handoff

**Prepared for account transfer:** 2026-12-18
**Absolute local repository path:** `E:\ddos_detection_v2`
**Git branch at inspection:** `main`
**Latest repository commit at inspection (before this handoff file):** `64acd81f87e28c14590b84979b677b15f8984bb5`
**Working tree at inspection:** clean, `main...origin/main`. This handoff is the sole new working-tree file.
**Project remote:** `https://github.com/ayushdhiman320/ddos_detection_v2.git`, branch `main`.

This file snapshots the repository state as of the preparation date. For later work, recheck `git status`, current `HEAD`, `PROJECT_STATUS.md`, and the newest entry in `Decision.md`. Some historical paragraphs in `PROJECT_STATUS.md`, `MASTER_BLUEPRINT.md`, and `EXPERIMENT_PLAN.md` describe earlier gates and are superseded by later dated decisions. In particular, D060 and the 2026-12-18 Phase 6.3 report are newer than the V8 preparation checkpoint dated 2026-12-17.

## 1. Project purpose and goals

The research project studies DDoS traffic detection/classification using CIC-DDoS2019 flow-record CSVs on the university HPC system. The near-term, active protocol is **Protocol A: binary BENIGN vs ATTACK detection** using November data and an approved rolling-origin temporal evaluation design. The long-term proposed research contribution is a behavior-driven, asymmetric hierarchical CNN-BiLSTM (BAH-CNN-BiLSTM) that routes attack traffic through increasingly specialized stages, with particular research interest in empirically grouping reflection/amplification attacks.

The repository also contains an inactive Protocol B hierarchical configuration template and plans for flat ML/deep-learning baselines, temporal sequences, deployment and research publication. Those are not evidence that those components have been implemented or approved. At this handoff, no classifier has been trained, no model metrics exist, and no deployment system has been built.

## 2. Current status at a glance

- **Phase 0:** HPC/workspace inspection completed from operator-provided environment evidence.
- **Phase 1:** Read-only profiling of the 18 supplied CSVs completed. Aggregate profile: 70,427,637 rows, 31,055,543,940 bytes and 88 ordered columns. Do not infer those counts as model-training rows.
- **Phase 2:** Binary assignment audit completed for 18/18 files; zero unassigned rows; no source changes or split datasets.
- **Phase 3:** November training-only EDA and focused quality audit accepted. Existing Protocol A binary cleaning policy approved; 16 exclusions and 66 retained features.
- **Phase 4 taxonomy/hierarchical split:** Not finalized. Label aliases/groupings remain unresolved; Protocol B stays inactive.
- **Phase 5:** Closed under D049 for Protocol A binary frozen folds, completed-flow row eligibility, separate fold-specific fit-only preprocessing artifacts and bounded validation previews. No complete cleaned dataset was materialized.
- **Phase 6.1:** Feature engineering/selection methodology approved.
- **Phase 6.2:** Feature semantics/availability audit and 66-row inventory complete; many historical exporter and deployment availability questions remain unresolved.
- **Phase 6.3:** V8 real aggregate audit completed for Fold 1/Fold 2 on HPC, followed by independent aggregate interpretation, derived tables and five figures. **Analysis is awaiting owner review. Phase 6 is not closed.** No feature selection or engineering decision was made.
- **Phases 7–15:** Planning only or pending. No ML/DL model, hierarchy, temporal sequence, final evaluation, deployment or paper result has been completed.

No model training, test-set scoring, feature selection, or model evaluation has taken place. No reported F1/accuracy/recall performance metrics exist.

## 3. Current architecture and repository map

### Implemented data flow

The implementation is a reusable, configuration-driven, chunked **tabular flow pipeline**. Its current operational path is:

1. `configs/data/protocol_a_binary.json` defines source schema/date convention, existing outer assignment, frozen inner manifest requirement, label mapping, metadata, exact ordered 66-feature allowlist, 16 exclusions, invalid-value behavior, fit-only median imputation, optional scaling profiles and proposed model scaler defaults.
2. `src/ddos_detection_v2/data/chunk_reader.py`, `schema.py`, `config.py`, `timestamps.py`, `partitions.py`, `labels.py`, and `eligibility.py` read chunks, normalize/validate schema, parse timestamps, assign the existing split, preserve raw labels and create a binary target.
3. `containment.py`, `causality.py`, and `support_reference.py` enforce completed-flow/partition boundaries and support-reference rules. The accepted Phase 5 policy checks both timestamp-anchored start/completion interpretations. The five-minute embargo is duration evidence, not proof of independence or Flow ID disjointness.
4. `cleaning.py`, `quality.py`, `pipeline.py`, `preprocessing.py`, and `artifacts.py` apply the 66-feature order and approved cleaning, fit an imputer/scaler on each fold's inner-fit rows only, and save versioned artifacts. Validation receives those saved parameters; it does not fit them.
5. `storage.py` guards project-owned outputs; `scripts/prepare_dataset.py` is the preprocessing CLI.
6. Phase 6 adds `phase6_authorization.py`, `release_identity.py`, `phase6_source_adapter.py`, and `phase6_statistics.py`. The real adapter uses a seven-file November allowlist, Fold 1/Fold 2 frozen inputs and the verified Phase 5 Fold 2 artifact; it performs one source traversal and writes compact aggregate-only reports. V8 added file-backed run authorization checks at CLI, adapter and row-collection boundaries. These are application workflow guards, not cryptographic security controls.
7. `scripts/analyze_phase6_real_audit_results.py` reads the downloaded aggregate reports (never source CSVs) to produce derived numerical tables and Matplotlib `Agg` plots; analysis outputs carry hashes/provenance.

The current repository is primarily a **data/preprocessing/audit and documentation** implementation. There are no production `models/`, `training/`, or `inference/` packages in `src/ddos_detection_v2`; the architecture below those phases remains planned.

### Important current paths

```text
configs/data/protocol_a_binary.json                 Protocol A binary data/cleaning config
configs/data/protocol_b_hierarchical.template.json  Inactive Protocol B template
configs/splits/approved_frozen/                     Three approved Protocol A binary folds
src/ddos_detection_v2/data/                         Shared preprocessing/audit modules
scripts/                                             Profiling, preprocessing, audit and plotting CLIs
tests/data_pipeline/                                 Phase 5 pipeline/causality synthetic tests
tests/phase6/                                        Release, authorization, source-adapter and statistics tests
hpc/jobs/                                            PBS wrappers; operator submits/runs HPC work
artifacts/preprocessing/protocol_a/                  Local reviewed fold artifacts (not all are tracked)
reports/dataset/                                     Phase reports and aggregate evidence
reports/figures/FIGURE_INDEX.csv                     Permanent plot index
Decision.md                                          Owner decisions and gate states
PROJECT_STATUS.md                                    Current-phase summary; check dated latest checkpoint
EXPERIMENT_PLAN.md                                   Model/experiment plan; proposals are not execution approvals
MASTER_BLUEPRINT.md                                  Full research blueprint, taxonomy and proposed architectures
CAUSAL_PREDICTION_CONTRACT.md                        Completed-flow and future sequence causality constraints
VISUALIZATION_PLAN.md                                Permanent visualization/provenance workflow
RESEARCH_LOG.md                                      Chronological results and failures
AGENTS.md                                            Repository-specific safety/Git instructions
```

## 4. Dataset and split facts

The operator reported two HPC dataset groups containing 18 CSVs: `CSV-01-12/01-12` (11 capture files) and `CSV-03-11/03-11` (7 capture files). The supplied report lists 70,427,637 rows total. The 2026-12-18 Phase 6.3 run read only the seven November 3 files. The source data remains operator-managed on HPC; the Codex account does not operate an interactive HPC connection. The user uploads/transfers code and results.

The November development assignment contains 20,356,746 records. Phase 5's completed-flow support audit also includes a 7,779-row November outer diagnostic tail, giving a unique source traversal population of 20,364,525 records. The two Phase 6.3 fold collectors route the same 20,364,525 records; their populations overlap and must never be summed. The December 1 holdout is locked. Its historical aggregate count in old reports does not permit access to December source CSVs or use for tuning.

Protocol A's approved `coverage_priority_3fold` intervals are UTC half-open intervals, each with a five-minute fit/validation embargo:

| Fold | Role | Fit | Embargo | Validation |
|---|---|---|---|---|
| 1 | Separate low-data/unseen-attack stress | `[09:15, 09:55)` | `[09:55, 10:00)` | `[10:00, 10:30)` |
| 2 | Primary | `[09:15, 10:35)` | `[10:35, 10:40)` | `[10:40, 11:00)` |
| 3 | Primary | `[09:15, 11:00)` | `[11:00, 11:05)` | `[11:05, 11:40)` |

Date is 2018-11-03. Use exact intervals from `configs/splits/approved_frozen/`, not this summary, for any future run. Fold 1 is never included in the primary Fold 2/Fold 3 aggregate. The five-minute embargo is supported by measured flow duration but does not prove independent records or no recurring Flow IDs. Original timestamps' timezone and event/export semantics are unresolved; retain the accepted dual containment interpretation.

## 5. Approved Protocol A binary cleaning/preprocessing policy

The common 66-feature order in the JSON config is fixed under the existing 16 exclusions. Those exclusions are: Bwd PSH Flags, Fwd URG Flags, Bwd URG Flags, FIN Flag Count, PSH Flag Count, ECE Flag Count, the six forward/backward bulk statistics (`Fwd/Bwd Avg Bytes/Bulk`, `Avg Packets/Bulk`, `Avg Bulk Rate`), SimillarHTTP, Fwd Header Length, Fwd Header Length.1, and `min_seg_size_forward`.

Approved policy for **Protocol A binary only**:

- Preserve raw labels, metadata and target separately; metadata/target never enter model features.
- Nonfinite/nonnumeric values become missing (nonnumeric counts are retained).
- Flow Bytes/s and Flow Packets/s undefined values become NaN, including zero-duration rates. Keep the row and preserve valid zero Flow Duration.
- Fit median imputation on that fold's inner-fit rows only; use the same artifact on validation.
- Negative Bwd Header Length is masked to missing. Preserve initial-window `-1` provisionally.
- Keep ports/protocol provisionally as baseline features, but treat them as nominal and assess potential capture/service shortcut risk.
- No arbitrary outlier clipping, no row deletion only because of undefined rates, no schema changes due to fold-specific constants.
- Fold 1 medians are exact on its small support; Fold 2/Fold 3 Phase 5 medians use approximate 25,000-row reservoirs. These are different per-fold artifacts.

These rules do not automatically transfer to Protocol B/hierarchical work; reassess under separate approval.

## 6. HPC execution and compatibility

Earlier environment evidence reported Linux/PBS, Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4; these are observations, not guaranteed current environment state. V8 package verification on the operator's HPC preceded the real run. The actual 2026-12-18 audit log also reports Python 3.11.11/pandas 1.5.3/NumPy 1.26.4.

Phase 5 fold fit jobs requested one CPU, 8 GiB and no GPU; individual runs/elapsed time and bounded previews are detailed in `reports/dataset/phase5/PHASE5_PREPROCESSING_FINAL_REPORT_20261205.md`. Phase 6.3 real audit requested one CPU, 8 GiB, 8 hours, no GPU; processed 20,364,525 rows in 1,022 chunks in 1,152.9 seconds application time. PBS walltime was 1,154 seconds; CPU use was 1,142 seconds/87%; memory 932,944 KiB and virtual memory 1,240,488 KiB. No GPU was used. The non-file-progress difference (33.6s) is not an isolated finalization measurement.

PBS record showed successful job/application exits and completion marker, but `Stageout_status=1` and an approximately 11-minute scheduler/node clock discrepancy remain unexplained. Downloaded archive and reports passed local SHA256/inventory/content checks. Do not claim the infrastructure observations are resolved. Prior V8 startup failure's exact cause was not established. No training job has ever run.

## 7. Phases and their status

### Completed

- **0 — Environment/workspace inspection:** user-provided HPC and PBS facts reviewed; no original dataset or existing project modified.
- **1 — Dataset profile:** read-only profiling and capture overlap/Flow ID screening. Duplicate/overlap counts are screening evidence, not proof of duplicate events.
- **2 — Binary split audit:** existing outer assignment audited; no source modification or split data copy.
- **3 — Training EDA and feature quality:** November training-only statistics and focused quality review accepted; binary cleaning exclusions/decisions approved.
- **5 — Split/containment/preprocessing:** completed-flow support audited; three frozen manifests; independent fold-specific preprocessing artifacts and bounded 5,000×66 validation previews accepted. Scope is preprocessing readiness, not model performance.
- **6.1 — Method plan:** approved for protocol A binary only.
- **6.2 — Semantics/availability:** complete as a documented audit, not proof of historical exporter or production feature availability.
- **6.3 — Statistical audit engineering:** synthetic parity, security/auth hardening, release packaging/verification and benchmark work are documented in dated checkpoints. V7 had an adapter authorization bypass and is superseded; V8 corrected it. The V8 real Fold 1/Fold 2 aggregate audit then ran on HPC. Results and analysis are recorded in the next section.

### Pending, inactive or not approved

- **4 taxonomy and Protocol B split:** raw-label alias decisions and hierarchical labels unresolved; Protocol B is inactive.
- **6.3 owner review:** results interpretation awaits owner review. D060 explicitly says no Phase 6.4 work, Fold 3 release, or training until next scope separately approved. Phase 6 is not closed.
- **6.4+ feature work:** no transformations, feature reduction, feature selection, or engineered feature has been approved or implemented.
- **7 onward:** no model fit, experiment score, final evaluation, December test, sequence, inference/deployment or publication result.

## 8. Phase 6.3 work completed and scientific results

### Run integrity and scope

- Run: `phase6_audit_fold12_20261217_v8_001`; release: `phase6_3_real_audit_activation_v8_20261217`.
- Reviewed source commit used for the release: `74eae7fe515755999269a6bf23cd725cde038976`.
- Result archive SHA256: `15753066a9c79cbcd933489a8d6142b057162b2ba3d07737fca79fee4287d948`.
- 23 archive report files; all 23 local extracted files matched corresponding archived bytes.
- Seven November files, 20,364,525 unique rows traversed once, Fold 1 and Fold 2 only; no December source access or persisted private row sample. No fit/refit, feature selection or model training.
- Frozen Fold 1/Fold 2 manifests, feature config, support references, support-report fingerprints and Fold 2 Phase 5 artifact identity were reconciled. Both independent support reference comparisons passed. Fold 2 artifact SHA256: `ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1`.

### Support conservation

| Partition | Assigned | Eligible | Excluded | Eligible BENIGN | Eligible ATTACK |
|---|---:|---:|---:|---:|---:|
| Fold 1 fit | 5,167 | 5,144 | 23 | 3,846 | 1,298 |
| Fold 1 validation | 5,764,656 | 5,764,646 | 10 | 6,717 | 5,757,929 |
| Fold 2 fit | 6,473,835 | 6,473,810 | 25 | 12,047 | 6,461,763 |
| Fold 2 validation | 5,092,330 | 5,091,667 | 663 | 3,275 | 5,088,392 |

The assigned/eligible/excluded and binary/raw-label totals reconcile. Fold 1 fit attack label is Portmap (1,298); validation labels LDAP 1,914,811, NetBIOS 3,657,497, Portmap 185,621. Fold 2 fit labels LDAP 1,915,122, MSSQL 702,184, NetBIOS 3,657,497, Portmap 186,960; validation MSSQL 2,096,790, UDP 2,991,602. Raw labels remain distinct. The 7,779-row outer diagnostic stays separate and is not a model-selection population. No invalid duration was excluded.

### Quality, zero-duration rates, samples

- All-fit missing cells: Fold 1 66/339,504 = 0.01944%; Fold 2 454,451/427,271,460 = 0.10636%. Fold 2 exactly matches Phase 5's imputation count.
- Fold 2 missing cells: Flow Bytes/s 227,217; Flow Packets/s 227,217; Bwd Header Length 17. The rate missing values include positive infinities and 21 missing tokens; the 17 negative Bwd Header Length values were masked. Counters overlap and are not additive unique affected rows.
- Initial window `-1` preserved: Fold 2 forward 6,464,296 and backward 6,467,045; Fold 1 forward 2,334/backward 3,132. No nonnumeric parsed values, negative infinity, all-missing feature, exact constant, or near-constant-SD flag in fold fit scopes.
- Zero-duration rows: Fold 1 33 (0.642%); Fold 2 227,217 (3.510%), comprising 227,079 ATTACK and 138 BENIGN. Fold 2 raw-label counts: BENIGN 138, LDAP 42,983, MSSQL 32,730, NetBIOS 141,603, Portmap 9,763. Undefined rate handling retained all rows; no change to approved cleaning is suggested.
- MI sampling per seed: 100,000 natural fit sample (1.5447%), BENIGN census 12,047 and 25,000 ATTACK; raw-label descriptive sample 5,000 each. Balanced MI sample 12,047 BENIGN + 12,047 ATTACK, with attack quotas LDAP 3,570/MSSQL 1,309/NetBIOS 6,819/Portmap 349. Seeds 20261205 and 20261206. Fold 1 natural sample was a census and its MI output is intentionally `no_rows`.
- Phase 6 natural-sample zero-IQR flags (Fold 1 17; Fold 2 52 per seed) differ from Phase 5's approximate 25,000-row robust scaler quantile diagnostic after imputation. Different samples/processing; not full-population quartiles and not a reason to alter features.

### Correlation and MI screening

- Spearman used 62 numeric features; nominal Source Port, Destination Port, Protocol and unresolved Inbound were omitted from this numeric correlation screen. Pairwise finite N at least 100. BENIGN pairs were all measured; ATTACK had 3,249 measured and 533 undefined due to constant rank vectors. Undefined values are NaN, never zero.
- Across two seeds, `|rho| >= .95` screen found 55 unique BENIGN pairs and 171 unique ATTACK pairs; 54 pairs overlap both classes. Repeated examples: Subflow Fwd Packets/Total Fwd Packets, Subflow Bwd Packets/Total Backward Packets, Packet Length Std/Packet Length Variance, and Fwd Packet Length Min/Total Length of Fwd Packets. These are investigation leads, not automatic removals.
- MI uses fit-only balanced samples, existing Fold 2 fit-only median artifact, a pure-NumPy discrete plug-in estimate in nats, and approximate first-order bias correction. The top ten adjusted MI results (seed 20261205): Min Packet Length 0.679107; Fwd Packet Length Min 0.673915; Fwd Packet Length Mean 0.609242; Avg Fwd Segment Size 0.609242; Flow Bytes/s 0.583582; Average Packet Size 0.547497; Packet Length Mean 0.530918; Total Length of Fwd Packets 0.507977; Subflow Fwd Bytes 0.507977; Fwd Packet Length Max 0.501151.
- Seed sensitivity: 65 common features, independently recomputed rank correlation 0.9994755245, top-10 Jaccard 1.0. This univariate, balanced-sample MI is not causality, accuracy, multivariate importance or generalization. Destination Port, Protocol, high packet-length features and rates may encode service/scenario shortcuts; that is unproven.
- Largest absolute Fold 2 sampled skewness examples include Active Min and Bwd Packets/s (~311.8), `act_data_pkt_fwd` (~297.0), Total Length of Bwd Packets (~295.1), Flow IAT Min (~288.3), Total Backward Packets (~278.4). Sample summaries do not reconstruct full distributions.

### Conclusions and limitations

Phase 6.3 data-integrity/support checks passed and supply quality/distribution/dependence screening evidence for Fold 1 and Fold 2. Preserve the current 66-feature schema. The audit does **not** select a subset, approve a transformation, decide attack hierarchy, prove feature leakage, or report classifier performance. Source timestamp timezone/semantics, Flow ID recurrence meaning and exact CICFlowMeter-V3 exporter semantics/availability remain unresolved. Historical Phase 5 validation preview and Fold 3 preprocessing aggregate exposure are disclosed; the project does not claim complete historical blindness.

## 9. Models, configurations, experiments and evaluation metrics

### Implemented / executed

**No models trained; no prediction metrics; no model accuracy/F1/AUC/confusion matrix exists.** The only executed computations are data profiling, split/support audits, fold-specific preprocessing fits, bounded validation previews, synthetic software tests/benchmarks, and the Phase 6.3 aggregate audit/analysis. Do not describe MI, Spearman or data quality statistics as model results.

### Planned configuration budget (not approval to execute)

`EXPERIMENT_PLAN.md` enumerates 14 core configurations plus two optional variants, maximum 16 configurations. Examples: logistic regression, random forest, XGBoost, flat BiLSTM, flat CNN-BiLSTM, mechanism-based hierarchical ML/CNN-BiLSTM, manual service hierarchy, BAH-CNN-BiLSTM with candidate reflection groups, routed end-to-end and per-stage/robustness analyses. Optional variants are stage-specific feature selection and confidence-aware routing. Exact blueprinted definitions must be reconciled before any execution. These are configurations, not completed experiments.

`configs/data/protocol_a_binary.json` proposes model scalers: logistic regression standard, random forest/XGBoost none, and BiLSTM/CNN-BiLSTM/BAH-CNN-BiLSTM standard. None has been frozen for training. Scaling-profile selection is still pending. `configs/data/protocol_b_hierarchical.template.json` is inactive.

### Approved Protocol A binary evaluation policy (not used yet)

- Fold 1 is separate stress evidence; primary model selection uses Fold 2 and Fold 3.
- Primary score is binary validation macro-F1, reported per fold and aggregated as the unweighted arithmetic mean of Fold 2 and Fold 3.
- Per-fold diagnostics: ATTACK recall, BENIGN false-positive rate, balanced accuracy, confusion matrix and raw attack-label recall/support. Fixed ATTACK probability-like threshold 0.5 where applicable.
- Any calibration or alternate threshold must come from fit-only temporal/grouped out-of-fold predictions, never held-out validation labels.
- Existing November outer diagnostic stays separate. December 1 holdout stays locked until separately authorized.
- These decisions apply only to Protocol A binary, not hierarchical/multiclass/Protocol B.

Blueprint metrics for eventual hierarchical/deployment work include per-class precision/recall/F1, confusion matrices, false-positive/negative rates, PR-AUC where appropriate, calibration/routing coverage, per-stage and routed end-to-end performance, inference latency and resource consumption. No measurements exist yet.

## 10. Important decisions and invariants

1. Do not alter source datasets or unrelated projects. All derived reports/artifacts/figures belong under versioned project-owned paths.
2. December source holdout is locked; do not open it for development/tuning. December aggregates, if any, are descriptive only and cannot alter Protocol A decisions.
3. Protocol B remains inactive. Its schema/taxonomy/split/artifacts need a distinct approved design.
4. Do not replace frozen manifests, the current outer assignment, containment, feature order, or Phase 5 artifacts silently.
5. Preserve raw labels and distinguish binary support from raw attack-label support. DrDoS_UDP vs UDP is unresolved; LDAP/MSSQL/NetBIOS aliases and UDP-lag spellings need verification; WebDDoS is binary ATTACK but provisionally outside any closed-set hierarchy/possible unknown-class study.
6. Ports and protocol remain nominal baseline inputs provisionally; assess shortcut risk. Inbound semantics/encoding unresolved. Initial-window `-1` semantics provisional.
7. Flow ID recurrence is screening evidence only, never proof of duplicate event or leakage.
8. Never use the known-invalid `min_seg_size_forward` backward-packet relationship.
9. Fit imputation, scaling, transformations and any feature selection only on the appropriate inner-fit/OOF data; preserve independent fold artifacts. Never tune on held-out fold validation.
10. Do not add models or experiments beyond the 14-core + 2-optional budget without an explicit decision.
11. No complete cleaned data set, final selected feature schema, model training, December scoring, sequence implementation, live inference or mitigation test is authorized by the current state.
12. Use `VISUALIZATION_PLAN.md`: saved numerical backing/provenance, `Agg`, 300-DPI PNG + vector PDF/SVG, unique versioned outputs, and keep `FIGURE_INDEX.csv` up to date.
13. GitHub `main` is the collaborator record. Commit/push completed project changes; never commit datasets, secrets, private authorization, raw HPC logs/scheduler records, local virtual environments, caches or model binaries.

## 11. Outstanding tasks and exact next steps

### Before Phase 6.4

1. Read `reports/dataset/phase6/PHASE6_3_REAL_STATISTICAL_AUDIT_RESULTS_20261218.md`, `reports/dataset/phase6/independent_verification_20261218.md`, D060, and the versioned output package. Ask the owner to review/accept or correct the interpretation. Phase 6.3 is awaiting owner review.
2. Do **not** start Phase 6.4 without explicit owner authorization of its exact scope. D060 states Phase 6.3 results do not authorize Phase 6.4, a Fold 3 statistical audit, or model training.
3. If Phase 6.4 is approved, write a reviewed protocol first: which Fold 2 fit-only evidence can inform candidate transformations/redundancy studies; feature-family hypotheses; fixed candidate set and comparison method; independent fold-fit treatment; immutable output IDs; compute/storage budget; prohibited validation/holdout evidence; and criteria for stopping. Preserve all 66 baseline features for control comparisons. No selection from low MI/high correlation alone.
4. Resolve semantic/export availability and potential shortcut questions where evidence can be obtained without December source access. Keep Ports/Protocol nominal, `Inbound` unresolved, and `-1` window behavior provisional until approved evidence supports a change.
5. Run only approved, memory-aware, fit-only candidate analysis on permitted Protocol A partitions. Store code/config, seeds, package versions, provenance, numerical tables and figures under a fresh run directory. Do not open Fold 3 statistical outputs until the approved sequential evidence-release gate permits it.
6. Return a concrete Phase 6.4 report for owner review; only after acceptance define a separately gated Phase 6.5/baseline model-training plan. No training is the automatic next action.

### Other unresolved gates

- HPC `Stageout_status=1` and the approximate node/log clock mismatch: unresolved observations; retain the verified successful application exit and complete downloaded results, but do not invent a cause.
- Source timestamp timezone/event semantics; recurring Flow ID meaning; exact historical exporter build and feature availability.
- Canonical taxonomy aliases and Protocol B split/class support.
- Future model-specific scaling profiles, exact training sample allocation, package/GPU compatibility and output retention/scratch paths.
- Phase 9 sequence construction must follow completion and actual availability time, use label-independent context groups, obey temporal ties/out-of-order/cold-start rules, and never cross fold/partition/embargo/holdout. No current sequence implementation exists.
- Deployment feature parity, exporter availability, inference latency, start-to-alert delay and live/replay controls are unverified.

## 12. Key files and change history

### Core source/config/test files

- `configs/data/protocol_a_binary.json`; inactive `configs/data/protocol_b_hierarchical.template.json`.
- Three `configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_{1,2,3}_v1_20261204.approved_frozen.json` manifests and separate support references.
- Shared pipeline modules listed in Section 3; `scripts/prepare_dataset.py`.
- Phase 6 security/audit modules: `src/ddos_detection_v2/data/phase6_authorization.py`, `release_identity.py`, `phase6_source_adapter.py`, `phase6_statistics.py`.
- Execution scripts/PBS: `scripts/run_phase6_real_audit.py`, `scripts/analyze_phase6_real_audit_results.py`, `hpc/jobs/phase6_3_fold12_real_audit.pbs`, `hpc/jobs/phase6_3_fold12_audit_gated.pbs`, synthetic benchmark job.
- Tests: `tests/data_pipeline/`, `tests/phase6/`; most recent analysis-specific suite `test_real_audit_analysis_outputs.py`.

### Main reports and outputs

- `reports/dataset/phase3/` EDA, feature-quality and 66-feature decision table.
- `reports/dataset/phase5/PHASE5_PREPROCESSING_FINAL_REPORT_20261205.md` and individual Fold 1/2/3 result reports.
- `reports/dataset/phase6/PHASE6_FEATURE_ENGINEERING_SELECTION_PLAN.md`, `PHASE6_FEATURE_SEMANTICS_AUDIT.md`, `PHASE6_STATISTICAL_AUDIT_SPECIFICATION.md`, V8 checkpoint, synthetic benchmark report.
- `reports/dataset/phase6/PHASE6_3_REAL_STATISTICAL_AUDIT_RESULTS_20261218.md` and `independent_verification_20261218.md`.
- `reports/dataset/phase6/real_audit_analysis_20261218_001/`: analysis provenance, quality by scope, sampled distributions, partition/containment support, zero-duration by label, 66-feature provisional evidence table, MI seed/top/lowest/rank tables, Spearman matrices/high-pair tables, performance tables and five PNG/PDF figure pairs.
- `Decision.md` D049 closes Phase 5; D059 documents V7 auth issue/V8 correction; D060 records Phase 6.3 analysis pending owner review and prohibits automatic next-phase activity.
- `PROJECT_STATUS.md`, `EXPERIMENT_PLAN.md`, `RESEARCH_LOG.md`, `MASTER_BLUEPRINT.md`, `VISUALIZATION_PLAN.md`, `CAUSAL_PREDICTION_CONTRACT.md`, `AGENTS.md`.

### Git context

At inspection, `main` was at `64acd81f87e28c14590b84979b677b15f8984bb5` and clean before this handoff was added. That commit contains the reviewed Phase 6.3 analysis package and documentation. This handoff records the source snapshot; after creating it, check Git status and commit/push the handoff as the sole file change according to `AGENTS.md`.

## 13. Reproduction commands

Run from `E:\ddos_detection_v2` in PowerShell. The local analysis environment used for the handoff-era analysis was `.venv-plot` (Python 3.14.6, pandas 3.1.2, NumPy 2.5.5, Matplotlib 3.11.2). The HPC run itself used Python 3.11.11, pandas 1.5.3, NumPy 1.26.4. The local plotting versions do not establish target-HPC compatibility.

```powershell
Set-Location E:\ddos_detection_v2

# Check repository snapshot
git status --short --branch
git rev-parse HEAD

# Re-run the Phase 6.3 analysis from the downloaded aggregate reports only.
# Choose a new, unused output name; the script refuses overwrite.
.\.venv-plot\Scripts\python.exe scripts\analyze_phase6_real_audit_results.py `
  --input hpc\results\phase6\reports\dataset\phase6\phase6_audit_fold12_20261217_v8_001 `
  --output reports\dataset\phase6\real_audit_analysis_20261218_reproduction_001

# The committed test reads the canonical derived tables and must not use source CSVs.
.\.venv-plot\Scripts\python.exe -m unittest discover `
  -s tests\phase6 -p test_real_audit_analysis_outputs.py -v

# Compile the aggregate-only analysis script.
python -m py_compile scripts\analyze_phase6_real_audit_results.py
```

The full V8 synthetic/regression suite was previously verified in a fresh release extraction (Phase 5 84/84, Phase 6 77/77, total 161/161). Separately, this Phase 6.3 analysis suite passed **4/4** and the analysis script compiled. A full current-repository suite was not rerun after adding the analysis-specific tests. To run current synthetic suites without real data, use the tests under `tests/data_pipeline/` and `tests/phase6/`; do not run any source-reading command or PBS job without exact current authorization. For a future HPC compatibility claim, use the release runbook and repeat the synthetic compatibility probe on the target environment.

## 14. Handoff guardrail

The next Codex account should first inspect repository `HEAD` and status and read this file plus the current dated status/decision/report. Treat owner approvals as scope-specific. The safe immediate state is: **wait for owner review of Phase 6.3; do not start Phase 6.4, read additional data, perform feature selection or train models without separate explicit authorization.**
