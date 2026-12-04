# Protocol A binary freeze and Fold 2 preprocessing execution plan

**Decision:** D045. The Phase 5 row-boundary gate is approved and active for Protocol A binary tabular processing. No real-data preprocessing fit has run; the Fold 2 job below is prepared but not submitted.

## Frozen manifests

All intervals are unchanged from the accepted `coverage_priority_3fold` proposal. Each manifest independently records its interval fingerprint and the current containment policy version/hash.

| Role | Manifest ID | File | Interval fingerprint |
|---|---|---|---|
| Fold 1 stress | `protocol_a_binary_coverage_priority_3fold_fold_1_frozen_v1_20261204` | `configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_1_v1_20261204.approved_frozen.json` | `d0c95549aef2550b6c9d905da0d879c867f5a0f88d7faaf124be2e10dd30b40f` |
| Fold 2 primary | `protocol_a_binary_coverage_priority_3fold_fold_2_frozen_v1_20261204` | `configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_2_v1_20261204.approved_frozen.json` | `59e1ece5d5db81bf9b1cdb7b834f5c325d8dabd219b76056ffdf36da0bed22c1` |
| Fold 3 primary | `protocol_a_binary_coverage_priority_3fold_fold_3_frozen_v1_20261204` | `configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_3_v1_20261204.approved_frozen.json` | `343179fc13b7cd9180c03c23e37f6d0f902a52402db10e32c3533ba9404b7a17` |

All retain the same approved outer cutoff, intervals and embargoes. Fold 1 is a separately reported low-data/unseen-attack stress evaluation; Fold 2 and Fold 3 are primary model-selection folds. The score remains the unweighted mean of the independently calculated Fold 2 and Fold 3 binary macro-F1. The 0.5 ATTACK score threshold and fit-only temporal/grouped out-of-fold calibration restriction are retained. The November outer tail remains diagnostic-only; December is locked. The Phase 9 temporal-sequence and deployment feature-availability flags remain false in all frozen manifests. No approval extends to Protocol B or hierarchical/multiclass work.

The original files under `configs/splits/approved_candidates/` are retained unchanged. `PartitionPlan.from_dict` verifies approval gates and, for the new frozen manifests, the embedded containment policy and interval fingerprints. The synthetic suite loads all three, compares endpoints with the pending predecessor records, and rejects tampering. Cross-fold artifact reuse remains rejected.

## HPC evidence received

The operator reports that commit `e0895e2a709eb44d1509c04fae63c86fe81315d0` passed 63 synthetic tests and `compileall` under Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4. See `hpc_containment_verification_20261204.md`. The current changes add frozen manifests, support-reference checks, and single-pass moment calculation; upload the new archive and rerun the synthetic checker before submitting the fit. The operator supplied SHA256 for the previously verified archive, but no local-to-HPC archive hash equality is claimed.

## Fold 2 fit specification

The prepared job is `hpc/jobs/phase5_preprocessing_fit_fold2.pbs`. It uses `workq`, one CPU, no GPU, 8 GB memory and an 8-hour walltime ceiling. It runs Python at `/home/soft/anaconda3/envs/pandas1.5.3/bin/python`, chunk size 20,000, config version 1.1.0 and the frozen Fold 2 manifest. It fits all 66 approved candidate features with fit-only median imputation and standard population scaling. It does not sample or write a complete cleaned dataset.

The independent expected-count reference is `configs/splits/protocol_a_binary_fold2_audit_reference_v1.json`, derived from the reviewed aggregate support report. The runtime computes observed counts from rows and compares the full assigned/eligible/excluded totals, eligible BENIGN/ATTACK counts, and eligible raw attack-label counts before creating an artifact. Any mismatch fails closed.

| Partition | Assigned | Eligible | Excluded | Eligible BENIGN | Eligible ATTACK |
|---|---:|---:|---:|---:|---:|
| Fold 2 fit | 6,473,835 | 6,473,810 | 25 | 12,047 | 6,461,763 |
| Fold 2 validation | 5,092,330 | 5,091,667 | 663 | 3,275 | 5,088,392 |

These are independent audit expectations, not generated fit outputs. Runtime output records observed support separately. Raw-label expected counts are also in the JSON reference.

## Pass count and computational complexity

