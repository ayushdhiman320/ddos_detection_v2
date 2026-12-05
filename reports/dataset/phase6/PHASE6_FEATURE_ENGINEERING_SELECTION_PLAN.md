# Phase 6.1 — Feature Engineering and Feature Selection Methodology Plan

**Status:** Phase 6.1 methodology approved; Phase 6.2 semantic audit completed. Phase 6.3 remains proposed and unauthorized pending separate owner approval.
**Scope:** Protocol A binary only, based on existing November evidence.
**Prepared:** 2026-12-05
**Phase 5 closure reference:** commit 29545f9f1e9a98c1777bc9004c3a486ec7ab39d3 and reports/dataset/phase5/PHASE5_PREPROCESSING_FINAL_REPORT_20261205.md.

## 1. Purpose and guardrails

This document records the owner-approved Phase 6.1 methodology and its gated path from the accepted Phase 5 baseline toward a feature configuration freeze. It is not approval of a feature change, new cleaning decision, collector implementation, or source-data read. The Phase 6.2 semantic audit used repository/public documentation only; no source CSV, December source, statistical feature calculation, model, feature selector, or HPC job was accessed or run.

The baseline remains the exact 66 ordered features in configs/data/protocol_a_binary.json, following the 16 approved exclusions recorded in Decision.md and the Phase 3 decision table. Keep the three approved-frozen manifests, dual-scenario completed-flow eligibility, independent fold artifacts, fit-only fitting, Fold 1 stress role, Folds 2–3 primary model-selection role, natural validation prevalence, binary macro-F1 mean over Folds 2 and 3, and the November outer diagnostic unchanged. Do not inspect December source CSVs, activate Protocol B, train a model, build sequences, or claim deployment availability. Phase 9 sequence and deployment gates remain separate.

The semantic-screening/Spearman/fit-only balanced-MI methodology is approved in principle with the refinements in the owner-approval addendum. Exact Phase 6.3 measurement settings remain proposals in `PHASE6_STATISTICAL_AUDIT_SPECIFICATION.md`. No transform, feature removal, new feature, final subset, or experiment-budget change is approved. Obtain explicit approval before collector implementation or real-data analysis.

## 2. Current evidence and its limits

The current repository contains useful aggregates but not enough evidence to freeze feature engineering or selection:

| Evidence available | What it supports | What it cannot establish |
|---|---|---|
| Phase 3 November training EDA: exact streamed counts, missing/nonfinite/negative counts, extrema, mean and population standard deviation by binary class; deterministic stratified sample quantiles | Broad binary-train distributions, data-quality counts, initial feature triage | Fold-specific results, exact quantiles, rank correlation, feature relevance, precise influential-row diagnostics, or selected features |
| Phase 3 focused feature-quality audit | Exact 0-duration/rate-infinity relation on its original binary training partition, initial-window -1 counts, invalid negative/header and constant/duplicate evidence | Exact fold-specific sentinel and zero-duration rates after frozen containment; newer fold support; feature decisions beyond the already approved 16 exclusions |
| Phase 5 results and safe fold_feature_parameters.csv | Per-fold support; all 66 fit-only median/scaler parameters; fit missingness counters; fit/validation raw-label support; bounded preview diagnostics | Fit-only correlations, near-constant definitions, robust quantiles, MI/relevance, class-conditional fold distributions, actual full-validation distributions, or selector stability |
| feature_availability_inventory.csv and CAUSAL_PREDICTION_CONTRACT.md | Current completed-flow prediction contract and known plausible availability categories | Exact historical exporter semantics, feature publication time, or deployment parity |

Phase 5 summaries show different raw-label compositions across folds and extreme standardized values in source-order preview prefixes. Those are reasons to investigate using fit-only evidence; they are not evidence for clipping or deletion. Fold 2/Fold 3 medians are approximate reservoirs; Fold 1 medians are exact on its small fit. The Phase 5 scaler moments are exact conditional on each fitted median, but this does not make a median-based distribution audit exact. Fold 1 has only 5,144 eligible fit rows and Portmap is its only fit attack label, so it is not a defensible feature-selection population.

## 3. Proposed phase sequence and gates

The estimates below are planning estimates, not measured runtimes. They assume one CPU, up to 8 GiB memory, no GPU, the seven-file November source allowlist, and chunked reads. Each phase must write only compact project-owned aggregates and provenance outside source directories.

### Phase 6.1 — Methodology planning (this deliverable)

- **Objective:** define semantics, proposed measurements, transformations, selection method, fold policy, costs, and approval gates before touching data.
- **Inputs:** existing reviewed documents, frozen config/manifests, code, and saved reports only.
- **Method:** repository review; distinguish measured facts, gaps, proposals, and decisions.
- **Outputs:** this plan; proposal status in PROJECT_STATUS.md and RESEARCH_LOG.md.
- **Acceptance:** all six later subphases have objectives, methods, outputs, criteria, costs and gates; no new method is represented as approved.
- **Cost:** local documentation work; no source scan/HPC job.
- **Gate:** Approved by owner on 2026-12-05 with refinements recorded in the owner-approval addendum below.

### Phase 6.2 — Feature semantics and availability audit

