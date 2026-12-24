# Experiment Plan

Status: Protocol A preprocessing prototype and all three independent real-data fold artifacts/bounded previews are accepted; Phase 5 is closed under D049. No training experiment has run. Phase 3 is accepted complete and Protocol A cleaning is approved. The 14 core configurations and two optional variants below are configurations, not individual classifier jobs. Protocol B taxonomy/split and any December source access remain gated by explicit approval. Follow the permanent [VISUALIZATION_PLAN.md](VISUALIZATION_PLAN.md) at every phase.

## Phase 5 closure — 2026-12-05

All three frozen Protocol A binary folds passed independent artifact integrity, loader, support-reference and bounded-preview acceptance. Fold 1 uses exact medians for all valid features and is retained separately as the low-data/unseen-attack stress fold; Folds 2–3 use independently fitted approximate reservoir medians and remain the primary model-selection folds. No feature selection, full transformed dataset, model training or performance evaluation occurred. The final synthesis is `reports/dataset/phase5/PHASE5_PREPROCESSING_FINAL_REPORT_20261205.md`; individual evidence is in the three `FOLD*_PREPROCESSING_RESULTS_20261205.md` reports. The Fold 3 missing-cell rate prose was corrected from per-thousand to exact per-million units without changing artifacts.

Phase 5 closure does not authorize Phase 6 transformations/selection, model training, Protocol B, December access, Phase 9 sequence construction or deployment. Use the Phase 6 handover in the final report to plan the next stage; preserve the unchanged 66-feature baseline until an explicit later decision.

## Phase 5 final disposition

Phase 5 is closed for Protocol A binary split/containment and independent fit-only artifact/preview readiness under D049. See the final report for the full result, cross-fold tables, operating limitations and Phase 6 handover. No model training or evaluation has occurred. Fold 1 is stress-only; Folds 2 and 3 are primary. Preserve the approved 66-feature set and 14 core + 2 optional configuration budget. Protocol B, December, sequence and deployment gates remain inactive.

## Preprocessing prototype status

Implemented reusable config-driven chunk pipeline: schema normalization, raw-label retention, 66-feature allowlist/16 exclusions, fixed feature ordering, partition assignment, target construction, metadata sidecar, invalid-value treatment, training-only imputation, optional scaling, quality assertions, and versioned artifacts. See `src/ddos_detection_v2/data/` and `scripts/prepare_dataset.py`. Protocol B is an inactive template; protocol configs and fitted artifacts will be separate.

For Protocol A, an approved frozen fold manifest is required before fitting. Each fold receives an independent preprocessing artifact; median imputation (and selected scaler) fits on that fold’s inner-fit rows only and transforms validation using saved parameters. Fold IDs are stored in artifacts; cross-fold reuse is rejected. All three folds now have independently reviewed preprocessing artifacts and bounded previews; see the Phase 5 final report. No full cleaned dataset or model fitting has occurred.

**Scaling remains configurable.** The implementation supports `none`, standard and robust scaling; tests use all three. Choose and freeze a model-specific profile before training, then fit it only on inner-fit rows. Proposed baseline profiles in the Protocol A config do not add mandatory model experiments.

## Artifact versioning and storage

The immutable artifact writer stores resolved config and split manifest, schema fingerprint, feature order, cleaning policy, imputer/scaler parameters, fit class/label counts, software versions, method/seed metadata and quality checks under `artifacts/preprocessing/protocol_a/<config-version>/<run-id>/`. It refuses overwrites. The reviewed Fold 2 artifact is retained locally and excluded from the public repository; transform-preview saves metadata separately and is capped at 5,000 November rows.

## Tests and HPC use

- Synthetic fixtures: whitespace-normalized headers and schema errors; raw-label preservation and target mapping; inclusive/exclusive partition boundaries; deterministic ordering; invalid ±Inf/missing rate and negative backward-header handling; retained zero-duration rows; imputer fitted only on the fit partition; validation transform consistency; no metadata/target leakage; scaler behavior; artifact round-trip/version/config fingerprint; chunk-size invariance.
- Historical prototype note: the initial 29-test local suite and `py_compile` passed. Subsequent synthetic suites and fold-specific HPC runs are recorded in the dated Phase 5 reports and decisions. Any future job still requires its specific scope authorization; the completed Phase 5 fit jobs do not authorize training or a December read. December remains inaccessible.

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

## Portfolio reconciliation adopted under D069

