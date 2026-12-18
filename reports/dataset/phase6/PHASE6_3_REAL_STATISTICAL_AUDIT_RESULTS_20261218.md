# Phase 6.3 real statistical audit: results and independent review

**Review date:** 2026-12-18
**Status:** Aggregate analysis completed; awaiting owner review. Phase 6 is not closed.
**Scope:** Protocol A binary, Fold 1 and Fold 2 outputs only. Fold 1 is descriptive stress evidence; Fold 2 is the primary feature investigation evidence. No Fold 3 statistics were used or accessed for feature decisions.

## Executive findings

The V8 HPC run completed with application and PBS exit status 0 and the expected completion marker. The downloaded result archive matches the supplied SHA256; all 23 extracted report files match their archive members. The independent Fold 1 and Fold 2 support-reference checks both report a match, and the exported partition/class/raw-label totals reconcile to the Phase 5 references. Fold 2 fit quality reproduces the previously reported 454,451 missing feature cells exactly. The approved 66-feature baseline and its 16 exclusions remain unchanged.

This audit provides descriptive screening evidence, not a selected feature subset. Mutual information (MI) rankings are stable across the two prespecified seeds (65 common ranked features, recomputed Spearman rank correlation 0.9994755, top-10 Jaccard 1.0). Numerous class-conditional feature pairs meet the `|rho| >= 0.95` investigation cue, many with perfect or near-perfect rank association. These merit semantic and implementation review; they do not establish that dropping a feature improves a model.

## Independent integrity and scope verification

| Check | Result | Evidence / limit |
|---|---|---|
| Result archive SHA256 | PASS: `15753066a9c79cbcd933489a8d6142b057162b2ba3d07737fca79fee4287d948` | Recomputed locally. |
| Archive inventory and extracted bytes | PASS: 23 archive files, 23 extracted files, all byte hashes match | Original archive and report tree were read-only. |
| V8 release identity | PASS as recorded in root provenance | Release `phase6_3_real_audit_activation_v8_20261217`; reviewed source commit `74eae7fe515755999269a6bf23cd725cde038976`; archive, manifest and file-index digests match the owner-supplied reviewed identity. This is an integrity/provenance check, not a cryptographic signature. |
| Frozen configuration identity | PASS | V8 config fingerprint `1ca8934c5f01d3994cda0edecb75161ab89d841b16833e54218f286f4f896cc9`; Fold 1 interval fingerprint `d0c95549aef2550b6c9d905da0d879c867f5a0f88d7faaf124be2e10dd30b40f`; Fold 2 `59e1ece5d5db81bf9b1cdb7b834f5c325d8dabd219b76056ffdf36da0bed22c1`. Fold 1/2 support-reference SHA values are `3051b44565d34a578684959a0cb3b80a2cd047edbee079271df4dce0315234ab` / `b457ce01c05417b7e986cc871c10532ed77385e159d402a00ce28c6838d20f67`; shared support report SHA is `6fc6c7bfd7b1a767acb40cc16311cdef0a0cf1e78457015294baa0e2183882d3`. |
| Frozen manifests and supports | PASS by provenance identity and independent support-reference matches | Fold 1 manifest SHA `1e89d0e9…c3d2306`; Fold 2 `0cf0e4cb…7bb3644`; support reference SHA values are bound in root provenance. |
| Fold 2 preprocessing artifact | PASS: SHA256 `ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1` | Recomputed from the local Phase 5 artifact; its Fold 2 identity and ordered 66-feature list agree with recorded audit provenance. The audit’s recorded fitted-state identity is `09d8ef1db0f46887b00c79602bd221d52ea03908156d6c769b4c1b23937f8cff`. |
| Scope assertions | Consistent | Root provenance says seven November files, 20,364,525 source records traversed once, folds overlap and must not be summed, no December access, and no private row samples persisted. The output includes Fold 1 and Fold 2 only. |
| Source stability | Recorded as `stable_before_after` | This is a before/after file metadata stability check as implemented by the release, not proof against all concurrent writes, filesystem anomalies, or content changes that preserve checked metadata. |
| Schema/summary checks | PASS | Expected aggregate files, CSV columns/row counts, feature identities, 66-feature order and unique per-feature/scope keys were checked; aggregate JSON and CSV support/quality summaries agree on reported totals. |

The aggregate file hashes are not repeated here; original downloaded outputs remain immutable and excluded from this commit. `independent_verification_20261218.md` records the verification procedure and exact boundaries between locally verified evidence, provenance assertions and interpretation.

## Support conservation and partition boundaries

