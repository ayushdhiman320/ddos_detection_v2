# Proposed Phase 6.3 — Fit-only Statistical Feature Audit Specification

**Status:** Statistical contract/settings accepted with synthetic-verification corrections recorded below. Synthetic-only collector implementation is authorized. Real November source execution remains separately gated.
**Scope:** Protocol A binary; exact 66-feature baseline; November source allowlist only after separate approval.
**Prepared:** 2026-12-05

This specification operationalizes the Phase 6.2 semantics audit. Synthetic fixtures may be used to implement and verify the collector. It does not authorize real source reads or fits/transforms, feature engineering/selection, model training, December access, or HPC submission. Synthetic benchmark measurements are implementation checks, not dataset findings.

## 1. Non-negotiable boundaries

1. Read only the seven November 3 source files named by the frozen Protocol A manifests and the existing project allowlist. Do not open December source files.
2. Use the exact 66 ordered columns in `configs/data/protocol_a_binary.json`; retain raw labels and the approved binary mapping. Preserve all existing cleaning rules, dual-scenario completed-flow containment, frozen interval manifests, and independent fold-specific Phase 5 artifacts.
3. Fit/measure only on each fold's eligible inner-fit rows. Validation and outer-diagnostic rows may be routed and counted for conservation only; never calculate feature statistics, bins, medians, correlations, MI, or samples from them.
4. Do not change the outer assignment, split, feature list, cleaning, artifact, or scaler. Do not drop rows because of missing/undefined rate values. Do not add sentinel/missingness indicator features, clipping, or new transformations.
5. Fold 1 is descriptive stress evidence only. Fold 2 and Fold 3 are primary. Natural validation prevalence remains untouched for future evaluation; no balanced audit statistic is a prevalence or performance estimate.
6. Report raw-label support separately from binary class support. Preserve recurring Flow IDs only as prior screening evidence; do not use IDs as sample keys or claim event independence.
7. Write only compact aggregate tables, JSON, provenance, and figures under versioned project report/figure paths. No row-level sample, IP, Flow ID, or private transformed observations may enter Git or public reports.

## 2. Required reconciliation and exact counters

For each fold and each assigned partition (`fit`, `validation`, `outer_diagnostic` where present), report assigned rows, containment exclusions by unique primary reason and secondary reason counters, eligible rows, binary BENIGN/ATTACK counts, and raw-label counts. Reconcile against the accepted Phase 5 completed-flow support audit and frozen manifests. Check source metadata stability (size/mtime as supported by the existing contract), expected date, timestamp parse status, unknown labels, and conservation. Any mismatch, unexpected timestamp/date, or source instability fails closed.

For each fold's eligible **fit** population, and separately for binary class and raw label where applicable, count:

- total rows; BENIGN and ATTACK; each exact raw label;
- rows assigned, excluded, eligible, and conservation residual;
- feature cells total, finite, missing, nonnumeric-to-missing, and positive/negative infinity counts before the final missing mask;
- negative counts for each feature; `-1` counts separately for both initial-window features;
- unique rows with any missing feature (count rows once, not one per missing cell);
- zero and invalid duration counts; zero-duration intersections with missing/nonfinite values for each of Flow Bytes/s, Flow Packets/s, Fwd Packets/s and Bwd Packets/s;
- unique exclusion counts and class/raw-label support after dual-scenario containment.

Apply the existing cleaner in exact order. In particular, only `Flow Bytes/s` and `Flow Packets/s` receive their approved zero-duration undefined-rate rule; `Fwd Packets/s` and `Bwd Packets/s` retain generic nonfinite handling. `Bwd Header Length < 0` becomes missing. The initial-window `-1` remains a valid retained baseline value. A valid zero duration is retained. Keep nonnumeric conversion and infinity counters distinguishable even when they overlap the final missing count.

For each feature on each eligible fit population, produce exact streaming finite count, missing count, minimum, maximum, mean, and population variance (float64 Welford/Chan accumulation). Means and moments describe the approved cleaned finite value before imputation; list the handling of approved negative-to-missing values. Count exact zeros and negatives. Add an exact or clearly labeled approximate distinct count only if the implementation is reliable; no such count is required for correctness. Median is the already accepted, fold-specific fit artifact parameter and must be reported by artifact fingerprint, not refitted or silently replaced.

