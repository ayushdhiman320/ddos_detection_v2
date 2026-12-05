# Phase 5 — Protocol A binary preprocessing final report

**Review date:** 2026-12-05  
**Status:** **CLOSED for the approved Protocol A binary split, completed-flow row eligibility and independent fit-only preprocessing artifacts.** This closure is limited to the explicit scope in this report.  
**No models trained; no performance measured.**

## 1. Purpose and approved scope

Phase 5 established and froze the owner-approved three-fold rolling-origin split for Protocol A binary tabular work, implemented completed-flow eligibility and fit-only preprocessing, independently fitted one artifact per fold, and verified a bounded validation transformation preview for each. Fold 1 is a separately reported low-data/unseen-attack stress experiment. Folds 2 and 3 are the primary model-selection folds; their binary macro-F1 values will be reported separately and aggregated as their unweighted arithmetic mean. Fixed ATTACK score threshold is 0.5 where applicable; any calibration or alternate threshold must use fit-only temporal/grouped out-of-fold data. Do not tune on held-out fold-validation labels.

The freeze is binary tabular only. It does not extend to hierarchical/multiclass work or Protocol B. The November outer diagnostic is preserved and separate from inner model selection. December 1 remains locked. The Phase 9 temporal sequence and deployment feature-availability gates remain false and inactive.

## 2. Implementation and fixed methodology

The shared, configuration-driven preprocessing pipeline preserves raw labels and metadata separately, assigns records through the frozen half-open UTC intervals, checks both audited completed-flow containment scenarios, accounts for exclusions, retains the ordered allowlist, and fits a fold-specific median imputer and configured scaler on eligible inner-fit rows only. The same fold artifact transforms that fold's validation data; validation never contributes fitting statistics. Artifacts record config, schema, manifest, interval and containment fingerprints, quality flags and fitting support.

The 66-feature Protocol A binary baseline and the 16 approved exclusions remain unchanged. Approved rules include: nonfinite/nonnumeric values become missing; undefined flow rates become NaN while retaining rows and valid zero durations; training-only median imputation; negative Bwd Header Length becomes NaN; preserve initial-window `-1`; exclude metadata/targets; provisional ports/protocol retained; no arbitrary clipping or undefined-rate row deletion. Fold-specific constant features do not remove features from the common schema. No complete transformed dataset or full validation matrix was materialized.

Completed-flow eligibility applies timestamp-to-half-open-interval routing followed by both approved start-time/completion-time containment scenarios. Unique containment exclusions are counted once with a primary reason. Five-minute gaps have measured duration support, but are not claims of statistical independence or Flow ID disjointness.

## 3. Frozen folds, exact support and temporal coverage

All three standalone manifests remain `approved_frozen` and are accepted by the current `PartitionPlan` validator. Their approved intervals are:

| Fold / role | Fit UTC interval | Five-minute embargo | Validation UTC interval |
|---|---|---|---|
| Fold 1 stress | `[2018-11-03 09:15, 09:55)` | `[09:55, 10:00)` | `[10:00, 10:30)` |
| Fold 2 primary | `[2018-11-03 09:15, 10:35)` | `[10:35, 10:40)` | `[10:40, 11:00)` |
| Fold 3 primary | `[2018-11-03 09:15, 11:00)` | `[11:00, 11:05)` | `[11:05, 11:40)` |

Intervals, manifest IDs, hashes and support are stored in the three manifests under `configs/splits/approved_frozen/`. The row counts below are actual independent support-reference results after completed-flow containment; they are not manifest pre-containment totals.

| Fold | Fit assigned | Excluded | Eligible | BENIGN | ATTACK | Validation assigned | Excluded | Eligible | BENIGN | ATTACK |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 stress | 5,167 | 23 | 5,144 | 3,846 | 1,298 | 5,764,656 | 10 | 5,764,646 | 6,717 | 5,757,929 |
| 2 primary | 6,473,835 | 25 | 6,473,810 | 12,047 | 6,461,763 | 5,092,330 | 663 | 5,091,667 | 3,275 | 5,088,392 |
| 3 primary | 14,556,097 | 633 | 14,555,464 | 16,830 | 14,538,634 | 4,890,238 | 93 | 4,890,145 | 4,922 | 4,885,223 |