D069 accepts the [canonical portfolio and legacy crosswalk](reports/dataset/phase6/PHASE6_6_EXPERIMENT_PORTFOLIO_MAPPING.md). Use ML1–ML6, DL1–DL4, H1–H3 and P1 as the 14 core IDs, with P2/O01 and P3/O02 as the two optional systems. E01–E03, E04–E05 and E06–E08 are historical aliases for ML1–ML3, DL1–DL2 and H1–H3 respectively. In particular E04 is binary DL1. E09–E11 describe P1 grouping hypotheses and E12–E14 are evaluation views. Neither group expands the configuration count. B is the shared assignment for binary ML1–ML3 and DL1–DL2, subject to operational and execution gates. A is the intended reference scope for gated multiclass/hierarchy tasks and requires task-specific revalidation. Preserve matched inputs and evaluation for direct comparisons. P2 still tests stage-specific selection and P3 tests confidence routing. There is no controlled, same-model A-versus-B predictive ablation in this portfolio. Feature selection alone provides no predictive improvement claim.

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

## Phase 6.3 real statistical audit preparation — 2026-12-09

The v5 archive target-HPC checks are accepted as operator-reported: 132/132 Phase 5/6 tests on target versions plus compilation, PBS syntax, closed-gate assertion and both synthetic smoke modes. The transferred 20k/100k full synthetic benchmark was separately verified from the downloaded archive and logs; its engineering interpretation, numerical provenance and figures are in `reports/dataset/phase6/PHASE6_SYNTHETIC_BENCHMARK_RESULTS_20261209.md` and `reports/figures/data/20261209_phase6_3_synthetic_benchmark_51193_001/`. The six plots are synthetic-only, saved as PNG/PDF and indexed.

The measured 100k adapter source-stream rate is 7,451.76 unique synthetic records/s; adapter source streaming took 13.420 s and statistical finalization 62.581 s, with 1.075 GiB worker peak RSS. These are synthetic engineering values only. The illustrative 45.5-minute streaming calculation over 20,364,525 historical November rows is explicitly not a real-data runtime estimate. Read the report for support, sampling, scaling, scheduler, and timing-field limitations.

The Phase 5 Fold 1/Fold 2 support references and locally retained artifacts were loaded and identity-checked. Accepted planned execution request: `workq`, one CPU, 8 GiB, 08:00:00, no GPU, chunk 20,000, existing pandas1.5.3 Python. The real runner remains closed; no source CSV, artifact-to-source comparison, quota preflight, qsub, December source, feature selection or training was performed. The local authorization draft is explicitly `owner_approved: false` and excluded from Git and release archives. The v6 preparation release does not enable execution; a separately reviewed gate activation and new archive are required.

## D070 batched binary strategy

Prepare ML1–ML3 as one development track and DL1–DL2 alongside genuine Phase 9 sequence construction under separate future implementation approvals. Once ready and expressly authorized, ML fold/model units may run in a resource-aware batch with shared compatible immutable fold/profile artifacts and separate outputs. DL joins only after its sequence and runtime gates. This does not expand the configuration budget, change D040 or make ML1 completion a prerequisite for other independent ML units. See [batched execution preparation](reports/dataset/phase6/PHASE6_6_BATCHED_BINARY_PLAN_D070.md).

## D071 generated-only implementation

ML1, ML2 and ML3 share a synthetic Representation B fit, scoring and validation interface. DL1 and DL2 use genuine synthetic temporal windows, independently gated from any real sequence activation. The [preparation report](reports/dataset/phase6/PHASE7_D071_BINARY_PREPARATION.md) records proposed settings and imbalance policy, hardware estimates, artifact binding and the refusal-only PBS draft. Real fitting, batch submission, D040 evaluation and sequence activation remain separately gated. No experiment slot was added.

## D072 target dependency inventory

Use the read-only binary diagnostic before any separately approved target synthetic compatibility checks. This preserves independent ML1–ML3 readiness and batching. DL remains dependent on genuine Phase 9 sequence acceptance and independently tested target GPU/runtime compatibility. The Fold 3 activation candidate does not change D040 or any model slot.

The D072 follow-up proposes `ddos_env` for all five binary learners and keeps `pandas1.5.3` for data processing. The bridge verifies generated B artifact identity and numerical transformation in both stacks. CPU verification covers all five model implementations; target CUDA verification is an independent requirement for DL. Neither is a research experiment. Use the commands and acceptance criteria in `reports/dataset/phase6/PHASE7_D072_DDOS_ENV_COMPATIBILITY.md` after separate approval.

The completed follow-up accepts the generated target CPU results and records the verified Fold 3 descriptive result. The current bounded ML1–ML3 proposal pins one starting preset/seed, a 50,000-row fit cap, full eligible validation streaming and at most two later CPU units at once. Production artifacts and real training require separate approval. Review `reports/dataset/phase6/PHASE6_6_D072_B_ACQUISITION_AND_ML_PLAN.md`. DL remains independent pending single-device PBS binding and Phase 9.