## 3. Deterministic samples and distribution summaries

Use primary seed `20261205` and seed-sensitivity replicate `20261206`. For row sampling, compute a stable 64-bit BLAKE2b priority from UTF-8 bytes of `seed|fold_id|relative_source_path|zero_based_data_row_ordinal`; retain bottom-k (lowest hash priorities) within the declared population/stratum. The row ordinal is the data-record ordinal after the header, not a dataframe index. Sampling is independent of chunk boundaries and does not include labels in the hash input. Strata select the eligible population; never select based on feature values. The canonical key is the four fields joined with literal `|` in the order shown, UTF-8 encoded. Fields containing `|`, absolute paths, parent traversal, and paths outside the November allowlist are rejected. Hash collisions are ordered by priority, UTF-8 relative-path bytes, then zero-based ordinal.

### Natural-population sample

- Uniform bottom-k sample up to 100,000 rows per fold from eligible fit rows, including Fold 1. If a fold has fewer rows, retain all.
- Report eligible N, sampled n, sampling fraction, seed, and raw-label/class composition. Use this sample only for descriptive empirical quantiles/skewness and natural-population charts; do not call estimates exact.
- Fold 1 is a small descriptive population, not a selection-training population.

### Class-conditional sample

- BENIGN: retain all eligible BENIGN fit rows (expected maxima from Phase 5: Fold 2 12,047; Fold 3 16,830).
- ATTACK: uniform bottom-k up to 25,000 eligible ATTACK rows per fold; retain all if fewer. Fold 1 has only 1,298 fit ATTACK rows and is descriptive only.
- Compute class-conditional distribution/correlation summaries separately; show the sampled n and exact eligible N. Do not combine these equalized samples into a natural-population estimate.

### Raw-label stratified sample

- For each raw attack label within each fit fold, retain a deterministic bottom-k sample up to 5,000 rows. If support is smaller, retain all. BENIGN remains its own class stratum and is reported separately.
- To support MI quotas without treating the descriptive 5,000-per-label sample as sufficient, maintain an independent per-attack-label bottom-k state with capacity up to 16,830 rows per label and seed (the maximum approved Fold 3 BENIGN census). Derive the descriptive 5,000-per-label view from that state. Realized selected count is limited by eligible support and the MI allocation.
- For the balanced MI attack quota `Q`, allocate integer quota over observed attack labels proportional to their eligible fit support: floor `Q * n_label / N_attack`, then distribute remaining rows by descending fractional remainder, ties by raw-label UTF-8 byte order. If any quota exceeds label support, cap at support and repeat the largest-remainder allocation over remaining capacity until `Q` is met or all attack rows are exhausted. Within each label use the same bottom-k hash rule.
- Record label support, quota, selected sample count, hash seed and allocation rule. Proportional allocation approximates the eligible attack-label conditional mixture subject to integer rounding and capacity redistribution, while preserving an overall equal BENIGN/ATTACK MI prior. Report realized quotas; do not call this an exact mixture match or a natural-prevalence sample.

### Quantiles and skewness

On each sample and feature, report empirical Type-7 linear-interpolation quantiles at p01, p05, p25, p50, p75, p95 and p99; exact min/max remain from streaming statistics. Do not report sampled p00/p100 as exact extrema. Estimate adjusted Fisher-Pearson sample skewness from finite sample values: `G1 = sqrt(n*(n-1))/(n-2) * m3/(m2**1.5)`, where `m2` and `m3` are sample central moments using divisor `n`; report null when `n < 3` or variance is zero. Label all sample quantiles/skewness as approximate empirical summaries, with n and seed.

### Near-constant diagnostic

Use exact streaming fit-only population variance. Flag a feature for review if `sqrt(var_pop) <= 1e-6 * max(1, abs(mean))`, or if the Type-7 sample IQR is zero. Report both flags and the exact observed finite support count. This is a diagnostic cue only: it does not automatically remove a feature or change the baseline.

## 4. Spearman dependence audit

Ports, Protocol, and unresolved `Inbound` are nominal and excluded from numeric Spearman analysis. For other numeric features, compute average-tie ranks and Pearson correlation of ranks on pairwise-complete finite observations; do not impute or add missingness indicators for correlation. Report the pairwise-valid `n` for every pair and mark correlations with `n < 100` as insufficient rather than interpreting them.

