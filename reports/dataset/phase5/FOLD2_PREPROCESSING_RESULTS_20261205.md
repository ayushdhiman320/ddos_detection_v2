# Protocol A binary Fold 2 preprocessing results

**Review date:** 2026-12-05

**Disposition:** **PASS for the Fold 2 preprocessing artifact and bounded preview only.** This does not complete Phase 5, authorize training, or accept model performance.

## Executive summary

The first real-data Fold 2 fit completed successfully with explicit exit status 0. Downloaded archive, component checksums, fit/support parity, artifact integrity, frozen configuration/manifest/policy fingerprints, and the bounded validation transformation all passed. The fit used 6,473,810 eligible inner-fit rows, all 66 approved candidate features, approximate training-only median imputation, and standard scaling. The fit used one complete source pass. No source CSV was opened locally for this review; only the already downloaded reports, artifact, and bounded preview were inspected.

The principal follow-up concerns are statistical rather than execution failures: every median was estimated from a seeded row reservoir, the two rate medians are large, and the nonrandom 5,000-row validation prefix contains several extreme standardized values. These are Phase 6 diagnostics; this review does not clip, drop, or select features. The validation prefix is not representative of the full validation interval.

## Execution provenance and integrity

The submitted run record identifies implementation commit `ae29c452faf7b0ecedb8d267abbc233e5d6066fc`, local execution date 2026-12-05, 11:50:41–12:05:56 IST, 915 seconds total, and explicit exit 0. Identifying PBS job/host values and HPC account paths are omitted from this public report. No GPU was requested; the node label in the private log does not mean GPU acceleration.

Downloaded archive SHA256 matched the supplied digest: `8fb2993eb8dcbcae259394d13d321cba9ee500f2d50ed7a17c0ced30542fa429`. Every component in the artifact, fit-report and preview checksum lists passed (2/2, 1/1 and 3/3 respectively). `load_artifact` accepted the artifact; the stored quality checks all passed: positive fit rows, unique feature order, finite imputation/scaler parameters and nonzero scales. The artifact checksum is `ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1`.

The artifact, fit report and preview agree on the frozen manifest `protocol_a_binary_coverage_priority_3fold_fold_2_frozen_v1_20261204`, interval fingerprint `59e1ece5d5db81bf9b1cdb7b834f5c325d8dabd219b76056ffdf36da0bed22c1`, containment policy `protocol-a-completed-flow-v1` / `546a29ceaba60fdaa82fc6474ea408745ffc1db7e41310dbde12410ff837a563`, 66-feature order and config/schema fingerprints. Fit and preview reports identify the resolved config; their file hashes are also recorded in the safe execution summary and figure provenance. Support reference comparison matched exactly. Source stability passed as a path/size/time metadata check, not as a content hash of the large source CSVs.

## Support reconciliation

| Fold 2 partition | Assigned | Excluded | Eligible | Eligible BENIGN | Eligible ATTACK | Result |
|---|---:|---:|---:|---:|---:|---|
| Inner fit | 6,473,835 | 25 | 6,473,810 | 12,047 | 6,461,763 | PASS |
| Inner validation | 5,092,330 | 663 | 5,091,667 | 3,275 | 5,088,392 | PASS |

Both rows satisfy assigned = eligible + excluded, and both exactly match the independent completed-flow support reference. Fit eligible raw attacks: LDAP 1,915,122; MSSQL 702,184; NetBIOS 3,657,497; Portmap 186,960. Validation eligible raw attacks: MSSQL 2,096,790; UDP 2,991,602. BENIGN is reported separately from raw attack labels. The taxonomy aliases remain unresolved and are not changed here.

All 25 fit exclusions were from `flow_start_scenario_completion_at_or_after_exclusive_end` (19 MSSQL attacks, 6 BENIGN). Validation exclusions: 28 MSSQL and 2 BENIGN for `flow_completion_scenario_start_before_inclusive_start`; 622 UDP attacks and 11 BENIGN for `flow_start_scenario_completion_at_or_after_exclusive_end`. Unique exclusions reconcile to the totals; reason counts are the primary unique reason assignment, not additive scenario-failure counts.

## Cleaning, imputation and scaling

All 66 approved features were retained. Direct fit-report counters are:

| Cleaning counter | Feature | Count |
|---|---|---:|
| Missing before imputation | Flow Bytes/s | 227,217 |
| Missing before imputation | Flow Packets/s | 227,217 |
| Missing before imputation | Bwd Header Length | 17 |
| Nonfinite mapped to missing | Flow Bytes/s | 227,196 |
| Nonfinite mapped to missing | Flow Packets/s | 227,217 |
| Negative values masked to missing | Bwd Header Length | 17 |

There were no nonnumeric feature values. Nonfinite counts are included within the resulting missing counts; categories overlap and must not be summed as distinct rows/cells. The combined imputation total is 454,451 feature cells (227,217 in each rate and 17 in Bwd Header Length). Undefined flow rates became missing while rows were retained. Valid zero `Flow Duration` values remain allowed by the approved preprocessing implementation; an exact Fold 2 zero-duration cross-tab was not emitted. Negative `Bwd Header Length` values were converted to missing (17). Initial-window `-1` values are preserved by the configured cleaning implementation; this run did not separately report their per-feature prevalence. These last two preservation statements describe configured behavior, not a new independent count audit.

Every feature median used the method `approximate_uniform_row_reservoir_median`, with seed 20261202 and reservoir capacity 25,000 rows. Per-feature observed values used ranged from 24,078 to 25,000; medians are approximate, not exact full-population medians. The full 66 fitted median values and per-feature sampling support are in `fold2_results_20261205_001/fit_parameters.csv`. The rate medians were 458,000,000 for Flow Bytes/s and 2,000,000 for Flow Packets/s; these large values are flagged for Phase 6 distribution/units review, not treated as a reason to alter the approved features now.

Standard population scaling was fitted on eligible inner-fit observations after median imputation. All 66 centers, scales and variances were finite; all scales were positive; there were zero zero-variance features. Scaling moments were exact for the imputed fit population, conditional on the approximate medians. Scale range was 0.00400805 (`SYN Flag Count`) to 1,098,233,703.28 (`Flow Bytes/s`); other large scales include `Flow Duration` 1,654,690.82. The values are compatible with highly skewed features but merit Phase 6 review. No arbitrary clipping, feature removal or additional feature selection was performed.

The fit implementation and artifact provenance show that imputation/scaling statistics came from eligible inner-fit rows only. Validation rows were counted during the single source pass but were not used to fit preprocessing parameters.

## Validation transformation preview

The saved preview has exactly 5,000 rows and 66 ordered features, all finite and matching the frozen feature order. The preview report confirms the Fold 2 `inner_validation` partition, unchanged artifact SHA256 and unchanged eligibility-report SHA256 before and after transformation. The implementation writes each transformed feature row and its metadata row in lockstep; all 5,000 metadata source-row keys are unique. The saved preview is a sequential eligible-row prefix, not a random sample. Its labels are 4,997 MSSQL attacks and 3 BENIGN rows, so it is visibly nonrepresentative of the full validation support, which includes both MSSQL and UDP.

Among 330,000 standardized preview values, 769 exceeded |z| > 3, 22 exceeded |z| > 5, and 19 exceeded |z| > 10. The largest absolute value was 96.66 for `Fwd Packet Length Std`; other large values included `Down/Up Ratio` 54.35, `CWE Flag Count` 50.19 and `Packet Length Std` 49.99. These are diagnostic flags for Phase 6. No outlier clipping or feature removal follows from this bounded preview. Validation means and scales are not expected to be zero and one because scaling was fitted on training rows only. Preview quartiles and extremes must not be generalized to the complete validation interval.

## Computational performance

| Measure | Observed |
|---|---:|
| Whole PBS elapsed time | 915 s (15 min 15 s) |
| Fit process runtime | 795.44 s (13 min 15.44 s) |
| Validation preview process runtime | 112.97 s (1 min 52.97 s) |
| Other job time | 6.60 s derived residual; not separately timed |
| Full source scans for fit | 1 |
| Source rows scanned in fit pass | 20,364,525 |
| Fit chunks | 1,022 at 20,000 rows/chunk |
| Fit throughput | about 25,600 source rows/s over the measured fit runtime |
| Fit-process peak RSS | 431,960 KiB (about 422 MiB / 0.412 GiB) |
| CPU utilization | Not measured |
| PBS resources requested | 1 CPU, 8 GiB memory, 8 h walltime, 0 GPUs |
| Extracted artifact output | 75,417 bytes |
| Extracted report and preview outputs | 8,186,693 bytes |
| Downloaded compressed archive | 698,094 bytes |

