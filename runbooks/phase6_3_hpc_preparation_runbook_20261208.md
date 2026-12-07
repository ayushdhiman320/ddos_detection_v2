# Phase 6.3 final benchmark and real-audit preparation runbook

Updated: 2026-12-08. Project: `/home/richa.kumari/ayushminor/ddos_detection_v2`.

## Current status and evidence

The owner reports that the **v3 archive** `phase6_3_adapter_v3_20261207.zip` passed remote SHA256 verification, ZIP integrity, isolated extraction, Python 3.11.11 / pandas 1.5.3 / NumPy 1.26.4 checks, Phase 5 tests (84/84), Phase 6 tests (43/43), the combined probe (127/127 in 2.453 seconds, exit 0), compilation, PBS syntax, and the disabled-runner check. These are owner-reported results for v3.

The v4 archive adds the dedicated synthetic benchmark, benchmark PBS job, real-audit CLI/PBS wiring, and regression tests. **v4 has not been uploaded or run on HPC.** No benchmark PBS job or real audit was submitted for this checkpoint. No real source CSV, real fitted artifact, December source, feature selection or model was accessed/run here. Synthetic benchmark measurements must not be used as a precise real-data runtime estimate.

## Local v4 archive and upload (PowerShell)

From `E:\ddos_detection_v2`:

```powershell
Get-FileHash .\hpc\transfers\phase6_3_final_v4_20261208.zip -Algorithm SHA256
Get-Content .\hpc\transfers\phase6_3_final_v4_20261208.zip.sha256
scp .\hpc\transfers\phase6_3_final_v4_20261208.zip richa.kumari@10.16.1.50:/home/richa.kumari/ayushminor/ddos_detection_v2/
scp .\hpc\transfers\phase6_3_final_v4_20261208.zip.sha256 richa.kumari@10.16.1.50:/home/richa.kumari/ayushminor/ddos_detection_v2/
```

Use the authorized university network/VPN. Transfer only this archive and sidecar; the archive contains code, frozen configs/references, approved aggregate support inputs and synthetic tests. It excludes datasets, fitted artifacts, validation previews, private logs, credentials, environments, caches and models.

## HPC archive and code verification (bash)

Run from an HPC login shell:

```bash
cd /home/richa.kumari/ayushminor/ddos_detection_v2
sha256sum -c phase6_3_final_v4_20261208.zip.sha256
mkdir -p hpc/transfers/phase6_3_final_v4_20261208
unzip -n phase6_3_final_v4_20261208.zip -d hpc/transfers/phase6_3_final_v4_20261208
CODE_ROOT="$PWD/hpc/transfers/phase6_3_final_v4_20261208/phase6_3_final_v4_20261208"
PYTHON=/home/soft/anaconda3/envs/pandas1.5.3/bin/python
export PYTHONPATH="$CODE_ROOT/src"
"$PYTHON" "$CODE_ROOT/scripts/check_phase6_hpc_compatibility.py"
"$PYTHON" -m compileall -q "$CODE_ROOT/src" "$CODE_ROOT/scripts" "$CODE_ROOT/tests"
bash -n "$CODE_ROOT/hpc/jobs/phase6_3_synthetic_benchmark.pbs"
bash -n "$CODE_ROOT/hpc/jobs/phase6_3_fold12_real_audit.pbs"
bash -n "$CODE_ROOT/hpc/jobs/phase6_3_fold12_audit_gated.pbs"
"$PYTHON" "$CODE_ROOT/scripts/run_phase6_real_audit.py" --assert-disabled
"$PYTHON" "$CODE_ROOT/scripts/benchmark_phase6_3_synthetic.py" --smoke --output-dir "$PWD/reports/dataset/phase6/synthetic_benchmarks/phase6_3_hpc_smoke_001"
```

Expected target versions are Python 3.11.11, pandas 1.5.3, NumPy 1.26.4. The compatibility probe should discover Phase 5=84 and Phase 6=48 tests (132 total); exit 1 means a test failure and exit 2 means tests pass but software versions differ. Compilation, all three PBS syntax checks, the disabled-runner assertion and the bounded 120-row two-mode smoke benchmark must return 0 before submitting the dedicated synthetic benchmark.

The `--smoke` run creates only temporary synthetic CSVs/artifact/support fixtures, plus the requested synthetic summary JSON/CSV. Choose a new output directory; output runs are immutable.

## Submit the synthetic benchmark only

The job runs four workloads: collector and Fold 1/Fold 2 adapter, each on generated 20,000-row and 100,000-row source sets, 20,000-row chunks. It requests workq, one CPU, 8 GiB, no GPU, 30 minutes. Synthetic fixture generation, support-reference preparation, source scan/routing, cleaning/collection, finalization stages, MI, serialization and end-to-end time are reported. It writes `benchmark_summary.json` and `benchmark_summary.csv` under the versioned output directory. All source rows are synthetic and generated in a temporary directory.

From the HPC project root, after the checks above pass:

```bash
cd /home/richa.kumari/ayushminor/ddos_detection_v2
qsub hpc/transfers/phase6_3_final_v4_20261208/phase6_3_final_v4_20261208/hpc/jobs/phase6_3_synthetic_benchmark.pbs
```