Calculate separate BENIGN and ATTACK correlation matrices from the corresponding class-conditional samples. Use pairwise complete rows; identify the sample and pairwise n. Do not compute a mixed-class correlation as primary evidence because fold attack-label mixtures differ. `abs(rho) >= 0.95` flags a pair/cluster for investigation only. No correlation threshold removes or excludes a feature.

## 5. Mutual information contract

MI is a fit-only binary relevance ranking diagnostic, not a predictive model, feature approval, or performance estimate. Compute only for Fold 2 and Fold 3. Fold 1 receives descriptive summaries but no selector ranking. Use all eligible BENIGN fit rows and an equal number of ATTACK fit rows, capped by available support:

- Fold 2: up to 12,047 BENIGN + 12,047 ATTACK.
- Fold 3: up to 16,830 BENIGN + 16,830 ATTACK.

These counts use the accepted Phase 5 fit supports as maxima; verify support and containment references before the future run. The balanced prior changes class prevalence and attack-label mixture; report the exact per-label attack allocation and never present MI sample statistics as natural-prevalence findings.

Use a pure NumPy discrete plug-in estimator so the previously inspected HPC environment does not require scikit-learn. Compute `I(X;Y) = sum_xy (n_xy/N) * ln(n_xy*N/(n_x*n_y))` in nats from nonzero cells. Report raw plug-in MI and the nonnegative-clamped, first-order Miller–Madow-style approximation `max(0, I - (Kx-1)*(Ky-1)/(2*N))`; this is an approximate bias adjustment, not an exact or universally unbiased estimator. Report effective observed category counts `Kx`, `Ky`, N and correction. Limitations are material for sparse/high-cardinality tables, small supports, and tables with many empty cells. Missing values are median-imputed using the existing fold artifact before binning; duplicate quantile edges collapse, empty bins are discarded, and category counts/pooled mass are retained. Ranking ties follow frozen config feature order.

Feature handling, fitted only using the balanced fit sample for bin edges:

- **Nominal ports:** categorical identity only. Within the balanced sample, keep the 64 most frequent values meeting frequency >=50; order ties by ascending integer category; map remaining values to `OTHER`. Record levels and pooled mass in aggregate metadata, not row data.
- **Protocol and verified small-cardinality discrete values:** preserve categories. Treat numerical integer features with at most 32 observed levels in the balanced sample as discrete, except ports; frequencies determine levels without using labels.
- **Continuous or higher-cardinality numeric values:** use at most 16 equal-frequency bins. Derive Type-7 quantile cutpoints from that feature's nonmissing balanced fit sample, collapse repeated edges, and assign by `searchsorted(interior_edges, value, side="right")`. Report actual bins and collapsed edges. A missing feature value is first transformed by that fold's existing Phase 5 fit-only median artifact. No missingness indicator is added.
- **Inbound:** omit from MI until semantics and encoding are verified; do not infer its type from sample values.
- For all features, discard empty bins before calculating category counts. No validation, outer, December, or Fold 3 value may determine Fold 2 bins or ranking.

Run the full balanced sample with seed `20261205` and repeat the sampling/allocation with seed `20261206`, keeping sample size and all estimator settings fixed. Report both MI values, rank Spearman correlation across the two seed rankings, and top-10 Jaccard overlap for each primary fold. This is the sole prespecified seed sensitivity; no repeated tuning or best-seed selection.

## 6. Cross-fold evidence-release and decision gate

The shared reduced schema, if later considered, must be defined from Fold 2 inner-fit evidence only. Before any Fold 2 validation outcome or Fold 3 statistics/rankings are opened:

1. Complete and review the Fold 2-only semantic/statistical evidence and candidate decision procedure.
2. Record the chosen shared schema/config (or explicitly retain all 66), version it, and compute a content fingerprint.
3. Lock the decision and its rationale in an owner-reviewed record. This is the release token for Fold 3 summaries.
4. Only after that lock may Fold 3 ranking/statistical summaries be released for descriptive stability analysis. They cannot revise the Fold 2 decision. Fold 1 remains separate stress evidence.