For every fold and partition, assigned = eligible + excluded; eligible binary classes and raw attack labels reconcile exactly. Every per-fold independent support reference matched. Raw validation attack support shows the planned shifts: Fold 1 validation contains LDAP 1,914,811, NetBIOS 3,657,497 and Portmap 185,621 while its fit has Portmap only; Fold 2 validation contains MSSQL 2,096,790 and UDP 2,991,602, with UDP validation-only; Fold 3 validation contains Syn 4,882,800, UDP 550 and UDPLag 1,873 while Syn/UDPLag are absent from fit. Preserve labels as recorded; this is binary support and coverage evidence, not finalized alias taxonomy or model generalization evidence.

The validation intervals are disjoint in time. Their aggregate counts across rolling folds overlap in the training populations and must not be summed as unique dataset rows. No cross-fold event independence is implied.

## 4. Three-fold preprocessing acceptance

| Check | Fold 1 | Fold 2 | Fold 3 |
|---|---|---|---|
| Manifest/config/schema/interval/containment identity | PASS | PASS | PASS |
| Archive/component checksums and artifact loader/integrity | PASS | PASS | PASS |
| Independent completed-flow support-reference parity | PASS | PASS | PASS |
| Ordered common feature schema | 66; PASS | 66; PASS | 66; PASS |
| Fit-only imputation and scaling; finite parameters, positive scales | PASS | PASS | PASS |
| Bounded validation preview 5,000 × 66, order/finiteness | PASS | PASS | PASS |
| Artifact/eligibility report unchanged during preview | PASS | PASS | PASS |
| Scientific disposition | Accepted artifact and preview only | Accepted artifact and preview only | Accepted artifact and preview only |

Fold 1's independently downloaded archive SHA256 is `58a1ae6a2a6f2f8cfb31d4099f899299b414480b5f545b39042e8d24f36eb811`; all six artifact/report/preview component checksum entries pass. The actual `load_artifact` function verified the fitted-state fingerprint and stored quality flags. Fold 2 and Fold 3 archive checksums, component checks, artifact loading and support reconciliation were documented in their reviewed acceptance reports. None of these checks is a model fit or test score.

## 5. Cleaning, medians and scaling

The common feature order stays fixed at 66 across folds. No all-missing feature or zero-variance feature was observed in any of the three artifacts; all folds report zero zero-IQR features as well. Fold 1 uses exact sorted-value medians for all 66 features because its 5,144 eligible rows are below the 25,000 exact-value threshold. Its two flow-rate features each have 5,111 valid values and 33 fit-only imputations; the other 64 features each have 5,144 valid values. No fallback median was needed. Fold 2 and Fold 3 use the approved seeded approximate row-reservoir median method for all 66 features, independently fit; their estimates must not be presented as exact population medians.

All three standard-scaler artifacts have finite centers, population variances and positive scales. Fold 1 scale range is 0.0573925 (`SYN Flag Count`) to 189,694,791.46 (`Flow Bytes/s`); Fold 2 range is approximately 0.00400805 to 1,098,233,703.28; Fold 3 range is approximately 0.00300000 to 861,488,661.67. These fold-specific differences are expected from separate fit-only estimation. No fold-specific constant was used to change the shared schema.

Fold 1 cleaning counters: missing after cleaning, 33 each for Flow Bytes/s and Flow Packets/s; nonfinite counters, 32 and 33 respectively; no nonnumeric values and no negative Bwd Header Length values. The nonfinite and missing counters overlap. Fold 2 and Fold 3 count 454,451 and 936,740 missing feature cells respectively, across their eligible fit populations; these are not unique affected flows.

### Normalized cleaning-rate correction

An earlier Fold 3 report sentence used per-thousand magnitudes while labeling them per million. Corrected calculation, with no change to preprocessing or artifacts:

- Fold 2: `454,451 / 6,473,810 × 1,000,000 = 70,198.38395` missing feature cells per million eligible fit rows.
- Fold 3: `936,740 / 14,555,464 × 1,000,000 = 64,356.58801` missing feature cells per million eligible fit rows.

The previous values 70.2 and 64.4 were approximately per thousand. The comparison script and numerical backing table already applied the correct per-million formula; the prose error is corrected in `FOLD3_PREPROCESSING_RESULTS_20261205.md`. Cleaning counter categories may overlap; no summed rate is a unique-flow prevalence.

## 6. Bounded preview findings

Each fold's deterministic traversal-prefix preview has 5,000 eligible validation rows × the frozen 66-feature order, finite transformed values, valid paired metadata and unchanged artifact/eligibility hashes. These are not random samples and must not be generalized to the complete validation partition.