- **Objective:** establish a documented feature-by-feature interpretation and distinguish dataset export availability from an eventual deployment signal.
- **Inputs:** 66-feature allowlist, Phase 3 decision table, saved causal inventory, causal contract, and appropriate versioned CICFlowMeter definitions/source where available. Preserve citations and unresolved disagreements.
- **Method:** map each feature to family, source statistic, units/direction, missing/sentinel behavior, earliest plausible availability, exact-export verification needed, shortcut risk, and confidence. Keep numeric directionality separate (forward/backward relative to the exporter’s flow key). Check candidate meanings against the exact historical exporter if evidence can be obtained without opening the locked holdout. Ports/protocol are early-observable in principle but may proxy scenario/capture; full-flow aggregates remain completed-record-only; Inbound remains unresolved. No feature is removed by this audit.
- **Outputs:** versioned 66-row semantics/availability table and uncertainty/verification log; references to source evidence.
- **Acceptance:** every retained feature maps exactly once to the 66-feature order; units and known unknowns are explicit; dataset meaning, completed-flow availability, shortcut possibility, and deployment status are separate fields; claims do not exceed evidence.
- **Estimated cost:** approximately 1–3 researcher-days; negligible CPU/storage and no source pass.
- **Gate:** Phase 6.2 completed under the owner authorization dated 2026-12-05. See `PHASE6_FEATURE_SEMANTICS_AUDIT.md` and the 66-row inventory. Unresolved deployment questions remain open; they do not authorize dropping a feature. Separate approval is required before Phase 6.3 source processing.

### Phase 6.3 — Fit-only statistical feature audit

- **Objective:** quantify fold-specific quality, distributions, dependence, and raw-label variation on approved fitting populations only.
- **Inputs:** exact 66-feature order; current approved-frozen manifests and containment implementation; Phase 5 artifacts/reports for reconciliation; seven November source files only if separately approved.
- **Method:** one planned chunked pass over the seven November files, routing each row independently through each frozen fold’s existing eligibility policy. Accumulate separate Fold 1/2/3 inner-fit statistics; never use validation/outer labels or values for fitting or selection. Exact counts include missing/nonfinite/nonnumeric, rate undefinedness, zero-duration, negative masks, and -1 initial-window sentinel prevalence. Compute finite extrema, moments and online near-constant diagnostics (with explicit numerical tolerance and exact distinct-count and variance evidence where feasible). Maintain deterministic fit-only samples/sketches for quantiles, robust tails, pairwise Spearman redundancy, and class/raw-label conditional distributions. Emit natural-sample and class-balanced descriptive summaries with sampling weights/denominators clearly stated; do not call balanced-sample summaries population prevalence. Preserve raw attack labels. For correlation, document pairwise-valid handling and report binary-class-conditional views so changing raw attack mixtures do not masquerade as intrinsic dependence. Cross-fold comparisons use independently derived fold values.
- **One-pass feasibility:** a purpose-built aggregate collector could route each chunk to three independent fold accumulators; counts/moments and samples can be accumulated together, then pairwise rank correlation and conditional summaries calculated from bounded fit-only samples without another CSV pass. The current source pipeline is single-PartitionPlan at a time, so this multi-fold collector would be new audit code and must first be parity-checked against the existing per-fold router on synthetic boundary/eligibility fixtures. If that implementation is not straightforward to verify, use three sequential one-fold passes rather than weakening routing safeguards. Do not persist sampled rows or identifiers in public reports; keep them in restricted scratch only if required, then remove them after aggregate outputs are reproduced.
- **Outputs:** fold-separated aggregate CSV/JSON, method/sample provenance, reconciliation against frozen fit support and Phase 5 counters, and approved research figures.
- **Acceptance:** source allowlist/date/labels/row counts match; source files remain unchanged; fold/partition containment and conservation reconcile; no validation/outer/December values enter any statistic; seeds, sampling rules, denominators, quantile/correlation methods and software versions are recorded; no row-level data enters Git; figures derive only from saved aggregates.
- **Estimated cost:** target one November pass with the multi-fold aggregate collector. Past one-fold Phase 5 jobs ranged from 7.4 to 20.1 minutes of fit-subprocess time for 20.36 million scanned rows; a support audit took about 3.1 minutes. Rank/sample work and multi-fold routing are additional and unmeasured. Budget provisionally 15–60 minutes compute for one comprehensive pass, plus queue wait and review. The fallback of three sequential single-fold passes could cost about 45–180 minutes at that same planning estimate. Cap each PBS request at the previously used one CPU/8 GiB/eight-hour ceiling unless an updated probe says otherwise. These are not guarantees.
- **Gate:** Phase 6.2 is complete. Do not implement or run this scan until the owner separately approves the exact measurement/sample plan in `PHASE6_STATISTICAL_AUDIT_SPECIFICATION.md`. Review output quality and provenance before Phase 6.4/6.5 execution.

### Phase 6.4 — Feature engineering candidate assessment

