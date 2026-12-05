# Phase 5 boundary audit: HPC handoff

This is an operator runbook; nothing submits a job automatically. **Current status (2026-12-05):** Phase 5 is closed for Protocol A binary split, completed-flow eligibility and independent fold preprocessing artifact/preview readiness (D049). Fold 1/2/3 results and limitations are recorded in `reports/dataset/phase5/PHASE5_PREPROCESSING_FINAL_REPORT_20261205.md` and the three individual fold reports. No job submission is authorized by this historical operator runbook. Phase 6 planning is next; no data-processing job, model training, December access, Protocol B or sequence/deployment implementation is authorized by this status. Historical notes below are dated checkpoints and are superseded where they conflict with D049.

## Scope

The prepared PBS job scans the seven November 3 CSV files under `/home/richa.kumari/ayushminor/dataset/CSV-03-11/03-11`, loading only `Flow ID`, `Timestamp`, `Flow Duration`, and `Label`. It uses one CPU and 20,000-row chunks, writes compact reports under the project’s `reports/dataset/phase5/`, and keeps its temporary SQLite index in system temporary storage. It never writes to the dataset. Both possible Timestamp conventions are checked; every nonnegative duration, including durations longer than the former 120-second reference, is checked for spanning the complete gap. The 120-second value limits only Flow ID recurrence screening.

## 1. Upload from Windows PowerShell

Run these commands in **Windows PowerShell on your computer**, not in the HPC terminal. They upload only the files needed for this audit and the aggregate-only candidate report.

```powershell
$Hpc = 'richa.kumari@10.16.1.50'
$RemoteBase = '/home/richa.kumari/ayushminor/ddos_detection_v2'
ssh $Hpc "mkdir -p $RemoteBase/scripts $RemoteBase/hpc/jobs $RemoteBase/reports/dataset/phase5/rolling_origin_candidates_20261202"
scp 'E:\ddos_detection_v2\scripts\audit_temporal_fold_boundaries.py' "${Hpc}:$RemoteBase/scripts/"
scp 'E:\ddos_detection_v2\scripts\check_hpc_compatibility.py' "${Hpc}:$RemoteBase/scripts/"
scp 'E:\ddos_detection_v2\hpc\jobs\phase5_boundary_flow_audit.pbs' "${Hpc}:$RemoteBase/hpc/jobs/"
scp 'E:\ddos_detection_v2\reports\dataset\phase5\rolling_origin_candidates_20261202\fold_candidates.json' "${Hpc}:$RemoteBase/reports/dataset/phase5/rolling_origin_candidates_20261202/"
```

## 2. Verify on HPC before submitting

Run in the HPC shell:

```bash
cd /home/richa.kumari/ayushminor/ddos_detection_v2
/home/soft/anaconda3/envs/pandas1.5.3/bin/python --version
/home/soft/anaconda3/envs/pandas1.5.3/bin/python -c 'import pandas, numpy, sqlite3; print("pandas", pandas.__version__, "numpy", numpy.__version__, "sqlite", sqlite3.sqlite_version)'
/home/soft/anaconda3/envs/pandas1.5.3/bin/python scripts/check_hpc_compatibility.py
```

The checker prints optional plotting/model library versions and runs the synthetic-only project verification. Continue only if it ends with `COMPATIBILITY: preprocessing prototype passed synthetic verification in this environment`. It does not read the source CSVs.

## 3. Submit and monitor only after review

From the HPC project root, submit when you are ready to run the reviewed audit:

```bash
qsub hpc/jobs/phase5_boundary_flow_audit.pbs
qstat -ans | grep ddos_v2_boundary_audit
```

Use the job number returned by `qsub` to follow its combined PBS log (replace `JOBNUM` with the numeric part, for example `49201`):

```bash
tail -f ddos_v2_boundary_audit.oJOBNUM
```

Press `Ctrl+C` to stop following the log; this does not cancel the job. Check completion and the final exit status in the same log:

```bash
cat ddos_v2_boundary_audit.oJOBNUM
find reports/dataset/phase5 -maxdepth 1 -type f -name boundary_audit.json -printf '%T@ %h\n' | sort -nr | head -1
```

The audit prints the exact output directory after the versioned files are written. Expected files are `boundary_audit.json`, `boundary_counts.csv`, `gap_overlap_findings.csv`, `flow_id_recurrence_examples.csv`, and `file_scan_summary.csv`. Confirm the log says `Exit status: 0` and that the audit JSON status is `boundary_evidence_only_not_split_approval`.