The fit requires **one full chunked read of the seven November CSV files**. Header/schema fingerprinting reads only the CSV headers. Eligibility, imputation medians, cleaning counters, row/class/raw-label aggregates and standard-scaler population moments are gathered during the same stream. Only eligible fit rows have their 66 candidate feature values cleaned during fitting; validation is routed and counted but its feature values are left untouched until preview. For standard scaling, Welford moments of nonmissing values are merged with the learned median repeated for each missing observation. This is mathematically the same population variance after median imputation and removes the former second read and second feature-cleaning pass. Robust scaling, if used in a separate future experiment, retains the pre-seeded uniform row reservoir during the same pass and imputes it after median estimation.

The validation preview is a separate routing/transform traversal that stops after **5,000 eligible transformed validation rows**. Its 5,000-row cap applies to eligible transformed rows, not arbitrary source rows. Depending on where validation rows occur in the sorted source allowlist, this preview may read part or all of the source files before finding 5,000; it writes only 5,000 feature rows and matching metadata rows. No full cleaned dataset is produced. The full fit pass is Python row-wise over the 20,364,525-row November source pool; it performs 66 numeric feature conversions for each of 6,473,810 eligible fit rows (about 427.3 million feature conversions), while validation rows are only routed and counted. The preview performs at most another 330,000 feature conversions for its 5,000 transformed rows. This is the main runtime concern on one CPU despite eliminating repeated full scans and validation feature cleaning. 20,000-row chunks and 25,000-row reservoirs bound memory. The actual runtime and peak RSS are unknown until the approved job runs; the 8-hour request is a ceiling, not an estimate.

The fit records environment versions, PBS job ID, host, start/runtime, free space, source signatures (relative path, size, mtime/ctime, device and inode), and checks file stability. This is a filesystem-stat stability check, not a content checksum of the large source CSVs. It records feature-cleaning counts, imputation method/support/seed/reservoir, scaling variance/zero-variance safeguards, eligibility audit totals, manifest/config/policy fingerprints and artifact checksums. The artifact is created with exclusive paths, reloaded through integrity validation, and never overwritten. Fit report and artifact directories are independent and versioned.

## Storage preflight correction — 2026-12-04

The earlier job used `quota -s` and positional `awk` fields. That is removed because it does not reliably establish this site's Lustre quota units or columns. Before fitting, the job now logs two separate read-only probes:

```bash
df -Pk --output=avail "$PROJECT"
lfs quota -u "$(id -un)" /home
```

The first is filesystem-wide available space in 1-KiB blocks. The second is this account's Lustre block quota on `/home`; its raw table is logged. `scripts/check_storage_headroom.py` and the parser in `src/ddos_detection_v2/data/storage.py` require the standard labeled nine-column Lustre table and one exact `/home` row, and parse numeric kbyte values rather than human-formatted units. They report the used amount, applicable soft and hard limits, and per-user quota headroom independently from filesystem availability. A minimum of 1 GiB is required under both. The job fails closed on command failure, unfamiliar/ambiguous output, unknown grace state, an expired grace value, soft quota at/over limit, insufficient soft or hard quota headroom, or insufficient filesystem availability. Historical quota values are not used as current capacity assumptions.

The read-only parser and its synthetic fixtures cover the previously observed Lustre table layout, unlimited zero limits, soft/hard exhaustion, active and expired grace values, low filesystem availability, malformed/ambiguous output and unknown grace tokens. The actual output from this account's HPC must still be reviewed from the job log before submission. The job also now requires a nonempty PBS job ID before constructing unique output paths. The PBS resource request and all data-processing/split logic are unchanged.

The final shell review also moved `PYTHONPATH="$PROJECT/src"` before the quota helper invocation (the helper imports the project parser) and disables the `EXIT` trap before the handler exits, avoiding a possible recursive trap. The explicit project `cd`, one CPU/8 GB/8-hour resource request, and no-GPU/no-`#PBS -d` settings are preserved.

## Post-fit transformation preview

The PBS job runs the `transform-preview` command after a successful fit. It loads the saved Fold 2 artifact, verifies fold and interval fingerprints, streams only eligible inner-validation records through the matching fit-only transform, and stops at 5,000 transformed rows. It checks all 5,000 × 66 output values are finite and in the configured feature order. It hashes the artifact and eligibility report before and after; any change fails. The preview saves transformed features, corresponding non-identifying source metadata, and before/after quantile summaries for plotting. It does not refit, alter the artifact, read December, or use the outer diagnostic.

## Research plots

`scripts/plot_preprocessing_fit_report.py` is prepared to consume the completed fit report and 5,000-row preview report only. It can render cleaning counts, imputation methods, scaling/zero-variance diagnostics, before/after validation-preview quantiles and runtime/peak RSS. It saves numerical tables, captions and provenance plus PNG/PDF/SVG and an index entry. **Do not run it until the real fit and preview reports exist.** The utility was syntax-checked only; no measured fit plots have been produced.