Both folds classify the same 20,364,525 source records; these overlapping fold populations are not additive. The independent support references match in both fold provenance files and in root provenance. The CSV support rows independently reconcile with assigned, eligible and excluded totals, including outer-diagnostic and embargo dispositions.

| Fold / partition | Assigned | Eligible | Excluded | Eligible BENIGN | Eligible ATTACK |
|---|---:|---:|---:|---:|---:|
| Fold 1 fit | 5,167 | 5,144 | 23 | 3,846 | 1,298 |
| Fold 1 validation | 5,764,656 | 5,764,646 | 10 | 6,717 | 5,757,929 |
| Fold 2 fit | 6,473,835 | 6,473,810 | 25 | 12,047 | 6,461,763 |
| Fold 2 validation | 5,092,330 | 5,091,667 | 663 | 3,275 | 5,088,392 |

Fold 1 fit attack support is Portmap 1,298. Its validation attack labels are LDAP 1,914,811, NetBIOS 3,657,497 and Portmap 185,621. Fold 2 fit attack support is LDAP 1,915,122, MSSQL 702,184, NetBIOS 3,657,497 and Portmap 186,960. Fold 2 validation attack support is MSSQL 2,096,790 and UDP 2,991,602. These raw labels are retained verbatim; no alias mapping or taxonomy is finalized. Validation and outer diagnostic rows were used for routing/support conservation only, not feature statistics or selection.

Assigned minus eligible counts equal excluded counts in each row above. Embargo assigned/excluded counts are 642 in Fold 1 and 2,989,932 in Fold 2. The outer diagnostic contains 7,779 rows per fold, all recorded as diagnostic exclusions from inner partitions. Its support is not a model-selection population. No invalid durations were excluded (`invalid_duration_excluded_rows=0` in both folds). Completed-flow containment retains its prior contract and does not claim statistical independence or Flow ID disjointness.

The exact containment-exclusion reason counts within assigned inner partitions are: Fold 1 fit, 2 rows completion at/after exclusive interval end and 21 BENIGN rows under that same scenario; Fold 1 validation, 1 LDAP row completion at/after end, 1 Portmap row start before inclusive validation start, and 8 BENIGN rows completion at/after end. Fold 2 fit, 19 MSSQL and 6 BENIGN rows completion at/after end; Fold 2 validation, 28 MSSQL and 2 BENIGN rows start before inclusive interval start, plus 622 UDP and 11 BENIGN rows completion at/after end. These sum to 23, 10, 25 and 663 respectively. These are the two audited containment scenarios and do not demonstrate Flow ID disjointness.

## Feature quality and cleaning interpretation

Exact all-fit statistics use eligible inner-fit rows only. Fold 1 has 5,144 × 66 = 339,504 feature cells; 66 cells are missing (0.01944%). Fold 2 has 6,473,810 × 66 = 427,271,460 cells; 454,451 are missing (0.10636%; 0.0702 missing cells per fit row on average). The latter exactly matches the Phase 5 fold-specific imputation total.

| Fold | Feature | Post-cleaning missing cells | Raw token count | Raw nonfinite count | Positive infinity | Negative-mask count |
|---|---|---:|---:|---:|---:|---:|
| 1 | Flow Bytes/s | 33 | 1 | 32 | 32 | 0 |
| 1 | Flow Packets/s | 33 | 0 | 33 | 33 | 0 |
| 2 | Flow Bytes/s | 227,217 | 21 | 227,196 | 227,196 | 0 |
| 2 | Flow Packets/s | 227,217 | 0 | 227,217 | 227,217 | 0 |
| 2 | Bwd Header Length | 17 | 0 | 0 | 0 | 17 |

There were no parsed nonnumeric feature values, no negative infinity, no all-missing features, and no exact near-constant-SD flags in either fit population. The raw token, nonfinite and negative-mask columns can overlap the resulting post-cleaning missing cells; they must not be summed as independent missing observations. For the two rate features, the infinite values are expected to occur with zero duration under the audited inputs and cleaning convention. Valid zero duration rows remain in the data; rate undefinedness does not trigger row deletion. The 17 negative Bwd Header Length values are masked to missing under the approved rule.

The only negative values in the two initial-window features are the approved `-1` sentinel: Fold 1 forward 2,334/backward 3,132; Fold 2 forward 6,464,296/backward 6,467,045. They remain preserved provisionally and are not treated as generic invalid negatives. All other exact fit-scope feature minima, maxima, means, variances and class/raw-label-scope summaries are available in `feature_quality_by_scope.csv`; the integrated table retains values for every baseline candidate.

