# Phase 5 synthetic compatibility verification on HPC

**Evidence received:** 2026-12-04, operator-provided terminal output and review attachment. Codex did not independently access the HPC or rerun the command.

## Reported verification

- Tested project commit: `e0895e2a709eb44d1509c04fae63c86fe81315d0`
- Python: 3.11.11
- pandas: 1.5.3
- NumPy: 1.26.4
- Synthetic suite: 63 tests passed in 0.194 seconds.
- `scripts/check_phase5_hpc_compatibility.py`: PASS.
- `python -m compileall -q src scripts tests/data_pipeline`: completed without errors.
- Reported coverage: vector/scalar nanosecond parity, exact interval boundaries, loader/audit parity, fit/transform eligibility, artifact fingerprints, chunk invariance, December rejection and pending-manifest rejection.
- The verification read no real dataset files, did not fit preprocessing, train a model, or submit an HPC job.

The operator supplied SHA256 `2297b8d8659790bb12444ae00a928434391abb74d5bd0b2e9672e8187690c130` for the archive used by that HPC run. The corresponding local archive identity was not independently verified, so no local/remote archive-hash match is claimed.

## Scope and limitation

This evidence verifies commit `e0895e2`; it predates the versioned `approved_frozen` manifests, the independent support-reference fail-closed check, the single-pass imputation/scaling optimization and the Fold 2 PBS preparation in the current revision. The expanded local suite now covers those additions, but the updated transfer archive must be uploaded and its synthetic compatibility check rerun on HPC before submitting the Fold 2 fit job.

This probe covers software behavior on synthetic fixtures only. It does not establish full-data runtime, memory, quota adequacy or source-file stability. It authorizes no Phase 9 sequence implementation, deployment availability, Protocol B, December access, or model training.