The initial collector uses the conservative sequential plan: produce Fold 1/Fold 2 outputs first; review and lock the Fold 2 shared-schema decision; then obtain an owner release token and separate authorization for a Fold 3-only pass. The Fold 3 collector validates a token containing the locked decision schema and evidence fingerprint before calculation or output. This is a workflow evidence gate, not cryptographic owner authentication. No Fold 3 value may influence a Fold 2 choice. Synthetic verification checks absent, malformed, and mismatched tokens. No Fold 3 report, index entry, or aggregate value is written or printed before the gate passes.

Previously reviewed Phase 5 validation previews were deterministic source-order prefixes and nonrepresentative. That prior exposure must be disclosed. No claim of total validation blindness is allowed, and no further validation-driven feature decision is allowed.

## 7. Numerical deliverables and provenance

Version outputs by unique run ID under `reports/dataset/phase6/`, with figures under the Phase 6 visualization paths. At minimum retain:

1. `support_conservation.csv`: fold, partition, binary class, raw label, assigned/excluded/eligible counts, and reconciliation status.
2. `feature_quality_exact.csv`: fold, class/raw-label scope, feature index/name, total cells, finite/missing/missing-token/nonnumeric/nonfinite/signed-infinity/negative/zero/sentinel counters, exact min/max/mean/population variance, and support. Counts are exact integers; float64 moment parity uses documented tolerances. Counter definitions identify pre-cleaning and post-cleaning meanings and possible overlaps.
3. `rate_duration_audit.csv`: per fold/class/raw-label and all four rate features, duration-zero rows and intersections for cleaned missing, raw missing token, nonnumeric, nonfinite/signed infinity, and finite values made undefined under the approved zero-duration rule; emit zero counts explicitly.
4. `sample_manifest.json`: seeds, hash algorithm/string schema, sample sizes, population sizes, class/raw-label allocations, source allowlist identifiers, artifact/split/containment fingerprints, and software versions.
5. `feature_distribution_sampled.csv`: Type-7 quantiles, skewness, near-constant flags, total sample rows, per-feature finite sample rows, eligible population, actual sampling fraction, seed and scope.
6. `spearman_pairwise.csv`: feature pair/order, class, rho, pairwise-valid n, sample seed and insufficient-support status.
7. `mi_balanced_fit_only.csv`: per fold/feature raw/adjusted MI, ranks, binning/type/cardinalities/effective category counts/bin edges/pooled mass, sample/seed details, and realized attack-label quotas. A separate two-seed record reports rank Spearman and top-10 Jaccard, with null/insufficient statuses. Medians are copied only from a verified artifact and reported with artifact-file/state/schema/config/interval/containment fingerprints. Internal MI state capacity is separate from descriptive raw-label sample size.
8. `run_provenance.json` and `AUDIT_INTERPRETATION.md`: command/config hashes, input paths/size/mtime evidence, scripts/versions, Python/pandas/NumPy versions, start/end/runtime, resource use, source stability, exit status, limitations and all conservation outcomes.
9. Figures only after numerical reports pass review; each figure must have backing CSV/JSON and a provenance/caption record. Do not render measured plots before results exist.

Do not export sampled row values or row IDs. A restricted in-memory sample may support exact deterministic sample calculations during the process; discard it after aggregate products have been validated. Hash priorities and allocation diagnostics are enough to reproduce sample membership from source if later authorized; no private sample artifact is needed.

## 8. Collector design, parity tests, and dependencies

Proposed collector: a future chunked 20,000-row reader using Python 3.11, pandas 1.5.3 and NumPy 1.26.4 from the previously inspected HPC environment; one CPU, no GPU, memory ceiling/request 8 GiB. Do not install packages. Scoring/MI routines should use NumPy only; CSV routing and feature conversion use the existing pandas-compatible pipeline. The previously inspected environment did not have scikit-learn, so do not depend on it. Local bounded aggregate/table visualization can use the existing plotting environment after results exist. Recheck exact Python/pandas/NumPy versions with a synthetic compatibility probe on the target host before any approved source read; previous environment facts are historical, not guaranteed current.