| Fold | Preview raw-label composition | Values `|z|>3` | `|z|>5` | `|z|>10` | Largest `|z|` |
|---|---|---:|---:|---:|---:|
| 1 | NetBIOS 4,992; BENIGN 8 | 7,171 | 18 | 2 | 16.7282 |
| 2 | MSSQL 4,997; BENIGN 3 | 769 | 22 | 19 | 96.6602 |
| 3 | Syn 5,000 | 43,109 | 42,919 | 40,130 | 381.1817 |

Each threshold count covers 330,000 transformed feature values per preview. The Fold 3 preview being all Syn is a deterministic prefix-composition fact, not representative full-validation support. Large standardized values remain diagnostics: no clipping, feature deletion or validation-driven refit was applied. Fold 1's largest magnitude occurs for Bwd IAT Mean; feature-level extremes and distributions are in its aggregate figure tables.

## 7. Runtime and computational observations

| Metric | Fold 1 | Fold 2 | Fold 3 |
|---|---:|---:|---:|
| PBS elapsed | 449 s | 915 s | 1,459 s |
| Fit subprocess | 442.850 s | 795.437 s | 1,203.257 s |
| Preview subprocess | 0.862 s | 112.966 s | 249.351 s |
| Logged fit source rows / chunks | 20,364,525 / 1,022 | 20,364,525 / 1,022 | 20,364,525 / 1,022 |
| Fit-process peak RSS | 376,408 KiB | 431,960 KiB | 427,656 KiB |
| PBS-reported memory | 382,380 KiB | Not present in retained sanitized summary | 433,116 KiB |
| Download archive size | 294,314 B | 698,094 B | 779,401 B |

Combined PBS elapsed time is **2,823 seconds (47 minutes 3 seconds)**. This excludes queue waiting, previous audits, development, transfer and review. The three observed scan rates differ; three executions do not establish linear scalability or constant memory complexity. Fit-process RSS and PBS memory have different measurement scopes and are not interchangeable.

Fold 1 used Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4, one CPU, 8 GiB requested RAM and no GPU. The scheduler reports PBS/application exit 0, CPU 89%, CPU time 00:07:12, walltime 449 seconds, memory 382,380 KiB and virtual memory 689,304 KiB. Its compute log elapsed is 448 seconds. The compute start/finish times (16:39:46–16:47:14 +05:30) differ from scheduler `stime`/obituary (16:51:04–16:58:34); `Stageout_status = 1` is also recorded despite successful download and checksum verification. Cause is unknown and not inferred. Current HPC synthetic suite (84 tests), compatibility, compile, PBS syntax and storage-preflight results are operator-reported; the downloaded run records independently confirm the execution versions, statuses, resources and outputs. Fold 1's per-run measured memory is distinct from the historically reported quota headroom, which is not a current quota guarantee.

## 8. Figures and numerical provenance

Fold 1's nine figures (PNG at 300 DPI, PDF and SVG) are in `reports/figures/phase5_preprocessing/20261205_fold1_results_001/`; backing tables, captions and provenance are in `reports/figures/data/20261205_fold1_results_001/`. The final consolidated seven-figure set is under `reports/figures/phase5_preprocessing/20261205_three_fold_comparison_007/` and its CSV/JSON provenance under `reports/figures/data/20261205_three_fold_comparison_007/`. The full 66-feature per-fold parameter table is `reports/figures/data/20261205_three_fold_comparison_007/fold_feature_parameters.csv`; each figure has numerical backing data and provenance. `reports/figures/FIGURE_INDEX.csv` includes the new entries. Fold 1 full feature tables are in `reports/dataset/phase5/fold1_results_20261205_001/`; individual Fold 2/Fold 3 results and figures remain linked in their acceptance reports.

## 9. Limitations retained

- Source timestamps lack confirmed timezone and event-time/export semantics. The parser convention and frozen boundaries are preserved, but that does not prove the historical capture timestamp meaning.
- The measured five-minute gap supports the completed-flow duration criterion; it does not prove statistical independence. Flow ID recurrence is a screening signal, not proof of duplicate events or leakage.
- Source-file stability checks are metadata comparisons, not full content hashes.
- Fold 1 is a very-low-data and unseen-attack stress fold; its results must remain separate from the Fold 2/Fold 3 primary aggregate.
- Fold 2/Fold 3 medians are approximate reservoir estimates; exact zero-duration rate counts and initial-window sentinel prevalence were not separately emitted.
- Bounded previews are deterministic source-order prefixes. Fold 3's is all Syn. Preview extreme counts are not full-validation estimates.
- Feature availability and timing for `Inbound`, ports, protocol and completed-flow aggregates remain operational research questions. No real-time availability is established.
- Taxonomy aliases, UDP versus DrDoS_UDP, WebDDoS unknown-class treatment and full hierarchy remain unresolved proposals; no labels were collapsed for this binary preprocessing review.
- PBS clock mismatch and Fold 1 `Stageout_status = 1` remain operational observations without a known cause.