- **Objective:** assess a small set of interpretable behavioral candidates without altering the 66-feature baseline.
- **Inputs:** accepted Phase 6.2 semantics and Phase 6.3 fit-only distributions/missingness; existing per-fold preprocessing artifacts only as baselines, not as reusable fit parameters for new engineered features.
- **Method:** score candidates in Section 6 on definition, units, measurement availability, numerical edge cases, redundancy, fit-only parameter need, and runtime. Initially compute candidate diagnostics on deterministic fit-only samples/streaming aggregates only; do not transform or serialize complete source or validation datasets. Any learned scale or imputer is fit separately on each fold’s fit partition. Validation is reserved for later approved model selection, not candidate discovery.
- **Outputs:** candidate assessment table with retain-for-experiment / reject / unresolved recommendations, numerical provenance, and proposed configuration deltas separate from the active baseline.
- **Acceptance:** every candidate has a mathematical definition, denominator/missing rule, semantic rationale, redundancy check and availability classification; no candidate is added to the 66-feature baseline and no model-performance claim is made.
- **Estimated cost:** can be fused with the approved Phase 6.3 scan; additional CPU for sample arithmetic only. A candidate introduced after the scan may require one additional chunked November fit-only pass; estimate 15–60 minutes, unmeasured.
- **Gate:** owner approves the specific candidate assessment and any additional scan before execution; owner separately approves any candidate promoted into an experiment configuration.

### Phase 6.5 — Feature selection candidate assessment

- **Objective:** determine whether a compact, reproducible fit-only selection procedure is justified, and whether it is stable across primary folds.
- **Inputs:** audited fold-specific fit statistics/samples, the 66-feature baseline and exact frozen manifests.
- **Method:** minimal hybrid: (1) semantic and operational screening as documented review flags, not automatic deletions; (2) fit-only Spearman redundancy analysis with correlation clusters as investigation cues; (3) deterministic, class-balanced fit-only mutual-information ranking for binary ATTACK/BENIGN relevance, with raw attack label preserved for stratification/diagnostics; (4) independent Fold 2 and Fold 3 rankings and stability summaries after both are frozen. Report ranks, support, class-specific behavior and sensitivity to deterministic seeds/sample sizes. Do not fit a predictive model. Do not optimize on any held-out fold-validation labels. Fold 1 contributes descriptive stress evidence only; no selector is fitted to its 5,144-row/single-attack fit.
- **Outputs:** fold-specific relevance and redundancy tables; stability summary (e.g., rank correlation and top-k overlap at predeclared k values); failure/low-support notes; recommendation on whether selection should be used at all. No final subset in this planning document.
- **Acceptance:** rankings reproduce from saved seed/sample metadata; every fit uses only its own fold’s eligible inner-fit data; missingness policy and sample denominators are reported; selection does not exploit later-fold data to affect earlier-fold decisions; a feature is never removed solely from one univariate score or one correlation threshold.
- **Estimated cost:** no new pass if bounded fit-only samples are retained privately for the authorized analysis. MI on at most roughly 35,000 rows × 66 columns per primary fold and pairwise rank correlation on an explicitly capped sample are CPU-manageable; no GPU. Benchmark only after approval. Fit memory expectation is tens of MiB for a float64 sample plus the chunk and library overhead; keep the 8-GiB cap and fail cleanly if exceeded.
- **Gate:** owner approves the analysis method before selector code or computation. Any supervised selector requiring model training, model-derived importance, or temporal out-of-fold predictions is a distinct, separately approved experiment and must fit within the existing 14 core + 2 optional configuration budget; do not silently add a run.

### Phase 6.6 — Feature configuration freeze

- **Objective:** publish a versioned, reviewable feature schema and processing configuration for later approved model experiments.
- **Inputs:** accepted semantics, fit-only audit, engineering/selection assessment, completed Phase 5 baseline, and existing experiment budget.
- **Method:** compare the unchanged 66-feature baseline against only owner-approved candidate schema/configurations. Freeze order, source/derived feature definitions, missingness/sentinel handling, fold-specific parameter fit rules, artifact identity/version, selection recipe, and reporting. Keep any proposed configuration set within 14 core + 2 optional.
- **Outputs:** owner-reviewed versioned config/manifest references, feature lineage table, updated decision/status/experiment docs, and freeze report; only after approval may model experiments be planned.
- **Acceptance:** identical predeclared baseline schema across folds; any selection procedure is independently applied with each fold’s fit only; no validation information, December information, Protocol B or sequences are used; configuration budget is reconciled; artifact compatibility and synthetic tests pass.
- **Estimated cost:** 1–2 researcher-days of review/documentation plus synthetic-only checks; no source scan unless a newly approved feature requires measurement.
- **Gate:** explicit owner approval of the final feature configuration and evaluation plan before model training. December remains locked pending its own approval.

## 4. Feature semantics and availability investigation map

The 66-feature inventory is to be audited, not changed. The current causal inventory classifies Source Port, Destination Port and Protocol as observable from a flow key in principle; 62 fields as completed-flow statistics; and Inbound as requiring extra exporter/capture-direction verification. Under the current research contract, even early-observable values are passed to the model only after the completed record is exported. Actual historical exporter parity and record publication time remain unverified.

