# Protocol A binary Fold 3 preprocessing results

**Review date:** 2026-12-05

**Disposition:** **PASS for the Fold 3 preprocessing artifact and bounded validation preview only.** Phase 5 remains open. This is not an evaluation of model performance or deployment readiness.

## Executive summary

Fold 3's real-data preprocessing run completed with PBS exit status 0 and internal exit status 0. The downloaded archive SHA256 matched the supplied digest, all six component checksums passed, the local artifact loader verified its fitted-state checksum and quality flags, the frozen Fold 3 manifest/configuration/support-reference fingerprints matched, and independent completed-flow support matched exactly. The fit processed 14,555,464 eligible training rows across the ordered 66-feature Protocol A binary allowlist. Median imputation and standard scaling were fitted on eligible Fold 3 inner-fit rows only. A bounded 5,000 × 66 validation preview was finite, used the unchanged artifact, and had unique aligned metadata source-row keys.

The support audit shows **Syn and UDPLag are absent from Fold 3 fit and present in its validation partition**. This creates an attack-label shift worth retaining in future binary generalization evaluation; it does not demonstrate achieved model generalization because no model has been trained or scored.

The preview is a deterministic traversal prefix, not a random sample. All 5,000 preview rows are Syn, and 43,109 of its 330,000 transformed values exceed |z| > 3. These values are review flags, not grounds to clip or remove features. The Fold 3 archive is accepted despite the recorded `Stageout_status = 1` because PBS and internal exit statuses are 0 and all expected outputs were downloaded and verified. The scheduler status and timestamp discrepancy remain unexplained and are reported without a causal claim.

## Scope and provenance

This review reads only the downloaded Fold 3 artifact, reports, bounded preview, archive, scheduler record and execution log, plus the already accepted Fold 2 result aggregates. It did not read or rescan any source CSV locally, read December source data, run an additional fit, submit a job, select features or train a model. The run used Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4; the fit wrapper records one source pass over the seven-file November allowlist, in 20,000-row chunks.

## Input integrity and frozen split checks

| Check | Evidence | Result |
|---|---|---|
| Downloaded archive | `phase5_fold3_results_50473.mgmt01.tar.gz`, 779,401 bytes; SHA256 `12c02619ca0ef6525ba16ba9142b955f8b3e58be54ddd998d3ffe8f6d5b45a46` | PASS |
| Component SHA256 lists | 2 artifact files, 1 fit report, 3 preview files | 6/6 PASS |
| Frozen Fold 3 manifest | ID `protocol_a_binary_coverage_priority_3fold_fold_3_frozen_v1_20261204`; manifest SHA256 matches local frozen file | PASS |
| Interval fingerprint | `343179fc13b7cd9180c03c23e37f6d0f902a52402db10e32c3533ba9404b7a17` | PASS |
| Config / resolved config | Config SHA256 `1ca8934c5f01d3994cda0edecb75161ab89d841b16833e54218f286f4f896cc9`; resolved config fingerprint matches artifact | PASS |
| Completed-flow policy | `protocol-a-completed-flow-v1`, SHA256 `546a29ceaba60fdaa82fc6474ea408745ffc1db7e41310dbde12410ff837a563` | PASS |
| Support reference | `completed_flow_support_50289_fold3_v1`; local reference fingerprint matches report | PASS |
| Artifact feature schema | Exact 66-feature order matches config and preview | PASS |
| Artifact loader / quality flags | `load_artifact` passed; fitted-state checksum, unique order, finite medians/scaler values, positive scales and positive fit rows verified | PASS |

The fit report recorded unchanged source path/size/time metadata before and after execution. This is a stability check, not a content hash of source CSVs. The artifact is independently fitted for Fold 3; it does not reuse Fold 2 parameters. The fitted artifact and raw preview remain local and are excluded from Git.

## Frozen support and containment reconciliation

Every assigned population equals eligible plus excluded. Eligible BENIGN and ATTACK counts sum to eligible rows, and BENIGN plus the preserved raw attack-label counts also sum to eligible rows. The independent support reference matched the run report.

| Partition | Assigned | Excluded | Eligible | BENIGN | ATTACK |
|---|---:|---:|---:|---:|---:|
| Inner fit | 14,556,097 | 633 | 14,555,464 | 16,830 | 14,538,634 |
| Inner validation | 4,890,238 | 93 | 4,890,145 | 4,922 | 4,885,223 |

Eligible raw attack-label support:

| Raw label | Inner fit | Inner validation |
|---|---:|---:|
| LDAP | 1,915,122 | 0 |
| MSSQL | 5,787,453 | 0 |
| NetBIOS | 3,657,497 | 0 |
| Portmap | 186,960 | 0 |
| Syn | 0 | 4,882,800 |
| UDP | 2,991,602 | 550 |
| UDPLag | 0 | 1,873 |

The 633 fit exclusions are 622 UDP attacks and 11 BENIGN rows, all assigned the unique primary reason `flow_start_scenario_completion_at_or_after_exclusive_end`. The 93 validation exclusions are 6 Syn, 1 UDP and 86 BENIGN; unique primary boundary reasons are 58 exclusive-end violations and 35 inclusive-start crossings. These unique reason counts sum to 93 and are not scenario-failure totals. The frozen half-open intervals, containment rules and manifests were not altered.

## Approved feature cleaning and median imputation

All 66 ordered candidate features were retained. The 16 approved exclusions remain: 12 verified constants; `SimillarHTTP` and its derived missingness indicators; `Fwd Header Length`, `Fwd Header Length.1`, and `min_seg_size_forward`. No feature selection or outlier clipping occurred.

| Cleaning counter (feature-value counts) | Count |
|---|---:|
| Missing: Flow Bytes/s | 468,347 |
| Missing: Flow Packets/s | 468,347 |
| Missing: Bwd Header Length | 46 |
| Nonfinite mapped to missing: Flow Bytes/s | 468,316 |
| Nonfinite mapped to missing: Flow Packets/s | 468,347 |
| Negative values masked: Bwd Header Length | 46 |
| Nonnumeric feature values | 0 |

The missing counters sum to 936,740 feature cells imputed in the fit artifact. Nonfinite values are included in the resulting missing counts; negative backward-header values are also represented in the missing count. These counters overlap and are not unique rows. The two undefined rate features were mapped to missing while preserving their rows. The approved cleaner preserves valid zero flow durations and initial-window `-1` sentinels; their per-feature occurrence counts were not recorded in this run.

All 66 medians use `approximate_uniform_row_reservoir_median` with seed 20261202 and a 25,000-row reservoir capacity. Each median is approximate (`exact=false`); observed per-feature samples range from 24,129 to 25,000 valid values. The fitted values and per-feature support are saved in `fold3_results_20261205_001/fit_parameters.csv`. The median for Flow Bytes/s is 750,000,000; Flow Packets/s is 2,000,000. No confidence interval or median estimation error was measured.

## Standard-scaling diagnostics

Standard population-scaling moments were computed on all 14,555,464 eligible inner-fit rows after the approved median imputation. All 66 centers, population variances and scales are finite; all scales are positive; there are no zero-variance or zero-IQR features. The moment calculation is recorded as exact conditional on the approximate fitted medians. Scale range is 0.002999996 (`SYN Flag Count`) to 861,488,661.67 (`Flow Bytes/s`); Flow Packets/s scale is 827,656.74 and Flow Duration scale is 1,182,125.63. The full per-feature centers, variances and scales are in the safe `fit_parameters.csv` and `scaling_diagnostics.csv` tables.

Fold 2 and Fold 3 medians/scales differ because they were independently fit on their own frozen inner-fit partitions. For example, the approximate Flow Bytes/s median is 458,000,000 in Fold 2 and 750,000,000 in Fold 3; the fitted scales are about 1.098 billion and 861.5 million respectively. This is expected fold-specific fitting, not evidence of a processing defect. It does not change the approved feature set or scaler.

## Bounded validation preview

The saved preview is exactly 5,000 rows × 66 ordered features. The report verifies all values finite, feature order matching, preview partition `inner_validation`, an unchanged artifact hash and unchanged eligibility-report hash before/after transformation. The metadata table has 5,000 records and 5,000 unique `(source path, source row number)` keys; it is paired with feature rows in the preview writer's traversal order. Raw preview records and identifiers are not copied to the public aggregate reports or figures.

The 5,000-row prefix contains 5,000 Syn attacks and no BENIGN rows or other labels. It is a sequential eligible-row traversal prefix, not a random/representative sample. Across its 330,000 standardized values, 43,109 exceed |z| > 3; 42,919 exceed |z| > 5; and 40,130 exceed |z| > 10. The maximum absolute standardized value is 381.18 (`Active Std`), followed by 375.27 (`Bwd IAT Mean`), 339.08 (`Idle Std`), 333.33 (`SYN Flag Count`) and 273.03 (`Bwd IAT Std`). These tail counts and maxima are preview-only descriptions, not complete-validation estimates and not predictive results. No clipping or feature removal follows from them.

## Runtime and resource use

