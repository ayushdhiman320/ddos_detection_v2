# Phase 6.3 collector hardening checkpoint

**Date:** 2026-12-07
**Scope:** Synthetic-only correctness, performance, report and HPC-preparation review.
**Status:** Synthetic hardening and transfer preparation only. Real November/December execution remains unauthorized.

**Checkpoint boundary:** This is the D052 hardening record. The owner-reported transfer/test results for archive v2 and the later production-adapter implementation are documented in `phase6_3_production_adapter_checkpoint_20261207.md`; that later evidence does not mean this adapter revision has passed on target HPC.

## 1. Profiling and optimization

A local `cProfile` run on 1,000 generated rows (Python 3.14.6/pandas 3.1.2/NumPy 2.5.5, Windows) showed finalization dominated that small run: `finalize` 5.982 s; pairwise-complete Spearman 5.720 s; `average_ranks` was called 15,128 times and consumed 5.138 s. The collector's 1,000 `observe` calls consumed 0.262 s and the existing row pipeline 0.243 s. This profile includes interpreter/library imports and is a function-level synthetic profile, not an HPC estimate.

Replaced the scalar loop that assigned average ties with a stable-sort/vectorized group-boundary calculation. The exact average-midrank rule is unchanged; pairwise-complete masks and full pair-specific reranking remain unchanged. A scalar implementation test compares exact ranks across ties, random discrete values, unique values and constants. On the same generated 100,000-value continuous vector, the scalar rank routine took 0.1019 s and the vectorized version 0.0111 s (about 9.2× faster), with exactly equal output arrays. Collection timing hooks separate CSV open/header read, header normalization, schema validation, timestamp parsing, label/partition/containment routing, feature cleaning, exact aggregation and hash/bottom-k maintenance; finalization separately times distribution summaries, pairwise Spearman and MI; serialization is timed by the synthetic benchmark.

Per-row `PreparedRow` creation/routing, validation, sampling, and side counters remain. Exact moments are accumulated in bounded 2,048-row batches using vectorized Chan/Welford merges; a scalar reference test checks counts, moments, extrema, and cleaning counters across batch sizes 1, 17, and 1,024. The bottom-k sampler remains row-wise. The eight-hour resource request remains provisional; target HPC has not been benchmarked.

## 2. Generated synthetic benchmark results

Both generated primary-fold (Fold 2 manifest) fixtures included four attack labels, 12% BENIGN prevalence, continuous variation, sparse missing values, ports/protocol categories, valid zero durations, rate nonfinites, Bwd Header Length negatives, balanced two-seed MI, distribution summaries, pairwise Spearman, report generation, and temporary fixture cleanup. They are engineering smoke measurements only.

| Fixture | Collection | Collection throughput | Finalization | Serialization | Peak RSS | Sample state |
|---:|---:|---:|---:|---:|---:|---|
| 20,000 rows | 3.303 s | 6,056 eligible rows/s | 20.895 s | 0.216 s | 333.5 MiB | 20,000 natural; 17,600 attack; 2,400 BENIGN census; each attack label 4,392–4,412 |
| 100,000 rows | 17.416 s | 5,742 eligible rows/s | 44.032 s | 0.196 s | 899.7 MiB | 100,000 natural; 25,000 attack sample; 12,000 BENIGN census; four raw-label states each saturated at 16,830 for both seeds |

The 100k RSS is below 1 GiB but close to that engineering target. No larger fixture was run because it would chiefly increase bounded-sample/finalization pressure beyond the two required scales. The old 20k 76.641-second result is not a strict apples-to-apples baseline: it used a less varied two-label fixture and did not include MI. The current 20k case is a more complete, more expensive workload and its collection/finalization/serialization are reported separately. Neither local result predicts real CIC-DDoS2019 or target-HPC performance.

Observed 100k function-stage seconds: CSV open/header read 0.008; header normalization 0.0002; schema validation 0.00003; row-to-dictionary conversion 1.496; timestamp parse 0.088; label/partition/containment 1.660; cleaning 3.763; exact batched streaming aggregation 1.021; hash/bottom-k 4.444; distributions 15.726; pairwise-complete Spearman 21.783; MI encode/score 4.561. Stage values are overlapping observer/pipeline timers only where their call boundaries are nested; do not sum them as wall time. Report serialization took 0.196 s.

## 3. Statistical contract and report hardening