**Implementation status (D053):** The fold-isolated collector still defaults to `synthetic_fixture: true` and contains no source-path reader. The separate `phase6_source_adapter.py` connects the existing shared Phase 5 reader, cleaner, routing, completed-flow containment, and frozen manifests to independent Fold 1/Fold 2 collectors in one bounded source traversal. It verifies the exact seven-file November allowlist and source size/mtime before and after traversal, and does not pass validation feature values into that fold's statistics. Fold 2 medians are loaded only with the integrity-checked project artifact loader and exact fold, manifest, resolved-config, ordered-feature, source-schema, interval and containment comparisons. The approved support JSON references are reconciled with the checksummed Phase 5 aggregate support report; assigned, eligible, excluded, binary-class and raw-label counts must match. The code-level CLI execution flag remains false. This adapter revision has only synthetic-fixture verification and has not been run on the real dataset or on target HPC. See `reports/dataset/phase6/phase6_3_production_adapter_checkpoint_20261207.md`.

Before any real source execution, synthetic verification must include:

- scalar-reference parity for current single-fold routing, assignment, two-scenario containment, cleaner outputs, and class/raw-label counters;
- exact half-open endpoints, embargo boundaries, zero and invalid durations, both start/completion containment scenarios, excluded-row uniqueness and overlap reasons;
- chunk-size invariance for all counts, streaming moments, row hashes and bottom-k sample membership;
- correct per-fold schema order, raw-label preservation, binary targets, zero-duration rate rules, Bwd Header Length negative mask, and preserved `-1` windows;
- exact conservation, unknown/malformed inputs fail closed, source files never opened for write, and no validation/outer values enter any statistic;
- deterministic sample allocations and Type-7 quantiles; Spearman pairwise n and average-tie behavior;
- pure-NumPy MI against hand-calculated contingency fixtures, category pooling, duplicate quantile-edge collapse and empty categories;
- output-release gate rejecting absent/wrong Fold 2 schema fingerprints and a synthetic demonstration that Fold 3 outputs cannot be opened before release;
- synthetic memory/runtime smoke benchmark and Python 3.11/pandas 1.5.3/NumPy 1.26.4 compatibility.

If multi-fold parity or evidence-release controls fail, do not weaken the boundary. Use the sequential fallback, rerun all relevant synthetic checks, and have the revised runtime/resource estimate approved.

## 9. Resource and runtime planning

Use one CPU, no GPU, 8 GiB requested memory, 8-hour walltime ceiling, and 20,000-row chunks unless a target-HPC synthetic benchmark demonstrates the need to revise these values before source access. This audit streams exact counters/moments and keeps only bounded numeric samples. A 100,000 × 66 float64 natural sample is about 53 MB; class/raw-label/MI samples are reusable bounded arrays, not full dataset copies. Budget memory for pandas chunks, ranks/binning workspaces and process overhead; record actual peak RSS. A conservative design target is below 1 GiB for the sample/aggregate arrays and below the 8 GiB job request including library/chunk overhead; this is an engineering target, not a measurement.

Planning estimate, not a promise: one verified combined scan approximately 15–60 minutes based on prior Phase 5 one-fold scan durations plus unmeasured added statistics; a sequential evidence-release fallback may need approximately 30–120 minutes (Fold 1/2 then Fold 3), with a three-independent-pass fallback estimated up to 45–180 minutes. Queue wait is additional. Benchmark on synthetic inputs only before source execution. Use the existing Lustre quota and filesystem preflight from the accepted runbook; keep outputs compact and never copy datasets or row samples.

## 10. Approval required before Phase 6.3

The owner request authorizes synthetic-only implementation and verification of this corrected contract and its production adapter; it does not authorize November CSV reads or measurements. The owner reports that the prior v2 hardening archive passed target-HPC checksum, ZIP, software-version, compilation and PBS-syntax checks and that the Phase 5/Phase 6 suites passed when run separately; the combined wrapper failed discovery. These results apply to v2 only. Before any real run, transfer this updated archive, run the corrected probe and adapter integration suite on target HPC without installing dependencies, confirm software versions, review results, and obtain separate explicit owner authorization for the Fold 1/Fold 2 source audit. Keep the Fold 3 sequential release gate. Do not read December CSVs, fit/transform real rows, select features, train models, or proceed to Phase 6.4–6.6 execution without their separate gates.
