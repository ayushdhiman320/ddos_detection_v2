# Phase 6.3 real-audit preparation runbook

Updated: 2026-12-09. HPC project: `/home/richa.kumari/ayushminor/ddos_detection_v2`.

## Status

The owner reports v5 compatibility verification passed at Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4: Phase 5 84/84, Phase 6 48/48, combined 132/132 in 5.666 seconds, compilation, three Phase 6 PBS syntax checks, disabled-runner assertion and both 120-row smoke workloads. This is owner-reported v5 evidence. The 20k/100k synthetic benchmark for PBS job 51193 was separately inspected locally and its transfer checksum/member contents verified. See `reports/dataset/phase6/PHASE6_SYNTHETIC_BENCHMARK_RESULTS_20261209.md`.

The v6 archive contains the same disabled real-data gate and must pass the isolated compatibility checks below before any future audit. The real statistical audit is not complete. No approval record has been completed, and no real-data operation or HPC job is authorized by this runbook. The local authorization draft has `owner_approved: false`, remains under ignored `hpc/authorization/`, and is not part of Git or the transfer archive.

## Release files and Windows PowerShell upload

From `E:\ddos_detection_v2`:

```powershell
Get-FileHash .\hpc\transfers\phase6_3_real_audit_prepared_v6_20261209.zip -Algorithm SHA256
Get-Content .\hpc\transfers\phase6_3_real_audit_prepared_v6_20261209.zip.sha256
scp .\hpc\transfers\phase6_3_real_audit_prepared_v6_20261209.zip richa.kumari@10.16.1.50:/home/richa.kumari/ayushminor/ddos_detection_v2/
scp .\hpc\transfers\phase6_3_real_audit_prepared_v6_20261209.zip.sha256 richa.kumari@10.16.1.50:/home/richa.kumari/ayushminor/ddos_detection_v2/
```

The local SHA is recorded in the dated preparation checkpoint and sidecar. Use the authorized university network/VPN. The ZIP contains code, tests, configs, documentation, aggregate references and sanitized benchmark evidence/figures. It excludes source datasets, fitted artifacts, row previews, raw benchmark transfer archives, private HPC logs, local authorization drafts, credentials, caches and environments.

## Immediately allowed HPC release checks

These checks verify the archive and synthetic code only. They do not access source CSVs or run a source-data preflight.

```bash
cd /home/richa.kumari/ayushminor/ddos_detection_v2
sha256sum -c phase6_3_real_audit_prepared_v6_20261209.zip.sha256
mkdir -p hpc/transfers/phase6_3_real_audit_prepared_v6_20261209
unzip -n phase6_3_real_audit_prepared_v6_20261209.zip -d hpc/transfers/phase6_3_real_audit_prepared_v6_20261209
CODE_ROOT="$PWD/hpc/transfers/phase6_3_real_audit_prepared_v6_20261209/phase6_3_real_audit_prepared_v6_20261209"
PYTHON=/home/soft/anaconda3/envs/pandas1.5.3/bin/python
export PYTHONPATH="$CODE_ROOT/src"
"$PYTHON" "$CODE_ROOT/scripts/check_phase6_hpc_compatibility.py"; probe_status=$?
printf 'compatibility_exit=%s\n' "$probe_status"
"$PYTHON" -m compileall -q "$CODE_ROOT/src" "$CODE_ROOT/scripts" "$CODE_ROOT/tests"
bash -n "$CODE_ROOT/hpc/jobs/phase6_3_synthetic_benchmark.pbs"
bash -n "$CODE_ROOT/hpc/jobs/phase6_3_fold12_real_audit.pbs"
bash -n "$CODE_ROOT/hpc/jobs/phase6_3_fold12_audit_gated.pbs"
"$PYTHON" "$CODE_ROOT/scripts/run_phase6_real_audit.py" --assert-disabled
```

Require Phase 5=84 and Phase 6=48, 132 passing tests, zero `_FailedTest` entries and no test errors. Exit 0 confirms the pinned environment; exit 2 means the suite passed but versions differ and must be reviewed. Exit 1, count mismatch or any error is a failure. Require every compilation/syntax/disabled-gate command to exit 0. The disabled assertion is path-free.

The operator reports that v5 passed these exact target-version test checks. V6 has not yet been checked on HPC; rerun them on v6 and save the sanitized command transcript before any future authorization review.

## Verified input identities and proposed run scope

The existing local project artifact and support identities were checked with the project loaders. Expected HPC paths use the same project-relative layout; confirm remote existence and digest using the authorized read-only checks below before any submission.

