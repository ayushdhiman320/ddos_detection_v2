# Protocol A binary Fold 1 preprocessing results

**Review date:** 2026-12-05  
**Disposition:** **PASS for the Fold 1 preprocessing artifact and bounded validation preview only.** Fold 1 is a separate low-data and unseen-attack stress evaluation. No model was trained or evaluated, so this is not evidence of achieved generalization.

## Executive summary

The downloaded Fold 1 result archive matched its expected SHA256. All six artifact, fit-report and preview component checksums passed. The actual project artifact loader verified the saved fitted-state checksum, frozen split binding, completed-flow policy binding and stored quality flags. The artifact and fit report match frozen manifest `protocol_a_binary_coverage_priority_3fold_fold_1_frozen_v1_20261204`, its configuration, schema and interval fingerprints, and the independent support reference `completed_flow_support_50289_fold1_v1`.

The accepted artifact was fitted on 5,144 eligible Fold 1 inner-fit rows, retaining the approved ordered 66-feature schema. All 66 median estimates were exact over their valid fit observations; the 25,000-row reservoir threshold was not reached. `Flow Bytes/s` and `Flow Packets/s` each had 5,111 valid observations and 33 imputed missing values. There were no all-missing, zero-variance or zero-IQR features. All stored scaling centers, variances and scales were finite and scales positive. A bounded 5,000 × 66 validation preview was finite, correctly ordered and transformed without changing the artifact or eligibility report.

This is intentionally a small stress fit: Portmap is present in fit, while LDAP and NetBIOS are absent from fit and present in validation. These composition differences motivate a future stress evaluation; they are not performance findings.

## Integrity, frozen identity and support

| Check | Observed result | Verdict |
|---|---|---|
| Download archive SHA256 | `58a1ae6a2a6f2f8cfb31d4099f899299b414480b5f545b39042e8d24f36eb811` | PASS |
| Artifact, fit report, preview component checksums | 6 of 6 entries pass | PASS |
| Actual project `load_artifact` | Fitted-state SHA256 verified; all five stored quality flags true | PASS |
| Frozen manifest SHA256 | `1e89d0e9b4c75d987d01e0f9f5e60d393bff776658a5c60e333ac7c74c3d2306` | PASS |
| Resolved config / config file SHA256 | `d2039d2a8bad568bb1b12939835851f68af98de58986a5008f1d65ca67202b7e` / `1ca8934c5f01d3994cda0edecb75161ab89d841b16833e54218f286f4f896cc9` | PASS |
| Feature schema SHA256 / feature order | `1f40a6a3c755ef0fe81585b51992f586a51ef996f50c21805c3e3d4281a82405`; 66 features | PASS |
| Interval fingerprint | `d0c95549aef2550b6c9d905da0d879c867f5a0f88d7faaf124be2e10dd30b40f` | PASS |
| Completed-flow policy | `protocol-a-completed-flow-v1`, SHA256 `546a29ceaba60fdaa82fc6474ea408745ffc1db7e41310dbde12410ff837a563` | PASS |
| Independent support reference | `completed_flow_support_50289_fold1_v1`; matched exactly | PASS |

The frozen Fold 1 windows remain fit `[09:15, 09:55)` UTC, five-minute embargo `[09:55, 10:00)`, and validation `[10:00, 10:30)` UTC under the approved parser convention. This reports the approved routing convention; source timestamp timezone and event-time semantics remain uncertain. Completed-flow containment evaluates the two approved start/completion scenarios without asserting event independence or Flow ID disjointness.

| Partition | Assigned | Excluded | Eligible | BENIGN | ATTACK | Eligible raw attack labels |
|---|---:|---:|---:|---:|---:|---|
| Inner fit | 5,167 | 23 | 5,144 | 3,846 | 1,298 | Portmap 1,298 |
| Inner validation | 5,764,656 | 10 | 5,764,646 | 6,717 | 5,757,929 | LDAP 1,914,811; NetBIOS 3,657,497; Portmap 185,621 |

Assigned = eligible + excluded in both partitions. Binary and raw-label support each reconcile exactly to eligible totals, and the independent completed-flow support reference matched. The support-audit exclusions were 21 BENIGN and 2 Portmap rows at the exclusive fit end; validation exclusions were 8 BENIGN, 1 LDAP and 1 Portmap, with nine exclusive-end failures and one inclusive-start crossing. The validation has both binary classes, but its raw-label mixture is different from fit: LDAP and NetBIOS are validation-only relative to this fold's fit.

## Approved cleaning, imputation and scaling

The frozen Protocol A binary configuration keeps the 66-feature order unchanged and excludes the 16 approved columns: Bwd PSH Flags, Fwd URG Flags, Bwd URG Flags, FIN Flag Count, PSH Flag Count, ECE Flag Count, Fwd Avg Bytes/Bulk, Fwd Avg Packets/Bulk, Fwd Avg Bulk Rate, Bwd Avg Bytes/Bulk, Bwd Avg Packets/Bulk, Bwd Avg Bulk Rate, SimillarHTTP, Fwd Header Length, Fwd Header Length.1 and min_seg_size_forward. Metadata and labels remain outside the feature matrix. No fold-specific feature was removed.

| Cleaning event | Feature | Count | Treatment/result |
|---|---|---:|---|
| Missing after approved invalid-value handling | Flow Bytes/s | 33 | Median imputed from fit only; rows retained |
| Missing after approved invalid-value handling | Flow Packets/s | 33 | Median imputed from fit only; rows retained |
| Nonfinite rate values | Flow Bytes/s | 32 | Converted to missing; counter overlaps missing accounting |
| Nonfinite rate values | Flow Packets/s | 33 | Converted to missing; counter overlaps missing accounting |
| Nonnumeric values | All features | 0 | None observed |
| Negative Bwd Header Length masked | Bwd Header Length | 0 | No invalid negatives observed |