| Measure | Fold 3 observation |
|---|---:|
| PBS elapsed time | 1,459 s (24 min 19 s) |
| Fit subprocess runtime | 1,203.257 s |
| Validation preview runtime | 249.351 s |
| Residual PBS time | 6.392 s, derived and not separately timed |
| Fit source scans | 1 |
| Source rows scanned in fit | 20,364,525 |
| Fit chunks | 1,022 at 20,000 rows/chunk |
| Fit scan throughput | 16,925 source rows/s (scanned rows divided by fit runtime) |
| Fit subprocess peak RSS | 427,656 KiB (about 418 MiB) |
| PBS-reported memory | 433,116 KiB |
| PBS-reported virtual memory | 749,176 KiB |
| PBS-reported CPU utilization / CPU time | 93% / 00:23:41 |
| Requested resources | 1 CPU, 8 GiB RAM, 8 h walltime, 0 GPUs |
| Read-only storage preflight | PASS; observed 23.506 GiB user quota headroom at job start (a run-time observation, not a current guarantee) |
| Extracted artifact files | 75,479 bytes |
| Fit report and preview component files | 7,904,088 bytes total |
| Downloaded compressed archive | 779,401 bytes |

Fit-process RSS and PBS-reported job memory are separate scheduler/process measurements, not interchangeable measures. The compute log reports 15:31:49–15:56:08, while PBS records start at 15:43:07 and completion/obituary at 16:08:10. Both elapsed measurements are 1,459 seconds, but timestamps are offset; no cause is inferred. PBS records `Stageout_status = 1`, while PBS `Exit_status = 0`, the application's explicit exit is 0, all expected project outputs exist, and all checksums pass. The stageout observation is unresolved; the verified result bundle is usable for this artifact acceptance.

## Fold 2 versus Fold 3

| Measure | Fold 2 | Fold 3 |
|---|---:|---:|
| Eligible fit rows | 6,473,810 | 14,555,464 |
| Eligible validation rows | 5,091,667 | 4,890,145 |
| Features / full fit scans | 66 / 1 | 66 / 1 |
| PBS elapsed | 915 s | 1,459 s |
| Fit runtime | 795.437 s | 1,203.257 s |
| Preview runtime | 112.966 s | 249.351 s |
| Fit scan throughput | 25,602 rows/s | 16,925 rows/s |
| Fit-process peak RSS | 431,960 KiB | 427,656 KiB |
| PBS-reported memory | not recorded in accepted Fold 2 report | 433,116 KiB |
| Extracted artifact files | 75,417 bytes | 75,479 bytes |
| Extracted report and preview | 8,186,693 bytes | 7,904,088 bytes |
| Download archive | 698,094 bytes | 779,401 bytes |

Fold 3 fit population is 2.25 times Fold 2, while its total elapsed time is 1.59 times longer. Throughput differs across these two runs; two observations do not support a linear-scalability or constant-memory claim. Fold 2 and Fold 3 fit-process RSS are close, but memory use should not be generalized beyond these runs. Fold 2 did not record PBS memory, so that category is not directly comparable.

The eligible fit ATTACK:BENIGN ratios are 536.38:1 in Fold 2 and 863.85:1 in Fold 3. Validation ratios are 1,553.71:1 and 992.53:1 respectively. Raw-label support shifts as follows:

| Raw label | Fold 2 fit | Fold 3 fit | Fold 2 validation | Fold 3 validation |
|---|---:|---:|---:|---:|
| LDAP | 1,915,122 | 1,915,122 | 0 | 0 |
| MSSQL | 702,184 | 5,787,453 | 2,096,790 | 0 |
| NetBIOS | 3,657,497 | 3,657,497 | 0 | 0 |
| Portmap | 186,960 | 186,960 | 0 | 0 |
| Syn | 0 | 0 | 0 | 4,882,800 |
| UDP | 0 | 2,991,602 | 2,991,602 | 550 |
| UDPLag | 0 | 0 | 0 | 1,873 |

Fold 2 validation contains MSSQL and UDP; Fold 3 fit has no Syn/UDPLag while validation contains 4,882,800 Syn and 1,873 UDPLag. These are temporal/attack-label composition facts, not claims of model performance. Binary BENIGN/ATTACK support for each partition is in `binary_class_support.csv` for both fold result runs.

