# Phase 6.4 implementation and synthetic verification

The owner accepted and closed Phase 6.3 at the reviewed correction checkpoint `16fb23782ad209719e293727ecfa133f8dbe6a1e`. The real audit and its corrected outputs were preserved. Phase 6.4 implements six candidates and verifies them on generated fixtures only. Candidate approval, feature selection, full schema freeze, and real-data execution remain separate decisions.

## Implementation

| Component | Responsibility |
|---|---|
| `src/ddos_detection_v2/data/phase64_features.py` | Float64 formulas, exclusive reason codes, overlapping diagnostics, fold-bound positive log scales, and a separate provisional 70-column representation |
| `src/ddos_detection_v2/data/phase64_assessment.py` | Reuses Phase 5 schema, cleaning, timestamp routing and containment, and V8 bottom-k sampling, largest-remainder allocation, Spearman and MI. Pins the Fold 2 inputs, reconciles support, and writes versioned aggregates. |
| `scripts/run_phase64_assessment.py` | Generates and grades an independent fixture with known boundary dispositions. The real entry rejects before path access. |
| `scripts/plot_phase64_assessment.py` | Optional renderer for completed synthetic aggregate results with numeric backing, captions and source hashes |
| `tests/phase64/test_phase64.py` | Formula, validity, overflow, isolation, matched MI, chunk invariance, guard, provenance and figure regressions |
| `hpc/jobs/phase64_fold2_assessment.pbs` | Prepared workq resource request and closed-gate check. Submission is outside this checkpoint. |

The log candidates replace `Flow Duration` and `Total Length of Bwd Packets` with `log1p(x / s)` in a separate configuration. Scale is the Type-7 median of at least 100 finite positive observations in the natural sample. Seed 20261205 determines the reference scale used for both evaluations. Seed 20261206 gives an independent scale diagnostic. Sparse or invalid scales defer the candidate without a divisor fallback. The code rejects cross-fold or cross-candidate scale reuse. These scale diagnostics are aggregate research evidence.

The four appended features are forward packet share, forward byte share, signed directional mean-packet-size asymmetry, and whole-flow IAT standard deviation divided by mean. Exact input names and formulas are in the candidate registry. Pre-imputation missingness propagates. Packet counts must be finite, nonnegative and integer-valued at Float64 precision. Shares with zero total are missing. The asymmetry keeps values in [-1, 1] and marks one-sided directions missing. IAT variability requires positive mean, nonnegative standard deviation, and at least three packets. The directional IAT variants produce support-screen counters only. Candidate values are never clipped. Domain checks cannot recover the original integer representation if a CSV value is already beyond Float64's exact integer range.

## Single traversal and assessment scope

The fixture adapter uses the exact November inventory, verified shared schema and one row traversal. Shared routing records every disposition. Only eligible inner-fit records enter feature statistics. The baseline config, registry, support reference and Fold 2 split are pinned by SHA256 after CRLF-to-LF normalization for portable Git checkouts. Provenance includes the actual file hashes too. The approved Fold 2 support and 3,570/1,309/6,819/349 attack quotas are verified independently with the largest-remainder allocator. Generated fixture runs separately reconcile their own known populations and compute their own balanced quotas.

Each seed has a 100,000-row natural cap, BENIGN census capped at the verified 12,047, and a 25,000-row ATTACK cap. Raw attack-label descriptive summaries use up to 5,000 rows per label. Per-label heaps may retain up to 12,047 projected vectors in memory so the same heaps can also supply balanced MI. Sampling uses physical source ordinals minus the CSV header offset, independently of read chunk size. The existing CSV reader still normalizes the complete schema. The assessment retains only relevant feature columns, typed sample vectors and bounded batch state. Source keys and row samples remain in memory and are absent from outputs.

Exact quality tables distinguish primary row dispositions from overlapping flags, including nonfinite values mapped to missing by shared cleaning. They report all-fit, binary-class and raw-label counts. For log candidates, exact counts cover input eligibility and sampled outputs report post-transform outcomes. Before/after distribution comparisons use matching candidate-valid observations. Spearman preserves signed rho, finite N and undefined status. MI compares each candidate and its original input comparators on a single common complete-case subset of the balanced sample. It records original and retained class support, prevalence, target entropy, encoding, raw MI, adjustment and adjusted MI. The implementation has no imputation sensitivity mode.

Output schemas, checksums and failure state are verified by tests. A run with an existing output directory refuses to overwrite it. The optional renderer checks aggregate schema and digest and marks synthetic evidence in its title. Test figures are temporary and do not enter the global research index.

## Verification and limits

The local verification ran 84 Phase 5, 77 Phase 6 release, 8 prior aggregate analysis and 19 Phase 6.4 tests. Python compilation and local PBS shell syntax checks passed. [Synthetic benchmark metrics](phase64_local_synthetic_benchmark_v1.json) record two separate Windows processes at 20,000 and 170,000 generated rows with 20,000-row chunks, including fixture time, collection, finalization and peak working set. The larger fixture exercises the ATTACK cap but does not saturate every sample budget or reproduce actual disk throughput, class proportions, invalidity, or job runtime. Target compatibility and headroom are unverified.

Exporter direction, byte accounting, IAT gap counting and zero conventions remain unresolved. Fitted scales are fold-specific. A monotonic log can improve conditioning while preserving Spearman and approximately preserving equal-frequency MI. These statistics do not establish prediction gains or justify automatic selection. The real entry and lower-level source adapter remain closed to real data. No source CSV, December data, or Fold 3 statistical output was opened. No production preprocessing artifact was fitted and no model has been trained.

See the [HPC preparation runbook](../../../runbooks/phase64_fold2_assessment_runbook.md). Wait for owner review before any real-data activation or execution.

## Subsequent checkpoint

[D063 preflight checkpoint](PHASE6_4_PREFLIGHT_CHECKPOINT.md) documents the expanded targeted comparisons, revised pairwise MI populations, exact log diagnostics, membership hashes, and the prepared disabled real pathway. This document records the preceding implementation checkpoint.