## Remaining pre-submission requirements

1. Upload `hpc/transfer/phase5_preprocessing_fold2_quota_v2_20261204.tar.gz` and verify the locally calculated SHA256 against the uploaded archive with `sha256sum -c`.
2. Extract in the existing project, run the updated synthetic compatibility probe and compile check under the target HPC environment. The earlier operator PASS on `e0895e2` does not cover the current changes.
3. Review the exact job script, output paths and available quota. Submit only if the current probe passes and all source/config/reference checks pass.

The job has not been submitted. No real dataset CSV has been read in this local preparation; no real fit/transform, training, December access, or Protocol B work has occurred.

## PowerShell upload

From the Windows project root, calculate and write the sidecar without a BOM/CRLF, then upload:

```powershell
$Hpc = 'richa.kumari@10.16.1.50'
$Project = '/home/richa.kumari/ayushminor/ddos_detection_v2'
$Archive = 'hpc/transfer/phase5_preprocessing_fold2_quota_v2_20261204.tar.gz'
$Hash = (Get-FileHash -Algorithm SHA256 $Archive).Hash.ToLower()
"$Hash  phase5_preprocessing_fold2_quota_v2_20261204.tar.gz" | Set-Content -Encoding ascii -NoNewline 'hpc/transfer/phase5_preprocessing_fold2_quota_v2_20261204.tar.gz.sha256'
ssh $Hpc "mkdir -p $Project/transfer"
scp $Archive "${Hpc}:$Project/transfer/"
scp 'hpc/transfer/phase5_preprocessing_fold2_quota_v2_20261204.tar.gz.sha256' "${Hpc}:$Project/transfer/"
Get-FileHash -Algorithm SHA256 $Archive
```

Compare the hash printed locally with the remote `sha256sum -c` result. This is a new archive; do not compare it to the operator-supplied hash for the earlier bundle.

## HPC verify, extract, and check

```bash
PROJECT=/home/richa.kumari/ayushminor/ddos_detection_v2
cd "$PROJECT/transfer"
sha256sum -c phase5_preprocessing_fold2_quota_v2_20261204.tar.gz.sha256
tar -tzf phase5_preprocessing_fold2_quota_v2_20261204.tar.gz
tar -xzf phase5_preprocessing_fold2_quota_v2_20261204.tar.gz -C "$PROJECT"
cd "$PROJECT"
bash -n hpc/jobs/phase5_preprocessing_fit_fold2.pbs
PYTHON=/home/soft/anaconda3/envs/pandas1.5.3/bin/python
export PYTHONPATH="$PROJECT/src"
"$PYTHON" scripts/check_phase5_hpc_compatibility.py
"$PYTHON" -m compileall -q src scripts tests/data_pipeline
"$PYTHON" -m unittest discover -s tests/data_pipeline -v
DF_AVAILABLE_OUTPUT=$(df -Pk --output=avail "$PROJECT")
LFS_QUOTA_OUTPUT=$(lfs quota -u "$(id -un)" /home)
export DF_AVAILABLE_OUTPUT LFS_QUOTA_OUTPUT
"$PYTHON" scripts/check_storage_headroom.py --filesystem /home --minimum-gib 1
```

Confirm the checker reports `Phase 5 synthetic HPC compatibility: PASS`, all tests end `OK`, compileall returns success, the storage parser tests pass, and the read-only storage check reports at least 1 GiB under both applicable limits. The `df` and `lfs quota` output is printed in the job log for review. These checks do not read the source CSVs. Stop on any mismatch or unrecognized quota output.

## Submit and monitor only after the refreshed check passes

```bash
cd /home/richa.kumari/ayushminor/ddos_detection_v2
qsub hpc/jobs/phase5_preprocessing_fit_fold2.pbs
qstat -ans | grep ddos_v2_prep_f2
```

The job prints a `RUN_ID` containing `$PBS_JOBID`. Inspect `logs/phase5_preprocessing_fold2_<PBS_JOBID>.log`, artifact directory `artifacts/preprocessing/protocol_a/fold-2/fold2_preprocessing_<PBS_JOBID>/`, and report directory `reports/dataset/phase5/preprocessing_fit_fold2_<PBS_JOBID>/`. Check terminal `Explicit exit status: 0`, support reference PASS, source stability, artifact checksums and the 5,000-row preview verification before interpreting or plotting outputs.