| Category in current allowlist | Interpretation to check | Availability/shortcut risks and open questions |
|---|---|---|
| Flow Duration; total forward/backward packet counts; total directional bytes | Units, inclusive packet convention, zero-flow behavior, and directional meaning | Final values require closure; flow timestamps/exporter completion semantics remain unresolved. Counts/bytes can encode generator/capture intensity. |
| Forward/backward and aggregate packet-length min/max/mean/std/variance; average packet size; average segment sizes | Definitions, population/sample standard deviation, packet selection, byte units, relationship/consistency across aggregate and directional fields | Completed-flow only. Related summaries may be algebraically or nearly redundant; packet generator signatures can be shortcuts. |
| Flow/Fwd/Bwd IAT mean/std/max/min/total | Time units, which packet pairs are included, treatment of first/last interval, direction, and zero/one-packet cases | Full flow history and closure are required. Total versus mean × count consistency needs semantic confirmation; heavy tails and derived redundancy are audit candidates. |
| Flow Bytes/s and Flow Packets/s; Fwd/Bwd Packets/s | Units/formula and exporter behavior for duration zero | The approved undefined-rate cleaning rule explicitly names Flow Bytes/s and Flow Packets/s only. Audit Fwd/Bwd Packets/s separately; do not silently extend the cleaning decision. Phase 3 tied the two Flow rate fields' infinities to zero duration on its training partition; exact fold-specific rate/sentinel counts and the behavior of directional packet rates need fit-only counts. Rate/volume/duration relations may be redundant. |
| Fwd PSH; SYN/RST/ACK/URG/CWE flag counts | Whether these are counts or binary indicators, direction, TCP-only semantics, and exporter treatment of non-TCP flows | Final values depend on packets through closure. Protocol/capture attack recipes may make them scenario shortcuts. No feature is excluded from the 66 by this plan. |
| Bwd Header Length | Byte/length definition and consistency; approved negative-to-missing handling | Completed-flow only. Negative values are already masked under the approved baseline; no relationship to min_seg_size_forward should be inferred. |
| Down/Up Ratio; forward/backward segment sizes; subflow packet/byte counts; act_data_pkt_fwd | Exact numerator/denominator, zero behavior, definition of active payload packets and subflow segmentation | Potential deterministic/near-deterministic redundancy with counts/bytes and directional means. Completed-flow only. |
| Init_Win_bytes_forward, Init_Win_bytes_backward | Historical -1 sentinel/version semantics and whether fields represent initial TCP windows in all protocols | -1 stays preserved in the baseline. It may be a missingness/capture signal and could enable shortcut learning. Keep value and sentinel occurrence separate in diagnostics; no remapping or indicator approval here. |
| Active/Idle mean/std/max/min | Exporter definition, active/idle state threshold, units, and omitted/zero semantics | Completed-flow only; potential heavy tails and overlap with duration/IAT. Means alone do not justify an “active occupancy” ratio; do not invent packet counts or time fractions from them. |
| Source Port, Destination Port, Protocol | Flow-key direction and representation, protocol coding, consistency with actual deployed extractor | In principle early-observable, but may encode attack recipe/capture collection. Evaluate context-only signal and fold distribution shift; do not call it leakage without evidence and do not one-hot or drop automatically. |
| Inbound | Direction definition, capture-interface/source/destination context, exporter implementation | Semantics remain uncertain; deployment availability requires exact capture/extractor verification. Keep separate from protocol-level dataset statistics. |

Absolute timestamp, Flow ID, IP addresses, Unnamed: 0, and labels remain metadata/targets rather than predictors. Raw labels must remain available for diagnostics. The min_seg_size_forward packet-direction relationship from the older report is invalid and must not be used to reason about any retained feature.

## 5. Phase 6.3 audit measurements and sufficiency

| Question | Existing evidence sufficient? | Future fit-only measurement proposed |
|---|---|---|
| Missing, nonfinite and nonnumeric values | Partially: Phase 3 binary-train exact counts; Phase 5 fold-level imputed/missing counters | Recompute exact counters after current containment separately by fold, class and raw label; distinguish overlapping field counters from unique rows. |
| Undefined rates / zero-duration flows | Phase 3 found all rate infinities on zero-duration rows in its training partition; 128 missing byte-rate rows lack byte-total cross-tab | Count duration-zero, each rate missing/nonfinite and their row intersections on each frozen inner-fit population; preserve zero-duration valid rows. |
| Initial-window -1 sentinel | Phase 3 exact counts exist for its broader training partition; no exact current fold support table | Exact -1, valid, other negative, missing counts per feature/fold/binary class/raw attack label. No automatic remap. |
| Distributions and skew | Phase 3 has exact first two moments/extrema and approximate stratified quantiles; Phase 5 has fit median/scaler and preview-prefix summaries | Deterministic fit-only quantile/tail sample or streaming sketch; report skewness with a defined estimator/sample; compare log-scale diagnostics without changing values. Clearly label approximation. |
| Extreme/influential observations | Phase 3 extrema, Phase 5 standardized preview extremes (nonrepresentative) | Fit-only tail quantiles and winsorization-free influence diagnostics; estimate contribution to means/variance and compare robust quantiles. Do not delete or clip. |
| Constant / near-constant | Phase 3 verified 12 excluded constants; Phase 5 no zero-variance/IQR among 66 | Exact distinct counts where feasible, zero/near-zero prevalence, fold-fit variance/IQR and predeclared numerical tolerance. “Near constant” is a diagnostic flag, not automatic removal. |
| Correlation and redundancy | No pairwise or rank-correlation aggregate saved | Fit-only Spearman rank correlation on capped deterministic samples; pairwise-valid counts; calculate separately for BENIGN and ATTACK when support permits. Correlation is an investigation prompt, not proof of duplicate meaning. |
| Class-conditional distributions | Phase 3 has binary conditional counts/moments and sampled quantiles; Phase 5 has fit binary and raw-label support only | Deterministic sample quantiles/ECDF summaries by BENIGN/ATTACK and raw label, with sample counts and estimator details. Keep natural support and balanced diagnostic summaries distinct. |
| Raw-label-specific behavior | Existing support and Phase 3 binary EDA; no fold-specific feature values by raw label | Fit-only per-label summaries while retaining exact raw names; report unsupported/low-support groups and never merge aliases for this binary plan. |
| Stability across folds | Per-fold medians/scales and support exist | Compare fold-specific fit-only distributions/rankings. F2/F3 separately; do not use comparison to revise a previously held-out fold selection. F1 only descriptive due low support. |