The activation target tests are accepted for generated acquisition. The Phase 6.6 owner checkpoint includes the exact fit quotas, preset settings, resource requests and no-extra-weighting policy for the separate Phase 7 CPU pilot. See `reports/dataset/phase6/PHASE6_6_B_OPERATIONAL_FREEZE_REVIEW.md`. The proposed pilot requires verified production artifacts and separate training approval before fitting. GPU scheduling and genuine temporal sequence acceptance remain independent.

D074 approves the Phase 6.6 operational freeze and one conditional Fold 1 acquisition. This approval does not authorize Fold 2/3 acquisition or any pilot. A later paired Fold 2/3 plan requires both run approvals and current evidence for safe shared-system capacity. The 50,000-row CPU pilot remains pending separate review and requires verified per-fold model-bound artifacts.

## D075 dependency-based core execution plan

Prepare ready work in parallel and advance each execution unit through its own gates. The canonical portfolio assigns ML1–ML3 and DL1–DL2 to Protocol A binary Representation B. ML4–ML6, DL3–DL4, H1–H3 and P1 retain A as the intended reference, subject to task-specific approval and fit-only preprocessing. These are the 14 core slots. P2/O01 and P3/O02 remain deferred until the core configurations and essential deliverables are complete. Use the [canonical portfolio mapping](reports/dataset/phase6/PHASE6_6_EXPERIMENT_PORTFOLIO_MAPPING.md) as accepted in D069. No extra Protocol B replication matrix or artifact reuse across incompatible tasks is in scope.

```mermaid
flowchart LR
    F1[Existing D074 Fold 1 workflow] --> E1[Independent Fold 1 acceptance]
    E1 --> F23[Separate Fold 2 and Fold 3 approvals + live capacity]
    F23 --> B23[Verified Fold 2 and Fold 3 artifacts]
    E1 --> B[Verified B artifact for the applicable fold]
    B23 --> B
    B --> ML[Approved ML pilot or training]
    AP[ML1–ML3 adapter and shared D040 evaluation prep] --> ML
    W[Phase 9 causal sequence prep] --> S[Approved real sequence evidence]
    G[Scheduler binding and target CUDA verification] --> DL[DL1 and DL2 training approval]
    S --> DL
    B --> DL
    T[Authorized aggregate taxonomy and Protocol B methodology] --> P[Approved taxonomy, source and split + fit-only evidence]
    P --> M[ML4–ML6 and gated hierarchy work]
    P --> N[DL3–DL4 and neural hierarchy work]
    S --> N
    G --> N
    R[Reporting, inference and dashboard prep] --> V[Verified results and separately approved deployment checks]
    ML --> V
    DL --> V
    M --> V
    N --> V
```

Arrows show evidence dependencies. Each real fit, sequence run, evaluation and job still requires applicable authorization. An approved execution unit can advance as soon as its own required artifacts are verified.

### Ready work and acceptance conditions

| Track | Prepare now | Evidence needed for the next release |
| --- | --- | --- |
| A · Binary ML | Preserve the [Fold 1 runbook](reports/dataset/phase6/PHASE6_6_B_FOLD1_APPROVED_RUNBOOK.md). Build the returned-evidence checklist around both exits, support and artifact hashes. Prepare disjoint Fold 2/3 contexts and a reusable ML1–ML3 adapter, bounded per-stratum sampler, job definitions and D040 evaluator. Reuse the verified CPU runtime and existing estimators and accumulator. | Independently accept Fold 1 output. Confirm separate Fold 2/3 approvals and actual PBS capacity, Lustre quota and I/O before overlap. Require model/fold-bound artifacts, a reviewed release and explicit pilot or training scope. Keep the [50,000-row pilot](reports/dataset/phase6/phase66_b_operational_freeze_review_v1/ml_pilot_proposal_v1.json) a separate decision. |
| B · Deep learning | Extend the genuine generated sequence prototype with completed-flow ordering, group isolation, split/embargo containment, cold-start accounting and coverage diagnostics. Prepare DL1–DL2 loaders, checkpoints and shared evaluation using the existing model components. Request site-confirmed allocation isolation and prepare the exact target CUDA probe after binding is confirmed. | Phase 9 real sequence access and validation approval, completed-flow causality and matching artifacts. A device count other than one remains a refusal. No arbitrary GPU selection or bypass. Require a passing isolated CUDA probe and separate real training approval. |
| C · Multiclass and hierarchy | Use the [existing Phase 4 taxonomy inventory and checkpoint](reports/dataset/phase4/phase4_taxonomy_split_checkpoint.md) to review raw-label aliases, unknown-class policy and candidate split/support requirements. Keep raw values, candidate aliases and approved classes distinct. Prepare ML4–ML6, DL3–DL4, Phase 8 group evaluation and H1–H3/P1 stage/routing interfaces from existing components. Use generated interfaces and evidence already authorized for the specific use. | Approve taxonomy and any Protocol B source, capture/temporal split and holdout decisions separately. Reconcile per-partition class support and fit artifacts independently. Neural items also require Phase 9 and target GPU acceptance. Form and freeze behavior-driven groups only with authorized training-side behavior evidence, under the existing P1 selection budget. Require end-to-end and conditional evaluation views on the approved partitions. |
| D · Deployment and documentation | Draft method descriptions, architecture and asymmetric routing diagrams, inference/artifact contracts and dashboard fixtures. Define result/provenance exports once and reuse them across tracks. Keep generated demonstrations identified as fixtures. | Independently accepted runs before adding performance results. Completed-record availability, historical exporter and serving parity evidence and separate approval before any live validation or deployment claim. |