Zero-duration rows remain eligible; undefined rates become missing without dropping rows. Initial-window `-1` values are preserved by the approved configuration. No clipping or arbitrary outlier removal occurred. The saved fit report does not separately quantify zero-duration rows or initial-window sentinel prevalence.

All 66 medians used `exact_sorted_values`, with 5,144 valid values for 64 features and 5,111 for each of the two rate features. The latter each had 33 imputed values; no feature was all-missing. The complete feature-by-feature values and counts are in `reports/dataset/phase5/fold1_results_20261205_001/fit_parameters.csv` and `imputation_methods.csv`.

Standard population scaling was independently fit after fit-only imputation. All 66 centers, population variances and scales are finite; scales are positive. Zero-variance features: **none**. Zero-IQR features: **none**. Therefore no zero-variance scale-1 fallback was needed. Scale range: `SYN Flag Count` 0.0573925 to `Flow Bytes/s` 189,694,791.46. Fold-specific constants, if any in other folds, must not change the common 66-feature schema.

## Bounded validation preview

The preview contains exactly 5,000 rows and 66 features in frozen order. The report confirms validation assignment, feature-order match and finite transformed values. Its paired metadata has 5,000 unique `(source_relative_path, source_row_number)` keys, all eligible validation records; raw-label support is NetBIOS 4,992 and BENIGN 8 (binary ATTACK 4,992, BENIGN 8). The preview is a deterministic source traversal prefix, not a random or representative sample.

The transformed 330,000 feature values include 7,171 values above `|z| > 3`, 18 above `|z| > 5`, and 2 above `|z| > 10`. The largest absolute standardized value is 16.7282 for Bwd IAT Mean; Bwd IAT Std reaches 10.4742. These diagnostics do not justify clipping, removal or validation-driven refitting. Per-feature distribution, quantile and extreme summaries are in the indexed Fold 1 figure-data directory. Artifact SHA256 stayed `a142f949c11fb95bc925acc3bf250c8a0b693d239c9066d5b84179e28d90ce8a` before and after preview. Eligibility report SHA256 stayed `4cbadb5a1a7d48bff594b5977c85cef9798ebd162227fcf3a98dd353a194359a`.

## HPC execution and resource record

The downloaded fit report records Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4; one full fit scan; 20,364,525 source rows and 1,022 chunks of 20,000 rows; and 5,144 fit rows. Fit throughput is 45,985 scanned rows/second (`20,364,525 / 442.850 s`).

| Measurement | Value |
|---|---:|
| PBS elapsed / application log elapsed | 449 s / 448 s |
| Fit subprocess / preview subprocess | 442.850 s / 0.862 s |
| Residual against PBS elapsed (derived) | 5.287 s |
| PBS CPU utilization / CPU time | 89% / 00:07:12 |
| Fit-process peak RSS | 376,408 KiB |
| PBS-reported memory / virtual memory | 382,380 KiB / 689,304 KiB |
| PBS requested resources | 1 CPU, 8 GiB RAM, 8 h, no GPU |
| Extracted artifact / fit report / preview files | 72,004 / 48,520 / 7,785,414 bytes |
| Compressed downloaded archive | 294,314 bytes |

PBS exit and application explicit exit status are both 0. The compute log says start `2026-12-05 16:39:46 +05:30`, finish `16:47:14` and elapsed 448 seconds. The scheduler record reports `stime` `16:51:04`, obituary/mtime `16:58:34`, walltime 449 seconds, and `Stageout_status = 1`. The clock offset and stageout status are unresolved; their causes are not inferred. Expected outputs were downloaded and all checksums/integrity checks passed, so this remains an operational observation, not a failed scientific acceptance check. The 84-test, target-HPC compatibility, compile, PBS syntax and storage-preflight checks are operator-reported pre-submission evidence; the actual downloaded result files independently verify the runtime software versions, exit statuses, measurements and output integrity.

## Figures and files

Nine Fold 1 figures (PNG 300 DPI, PDF, SVG) and safe numerical data/captions/provenance are indexed under `reports/figures/phase5_preprocessing/20261205_fold1_results_001/` and `reports/figures/data/20261205_fold1_results_001/`. The full 66-feature tables are in `reports/dataset/phase5/fold1_results_20261205_001/`. The local artifact, raw row-level preview, archive, scheduler record and execution log remain ignored/uncommitted.

## Limitations and acceptance verdict

Timestamp timezone/semantics remain unresolved. The five-minute embargo is supported by measured duration evidence but does not establish independence. Flow ID recurrence is screening evidence only. Source stability reflects recorded path/size/time metadata rather than content hashing. The validation preview is not representative. Fold 1's very small fit and unseen LDAP/NetBIOS labels make it a stress evaluation only; no classifier performance or generalization was measured. Exact rates and sentinel prevalence were not separately emitted. PBS `Stageout_status = 1` and timestamp differences remain unexplained despite exit-zero application and verified downloaded outputs.

**Acceptance: PASS** for the Fold 1 frozen Protocol A binary preprocessing artifact and bounded preview. Every required artifact integrity, support, fit-only preprocessing, exact-median, zero-variance, scale, preview shape/order/finiteness/uniqueness and immutability check passed. The residual scheduler/time observations are documented limitations without an unresolved acceptance blocker. This does not authorize training, open the December test, approve Protocol B, modify the 66-feature baseline, or activate Phase 9 sequence/deployment gates.