Fit-process peak RSS is not a whole-job peak. Requested memory is not measured consumption. Preview progress logging only captured checkpoints (including 5,613,234 scanned rows / 281 chunks at its last displayed checkpoint); exact final source rows read for the preview cannot be reconstructed from the bounded log. Filesystem free-space observations before/after differed, but that change is not attributed to the job because concurrent activity cannot be excluded. Per-user quota figures and raw paths are intentionally omitted from this public record.

## Figures and interpretation

Nine measured figures were rendered from the saved fit report, artifact-derived summary, and bounded preview only. PNGs are 300 DPI; each also has PDF and SVG versions. Numerical CSVs, captions and sanitized provenance accompany the figures under `reports/figures/data/20261205_fold2_results_001/`; all nine are indexed as pilot. The preview plots are explicitly nonrepresentative. The source dataset was not accessed for plotting.

1. `row_support`: assigned/eligible counts and containment exclusions by partition.
2. `binary_class_support`: eligible class support on a log scale, showing severe imbalance.
3. `raw_attack_support`: eligible raw attack labels by partition; no taxonomy alias resolution is implied.
4. `cleaning_counts`: cleaning event counters; categories overlap and are not unique rows.
5. `imputation_methods`: per-feature median sample support and approximation method.
6. `scaling_diagnostics`: fitted standard scales across the 66 features.
7. `validation_feature_distributions`: selected bounded-preview quartiles before and after transformation.
8. `validation_preview_extremes`: maximum standardized values and threshold counts across the 5,000-row prefix.
9. `runtime_resources`: fit/preview timing, derived residual and fit-process peak RSS.

Figure IDs start with `20261205_fold2_results_001_`. The Figure Index records their saved paths and captions.

## Limitations, unresolved concerns and Phase 6 implications

- Timestamp timezone/semantics remain unresolved; accepted containment uses both candidate timestamp interpretations. Flow ID recurrence is not resolved and is not evidence by itself of duplicate events or leakage.
- Source stability was checked using filesystem metadata, not content hashes of source CSVs.
- Approximate reservoir medians introduce estimation error not quantified here; per-feature sample sizes and seed are retained.
- Flow-rate median magnitudes, feature scale range and rare extreme preview z-scores should be reviewed using approved fit-only/grouped analyses in Phase 6. Do not infer that clipping/removal is justified from this preview.
- Exact zero-duration rate counts and initial-window -1 prevalence are not separately present in the Fold 2 report.
- CPU utilization and total-job peak memory were not recorded. The preview scan's exact final traversal extent is not logged.
- This is a preprocessing acceptance review only. No model was trained and no predictive performance is measured.

Phase 6 should use the saved fit-only statistics and the previously approved audit evidence to inspect rate-value definitions, skew and influential extremes under a predeclared protocol. Any new transformation decision must be reviewed before fitting a model and applied consistently without consulting held-out validation outcomes. Preserve all 66 features for the current baseline unless a separately approved analysis changes that scope.

## Acceptance recommendation

**PASS — Fold 2 preprocessing artifact and bounded transformation preview.** Execution exited successfully; checksums, artifact reload, all parameter validity checks, support-reference parity, frozen fingerprints and preview invariants passed. The nonfatal distribution and approximate-median concerns above are carried forward as explicit Phase 6 diagnostics. This disposition does not complete all Phase 5 work: Fold 1 and Fold 3 preprocessing fits remain outstanding, and no training is authorized by this report.

## Proposed next execution sequence (not submitted)

After the owner reviews and approves this result, prepare independent Fold 1 and Fold 3 fit/preview jobs using their existing frozen manifests and the same fit-only, immutable-artifact and support-reference safeguards. Keep Fold 1 as a separately reported low-data/unseen-attack stress evaluation; keep Folds 2 and 3 as primary model-selection folds. Verify each downloaded run independently and do not train until all required preprocessing evidence and the user's next gate are reviewed. No remaining-fold job was created or submitted in this review.