- Sampling priorities, UTF-8 pipe-delimited key, zero-based source data ordinal, tie-breaking, fixed seeds, sample caps and MI method remain unchanged.
- Natural distribution rows report total sample rows, per-feature finite sample count, exact population and actual fraction. Natural sample manifest reports raw-label composition. Descriptive raw-label sample size is reported separately from internal MI state size.
- MI exports two-seed rank Spearman and top-10 Jaccard, with null/status behavior for insufficient rankings; both raw and adjusted MI plus effective category counts, bin encodings/edges and pooled mass remain in the outputs. Proportional attack-label quotas approximate the conditional attack-label mixture subject to integer/capacity effects while balancing binary classes.
- Exact feature counters report total cells and explicit pre-cleaning/post-cleaning semantics. Rate-duration output includes all four rate features for every observed raw label, including explicit zero counts for intersections. Support-reference and strict primary-fold completeness gates are available; strict mode rejects missing support references, missing/invalid artifact medians, unexpected BENIGN census, incomplete MI, or unexpected balanced sample size.
- `load_verified_phase5_medians` obtains medians only via the project `load_artifact` integrity check and binds the artifact-file checksum, fitted-state and schema fingerprints, fold/manifest, resolved configuration, exact feature order, interval and containment policy. This helper is synthetic-fixture tested. It does not open or inspect any existing user artifact in this checkpoint.

## 4. Semantic inventory unit correction

Systematically reviewed all 66 unit entries. Corrected `Total Length of Fwd Packets`, `Total Length of Bwd Packets`, `Subflow Fwd Bytes`, and `Subflow Bwd Bytes` from packet/flag counts to byte-volume entries with exporter byte-layer uncertainty retained. `Average Packet Size` is now byte/payload-byte with exact exporter scale unresolved. No unsupported byte-layer definition was inferred. Existing semantic figures encode category/availability counts rather than units, so no figure needed regeneration; no research result figure was made.

## 5. Verification

- Phase 6 synthetic suite: **27 passed**.
- Phase 5 data-pipeline regression suite: **84 passed**.
- Vectorized average ranks exactly match independent scalar midranks in fixtures. Batched Chan/Welford summaries match scalar accumulation within tight floating-point tolerance and preserve exact counters. Existing same-rows/multiple-chunk test preserves counts and deterministic membership; Phase 5 regression checks pass.
- The actual local Fold 1 and Fold 2 Phase 5 artifact files were read-only checksum-checked and loaded with the existing `load_artifact` implementation; the new `load_verified_phase5_medians` helper also accepted both and returned all 66 medians with file/state/schema/config/interval/containment fingerprints. Fold 1 artifact SHA256: `a142f949c11fb95bc925acc3bf250c8a0b693d239c9066d5b84179e28d90ce8a`; Fold 2: `ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1`. Full identity hashes and measured provenance are in `hardening_verification_20261207.json`. The stored source-schema fingerprint was cross-checked against artifact metadata; no dataset CSV headers were rescanned.
- Additive infinity/zero-duration counters are excluded from `_cleaning_snapshot` used in the serialized fitted state. Tests assert the saved cleaning-counter key set remains unchanged; all 84 Phase 5 behavior/routing/fit/transform regression tests pass. Existing artifacts were read-only and unchanged.
- Compilation: `.venv-plot\\Scripts\\python.exe -m compileall -q src scripts tests` passed.
- Target HPC compatibility remains unverified until the bundled command runs there. Local version is intentionally different (Python 3.14.6/pandas 3.1.2/NumPy 2.5.5); target script must return nonzero for this environment mismatch.

## 6. Real-data execution infrastructure and blockers

`scripts/run_phase6_real_audit.py` and `hpc/jobs/phase6_3_fold12_audit_gated.pbs` are fail-closed preparation scaffolding. The code-level execution flag is false; the PBS wrapper requests one CPU, 8 GiB RAM, no GPU and eight hours, uses explicit `cd`, has no unsupported `#PBS -d`, checks compatibility, and stops before any dataset path without an owner token. Existing `df -k --output=avail`, Lustre quota and `check_storage_headroom.py` commands are positioned after the closed gate.

**Important blocker:** the source-enabled Phase 6 row adapter does not exist yet. The synthetic collector has no dataset reader. The gated PBS wrapper is not an executable audit job and must not be submitted. Before any real scan, a separately reviewed production adapter must wire the exact seven-file November allowlist, before/after source size+mtime checks, support-reference loading, verified fold-specific artifact median loading and file/config/schema/interval/containment checks, required MI and primary support assertions, aggregate provenance, and tests on synthetic rows. Then the owner must separately authorize the Fold 1/Fold 2 pass. Do not enable the code flag by environment variable. There is no Fold 3 job; Fold 3 remains after the Fold 2 decision lock and token. December stays locked.

## 7. Transfer package

The regenerated minimal archive is `hpc/transfers/phase6_3_hardening_v2_20261207.zip` (57 files, 153,686 bytes; zip integrity PASS), SHA256 `8735143bdb4c8e488318cf1c75f916af761dcfc216536710fa4a34ddd0e676df`. Sidecar: `hpc/transfers/phase6_3_hardening_v2_20261207.zip.sha256`. Transfer and extraction instructions plus HPC-only synthetic commands are in `runbooks/phase6_3_hpc_preparation_runbook_20261207.md`. No archive upload, HPC access, dependency installation, qsub or real source read occurred.
