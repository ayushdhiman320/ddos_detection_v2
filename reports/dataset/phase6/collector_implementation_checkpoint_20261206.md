# Phase 6.3 synthetic collector implementation checkpoint

**Date:** 2026-12-06  
**Scope:** Synthetic-only implementation verification for Protocol A binary.  
**Status:** Implementation and local synthetic checks complete. Real-data execution remains separately unauthorized.

## Implemented

- `src/ddos_detection_v2/data/phase6_statistics.py` adds bounded, configuration/manifest-aware aggregate statistics using the existing prepared-row and cleaning pipeline. The collector requires an explicit synthetic-fixture marker, validates November-relative path shape and fold/manifest/interval/containment identities, and has no file reader.
- The collector preserves the frozen 66-feature order and raw labels; keeps fit feature statistics isolated from validation/outer rows; tracks support, cleaning and rate/duration counters; computes vectorized exact finite moments and bounded deterministic samples; and implements sampled distribution summaries, pairwise-tie Spearman, nominal pooling and pure-NumPy binned binary MI.
- Stable BLAKE2b sampling uses the canonical UTF-8 key `seed|fold_id|relative_source_path|zero_based_data_row_ordinal`; `|` in fields, absolute/traversal paths and December paths are rejected. Deterministic collision ordering is priority, UTF-8 path bytes, then row ordinal. Samples are independent of chunk boundaries.
- Per-label state is independently bounded at up to 16,830 rows per label/seed so MI quotas do not rely on the descriptive 5,000-per-label view. MI uses exact Fold 2/Fold 3 fitted-artifact identity, approximate nonnegative first-order bias adjustment, actual bin/category counts and feature-order tie-breaking.
- Fold 3 is sequentially gated. It cannot calculate or release aggregate output without an owner-provided token matching the locked Fold 2 schema/evidence fingerprint. This is a workflow gate, not cryptographic authentication. No token is created or supplied here.
- Additive cleaner/pipeline counters expose positive and negative infinity and zero-duration undefined-rate behavior without changing cleaned values.
- `scripts/phase6_synthetic_probe.py` only runs synthetic checks and rejects a dataset-root argument. `scripts/benchmark_phase6_synthetic.py` creates/removes a temporary synthetic CSV. `scripts/check_phase6_hpc_compatibility.py` checks exact expected versions and runs tests but is prepared only; it has not run on HPC or been transferred.

## Local synthetic verification

- Synthetic suite: **22 tests passed** in 0.859 seconds.
- Compilation: `compileall` passed for the Phase 6 modules, scripts and tests.
- 20,000-row generated CIC-shaped CSV benchmark, chunk size 20,000: **76.641 seconds**, **261 rows/second**, peak process RSS **237.6 MiB**.
- Benchmark environment: Python 3.14.6, pandas 3.1.2, NumPy 2.5.5 on Windows. This is a local synthetic engineering measurement, not a real dataset performance estimate or target-HPC compatibility claim. The fixture had two attack labels and does not stress the maximum distinct-label sampler state.
- No research figures were rendered because no real measurements exist.

## Not performed / remaining gates

- No November or December source CSV was opened. No real fit, transform, feature selection, model training, HPC job, dependency installation, manifest/config/artifact mutation or research-figure rendering occurred.
- Source size/mtime stability, actual source timestamp/label/date validity, real support conservation, actual class/label sample allocations and real memory/runtime remain unmeasured and must fail closed if any checks mismatch.
- Before a real-data pass: transfer the approved code to HPC; run the compatibility script in the existing environment and confirm Python 3.11.11/pandas 1.5.3/NumPy 1.26.4; review the probe output; obtain separate explicit authorization for the Fold 1/Fold 2 November-only pass. Fold 3 requires its own post-Fold-2 locked decision token and separate authorization. December remains locked; training, feature selection and later Phase 6 execution remain outside this checkpoint.

## Local operator verification

```powershell
\.venv-plot\Scripts\python.exe scripts/phase6_synthetic_probe.py --synthetic-self-check
\.venv-plot\Scripts\python.exe -m compileall -q src/ddos_detection_v2/data scripts/phase6_synthetic_probe.py scripts/benchmark_phase6_synthetic.py scripts/check_phase6_hpc_compatibility.py tests/phase6
\.venv-plot\Scripts\python.exe scripts/benchmark_phase6_synthetic.py --rows 20000
```