Fix statistical definitions before execution: population support and missing denominator; finite-value inclusion; quantile estimator; skew estimator; near-constant tolerance; sampling hash/seed; pairwise-correlation missing policy; minimum support for class/raw-label summaries. Do not infer sample sizes from older EDA quantiles. Retain exact counts when quantiles/correlations are sampled.

## 6. Engineering candidates for later assessment (not approved)

The candidates below are limited to interpretable relationships already represented in the export. Compare with baseline and assess redundancy; do not create a combinatorial feature set.

| Candidate | Mathematical definition | Required fields and interpretation | Availability / numerical rules / fit parameters | Redundancy and cost |
|---|---|---|---|---|
| Scale-normalized log transform for selected nonnegative heavy-tailed fields | g_j(x) = log1p(x / s_j), where s_j is the median of positive finite values of feature j estimated on that fold’s inner fit only | Candidate fields: duration, packet/byte volumes, packet-length and IAT summaries, rates, active/idle statistics after semantics confirm nonnegative units. Compresses multiplicative range while preserving order. | Completed-flow fields remain completed-flow-only. s_j > 0 is learned separately per fold; if unavailable, mark candidate undefined and fail closed. Existing NaN rate values remain NaN before existing fit-only imputation. Do not transform ports/protocol or -1 sentinels this way. | Likely overlaps with robust scaling and may be unnecessary for tree models. Linear cost for selected columns; parameters are small. |
| Directional packet/byte share | F_share = F / (F + B) for forward/backward packet counts or byte totals, only when both operands are finite and F+B > 0 | Measures directional balance in [0,1]; use count and byte variants only if exporter semantics support them. | Completed-flow-only. Missing operand or zero total yields NaN; retain row and use fit-only imputation later. No arbitrary epsilon. | Potentially redundant with Down/Up Ratio, counts and bytes. Constant-time arithmetic. |
| Normalized directional packet-size asymmetry | (mean_fwd - mean_bwd) / (abs(mean_fwd) + abs(mean_bwd)) when both means are finite and denominator is positive | Signed relative difference of directional average packet sizes; bounded when both lengths are nonnegative. | Completed-flow-only. Missing means or zero denominator yields NaN. Do not infer zero for no backward packets. | Related to directional packet-length and average-segment-size fields. One subtraction/division. |
| IAT coefficient of variation | std / mean for Flow, Fwd, and Bwd IAT when finite mean > 0 | Dimensionless variability relative to typical inter-arrival time; candidate burstiness descriptor. | Completed-flow-only. Mean zero, invalid or missing yields NaN; no epsilon. Calculate separately by direction. | Strongly related to existing mean/std/max/min; may amplify small-mean noise. One division per candidate. |
| Initial-window sentinel indicator (conditional candidate) | 1[x == -1] for each initial-window feature, keeping original value in a separate candidate configuration | Makes unavailable-sentinel behavior explicit if future exporter evidence justifies it. | Completed-flow record under current contract; first resolve historical -1 semantics and current exporter parity. No fit parameter. | High shortcut/capture-version risk and overlaps raw sentinel. Do not construct unless semantics and owner explicitly approve. |

### Transformation comparison

The first assessment should compare (a) existing standard scaling, (b) log-normalized transform followed by the existing scaler, and (c) robust scaling as an unselected candidate. The robust scaler already exists in config/code, but no Protocol A feature decision switches to it here. Assess using fit-only tail/skew diagnostics and later a preapproved model comparison. Do not choose a transform from validation distributions, preview-prefix extremes, or scores from an unapproved experiment. No arbitrary clipping, polynomial expansion, products of unrelated columns, or port-number arithmetic is proposed.

## 7. Minimal feature selection proposal