Protocol B remains inactive. Existing December aggregates, when already authorized, remain descriptive provenance only and cannot inform Protocol A tuning. Opening December or reallocating it for a Protocol B split requires an explicit scope decision and an approved independent holdout plan. A capture-aware class-coverage gap remains a documented gate, with no label merges to create artificial coverage. Preserve the same fit-only imputation/scaling, causal windows and held-out isolation required in the approved method. Under D040, binary ATTACK uses 0.5 with full natural-prevalence eligible validation. Report Fold 1 separately and compute the unweighted mean of the separately scored Fold 2 and Fold 3 macro-F1 values.

For the first taxonomy review, preserve DrDoS_UDP and UDP as separate leaves, carry unverified LDAP/MSSQL/NetBIOS and UDP-lag spelling aliases as candidates, and retain the provisional WebDDoS handling. Record unsupported leaves using the existing aggregate support with its provenance. For Phase 8, prepare the training-only behavior profiles, group-selection record and matched manual-versus-behavioral P1 comparison. Keep fold/partition IDs, preprocessing hashes, route decisions and class support in the shared results contract so that H1–H3 and P1 can be compared on the approved evaluation views.

### Critical path and working-day targets

| Working-day target | Parallel milestone |
| --- | --- |
| 1–3 | Continue Fold 1 and review the evidence as soon as it arrives. Prepare CPU runner and metric integration, causal sequence and GPU diagnosis work, aggregate taxonomy and blocked Protocol B proposal, and report/inference contracts. |
| 4–8 | If Fold 1 is accepted and individual approvals and live capacity are available, run the ready Fold 2/3 acquisitions as an independent batch. Review the bounded CPU pilot package, Phase 9 and GPU evidence, and taxonomy/split requirements in parallel. Release only work within the explicitly accepted scope. |
| 9–15 | Under the required approvals, batch verified ready model/fold jobs. Check runtime and memory after the authorized pilot before committing larger jobs. Complete core comparisons, independently verify evidence and assemble the methodology, reproducibility and deployment-interface deliverables as those results arrive. |

The first real CPU path is Fold 1 evidence acceptance → separately authorized Fold 2/3 acquisition and verification → approved model jobs and D040 evaluation. The neural critical path runs independently through Phase 9 and GPU binding. The multiclass and hierarchy critical path runs through taxonomy, Protocol B scope and training-only group evidence. The 15-working-day horizon depends on all three and may extend with queued jobs, unresolved coverage or owner gates. Re-estimate after the first relevant measured benchmark and track the active blocker per branch. Advance another ready branch when the critical path stalls. Keep P2/P3 off the schedule until all accepted core and essential deliverables are complete.

Batch owner reviews by dependency: Fold 1 evidence plus the separate Fold 2/3 resource and approval proposals, Phase 7 pilot and production training scope, Phase 9 plus independently reported GPU evidence, and taxonomy/Protocol B plus the required holdout design. For later jobs, batch only units whose specific approvals and artifacts are verified, within current PBS, memory, storage and shared-I/O availability. Keep independent job IDs, outputs, provenance and failure handling. Reuse accepted synthetic verification for the same code, environment, release and scope. When any relevant surface changes, test the changed code and its affected interfaces and rerun target checks if the change reaches the target runtime. Use [the permanent visualization and logging plan](VISUALIZATION_PLAN.md) for versioned, evidence-backed reporting.

The [D075 integration checkpoint](reports/dataset/phase6/D075_INTEGRATION_CHECKPOINT.md) records the implemented bounded ML cohort and validation path, the Phase 9 tensor handoff, and Protocol B preparation checks. It preserves the separate owner gates above.

The [dependency checkpoint and activation review](reports/dataset/phase6/D075_INTEGRATION_CHECKPOINT.md#dependency-checkpoint-while-fold-1-is-queued) adds the resource-checked CPU wave plan, nine-unit result consolidation, Phase 9 independent coverage and scratch requirements, and shared DL fit/tune replay. ML1–ML3 can proceed independently of temporal, GPU and taxonomy approvals. Protocol B flat and hierarchical ML require an approved class and capture scope. Neural Protocol B work also requires separate temporal and GPU acceptance. The result table tracks stress and primary folds without changing the experiment matrix.
