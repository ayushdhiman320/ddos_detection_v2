# Phase 5 completed-flow containment implementation checkpoint

**Scope:** Protocol A binary preprocessing only. This checkpoint documents implementation readiness; it does not approve a gate, activate a manifest, or authorize a real-data fit.

## What changed

- Added a shared timestamp parser and completed-flow predicate in `src/ddos_detection_v2/data/timestamps.py` and `containment.py`. Timestamps are parsed consistently as UTC nanoseconds; durations are interpreted as microseconds, checked for finite nonnegative values, and converted with a defined nanosecond rounding rule. The predicate preserves zero-duration rows and uses the exact half-open interval selected by timestamp routing.
- Updated `PartitionPlan` and the prepared-row loader to route first, then apply the two audited timestamp scenarios, with embargo, unknown-label, invalid timestamp/duration, unexpected-date and outside-interval rows recorded as ineligible.
- Added aggregate `EligibilityAccumulator` reports by fold, partition, binary class, raw label, disposition and reason. Reports retain no feature vectors or row identifiers and include row/class/raw-label/disposition/reason conservation.
- `fit_preprocessor` requires the matching Protocol A plan and uses only eligible `inner_fit` rows in median imputation and standard/robust scaler passes. Validation and opt-in outer diagnostic transformations require the same fold's artifact, current containment policy and interval fingerprint. Raw labels and metadata do not enter the feature matrix.
- Artifact metadata records containment policy version/hash, exact interval fingerprint and the aggregate eligibility report hash. Existing Protocol A cleaning and the 66 approved candidate features are unchanged.
- Updated the audit implementation to share timestamp parsing and containment logic. Vectorized audit and loader results agree on the synthetic fixtures; measured audit reports and original datasets were not modified.

## Verification

- Full synthetic suite: **63 tests passed** locally using `.venv-plot` (Python 3.14.6, pandas 3.1.2, NumPy 2.5.5).
- `scripts/check_phase5_hpc_compatibility.py`: passed locally. It builds a synthetic audit fixture and runs the full data-pipeline suite.
- Compilation checks are part of the release verification. The local probe is not a substitute for running under the target HPC stack. The required target environment is Python 3.11, pandas 1.5.3 and NumPy 1.26.4; this check remains outstanding.
- No source CSV was accessed, no preprocessing fit or transform was run on real data, no feature selection or training occurred, December remained unopened, and no HPC job was submitted.

## Measured report expectations for a future first fit

These are references from completed aggregate audit `completed_flow_support_50289.mgmt01`, not hardcoded output values. Fit and validation populations are fold-specific and may overlap across rolling folds. Do not sum across folds as globally unique records.

| Fold | Fit rows expected eligible | Validation rows expected eligible | Fit + validation boundary exclusions |
|---|---:|---:|---:|
| F1 stress | 5,144 | 5,764,646 | 33 |
| F2 primary | 6,473,810 | 5,091,667 | 688 |
| F3 primary | 14,555,464 | 4,890,145 | 726 |

The November outer tail has 7,774 diagnostic-contained rows and 5 exclusions, but is excluded unless explicitly requested and must never be used for model selection. Expected counts are verification references only; a future real run must calculate and report observed counts independently.

## Evidence figures

Five figures based only on saved aggregate audit reports are available in `reports/figures/phase5_preprocessing/20261204_support_audit_002/` as 300-DPI PNG, PDF and SVG. Their numerical source tables, captions and provenance are in `reports/figures/data/20261204_support_audit_002/`. `FIGURE_INDEX.csv` marks this corrected version as pilot and the earlier `20261204_support_audit_001` as superseded. No new source-data scan was used for plotting.

## Remaining limitations and gates

- Source timestamp timezone and CICFlowMeter export-time semantics remain unresolved. The two-scenario containment policy is conservative; it does not establish statistical independence or Flow ID disjointness.
- Run the synthetic compatibility probe in the actual HPC environment before any source-data fit. This is a compatibility prerequisite, not a new dataset audit.
- Review this checkpoint and code, then explicitly approve activation of the **Phase 5 `completed_flow_row_boundary_reviewed` gate only** before a real-data fit. Do not set approval flags or freeze manifests as part of this checkpoint.
- Phase 9 sequence implementation/validation and deployment feature-availability gates remain independent and false. Protocol B remains inactive; December source data remains locked.