1. **Semantic/availability screen:** classify each feature as clear, uncertain, or deployment-unverified. This produces flags and open questions, not automatic deletions. The 16 exclusions remain fixed for this Protocol A baseline.
2. **Redundancy screen:** compute sample-based Spearman correlation from each fold’s own fit data. The owner-approved |rho| >= 0.95 value is an “inspect this pair/group” cue only; it must not automatically discard a feature. Review pairwise support, class-conditional correlation, semantics, and duplication evidence. Exact sample and computation settings remain pending Phase 6.3 approval.
3. **Nonlinear relevance screen:** estimate binary mutual information with a deterministic fit-only, class-balanced sample. The Phase 6.3 proposal specifies a pure-NumPy binned plug-in estimator because scikit-learn was absent in the previously inspected HPC environment; this estimator and its bins/correction remain pending explicit approval. MI is ranking evidence only, not a performance estimate. Keep raw attack-label identity for stratified sampling and report allocation; do not collapse taxonomy aliases.
4. **Optional supervised model importance:** not part of the minimal plan. Tree/linear model-based importance or temporal OOF selection requires model fitting or extra predictions and would consume/reconcile with the frozen experiment budget. It needs separate owner approval and may not use held-out validation labels.
5. **Selection decision:** recommend no removal unless evidence is consistent across the predeclared method, semantic audit, and independently fitted primary-fold analyses. Any proposed reduced configuration is separate from the unchanged 66-feature baseline and requires later approved evaluation.

### Imbalance, bias, and reproducibility

- Preserve natural prevalence in validation and test partitions. Never balance, downsample, or reweight validation to make plots or selectors look favorable.
- For MI only, use all eligible fit BENIGN rows where feasible and sample the same number of ATTACK rows, stratified across each fold’s raw attack labels with deterministic allocation. Record exact selected class/raw-label sample counts. This deliberately changes the sample prior; describe MI as balanced-sample relevance, not population relevance. Repeat with a second predeclared allocation or seed only if the approved budget allows it.
- Do not use Fold 1 to select features: it has 3,846 BENIGN fit rows and 1,298 Portmap attack rows after containment, with only one attack type. Report its feature diagnostics as low-data stress evidence and flag estimates as low support.
- Class-conditional summaries must show denominators and support. Avoid letting the largest attack type entirely determine ATTACK relevance; raw-label stratification helps, but can overrepresent rare types, so report allocation and never call it natural attack prevalence.
- Use a fixed documented seed, stable source path/row-key hash sampling, pinned versions, explicit missing handling, feature order, estimator parameters and provenance. Compare ranks, not raw score magnitude alone, when estimator sensitivity matters.
- MI and correlation scores can favor continuous/high-cardinality variables, vary with attack mix, or reflect capture shortcuts. No one statistic is a causal or operational validity test.

## 8. Leakage-safe cross-fold policy

1. The common baseline is the same ordered 66-feature schema in all folds. This predeclared schema does not depend on data from any fold.
2. Any learned transformation is fit separately on that fold’s eligible inner-fit rows only. For a fold-adaptive selection study, each selector uses only its own fold fit. For the recommended shared selected schema, the selector uses Fold 2 inner-fit only and is frozen before F2 validation outcomes are opened. Validation values and labels do not drive feature selection.
3. **Never select a shared subset from the union of F2/F3 fit data and then retrospectively score it on F2 validation.** Fold 3 fit includes later time intervals that overlap the F2 validation period. An F3-derived ranking/subset cannot flow backward into F2’s selection or interpretation.
4. Fold-specific feature selections can differ. The evaluation recipe must be fixed in advance and applied independently; report each fold’s selected list and score. Do not imply that one static feature list was tested when each fold used a different list.
5. Compare F2/F3 rankings and top-k overlap only after both per-fold analyses are frozen, and label this descriptive stability. It must not feed back into either fold’s completed selection or validation score.
6. Fold 1 remains separate, stress-only, and never contributes to the primary selector or score.
7. A final development refit may be considered only after model/feature-selection decisions are complete. A later refit using additional November development rows, including prior validation intervals, creates a new artifact for final development/deployment preparation; it does not retroactively change frozen fold evaluation. December remains untouched and unavailable as tuning feedback; any eventual final test use requires explicit unlock.

### Comparison and recommendation for one shared selected schema

| Policy | Benefit | Limitation/leakage risk | Recommended use |
|---|---|---|---|
| Independent F2/F3 feature selection | Each evaluation fold uses only its own fit data; assesses an adaptive selection recipe under two fit populations | Selected columns can differ, so the fold metric mean does not compare one identical reduced schema | Optional secondary analysis only if the recipe is fully fixed before validation and the report explicitly calls it fold-adaptive |
| Common predeclared schema | Directly comparable feature representation across both primary folds; simplest audit trail | A schema chosen using the union of F2/F3 fits would contain information from later times overlapping F2 validation | Preferred for the main comparison: keep the existing 66-feature schema, or, if reduced selection is later approved, run a predeclared selector using **Fold 2 inner-fit only**, freeze the resulting list before opening any F2 validation score/labels, and apply that identical list to F2 and F3. Fit every learned transform/imputer independently within each fold. |
| Cross-fold ranking stability | Describes whether relevance order changes with fit period/raw attack mix | If a stability summary is used to change the common subset, Fold 3 information flows backward into F2 | Compute and report only after both fold-local rankings are frozen; descriptive and no feedback into the frozen schema or earlier evaluation |
| Final development-data refit | Uses additional permitted development rows to fit a later final artifact | Refitting after model selection is not a new unbiased validation result and cannot justify retroactively changing fold scores | Consider only after feature/model choices are complete; write a new artifact and keep December sealed for a separately authorized final test |

