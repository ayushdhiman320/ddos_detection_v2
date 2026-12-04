# Local verification for the frozen-manifest and Fold 2 preparation revision

Date: 2026-12-04

## Results

- Full `tests/data_pipeline` suite: **70 passed**.
- `scripts/check_phase5_hpc_compatibility.py`: **PASS** on the synthetic seven-file fixture and full 70-test suite.
- `python -m compileall -q src scripts tests/data_pipeline`: passed.
- `scripts/plot_preprocessing_fit_report.py --help`: loaded successfully in `.venv-plot`; no figures were generated.
- Frozen-manifest tests load all three approved manifests, preserve the accepted intervals, verify unique fold IDs/fingerprints, confirm Phase 9/deployment flags remain false, and reject tampered fingerprints.
- Support-reference synthetic tests pass and fail closed on mismatched counts or fold IDs.
- Single-pass scaling tests confirm standard population variance after median imputation and one row-factory traversal for standard and robust scalers.

Local environment: Python 3.14.6, pandas 3.1.2, NumPy 2.5.5, Windows. No source dataset CSV was opened, no real preprocessing fit or transformation was run, no model was trained, and no HPC job was submitted.

## Shell syntax check

The local Git Bash invocation failed before reading the PBS file with an MSYS `NtCreateDirectoryObject ... 0xC0000022` environment error. This is not evidence of a syntax error in the PBS script. The transfer runbook requires `bash -n hpc/jobs/phase5_preprocessing_fit_fold2.pbs` on HPC before submission. The scheduler syntax retains no `#PBS -d` directive and includes explicit `cd "$PROJECT"`.

## HPC compatibility status

The operator-supplied HPC PASS for commit `e0895e2` is recorded in `hpc_containment_verification_20261204.md`. It does not cover this newer code. Run the synthetic compatibility checker and compileall from the current transfer bundle on HPC before the Fold 2 job.

## Quota preflight correction verification — 2026-12-04

- Full synthetic suite after the quota-parser addition: **80 passed** using `.venv-plot` (Python 3.14.6, pandas 3.1.2, NumPy 2.5.5).
- `scripts/check_phase5_hpc_compatibility.py`: **PASS** locally; it ran the synthetic fixture and all 80 tests. No real CSV files were opened.
- `python -m compileall -q src scripts tests/data_pipeline`: passed.
- `scripts/check_storage_headroom.py` passed a synthetic CLI invocation using fixture text in environment variables; filesystem availability and per-user Lustre quota were reported separately.
- The new parser fixtures cover standard quota columns, soft limit at/exceeded, active/expired grace, hard limit, unlimited limits, filesystem headroom, malformed/ambiguous rows and unknown grace values.
- Local `bash -n hpc/jobs/phase5_preprocessing_fit_fold2.pbs` could not start Git Bash because MSYS failed with `NtCreateDirectoryObject ... 0xC0000022` before parsing the file. This does not establish shell syntax success or failure. Run `bash -n` on HPC before submission.

This local environment does not establish the target HPC's `df` or `lfs quota` output shape. The job logs both read-only probes and fails closed unless the current output matches the tested labeled layout and provides at least 1 GiB under both applicable limits. No real-data fit, transformation, model training, December access, or HPC submission occurred.