**Zero-IQR reconciliation:** Phase 6 reports 17 Fold 1 and 52 Fold 2 features whose *natural-sample* 25th and 75th percentiles coincide, for each seed. This is a 100,000-row bottom-k sample diagnostic before imputation (Fold 1 sample is a census). Phase 5’s “zero-IQR features: none” comes from the fitted robust-scaler diagnostic, which uses an approximate 25,000-row uniform row reservoir after median imputation (`approximate_uniform_row_reservoir_quantiles`; see `src/ddos_detection_v2/data/preprocessing.py`). Both are empirical summaries but use different sample constructions and data treatment, so they are not interchangeable and neither is a full-population quartile result for Fold 2. The Phase 6 flag prompts distribution inspection; it does not establish a changed Phase 5 artifact or an exact population constant. No all-missing or exact constant feature was found, and no feature was removed.

## Zero-duration and rate audit

Fold 1 has 33 zero-duration fit rows (0.642%); Fold 2 has 227,217 (3.510%). Fold 2 rates at zero duration are class-concentrated: 227,079 ATTACK and 138 BENIGN. At those records, Flow Bytes/s has 227,217 cleaned missing values (227,196 positive infinity and 21 missing tokens); Flow Packets/s has 227,217 positive infinities. No finite rate was newly turned undefined by the zero-duration rule, and no such rows were removed. Fwd Packets/s and Bwd Packets/s do not receive the special zero-duration conversion and contain no missing/nonfinite values in the all-fit scope. Fold 1 has the same rule pattern at 33 zero-duration rows. These results support the already approved cleaning rule; they do not justify revising imputation or deleting zero-duration observations.

Fold 2 zero-duration counts by raw label are: BENIGN 138, LDAP 42,983, MSSQL 32,730, NetBIOS 141,603 and Portmap 9,763. For each label these equal Flow Bytes/s cleaned-missing-at-zero counts. Fold 1 has BENIGN 32 and Portmap 1. The detailed class/raw-label table is `zero_duration_by_raw_label.csv`.

The export does not provide a deduplicated union count of rows affected by any missing feature. Since the two missing-rate features coincide on the same zero-duration rows and 17 Bwd Header Length negatives may overlap, a unique affected-row total cannot be read from cell counters. No such total is inferred here.

## Sampling, distribution and skew

The exported sample manifests match the specified deterministic BLAKE2b bottom-k priority, seeds 20261205/20261206, path/ordinal tie-break and value-independent key construction. Neither Flow IDs, IPs, features nor labels enter priority. Each Fold 2 seed has a 100,000-row natural sample (1.5447% of fit population), with BENIGN sampled as a census (12,047) and 25,000 ATTACK rows (0.3869% of attack population). Each raw attack label has a 5,000-row descriptive sample. MI uses 12,047 BENIGN plus 12,047 ATTACK per seed; the ATTACK quota is LDAP 3,570, MSSQL 1,309, NetBIOS 6,819 and Portmap 349. Per-label state capacity is 16,830. Fold 1’s 5,144-row natural sample is a census; it has no MI ranking by design, and its MI file is an intentional `no_rows` placeholder.

Quantiles and adjusted Fisher–Pearson skewness are sample estimates, not exact fit-population distribution parameters. The largest absolute skewness values in Fold 2’s seed-20261205 natural sample include Active Min (311.8), Bwd Packets/s (311.8), `act_data_pkt_fwd` (297.0), Total Length of Bwd Packets (295.1), Flow IAT Min (288.3), and Total Backward Packets (278.4). These very large values are consistent with highly concentrated low values plus sparse tails in the sample, but do not reconstruct or specify the full distribution. More scale-aware or log-like transforms are only hypotheses for later fit-only investigation; no transform is approved here. Histograms, KDEs and violin plots were omitted because row-level observations were not retained in the aggregate outputs.

## Fold 2 Spearman screening

The correlation audit covers 62 numeric inputs; Source Port, Destination Port and Protocol are nominal and excluded, and Inbound is excluded from this numeric-correlation screen. The implementation uses average ranks for ties and pairwise complete finite values. Every measured pair exceeds the 100-observation minimum (BENIGN pairwise N 11,892–12,047; ATTACK N 24,127–25,000). Of the 3,782 pair/seed rows per class, all BENIGN pairs are measured; 3,249 ATTACK pairs are measured and 533 are undefined because at least one rank vector is constant. Undefined entries remain NaN and are not plotted as zero.

Across both seeds, 55 unique BENIGN pairs and 171 unique ATTACK pairs satisfy `|rho| >= .95`; 55/55 and 132/171 respectively meet the cue in both seeds. Examples of strong repeated associations include:

| Class | Pair | Seed repetitions | Absolute rho range |
|---|---|---:|---:|
| BENIGN | Subflow Fwd Packets / Total Fwd Packets | 2 | 1.000000 |
| BENIGN | Subflow Bwd Packets / Total Backward Packets | 2 | 1.000000 |
| BENIGN | Subflow Fwd Bytes / Total Length of Fwd Packets | 2 | 1.000000 |
| BENIGN | Packet Length Std / Packet Length Variance | 2 | 1.000000 |
| ATTACK | Fwd Packet Length Min / Total Length of Fwd Packets | 2 | 0.9980–0.9986 |
| ATTACK | Avg Bwd Segment Size / Total Length of Bwd Packets | 2 | 1.000000 |
| ATTACK | Bwd Header Length / Total Backward Packets | 2 | 1.000000 |
| ATTACK | Idle Max / Idle Mean | 2 | 1.000000 |

There are 54 unique feature pairs that meet the threshold in both classes (the class-specific screening tables retain their per-seed replication). These pairs include plausible algebraic/semantic relationships as well as rank ties and mass-at-value effects. Spearman correlation cannot distinguish duplication, deterministic derivation, shared exporter logic or capture-specific association. Review against verified historical feature definitions and availability before any later decision. No correlation-based exclusion is made.

## Fold 2 fit-only mutual information

The output has 65 features per seed; Inbound is intentionally omitted because its meaning and encoding are unverified. The implementation uses existing Fold 2 fit-only median imputation, balanced fit-only support, a pure NumPy discrete plug-in MI in nats, and a clamped first-order Miller–Madow-style subtraction. Ports are nominal (Destination Port is rank 12; Source Port rank 46); Protocol is treated as a category. Numeric high-cardinality inputs use at most 16 equal-frequency Type-7 bins with duplicate edge collapse; low-cardinality values remain categories. Sparse-cell correction is approximate, and stable feature-order tie breaking is used. The table reports raw MI, correction and adjusted MI separately.

| Rank | Feature | Adjusted MI (nats; seed 20261205) | Rank seed 20261206 |
|---:|---|---:|---:|
| 1 | Min Packet Length | 0.679107 | 1 |
| 2 | Fwd Packet Length Min | 0.673915 | 2 |
| 3 | Fwd Packet Length Mean | 0.609242 | 3 |
| 4 | Avg Fwd Segment Size | 0.609242 | 4 |
| 5 | Flow Bytes/s | 0.583582 | 5 |
| 6 | Average Packet Size | 0.547497 | 6 |
| 7 | Packet Length Mean | 0.530918 | 7 |
| 8 | Total Length of Fwd Packets | 0.507977 | 8 |
| 9 | Subflow Fwd Bytes | 0.507977 | 9 |
| 10 | Fwd Packet Length Max | 0.501151 | 10 |
| 11 | Max Packet Length | 0.500475 | 11 |
| 12 | Destination Port | 0.426870 | 12 |
| 13 | Fwd Packets/s | 0.406155 | 13 |
| 14 | Flow Packets/s | 0.398101 | 15 |
| 15 | Flow Duration | 0.396271 | 14 |
| 16 | Flow IAT Max | 0.395640 | 16 |
| 17 | Flow IAT Mean | 0.389785 | 17 |
| 18 | Flow IAT Std | 0.374414 | 18 |
| 19 | Protocol | 0.356651 | 19 |
| 20 | Total Backward Packets | 0.345098 | 20 |

The two seeds have 65 common ranked features; independently recomputed average-tie Spearman rank correlation is 0.9994755244755245. Top-10 intersection/union are 10/10 and Jaccard is 1.0. Only 12 features change rank, by at most two positions; Flow Packets/s and Flow Duration swap adjacent ranks. First-order corrections range from zero to 0.000249 nats and are small compared with top scores, though sparse-category and discretization bias remain. Idle Std and Active Std have adjusted MI 0 in both seeds; SYN Flag Count is near zero (0.00144/0.00162). These are sample-, estimator- and label-specific univariate associations, not causal importance, multivariate contribution, model accuracy, unseen-attack performance or temporal stability. High ranks of packet length measures, rates and destination port motivate checking scenario/service shortcuts and semantic redundancy, not dropping them.

## HPC resource use and runtime