- Dataset root: `/home/richa.kumari/ayushminor/dataset`
- Exact November source group: `CSV-03-11/03-11/{LDAP.csv,MSSQL.csv,NetBIOS.csv,Portmap.csv,Syn.csv,UDP.csv,UDPLag.csv}`
- Fold 1 frozen manifest: `configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_1_v1_20261204.approved_frozen.json`; SHA256 `1e89d0e9b4c75d987d01e0f9f5e60d393bff776658a5c60e333ac7c74c3d2306`
- Fold 2 frozen manifest: `configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_2_v1_20261204.approved_frozen.json`; SHA256 `0cf0e4cb6d6b7b2604534c1cbf9df1771c381db6c55b432e70476257e7bb3644`
- Feature config: `configs/data/protocol_a_binary.json`; SHA256 `1ca8934c5f01d3994cda0edecb75161ab89d841b16833e54218f286f4f896cc9`; 66 ordered features
- Fold 1 support reference: `configs/splits/protocol_a_binary_fold1_audit_reference_v1.json`; SHA256 `3051b44565d34a578684959a0cb3b80a2cd047edbee079271df4dce0315234ab`
- Fold 2 support reference: `configs/splits/protocol_a_binary_fold2_audit_reference_v1.json`; SHA256 `b457ce01c05417b7e986cc871c10532ed77385e159d402a00ce28c6838d20f67`
- Reviewed support CSV SHA256: `6fc6c7bfd7b1a767acb40cc16311cdef0a0cf1e78457015294baa0e2183882d3`
- Fold 2 existing artifact: `/home/richa.kumari/ayushminor/ddos_detection_v2/artifacts/preprocessing/protocol_a/fold-2/fold2_preprocessing_50426.mgmt01/preprocessing_artifact.json`; verified local SHA256 `ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1`; fitted-state SHA256 `09d8ef1db0f46887b00c79602bd221d52ea03908156d6c769b4c1b23937f8cff`
- Fold 1 accepted artifact (identity reference only; not used for MI): `/home/richa.kumari/ayushminor/ddos_detection_v2/artifacts/preprocessing/protocol_a/fold-1/fold1_preprocessing_50497.mgmt01/preprocessing_artifact.json`; local SHA256 `a142f949c11fb95bc925acc3bf250c8a0b693d239c9066d5b84179e28d90ce8a`
- Exact immutable output: `/home/richa.kumari/ayushminor/ddos_detection_v2/reports/dataset/phase6/phase6_audit_fold12_20261209_v6_001`
- Resource request: workq, 1 CPU, 8 GiB, 08:00:00, no GPU, chunk size 20,000
- Runtime: `/home/soft/anaconda3/envs/pandas1.5.3/bin/python` (Python 3.11.11, pandas 1.5.3, NumPy 1.26.4)

The one traversal routes exactly Fold 1/Fold 2 and conserves per-fold support; fold totals are overlapping views and are not summed as unique source records. Only eligible inner-fit observations contribute feature statistics, deterministic samples and MI. Fold 1 remains descriptive and has no MI. Fold 2 is the primary feature-decision population; balanced MI uses seeds 20261205 and 20261206 with existing Fold 2 fit-only medians. Validation and outer diagnostic rows contribute only routing/support accounting. No preprocessing medians/scales are refit. Fold 3, Protocol B and December are rejected/blocked.

The adapter validates normalized headers against the exact configured schema, rejects missing/unexpected/duplicate normalized names, hashes the per-file normalized schemas, and compares that fingerprint to the verified Fold 2 artifact before row traversal. No November headers were read in this preparation task; actual source compatibility is evaluated only within the separately authorized audit.

## Later owner-only authorization stage — do not run now

First obtain explicit owner approval naming this exact scope, output, archive SHA, artifact SHA and an expiration. The run-specific JSON must set `owner_approved: true`, bind the actual reviewed commit/archive/artifact hashes and absolute paths, and be stored privately with mode 600. The local draft in `hpc/authorization/phase6_3_real_audit_fold12_draft_20261209.json` is incomplete and cannot pass the runner.

A separate reviewed activation commit/archive is mandatory. The v6 release keeps `REAL_DATA_EXECUTION_ENABLED = False`; it will refuse `--real-data`. Proposed activation change (not applied):

```diff
--- a/scripts/run_phase6_real_audit.py
+++ b/scripts/run_phase6_real_audit.py
@@
-REAL_DATA_EXECUTION_ENABLED = False
+REAL_DATA_EXECUTION_ENABLED = True
```

After that change is reviewed, issue a new immutable enabled release with an updated PBS `CODE_ROOT`, run the full compatibility/isolated checks against that exact release, and create an authorization record bound to that release's commit and ZIP SHA. Do not patch the extracted v6 directory in place; that would break release identity. The exact `qsub` path must come from that separately reviewed enabled release. Until then, no real-audit PBS submission is allowed.

### Storage and artifact checks at the authorized stage only

After owner approval and target-HPC compatibility of the reviewed enabled release, the owner/operator may confirm the preexisting artifact and run a read-only quota/free-space probe. These commands do not read source CSV contents, but they are intentionally deferred until the authorized run stage:

```bash
PROJECT=/home/richa.kumari/ayushminor/ddos_detection_v2
DATASET_ROOT=/home/richa.kumari/ayushminor/dataset
FOLD2_ARTIFACT="$PROJECT/artifacts/preprocessing/protocol_a/fold-2/fold2_preprocessing_50426.mgmt01/preprocessing_artifact.json"
test -f "$FOLD2_ARTIFACT"
sha256sum "$FOLD2_ARTIFACT"
test "$(sha256sum "$FOLD2_ARTIFACT" | awk '{print $1}')" = ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1
DF_AVAILABLE_OUTPUT="$(df -k --output=avail /home)"
LFS_QUOTA_OUTPUT="$(lfs quota -u "$USER" /home)"
export DF_AVAILABLE_OUTPUT LFS_QUOTA_OUTPUT PYTHONPATH="$ACTIVATED_CODE_ROOT/src"
"$ACTIVATED_PYTHON" "$ACTIVATED_CODE_ROOT/scripts/check_storage_headroom.py" --filesystem /home --minimum-gib 1
```

The parser fails closed on unrecognized quota output and requires at least 1 GiB headroom beneath applicable filesystem and user-quota limits, including soft-limit expiry. Never rely on a historical quota result. Confirm the Fold 2 artifact SHA exactly matches above and the actual v6/v7 support/config files are unchanged before preparing authorization.

## Subsequent real-audit command sequence — only after activation and approval

The following are future-stage command templates, not current submission instructions. Set `ACTIVATED_CODE_ROOT`, `ACTIVATED_PYTHON`, `AUTHORIZATION_FILE`, `OUTPUT_DIR`, and `TRANSFER_ARCHIVE` to the separately reviewed enabled release and complete owner record. Confirm `OUTPUT_DIR` does not exist. The activated release must retain the resource request above, run quota preflight internally, and preserve the current fail-closed checks.

```bash
PROJECT=/home/richa.kumari/ayushminor/ddos_detection_v2
DATASET_ROOT=/home/richa.kumari/ayushminor/dataset
FOLD2_ARTIFACT="$PROJECT/artifacts/preprocessing/protocol_a/fold-2/fold2_preprocessing_50426.mgmt01/preprocessing_artifact.json"
OUTPUT_DIR="$PROJECT/reports/dataset/phase6/phase6_audit_fold12_20261209_v6_001"
AUTHORIZATION_FILE="$PROJECT/hpc/authorization/phase6_3_real_audit_fold12_owner_approved.json"
TRANSFER_ARCHIVE="$PROJECT/$ACTIVATED_ARCHIVE_NAME"
export DATASET_ROOT FOLD2_ARTIFACT OUTPUT_DIR AUTHORIZATION_FILE TRANSFER_ARCHIVE
qsub "$ACTIVATED_CODE_ROOT/hpc/jobs/phase6_3_fold12_real_audit.pbs"
```

The exact archive name and PBS path are unresolved until the separate activation release is reviewed; do not substitute the still-closed v6 release. On submission, save the returned job ID and monitor/account with:

```bash
JOB_ID=<returned-pbs-id>
qstat -ans "$JOB_ID"
qstat -fx "$JOB_ID"
# After the job leaves the queue:
qstat -xf "$JOB_ID" 2>&1 || true
tracejob "$JOB_ID" 2>&1 | tail -n 80
```

Require explicit audit exit status 0 and completion marker. Check both fold output directories, run provenance, support matching, source stability, environment/artifact/schema identities and aggregate-only filenames; ensure no raw row samples or IP/Flow ID fields are present. A discrepancy must be reported, not repaired by changing frozen references. Do not create figures until actual authorized audit output is accepted.

Only after verifying output contents, package the unique run directory and checksum:

```bash
RUN_PARENT="$PROJECT/reports/dataset/phase6"
RUN_NAME=phase6_audit_fold12_20261209_v6_001
tar -czf "$RUN_PARENT/${RUN_NAME}.tar.gz" -C "$RUN_PARENT" "$RUN_NAME"
sha256sum "$RUN_PARENT/${RUN_NAME}.tar.gz" > "$RUN_PARENT/${RUN_NAME}.tar.gz.sha256"
```

Download to a project-owned Windows folder and compare its hash to the HPC sidecar before extraction:

```powershell
New-Item -ItemType Directory -Force -Path 'E:\ddos_detection_v2\hpc\results\phase6\real_audit' | Out-Null
scp "richa.kumari@10.16.1.50:/home/richa.kumari/ayushminor/ddos_detection_v2/reports/dataset/phase6/phase6_audit_fold12_20261209_v6_001.tar.gz" "E:\ddos_detection_v2\hpc\results\phase6\real_audit\"
scp "richa.kumari@10.16.1.50:/home/richa.kumari/ayushminor/ddos_detection_v2/reports/dataset/phase6/phase6_audit_fold12_20261209_v6_001.tar.gz.sha256" "E:\ddos_detection_v2\hpc\results\phase6\real_audit\"
Get-FileHash 'E:\ddos_detection_v2\hpc\results\phase6\real_audit\phase6_audit_fold12_20261209_v6_001.tar.gz' -Algorithm SHA256
Get-Content 'E:\ddos_detection_v2\hpc\results\phase6\real_audit\phase6_audit_fold12_20261209_v6_001.tar.gz.sha256'
```

Real audit remains unauthorised until the separate review and activation happen. No command above was run in this preparation task.