Fold 2 and Fold 3 both use the same approximate-reservoir median method, seed and capacity, and standard scaler; their per-feature parameters are independently fitted. Correction (reporting units only; no fitted artifacts or preprocessing decisions changed): the normalized missing-feature-cell rate is 454,451 / 6,473,810 × 1,000,000 = 70,198.38395 cells per million eligible Fold 2 fit rows and 936,740 / 14,555,464 × 1,000,000 = 64,356.58801 cells per million eligible Fold 3 fit rows. The earlier values 70.2 and 64.4 were approximately per thousand, not per million. These are missing feature cells, not unique affected flows; cleaning counters/categories can overlap. The comparison plotting code and its backing per-million values already used the correct unit.

## Figures and numerical outputs

Nine Fold 3 figures are stored as 300-DPI PNG plus PDF/SVG under `reports/figures/phase5_preprocessing/20261205_fold3_results_002/`; their numerical tables, captions and sanitized provenance are under `reports/figures/data/20261205_fold3_results_002/`. Five preliminary comparison figures are under `reports/figures/phase5_preprocessing/20261205_fold2_fold3_comparison_001/`, with backing CSVs/provenance under `reports/figures/data/20261205_fold2_fold3_comparison_001/`. All fourteen are indexed as pilot in `reports/figures/FIGURE_INDEX.csv`.

The nine Fold 3 figures cover row support, binary support, raw attack labels, cleaning counters, median-estimation support, fitted scales, preview distributions, preview extremes and runtime/resources. The five cross-fold figures cover populations, normalized cleaning counters, feature-specific parameter ratios, preview composition/extremes and measured computational metrics. Each chart is an evidence visualization, not a conceptual illustration. Full per-feature values, fit medians, scaler parameters, support, cleaning counts, preview aggregate diagnostics and runtime records are available as CSV/JSON without row-level preview data.

## Limitations and Phase 6 considerations

- Timestamp timezone and exact dataset timestamp/feature availability semantics remain unresolved. Fold containment follows the approved two-scenario policy; five-minute gaps are not a claim of statistical independence. Flow ID recurrence remains screening evidence, not proof of duplicates or leakage.
- Source-file stability was checked by metadata, not content hashes.
- All median imputations are reservoir estimates; their estimation error was not quantified.
- Exact per-fold zero-duration rate prevalence and initial-window sentinel prevalence were not reported.
- The 5,000-row validation prefix is nonrandom and entirely Syn. Its high standardized tail counts do not estimate whole-validation prevalence or justify clipping/removal.
- Scheduler timestamp offset and `Stageout_status = 1` remain unexplained despite successful application/PBS exits and verified outputs.
- No model fit, validation score, attack recall, false-positive rate, calibration or operational performance was measured.
- Protocol B remains inactive; December source holdout remains locked; Phase 9 sequence and deployment feature-availability gates remain separate and false.

Phase 6 may assess rate definitions/units, skew and influential extremes using a predeclared fit-only or grouped analysis and approved validation discipline. Any new transform or feature decision requires review before it changes the baseline. Preserve the current 66-feature list and fold-specific preprocessing unless separately approved.

## Verification and acceptance verdict

Local verification for this review: archive digest and six component checksums passed; frozen manifest/config/support fingerprints and exact support reconciliation passed; project `load_artifact` accepted the artifact; preview shape/order/finiteness/fingerprint invariants and metadata-key uniqueness passed; all fourteen figures rendered as PNG/PDF/SVG with numerical provenance; output charts were visually inspected; source dataset files were not read locally.

The preparation checkpoint reports 84 synthetic tests and compilation passed locally. The user-supplied task notes additionally report that both PBS scripts passed HPC shell syntax checks, all 84 synthetic tests passed under the pinned HPC environment, compilation passed and the storage preflight passed. The repository contains an earlier target-HPC report for 63 tests on a previous commit, but no raw transcript for these later 84-test/HPC shell/storage checks. They are therefore recorded as owner/operator-reported, not independently confirmed from a fresh target-HPC log. This does not block acceptance of the already completed Fold 3 artifact.

**PASS — Fold 3 preprocessing artifact and bounded validation preview.** The artifact was fit from the approved Fold 3 inner-fit partition and is independently valid. This verdict does not accept a full validation transform, a trained model, model performance, Phase 5 completion, sequence construction, deployment, Protocol B or December access.

## Fold 1 stress-job readiness recommendation

The prepared Fold 1 stress-fit package is technically ready for its separate execution gate: Fold 3 has now been reviewed and accepted, and the user reports that both PBS syntax checks, 84 pinned-HPC synthetic tests, compilation and storage preflight passed. I recommend proceeding with Fold 1 only after the operator confirms those current checks on HPC and follows the existing explicit submission approval gate. Preserve Fold 1's separate low-data/unseen-attack stress role. No Fold 1 job was submitted or run as part of this review.