Seven allowlisted November CSV files contributed 20,364,525 rows and 1,022 chunks. The run used Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4. Per-file seconds sum to 1,119.3 seconds (18,194 rows/s); the application elapsed time is 1,152.9 seconds (17,664 rows/s end-to-end). The remaining 33.6 seconds are the difference between application elapsed and summed file-progress intervals; this is not a separately measured finalization stage. PBS reports 1,142 CPU seconds, 87% CPU utilization, 932,944 KiB resident memory (0.890 GiB, 11.1% of requested 8 GiB), 1,240,488 KiB virtual memory (1.183 GiB), and 1,154 seconds walltime (4.01% of requested eight hours). One CPU and no GPU were requested.

Per-file rates varied (for example, NetBIOS approximately 10.3k rows/s and Syn approximately 29.7k rows/s); data parsing, filesystem and workload composition vary by file. The synthetic 100,000-row integrated adapter benchmark reported 7,451.76 unique source rows/s for its source-stream interval, versus 18,194 rows/s for the real run's summed file-progress intervals (and 17,664 rows/s end-to-end). These timing definitions are the closest available comparison, but do not support a controlled speedup claim: generated fixtures, row eligibility, I/O, filesystem and scheduler conditions differ. Do not use synthetic rates as a real runtime predictor. `Stageout_status=1` remains unresolved despite PBS `Exit_status=0`, application exit 0 and verified complete downloaded outputs. The scheduler timestamp and node log differ by approximately 11 minutes; the cause is unknown. The initial V8 startup failure's cause is likewise not established.

## Semantic risks and provisional evidence table

`provisional_66_feature_evidence.csv` contains exactly one ordered row for every retained feature. It combines family/meaning/units and availability claims from the semantics inventory with exact fit-scope quality, sampled quantiles/skewness, Fold 2 MI and rank, class-specific high-correlation counts, shortcut hypotheses and limitations. Recommendations are investigation prompts only. In particular:

- Ports and Protocol are nominal. Their MI can be meaningful under categorical encoding, but integer Spearman is inapplicable. Port identity can encode service or capture scenario; this is a hypothesis, not proof of leakage.
- Inbound is unresolved and excluded from both MI and numeric Spearman scope.
- The initial-window `-1` sentinel semantics remain provisional.
- Historical CICFlowMeter-V3 definitions/build and exact feature export times have not been established. The completed-flow contract means these experiments do not claim early-flow prediction.
- The 66-feature baseline and 16 approved exclusions are preserved; no final subset or engineered feature is approved.

## Limitations and historical exposure

This is a chunked aggregate audit and does not provide raw row records, exact joint missing-row counts, full-population empirical quantiles, or full contingency tables. No plots reconstruct unavailable raw distributions. Source timestamps' original timezone/semantics and recurring Flow ID interpretation remain unresolved. Stageout and clock observations are unresolved infrastructure issues. The historical record includes disclosed Phase 5 validation preview exposure and Fold 3 preprocessing aggregate exposure; therefore the project does not claim complete historical blindness. This task did not open Fold 3 statistical audit output, December sources, or validation feature statistics for selection.

## Reproducibility and figures

Run `python scripts/analyze_phase6_real_audit_results.py --input hpc/results/phase6/reports/dataset/phase6/phase6_audit_fold12_20261217_v8_001 --output reports/dataset/phase6/real_audit_analysis_20261218_001` in an environment with pandas and Matplotlib. The script reads only the downloaded aggregate JSON/CSV reports and the committed semantic inventory. It will refuse to overwrite an existing output directory. Numerical summaries, pair tables, MI rankings, per-file HPC performance and the 66-feature evidence table are stored alongside `analysis_provenance.json`. Figures use the Matplotlib Agg backend and are saved as 300-DPI PNG plus vector PDF. Captions and source/provenance details are in `FIGURE_CAPTIONS.md` in the output directory and `reports/figures/FIGURE_INDEX.csv`.

## Recommendations for later phases (not approvals)

1. Phase 6.4: after owner review, use the Fold 2-only evidence table to design a preregistered, fit-only feature-engineering/selection procedure. First resolve semantic/availability uncertainties and inspect exact highly correlated pairs. Compare candidates only within already approved binary training folds; do not consult held-out validation outcomes or Fold 3 statistics during this design step.
2. Phase 6.5: prepare a methodological plan for fair baseline comparisons using the unchanged 66-feature schema and frozen artifacts/splits. Model training and evaluation require separate explicit authorization and must retain existing primary validation metrics and December lock.
3. Do not implement transformations, select features, open Fold 3 statistical reports, change taxonomy, train, or evaluate until the owner has reviewed this Phase 6.3 interpretation and separately approved the next scope.

**Disposition:** Phase 6.3 audit-result analysis is documented and awaiting owner review. Phase 6 is not closed; no Phase 6.4 work or model work was started.