Copy the returned PBS ID, for example `12345.mgmt01`, into `JOB_ID`:

```bash
JOB_ID=12345.mgmt01
qstat -ans | grep "$JOB_ID"
qstat -fx "$JOB_ID"
```

After it leaves the queue, retrieve scheduler accounting (site PBS variants may expose one or both):

```bash
qstat -xf "$JOB_ID" 2>&1 || true
tracejob "$JOB_ID" 2>&1 | tail -n 80
```

Require the log's `BENCHMARK_EXIT_STATUS=0` and `COMPLETION_MARKER phase6_3_synthetic_benchmark_complete`; confirm all four workload records and `synthetic_fixture_only` provenance in the JSON/CSV. A failed, partial, or timed-out run must be reported as such. Do not extrapolate exact CIC-DDoS runtime from it.

## Package and download benchmark results

The job output name uses the PBS ID with non-alphanumeric characters replaced by `_`:

```bash
JOB_ID=12345.mgmt01
SAFE_JOB_ID=$(printf '%s' "$JOB_ID" | tr -c 'A-Za-z0-9_-' '_')
RUN_NAME="phase6_3_${SAFE_JOB_ID}_001"
RUN_PARENT=/home/richa.kumari/ayushminor/ddos_detection_v2/reports/dataset/phase6/synthetic_benchmarks
tar -czf "$RUN_PARENT/${RUN_NAME}.tar.gz" -C "$RUN_PARENT" "$RUN_NAME"
sha256sum "$RUN_PARENT/${RUN_NAME}.tar.gz" > "$RUN_PARENT/${RUN_NAME}.tar.gz.sha256"
```

Download from Windows PowerShell to a local project-owned results folder:

```powershell
New-Item -ItemType Directory -Force -Path 'E:\ddos_detection_v2\reports\dataset\phase6\synthetic_benchmarks' | Out-Null
scp "richa.kumari@10.16.1.50:/home/richa.kumari/ayushminor/ddos_detection_v2/reports/dataset/phase6/synthetic_benchmarks/phase6_3_12345_mgmt01_001.tar.gz" "E:\ddos_detection_v2\reports\dataset\phase6\synthetic_benchmarks\"
scp "richa.kumari@10.16.1.50:/home/richa.kumari/ayushminor/ddos_detection_v2/reports/dataset/phase6/synthetic_benchmarks/phase6_3_12345_mgmt01_001.tar.gz.sha256" "E:\ddos_detection_v2\reports\dataset\phase6\synthetic_benchmarks\"
```

Replace the example safe name with the exact `RUN_NAME` printed from the submitted job ID. Verify the downloaded archive with `Get-FileHash ... -Algorithm SHA256` and compare it to the HPC sidecar before extraction. These benchmark outputs are synthetic engineering records; preserve their provenance and do not render research figures as if they measured dataset traffic.

## Real-audit authorization gate (closed; do not submit)

The actual source runner remains `REAL_DATA_EXECUTION_ENABLED = False`. The real-audit PBS wrapper requests the provisional one CPU, no GPU, 8 GiB, eight-hour resources but is not a command to submit now. The `--assert-disabled` path is safe and path-free. With the code gate closed, a `--real-data` request refuses before reading any supplied path.

Future real execution requires all of the following in separate reviewed steps:

1. Review and accept the v4 target-HPC compatibility results and full synthetic benchmark reports.
2. Obtain a separate explicit owner decision naming Protocol A binary, Fold 1/Fold 2, exactly the seven November files, artifact, destination, code/transfer archive SHA256, and a bounded authorization expiry.
3. Create an owner-reviewed authorization JSON outside Git and the transfer archive. It must include `authorization_id`, `decision_reference`, `reviewed_by`, timezone-aware `reviewed_at_utc` and `expires_at_utc`, `owner_approved: true`, the reviewed 40-character commit SHA, `release_archive_sha256`, `fold2_artifact_sha256`, exact `protocol_id`, ordered `fold_ids`, exact `source_files`, and exact absolute `dataset_root`, `fold2_artifact_path`, `output_dir`. This is an auditable workflow record, not cryptographic authentication. No authorization record is included or created by this project change.
4. In a separate reviewed code change, enable the code-level runner gate only after explicit owner approval. Keep the authorization file private and bind each run to the exact archive, dataset/artifact hashes, paths and expiry. Never use an environment variable or guessed token to enable it.
5. Confirm the target environment and at least 1 GiB headroom under both Lustre `/home` per-user soft/hard limits and filesystem free space. The runner fails closed if either probe cannot be parsed or if soft quota is reached/expired.
6. Only then consider the real PBS wrapper with exact approved paths and authorization file. That wrapper must not be submitted while the gate is false or before the separate approval above.

The runner independently checks Protocol A, the exact Fold 1/Fold 2 frozen plans, seven-file November allowlist, 66-feature config, verified Fold 2 artifact medians, independent support references, source size/mtime stability, exact Python/pandas/NumPy versions, storage headroom, immutable output and aggregate-only serialization. It logs progress and explicit completion/failure markers. Any failed check must exit nonzero. December remains locked; Fold 3 release remains sequential and unavailable; Protocol B, feature selection and model training remain inactive.
