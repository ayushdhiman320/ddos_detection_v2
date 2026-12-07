# Phase 6.3 final benchmark and audit execution-preparation checkpoint

**Date:** 2026-12-08  
**Decision:** D054  
**Scope:** Final synthetic benchmark tooling, target-HPC submission preparation, and real-audit execution wiring.  
**Source access:** None. Real source execution remains disabled and unauthorized.

## Owner-reported verification for v3

The owner reports that `phase6_3_adapter_v3_20261207.zip` (SHA256 `94549c830230efca5ebd5a6e9bbca5dcaf8054332788ca018edfdaf0394a2460`) passed remote checksum, ZIP integrity, and isolated extraction on HPC. The reported versions are Python 3.11.11, pandas 1.5.3, NumPy 1.26.4. Phase 5 passed 84/84, Phase 6 passed 43/43, and the combined probe passed 127/127 in 2.453 seconds with exit 0. Compilation, PBS syntax, and disabled-runner checks returned 0. This evidence applies only to v3; it does not validate later code/archive changes.

## New synthetic benchmark

Added `scripts/benchmark_phase6_3_synthetic.py`. It measures both the existing Phase 6 collector and the integrated one-pass Fold 1/Fold 2 adapter on 20,000 and 100,000 generated records, using 20,000-row chunks. The adapter uses seven generated November-named files, synthetic support references derived only from the fixture, and a synthetic preprocessing identity/median JSON created under a temporary directory. It runs the actual chunk reader, schema normalization, parser, fold routing, completed-flow containment, feature cleaner, fold-isolated collectors, fit-only stats, samplers, MI, and aggregate report serializer. Temporary fixture sources/artifact files are removed at worker exit.

Per-workload aggregate JSON/CSV include synthetic-only provenance, start/finish/total time, fixture/support setup, source stream and end-to-end time, stage timing where instrumented, MI, serializer, peak RSS, unique source rows, per-fold assigned/eligible/excluded/fit rows, source and eligible-fit throughput, sample-state capacities/realized sizes, environment and exit status. CSV contains scalar measurements for comparison; JSON retains nested per-fold and stage detail. Throughput combines unique rows with a source-traversal denominator; fit throughput counts fold-eligible rows, so the overlapping fold populations may sum above unique rows. The output is not a real-data runtime estimate. No measured research figures were created.

Added `hpc/jobs/phase6_3_synthetic_benchmark.pbs`: workq, one CPU, no GPU, 8 GiB, 30 minutes. It runs all four full workloads and places reports in a unique project-owned directory. This PBS job was not submitted.

## Real-audit runner and PBS wiring

The CLI remains code-disabled (`REAL_DATA_EXECUTION_ENABLED = False`) and refuses `--real-data` before inspecting any paths. If a separately reviewed code change enables it in the future, the CLI requires an owner-reviewed run-specific JSON matching Protocol A binary Fold 1/Fold 2, the exact seven November source names, exact data/artifact/output paths, verified Fold 2 artifact SHA256, transfer archive SHA256, reviewed commit SHA and nonexpired timezone-aware review. It checks exact Python/pandas/NumPy versions and runs filesystem free-space plus Lustre per-user soft/hard quota preflight with a 1 GiB minimum. Unknown probe output, soft-limit exhaustion/expiry or insufficient headroom fails closed. The record is a review workflow aid, not cryptographic authentication; none was generated.

Added `hpc/jobs/phase6_3_fold12_real_audit.pbs` with the existing one-CPU/no-GPU/8-GiB/eight-hour request, explicit working-directory setup, bounded progress/completion logging, and invocation of the disabled CLI. It is not to be submitted while the code gate is false or without later explicit authorization. The preparation-only PBS wrapper remains distinct.

## Local checks

- Phase 6 execution-wiring tests: **5 passed** within the combined compatibility suite.
- Combined compatibility probe: **Phase 5=84, Phase 6=48, total=132 tests passed**. It returned exit 2 as expected because local Python 3.14.6/pandas 3.1.2/NumPy 2.5.5 differs from the HPC target; this is not target-HPC compatibility evidence.
- Synthetic smoke run: **120 generated source records** for the existing collector and **120 records across the integrated two-fold adapter**; both completed and wrote synthetic-only aggregate JSON/CSV under `reports/dataset/phase6/synthetic_benchmarks/local_smoke_20261208_001/`. Adapter reports 120 unique source records traversed once and separate overlapping fold populations. On this local environment, end-to-end wall time was approximately 0.87 s for the collector and 1.36 s for the adapter; peak RSS was 82.0 and 85.6 MiB respectively. This is a tiny smoke check, not a performance benchmark or real-data runtime estimate.
- No 20k/100k full workload was run locally for this checkpoint; those are the dedicated HPC benchmark job's scope.
- `compileall` passed; all three PBS files passed local `bash -n`; `--assert-disabled` returned 0 without inspecting paths.
- The v4 archive contains 72 checked members, size 307,783 bytes, SHA256 `36b9801c997f127c66d8aaac0d30732d1a2a27e769352a1ac0b0dd954bd5ee4a`. Its builder validated CRC/integrity, unique member names, required files, and excluded unapproved CSV/data members. The v4 archive is not yet verified on target HPC. The owner-reported v3 results are not reused as v4 evidence.

## Non-actions and remaining gates

No source CSV, real fitted artifact, December data, Fold 3 statistical output, real-data benchmark, or real audit was opened or executed. No HPC job was submitted, no feature selection or model training occurred, and no frozen manifest, Phase 5 artifact, or approved statistical setting changed. No research figure was rendered. Before a source scan: transfer v4; pass target-HPC compatibility/compile/PBS/disabled-runner/smoke checks; submit and review only the synthetic benchmark; then obtain separate explicit authorization for the exact real-data run and a separately reviewed code change to enable the runner.

Detailed upload, verification, synthetic job, monitoring, result package/download and authorization instructions are in `runbooks/phase6_3_hpc_preparation_runbook_20261208.md`.