## 10. Phase 5 closure checklist

| Closure requirement | Result |
|---|---|
| Three frozen manifests valid under current `PartitionPlan` | PASS |
| Three independent artifacts pass integrity/loader/quality checks | PASS |
| Three support references reconcile row/class/raw-label counts | PASS |
| Frozen cleaning and containment rules unchanged | PASS |
| Three bounded previews pass shape/order/finiteness/alignment/immutability checks | PASS |
| Fold 1 exact median and zero-variance policy verified | PASS: 66 exact medians; no zero-variance or all-missing features |
| Research reports, numeric backing data and figures complete | PASS |
| Fold 3 normalized-rate units corrected | PASS |
| Scientific/operational limitations retained | PASS |
| Raw dataset, raw archives, fitted artifacts, scheduler/log files and row-level previews excluded from Git | PASS (verified before commit) |
| Unresolved acceptance blocker | None |

### Final disposition

**Phase 5 is closed for Protocol A binary split, completed-flow row eligibility, and fold-specific preprocessing artifact/preview readiness.** No unresolved acceptance blocker remains. The timestamp, event semantics, source identity and scheduler observations listed above remain nonblocking limitations. Future model-selection and evaluation gates still apply. Closure does not mean a complete transformed dataset was materialized, full validation populations were transformed, features selected, models trained, metrics measured, Protocol B approved, December unlocked, sequence construction authorized, deployment features verified or real-time readiness demonstrated.

## 11. Phase 6 handover — feature engineering and feature selection

Begin Phase 6 planning/review on the **unchanged 66-feature baseline**. Before any transform or selection, define a fold-aware evaluation interface and how artifacts/feature choices are fit within each inner-fit partition; preserve independent fold imputation/scaling. Investigate:

1. Severe BENIGN/ATTACK imbalance and each fold's raw-attack support/validation shifts; keep Fold 1 a separate stress result and preserve natural validation prevalence.
2. Flow Bytes/s and Flow Packets/s undefined-rate behavior, approved median imputation, and missingness semantics without changing the approved baseline absent a new decision.
3. Approximate primary-fold medians versus exact Fold 1 medians; estimate whether the reservoir approximation matters, using only permitted fit data and a documented budget.
4. Fold-specific feature skew, fitted scale ranges and preview extremes, including the all-Syn Fold 3 prefix; do not infer full-validation tails from prefixes.
5. Initial-window `-1` sentinel meaning and count, zero-duration behavior, and whether features are available at the declared prediction time.
6. `Inbound`, ports, protocol and other deployment feature availability, timestamp semantics, and whether flow-completion aggregate inputs match the intended deployment prediction event.
7. Candidate engineered/selected features with training-only fitting and independent fold artifacts; validate stability without using held-out validation labels for feature selection.
8. Computational budget and materialization/sampling policy within the already approved 14 core plus 2 optional experimental configuration budget. Do not silently expand it.

Do not implement transformations, select or drop features, retrain preprocessing, train models, create temporal sequences, activate Protocol B or access December under this handover. Phase 9 sequence causality and deployment feature availability stay independently gated. The approved research direction remains BAH-CNN-BiLSTM; Phase 6 must prepare a reviewed, reproducible feature plan before authorized implementation.

## 12. Reproducibility references

- Fold 1 result: `reports/dataset/phase5/FOLD1_PREPROCESSING_RESULTS_20261205.md`
- Fold 2 result: `reports/dataset/phase5/FOLD2_PREPROCESSING_RESULTS_20261205.md`
- Fold 3 result: `reports/dataset/phase5/FOLD3_PREPROCESSING_RESULTS_20261205.md`
- Aggregate comparison: `reports/figures/data/20261205_three_fold_comparison_007/`
- Fold 1 safe aggregate: `reports/dataset/phase5/fold1_results_20261205_001/`
- Split freeze: D045 and the three standalone approved-frozen manifests
- Fold acceptances/closure: D046, D048 and D049 in `Decision.md`

Private row-level preview files, scheduler records, downloaded archives, fitted artifacts and execution logs remain local and are not committed.