This recommendation reconciles the blueprint’s shared-representation goal with the rolling-origin design. The unchanged 66-feature baseline remains the main shared representation unless the owner separately approves a reduced schema. If a reduced schema is approved, the selector procedure and Fold 2 fit-only selection must be frozen before any primary validation outcomes are used. Fold 3 rankings may be reported for stability but cannot revise that schema.

## 9. Sampling, processing, compute and storage proposal

- **Pass count:** target one new chunked pass over the allowlisted seven November files for Phase 6.3/6.4, combining per-fold counts, exact moments, zero-duration/sentinel counts, bounded deterministic samples, candidate formula diagnostics and fit-only correlation/relevance input. Route each chunk independently through each frozen manifest and completed-flow predicate. If a required statistic cannot be derived from saved samples, request a distinct pass and approval rather than silently expanding scope.
- **Partitions:** only eligible inner-fit rows contribute to fit-only estimates. Validation is not sampled for selection. Outer diagnostic values are not included. No December source access.
- **Sampling:** exact streaming counts/moments where feasible; deterministic fit-only hash/reservoir samples for quantiles, Spearman and MI. For MI, propose all fit BENIGN plus an equal count of ATTACK sample. Allocate the attack sample approximately equally among raw labels that have enough support, cap by each label's available fit support, then distribute any remaining slots proportionally to remaining support with a deterministic tie-break. Record realized per-label counts. Fold 2/3 expected MI sample sizes are bounded by twice their BENIGN fit counts (about 24,094 and 33,660 rows); these are support-derived ceilings, not measured selector outputs. Fold 1 is excluded from selector fitting. For natural-distribution diagnostics, retain a separate uniform sample or exact streaming aggregates; never present the balanced sample as natural prevalence.
- **Rare BENIGN:** do not discard fit BENIGN merely to cap sample size if counts remain in the current small range; explicitly retain all eligible fit BENIGN where feasible. If future data size changes, predeclare a deterministic cap and report inclusion probability. Keep validation BENIGN rows and natural prevalence untouched.
- **Memory/storage:** process one CSV chunk at a time; do not materialize a full transformed matrix. At 35k × 66 float64, one bounded selector sample is roughly 18.5 MB before labels/overhead. Process folds sequentially or budget bounded samples explicitly. Persist only aggregate outputs, sample definitions, checksums, and provenance. No row-level sample or preview goes into Git. Use a unique versioned output directory and preserve earlier results.
- **Compute:** CPU-only; GPU adds no value for these statistics. Use the tested pandas/numpy environment and add no dependency unless justified. HPC compatibility must be probed on target before claiming support. Previous fit jobs used one CPU, 8 GiB, 8-hour maximum and no GPU; retain this provisional ceiling and update only if a synthetic memory/runtime pilot requires it.
- **Artifacts:** existing Fold 1–3 Phase 5 artifacts remain immutable baseline preprocessing artifacts. They may be referenced as provenance and baseline medians/scaling, but cannot transform newly engineered features or substitute for new fit-only parameters. Every approved derived-feature transform/selector requires independently fitted fold-specific configuration and artifacts, versioned separately from Phase 5; no artifact is written in this planning task.

## 10. Research visualization plan

Create plots only in the phase that produced the values, from saved aggregate tables, with numerical backing data, captions and provenance under a unique run ID; register final renderings in reports/figures/FIGURE_INDEX.csv per VISUALIZATION_PLAN.md. Use Matplotlib Agg where available. A missing plot dependency must not block numerical reports. Do not produce a measured chart before Phase 6.3 values exist.

| Proposed figure | Required backing data and caveat |
|---|---|
| Feature-category/availability inventory | Reviewed 66-row semantic table, evidence citation, confidence and completed-flow/deployment status. Does not imply operational validation. |
| Missingness, nonfinite, zero-duration and sentinel prevalence | Exact fold × fit × feature × class/raw-label counters and denominators; separate overlapping counters from unique affected-row totals. |
| Skew/distribution and tail diagnostics | Fold-specific fit-only quantiles/skew summaries, estimator, sample seed/size and inclusion policy. Do not use validation prefixes. |
| Correlation/redundancy heatmaps | Fit-only Spearman matrices plus pairwise-valid counts; label fold and class/sample scope. Do not pool fits or treat correlation as automatic deletion. |
| Class-conditional and raw-label distributions | Fit-only exact support plus sample-based summaries and uncertainty/support flags; retain raw names and note Fold 1’s narrow attack coverage. |
| Relevance rankings | MI scores/ranks, sample construction, seeds, estimator version, raw-label allocation and sensitivity; identify as balanced-sample fit-only relevance. |
| Cross-fold ranking stability | F2/F3 rank comparison and top-k overlap, generated only after fold-local rankings are frozen; descriptive, no feedback to prior decisions. |
| Candidate configuration inventory/trade-off | Candidate formula, feature count, parameter provenance and eventual approved validation metrics only when actual authorized model results exist. Until then, plot inventory/complexity only; no fabricated performance trade-off. |