## HPC synthetic compatibility commands

Run from the project root on HPC; this checker uses synthetic fixtures only and does not read the real dataset:

```bash
cd /home/richa.kumari/ayushminor/ddos_detection_v2
export PYTHONPATH=src
PYTHON=/home/soft/anaconda3/envs/pandas1.5.3/bin/python
"$PYTHON" scripts/check_phase5_hpc_compatibility.py
"$PYTHON" -m py_compile scripts/audit_completed_flow_support.py scripts/prepare_dataset.py scripts/check_phase5_hpc_compatibility.py src/ddos_detection_v2/data/containment.py src/ddos_detection_v2/data/timestamps.py src/ddos_detection_v2/data/eligibility.py src/ddos_detection_v2/data/partitions.py src/ddos_detection_v2/data/pipeline.py src/ddos_detection_v2/data/preprocessing.py src/ddos_detection_v2/data/artifacts.py src/ddos_detection_v2/data/support_audit.py
```

Save the command output under a new project-owned verification report before using this environment for a future source-data operation.

## Historical first-fit execution planning — superseded by D045

The initial illustrative fit command in this checkpoint predates the frozen manifests, support-reference guard and independent report-directory requirement. Do not use that old command. The owner subsequently approved the Phase 5 row gate and froze the folds. The current Fold 2 job, including all required CLI arguments and runtime checks, is `hpc/jobs/phase5_preprocessing_fit_fold2.pbs`; transfer, synthetic HPC verification, exact operator commands and resource requirements are documented in `reports/dataset/phase5/frozen_binary_split_and_fold2_fit_plan_20261204.md`. The job remains unsubmitted and must not be submitted until the updated archive passes HPC synthetic verification.

## Owner approval and freeze addendum — 2026-12-04

This checkpoint's earlier next-approval text is superseded by D045. The owner explicitly activated the Phase 5 row-boundary gate and approved freezing Protocol A binary folds. Frozen copies are in `configs/splits/approved_frozen/`; original candidate files remain unchanged. Phase 9 and deployment gates remain false. Frozen manifest IDs and fingerprints, HPC evidence provenance, Fold 2 references, and operator commands are in `reports/dataset/phase5/frozen_binary_split_and_fold2_fit_plan_20261204.md`.

The latest local implementation reduces the preprocessing fit to one full source pass for standard and robust scaling while preserving the same training-only median and population-moment/reservoir methods. Fit-time feature cleaning is limited to eligible fit rows; validation is routed/counted without cleaning until preview. Latest local checks pass 70 synthetic tests and compile checks. The operator-provided HPC compatibility PASS is for commit `e0895e2`; the updated package must be uploaded and pass its own synthetic HPC check before the prepared fit job is submitted.

## Fold 2 storage preflight correction — 2026-12-04

Review of commit `ca101ff82331c0c4434fbbec4a2f99e4e3bbe856` found that its PBS preflight parsed `quota -s` using assumed positional fields. That check is replaced with logged, read-only `df -Pk --output=avail` and `lfs quota -u <current-user> /home` probes. A strict helper validates the standard Lustre table layout, block units, `/home` row, usage, soft/hard limits and grace state; it fails closed on unreadable output, expired/active-or-exceeded soft quota, insufficient quota headroom, or less than 1 GiB filesystem availability. The filesystem-wide and per-user quota checks are reported separately. Synthetic quota parsing tests cover success and failure cases. Historical 76.48 GB / 100 GB / 200 GB values are contextual only, not current capacity. Final shell review also placed `PYTHONPATH` before the helper call and made the exit-status trap nonrecursive. Job resources and all data/split/containment logic remain unchanged. Updated bundle and operator verification instructions are in `frozen_binary_split_and_fold2_fit_plan_20261204.md`; no HPC probe or job submission has happened for this correction.

## GNU `df` option correction — 2026-12-04

The quota-check follow-up used `df -Pk --output=avail`, but GNU `df` does not allow `-P` with `--output`. Replaced it with `df -k --output=avail` in the Fold 2 PBS job and all verification/runbook commands. No quota interpretation, storage threshold, preprocessing, split, or resource setting changed. A new `quota_v3` transfer archive records this shell correction; HPC `bash -n` and read-only storage probes remain required before submission.
