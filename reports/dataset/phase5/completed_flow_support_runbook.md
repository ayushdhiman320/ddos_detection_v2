# Phase 5 completed-flow support audit — transfer and operator runbook

**Status: prepared for transfer; not submitted.** This is a read-only Protocol A binary audit. It does not fit preprocessing, train a model, change approved interval endpoints, activate any gate, or access December data.

**PBS compatibility note:** The HPC rejected `#PBS -d` with `qsub: invalid option -- 'd'`. That directive has been removed. The wrapper retains `cd "$PROJECT"` so commands and default PBS output run from the project directory. Do not restore the unsupported directive.

**Windows checksum note:** When creating the `.sha256` sidecar from PowerShell, use `Set-Content -Encoding ascii -NoNewline`. Default Windows text output can add a UTF-8 BOM and/or CRLF; `sha256sum -c` on Linux then may parse a different filename or report a malformed checksum line. If a sidecar was created with default encoding, regenerate it using the command below, re-upload both archive and sidecar, then verify on HPC with `sha256sum -c`.

## What the corrected audit does

- Reads exactly the seven CSVs under `CSV-03-11/03-11`, and only `Timestamp`, `Flow Duration`, and `Label`.
- Normalizes column headers by trimming and collapsing whitespace; rejects normalized collisions, matching the prior November audit.
- Parses the three fields once per Pandas chunk, then routes the prepared arrays through each fold using vectorized NumPy/Pandas masks. Timestamp parsing matches the existing audit convention: `pd.to_datetime(errors="coerce", utc=True)` and explicit `datetime64[ns, UTC]` normalization.
- Preserves the approved half-open timestamp routing and five-minute embargoes. Fit/validation rows are retained only if both timestamp interpretations are fully contained in the assigned partition. An endpoint at the exclusive end is rejected; a zero-duration row at the inclusive start is eligible after routing.
- Reports one primary boundary reason per excluded crossing row. Scenario failure totals are labeled nonexclusive. Outer November assignment is unchanged and its contained support is reported as diagnostic only.
- Produces aggregate files only. In `support_before_after.csv`, keys are unique by `(fold_id, partition, support_type, label)`. `after_rows=NA` means containment does not apply; numeric zero means it applies and measured support is zero.
- Checks file counts, quality totals, file size/mtime stability, row disposition conservation, binary class support conservation, raw attack-label support conservation, unique output keys, and required report presence. A complete execution is **for owner review only** and cannot approve or freeze a manifest.
- Refuses to run if the manifests are no longer in the pending row-audit state, any Phase 5/Phase 9/deployment activation flag is true, the exact approved fold endpoints differ, or a source path resolves outside the November directory.

## Local verification already performed

The full synthetic suite and the synthetic-only HPC compatibility probe run locally. They create seven small fixtures in temporary directories and do not read the HPC dataset. The local Python/pandas/NumPy versions are recorded in `reports/dataset/phase5/synthetic_verification_20261204.json`. This does not establish compatibility in the HPC's Python 3.11.11/pandas 1.5.3/NumPy 1.26.4 environment. Run the compatibility probe on the HPC before submission.

The measured plotter is not run until actual audit output exists and reports successful completion/conservation. It uses Matplotlib Agg, exports PNG/PDF/SVG at 300 DPI, and appends a row matching the permanent `reports/figures/FIGURE_INDEX.csv` schema. No measured plots are included in the transfer archive.

## Transfer archive contents

`hpc/transfer/phase5_support_audit_pre_submit_20261204.tar.gz` contains the current Python package source modules, Protocol A config, the three pending candidate manifests, audit/plot/compatibility scripts, all data-pipeline synthetic tests, output schema, PBS wrapper, required project specifications, and this runbook. It excludes datasets, virtual environments, Python caches, generated model artifacts, and measured results. The archive paths are relative to the repository root.

## Windows PowerShell: hash and upload

Run from `E:\ddos_detection_v2`:

```powershell
$Hpc = 'richa.kumari@10.16.1.50'
$Project = '/home/richa.kumari/ayushminor/ddos_detection_v2'
$Archive = 'hpc/transfer/phase5_support_audit_pre_submit_20261204.tar.gz'
$Hash = (Get-FileHash -Algorithm SHA256 $Archive).Hash.ToLower()
"$Hash  phase5_support_audit_pre_submit_20261204.tar.gz" | Set-Content -Encoding ascii -NoNewline 'hpc/transfer/phase5_support_audit_pre_submit_20261204.tar.gz.sha256'
ssh $Hpc "mkdir -p $Project/transfer"
scp $Archive "${Hpc}:$Project/transfer/"
scp hpc/transfer/phase5_support_audit_pre_submit_20261204.tar.gz.sha256 "${Hpc}:$Project/transfer/"
Get-FileHash -Algorithm SHA256 $Archive
```

The prior attempted upload checksum was affected by Windows line-ending/encoding behavior. The successful workaround was to write the SHA-256 sidecar as ASCII without a trailing newline (`Set-Content -Encoding ascii -NoNewline`); verify the uploaded archive on the HPC before extracting it.

## HPC login node: verify, extract, and run synthetic compatibility checks

These commands read project code/configs and create only temporary synthetic CSV fixtures. They do **not** scan the real dataset. Stop if hash verification, compatibility, compilation, or tests fail.

```bash
PROJECT=/home/richa.kumari/ayushminor/ddos_detection_v2
cd "$PROJECT/transfer"
sha256sum -c phase5_support_audit_pre_submit_20261204.tar.gz.sha256
tar -tzf phase5_support_audit_pre_submit_20261204.tar.gz
cd "$PROJECT"
tar -xzf "$PROJECT/transfer/phase5_support_audit_pre_submit_20261204.tar.gz" -C "$PROJECT"
bash -n hpc/jobs/phase5_completed_flow_support_audit.pbs
PYTHON=/home/soft/anaconda3/envs/pandas1.5.3/bin/python
export PYTHONPATH=src
"$PYTHON" --version
"$PYTHON" -c 'import pandas, numpy; print("pandas", pandas.__version__); print("numpy", numpy.__version__)'
"$PYTHON" scripts/check_phase5_hpc_compatibility.py
"$PYTHON" -m py_compile scripts/audit_completed_flow_support.py scripts/plot_completed_flow_support.py scripts/check_phase5_hpc_compatibility.py src/ddos_detection_v2/data/support_audit.py src/ddos_detection_v2/data/partitions.py
"$PYTHON" -m unittest discover -s tests/data_pipeline -v
```

Expected versions are Python 3.11.11, pandas 1.5.3, and NumPy 1.26.4. The compatibility probe must print `Phase 5 synthetic HPC compatibility: PASS`; the complete test suite must finish `OK`. It verifies vector/scalar parity at exact boundaries, normalized-header handling, unique support keys, output conservation, and outer diagnostic support on fixtures. It must not access `/home/richa.kumari/ayushminor/dataset`.

## Review and submit the PBS audit

Only after the synthetic HPC compatibility check passes and the owner reviews this bundle, submit the one-CPU/no-GPU job:

```bash
cd /home/richa.kumari/ayushminor/ddos_detection_v2
qsub hpc/jobs/phase5_completed_flow_support_audit.pbs
```

The wrapper logs job ID, hostname, start/finish timestamps, elapsed seconds, Python/Pandas/NumPy versions, per-file/bounded chunk progress, and explicit exit status to `logs/phase5_flow_support_<PBS_JOBID>.log` (PBS also retains its normal merged output). It requests one CPU, 8 GB memory, eight hours, and no GPU. The script writes a new `reports/dataset/phase5/completed_flow_support_<PBS_JOBID>/` directory.

Expected compact outputs: `audit_summary.json`, `partition_counts.csv`, `support_before_after.csv`, `exclusion_by_boundary.csv`, `row_dispositions.csv`, `unknown_labels.csv`, `file_scan_summary.csv`, and `audit_output_schema_v1.json`. Download the full directory and PBS log for review. Do not plot an incomplete run. Do not set any approval flag based solely on successful execution. The owner must review counts, limitations, and conservation evidence and explicitly activate the Phase 5 row-boundary gate. Phase 9 and deployment checks remain separate; no manifest is automatically frozen.