## 11. Recommended minimum experiment strategy

1. Keep the existing 66-feature binary configuration as the reference in all folds.
2. Complete the semantics/availability audit (completed under D050); separately approve the proposed Phase 6.3 fit-only statistical pass before execution.
3. Assess only the small interpretable candidate set above; favor no transform unless fit-only evidence gives a reason and later approved validation comparison can test it fairly.
4. Start with semantic flags + correlation investigation + fit-only MI rankings. Do not add model-based selection to Phase 6 unless separately approved and reconciled with the 14 core + 2 optional budget.
5. Keep Fold 1 descriptive/stress only; use fold-local F2/F3 methods, then report stability without feedback.
6. Freeze at most the baseline plus already-budgeted configurations; feature-engineering candidates must replace/reconfigure a budgeted experiment or receive explicit approval, not increase the count.

## 12. Decisions and approvals still required

The following decisions remain for owner review; items resolved by D050 are recorded below:

1. Approve the exact Phase 6.3 statistical measurement/sampling/MI/evidence-release specification before any collector implementation or source access.
2. Approve any specific engineered candidate assessment, especially any future initial-window sentinel indicator; no indicator is currently approved.
3. Decide which candidate configurations, if any, may occupy the existing 14 core + 2 optional budget; no budget expansion is assumed.
4. Approve any eventual subset/configuration freeze before training.

No approval is sought or presumed for December access, Protocol B, temporal sequences, full-dataset materialization, model training, or deployment validation; those remain separately gated.

## 13. Risks, limitations and blockers

- Historical Timestamp timezone/event meaning and feature export-availability time remain unconfirmed; completed-flow containment does not establish exporter/deployment parity.
- Ports, protocol, initial-window sentinel, Inbound, and capture-direction fields may carry scenario-specific signals. This is a risk to investigate, not proof of leakage.
- Attack-label composition shifts across frozen folds; raw-label stratification changes the effective MI sampling distribution and must be reported.
- BENIGN sample sizes are small relative to ATTACK; Fold 1 is particularly unsuitable for selection. Estimates can be unstable even when deterministic.
- Existing EDA quantiles and Phase 5 preview diagnostics do not supply fold-wide rank correlation, robust tails, feature importance, or full validation distributions.
- MI estimates and Spearman statistics depend on sampling, missingness, feature cardinality and class composition; neither establishes causality or generalization.
- Correlated features can both be scientifically meaningful; automatic pruning risks losing behavior coverage.
- Any cross-fold aggregation can leak later-fold information backward if used to revise F2 selection. Stability analysis must remain descriptive after local fits are frozen.
- Phase 5 artifacts are baseline-only. New transforms or selection decisions need independently fitted and fingerprinted parameters; reuse would violate fit-only separation.
- HPC run times vary substantially; stated resource/runtime estimates are planning bounds, not guarantees.

**Current gate:** Phase 6.1 is approved and Phase 6.2 is complete. Phase 6.3 implementation, source reads and feature calculations remain unauthorized pending explicit approval of its exact specification.

## 14. Owner approval and Phase 6.2 completion addendum — 2026-12-05

The owner approved the Phase 6.1 methodology with the refinements in the Phase 6.2 authorization. This supersedes the earlier pending-approval text above. Scope is Protocol A binary only. The ordered 66-feature config and its 16 exclusions, frozen manifests, completed-flow containment, independent fit-only fold preprocessing, Fold 1 stress role, Fold 2/3 primary roles, natural validation prevalence, binary macro-F1, locked December holdout, inactive Protocol B, separate Phase 9 gates, BAH-CNN-BiLSTM direction, and 14 core + 2 optional configuration budget remain in force.

Approved in principle for later, separately gated analysis: semantic/operational screening, Spearman investigation with `abs(rho) >= 0.95` only as an investigation cue, fit-only balanced MI, and descriptive cross-fold ranking stability only after the Fold 2 shared schema is frozen. No model-based importance, RFE, PCA, genetic algorithm, SHAP selection, new feature, or final subset is approved. Prior Phase 5 source-order validation preview diagnostics were exposed and must be disclosed; no claim of complete validation blindness or further validation-guided tuning is allowed.

Phase 6.2 is completed with `PHASE6_FEATURE_SEMANTICS_AUDIT.md` and `feature_semantics_availability_inventory_v1.csv`. Structural acceptance is 66 unique rows in exact config order, with all 24 fields populated. The audit distinguishes project rules, public current-source interpretation, historical exporter uncertainty, dataset export availability, and deployment availability. No source CSV was read and no statistical calculation was performed.

The exact proposed Phase 6.3 contract is in `PHASE6_STATISTICAL_AUDIT_SPECIFICATION.md`. It includes proposed samples, seeds, counters, estimators, bins, technical parity checks, and a Fold 2 evidence-release gate before Fold 3 output release. Phase 6.3 remains unauthorized: do not implement its collector, read source data, calculate statistics, select/transform features, train, access December, or submit a job until the owner separately approves the exact contract and any required revisions.