## 4. Download from HPC to Windows

`New-Item` and the download `scp` belong in **Windows PowerShell**, not in the HPC shell. First create the local parent directory:

```powershell
$Hpc = 'richa.kumari@10.16.1.50'
$LocalParent = 'E:\ddos_detection_v2\reports\dataset\phase5'
New-Item -ItemType Directory -Force -Path $LocalParent | Out-Null
```

Copy the exact remote run directory printed by the audit log. Replace `<RUN_DIRECTORY>` with its full path, such as `/home/richa.kumari/ayushminor/ddos_detection_v2/reports/dataset/phase5/boundary_audit_20261202T120000Z_49201.mgmt01`:

```powershell
scp -r "${Hpc}:/home/richa.kumari/ayushminor/ddos_detection_v2/reports/dataset/phase5/<RUN_DIRECTORY>" (Join-Path $LocalParent '<RUN_DIRECTORY>')
```

To download the PBS log too, replace `JOBNUM` with the numeric job number:

```powershell
scp "${Hpc}:/home/richa.kumari/ayushminor/ddos_detection_v2/ddos_v2_boundary_audit.oJOBNUM" $LocalParent
```

After download, the JSON/CSV reports will be under `E:\ddos_detection_v2\reports\dataset\phase5\<RUN_DIRECTORY>`. Review the JSON and gap CSV before freezing any fold manifest. The audit is boundary evidence, not split approval.

## Follow-up interpretation

- Any event spanning both edges of a fit/validation gap under either timestamp convention is a potential overlap; resolve source timestamp semantics before deciding whether the gap must widen.
- The script reports the maximum observed duration, counts above 120 seconds, and exact longest crossing duration. It checks observed duration crossings beyond 120 seconds; it does not assume the previous EDA maximum is a hard bound.
- Flow ID recurrence is hashed and bounded to a 120-second neighborhood. It is only a screening signal, not proof of duplicates or leakage.
- No audit evidence can establish statistical independence. Sequence generation must later keep windows within their assigned partition.
- No dataset preprocessing, fitted artifact, model training, December source access, or Protocol B run is part of this job.

## Current Fold 2 preprocessing job: storage preflight

The active prepared job is `hpc/jobs/phase5_preprocessing_fit_fold2.pbs`. It keeps the existing resources (`workq`, one CPU, 8 GB RAM, 8-hour walltime, no GPU) and has no PBS `-d` directive; it explicitly changes to the project directory. Before any dataset scan, it runs and logs these read-only storage probes:

```bash
df -k --output=avail "$PROJECT"
lfs quota -u "$(id -un)" /home
```

The `df` result is filesystem-wide available space; Lustre output is the current user's per-user `/home` quota in numeric KiB. The raw results are passed to `scripts/check_storage_headroom.py`, which validates the expected output shape and requires at least 1 GiB under both filesystem availability and applicable quota headroom. It recognizes soft and hard block limits, fails if a soft limit is reached or exceeded (including when grace remains), and fails on an explicit expired grace marker. Unknown or ambiguous output, unavailable commands, or inconsistent grace state fail closed. A zero quota limit is treated as unlimited by Lustre; filesystem availability still applies. The historical report of about 76.48 GB used, 100 GB soft and 200 GB hard is not used by the check and does not describe current headroom.

Before considering submission, upload and verify the current bundle as described in `reports/dataset/phase5/frozen_binary_split_and_fold2_fit_plan_20261204.md`, run the HPC synthetic compatibility suite, compilation, quota-parser fixtures, and `bash -n hpc/jobs/phase5_preprocessing_fit_fold2.pbs`. Review both raw storage probes and the helper's parsed diagnostics. Stop on any parser or quota failure. No real-data fit or job submission has occurred for this correction.


## Phase 5 closeout note — 2026-12-05

The fold preprocessing jobs are complete and reviewed under D046, D048 and D049. Final acceptance and handover are in `reports/dataset/phase5/PHASE5_PREPROCESSING_FINAL_REPORT_20261205.md`. The earlier operator command sections are historical procedures, not authorization to submit another fit. No further Phase 5 preprocessing job is needed. Phase 6 planning must preserve the 66-feature baseline and wait for its own review before any source processing, feature selection or model training. December, Protocol B, Phase 9 sequences and deployment availability remain gated.
