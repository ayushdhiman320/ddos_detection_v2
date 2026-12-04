# Phase 5 completed-flow support audit — operator runbook

Status: prepared, not submitted. This is a read-only Protocol A binary audit. It does not fit preprocessing, train a model, change candidate interval endpoints, activate any gate, or access December data.

## Local bundle to upload

Upload these changed/new project files while preserving their relative paths:

- `scripts/audit_completed_flow_support.py`
- `scripts/plot_completed_flow_support.py`
- `src/ddos_detection_v2/data/support_audit.py`
- `hpc/jobs/phase5_completed_flow_support_audit.pbs`
- `reports/dataset/phase5/completed_flow_support_schema_v1.json`
- `configs/splits/approved_candidates/coverage_priority_3fold-fold-1.json`
- `configs/splits/approved_candidates/coverage_priority_3fold-fold-2.json`
- `configs/splits/approved_candidates/coverage_priority_3fold-fold-3.json`

Also upload the updated `src/ddos_detection_v2/data/partitions.py` if replacing the existing file. The new Phase 5 gate remains false in all candidates.

## Windows PowerShell upload commands

Run these from the local `E:\ddos_detection_v2` directory. These transfer project files only; they do not touch the dataset.

```powershell
$Hpc = 'richa.kumari@10.16.1.50'
$Project = '/home/richa.kumari/ayushminor/ddos_detection_v2'
ssh $Hpc "mkdir -p $Project/scripts $Project/src/ddos_detection_v2/data $Project/hpc/jobs $Project/reports/dataset/phase5 $Project/configs/splits/approved_candidates"
scp scripts/audit_completed_flow_support.py "${Hpc}:$Project/scripts/"
scp scripts/plot_completed_flow_support.py "${Hpc}:$Project/scripts/"
scp src/ddos_detection_v2/data/support_audit.py "${Hpc}:$Project/src/ddos_detection_v2/data/"
scp src/ddos_detection_v2/data/partitions.py "${Hpc}:$Project/src/ddos_detection_v2/data/"
scp hpc/jobs/phase5_completed_flow_support_audit.pbs "${Hpc}:$Project/hpc/jobs/"
scp reports/dataset/phase5/completed_flow_support_schema_v1.json "${Hpc}:$Project/reports/dataset/phase5/"
scp configs/splits/approved_candidates/coverage_priority_3fold-fold-1.json "${Hpc}:$Project/configs/splits/approved_candidates/"
scp configs/splits/approved_candidates/coverage_priority_3fold-fold-2.json "${Hpc}:$Project/configs/splits/approved_candidates/"
scp configs/splits/approved_candidates/coverage_priority_3fold-fold-3.json "${Hpc}:$Project/configs/splits/approved_candidates/"
```

## Before submission

On the HPC login node, verify the allowlisted files and wrapper exist; do not run the audit interactively on the login node:

```bash
cd /home/richa.kumari/ayushminor/ddos_detection_v2
ls -l scripts/audit_completed_flow_support.py src/ddos_detection_v2/data/support_audit.py hpc/jobs/phase5_completed_flow_support_audit.pbs
/home/soft/anaconda3/envs/pandas1.5.3/bin/python scripts/audit_completed_flow_support.py --help
```

After reviewing this runbook and the prepared code, submit the one-CPU read-only job:

```bash
cd /home/richa.kumari/ayushminor/ddos_detection_v2
qsub hpc/jobs/phase5_completed_flow_support_audit.pbs
```

The expected output is a new `reports/dataset/phase5/completed_flow_support_<PBS_JOBID>/` directory containing `audit_summary.json`, `partition_counts.csv`, `support_before_after.csv`, `exclusion_by_boundary.csv`, `row_dispositions.csv`, `unknown_labels.csv`, `file_scan_summary.csv`, and a copied output schema. A failure should leave a `partial_error.log` when execution started; do not treat partial reports as evidence.

Download the complete output directory and PBS log for review. Do not run the plotter until `audit_summary.json` has `status=complete` and all per-fold conservation checks pass. The plotter creates versioned PNG/PDF evidence and appends figure index entries; it refuses an incomplete run.

## Interpretation and gate

Review before/after binary and raw-label support for each fold/partition, unique exclusions by boundary reason, malformed timestamp/duration/unknown-label counts, source-stat stability, and row conservation. Timestamp timezone/semantics remain unresolved; this audit brackets both conventions but does not prove exporter availability, independence, or Flow ID disjointness. No manifest is frozen automatically. The row-boundary gate may only be activated after the owner reviews the actual HPC output and explicitly approves activation. Phase 9 sequence and deployment gates remain independent.
