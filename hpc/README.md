# UPES COEAI HPC — Phase 0 Notes

## Verification status

**Not verified against the live cluster.** The project blueprint references `10.16.1.50`, PBS queues `gpu` and `workq`, `qsub`/`qstat`, Conda at `/home/soft/anaconda3/`, and a `pytorch-gpu` environment. Treat these as guide-reported values only until checked against current cluster documentation or an authorized session.

Read-only SSH probes on 2026-11-04 and 2026-11-17 to `10.16.1.50` both failed with `connect to host 10.16.1.50 port 22: Permission denied` (the 2026-11-17 probe exited 255). There was no local SSH config file. The official resources URL referenced in the blueprint was inaccessible to the available browsing tool. No remote commands completed, no remote directory was created, and no PBS job was submitted.

## Paths

The blueprint identifies the source dataset as `~/ayushminor/dataset/` and the new project path as `~/ayushminor/ddos_detection_v2/`. Neither path has been checked on the live cluster. Never modify source CSVs. Before creating the project path, inspect it and stop if it already contains user data.

The local candidate `E:\ayushminor\dataset` contains 18 CSV filenames matching the blueprint's two listed directories. Its identity with the remote dataset is unknown; see `reports/phase0_environment_report.md`.

## Environment and commands

The blueprint reports Python 3.10.16, PyTorch 1.11.0, CUDA-related packages, a `pytorch-gpu` Conda environment, and PBS. None has been verified on HPC. Local Windows Python 3.14.6 has no PyTorch, pandas, Polars, or NumPy; local `qsub` and Conda are unavailable. On 2026-11-17, `nvidia-smi` reported a local GTX 1650 with 4 GiB, driver 610.91, CUDA UMD 13.3. This workstation GPU is not an HPC resource and is not a training target.

The blueprint lists these commands as examples to verify after access is restored:

```bash
qsub hpc/jobs/<verified-job-script>.pbs
qstat -ans
qstat -f <JOB_ID>
```

Queue availability, resource syntax/limits, cancellation command, storage quotas, module names, activation procedure, and GPU properties are unresolved. Do not submit jobs or choose resource requests until verified. Expensive workloads belong on approved compute nodes through the scheduler, not on the login node.

## Inspection checklist

After authorized access is available, record date and sanitized outputs for:

- Host/user, OS/kernel, working directory, relevant filesystem and free space.
- Existing `~/ayushminor/` entries and source dataset paths.
- Read-only recursive source inventory (paths, sizes, timestamps, permissions).
- Module system, Conda installation and environments, Python/PyTorch/CUDA versions.
- Compute-node GPU model, visible memory, driver/runtime compatibility.
- PBS server, queues, valid resource syntax, limits, monitoring and cancellation commands.
- Account quota, approved storage locations, and job/log retention policy.

Do not place credentials, tokens, or private keys in this file. No PBS job scripts exist yet.

## User-run Phase 0 inspection

The project owner has uploaded the Phase 0 files to HPC and run the inspection from the `hpc` directory. The initial `bash hpc/phase0_inspect.sh` failed because that relative path incorrectly looked for `hpc/hpc/phase0_inspect.sh`; `bash phase0_inspect.sh` from within `hpc` ran successfully. The helper now also queries queue-specific settings and the account quota when available. From the repository root, the command is:

```bash
bash hpc/phase0_inspect.sh
```

It prints the host and account context, path existence, recursive CSV path/size/mtime metadata, available modules, Conda/Python/PyTorch/GPU details, and visible PBS client/queue information. It does not read dataset contents or create/modify files. Review output for sensitive account details before sharing it back. Do not run profiling or training as part of this check.

## Findings from the uploaded inspection (2026-11-17)

- The commands ran on `mgmt01`, as account `richa.kumari`, with home `/home/richa.kumari`; confirm this is the intended HPC account for the project.
- `/home/richa.kumari/ayushminor/dataset` exists and the metadata inventory lists the 18 expected attack CSVs. Their byte sizes match the local candidate inventory. The inspection did not read file contents; it does not verify labels or discover benign traffic outside this directory.
- A user-provided `ls -R` from the dataset root confirms the two expected extracted directory trees and all 18 attack filenames. No benign-named CSV appeared in that listing; benign traffic may be elsewhere and actual labels are not yet verified.
- `/home/richa.kumari/ayushminor/ddos_detection_v2` already exists. Do not recreate or overwrite it; inspect its contents before any further upload or directory creation.
- The login-node filesystem reports 166T total and 79T available for the mounted `/home` filesystem. This is filesystem-level information, not the user's quota.
- The current environment includes `/usr/bin/python` 3.9.21 with PyTorch 2.5.1+cu121 and the documented `pytorch-gpu` Conda environment with Python 3.10.16, PyTorch 1.11.0, and CUDA build 11.1. On this login node, both report `torch.cuda.is_available() == False` and zero visible GPUs; `nvidia-smi` cannot communicate with a driver. GPU compatibility remains unverified on a compute node.
- Environment Modules reports `cuda/12.8`. Conda also lists a user environment named `ddos_env`; no environment has been selected for this project.
- PBS commands are available at `/opt/pbs/bin`; queues `workq` and `gpu` are reported enabled/started, and the server reports PBS 23.06.06 with default queue `workq`. A subsequent `qstat -Qf` showed both queues enabled/started with `max_user_run = 2`. Queue `resources_assigned` values are aggregate live usage, not capacities. The output did not establish per-job GPU/memory limits, walltime, GPU availability, or a safe resource request; `quota -s` was not included, so account quota remains unknown.
- A later listing from the remote project root showed only `hpc/phase0_inspect.sh` within depth 2. The Phase 0 documentation files were not visible at that depth, so verify/upload them before treating the remote project as fully staged.
- A later `quota -s` invocation returned no visible text. This is inconclusive without the command path and exit status; it does not establish that the account has no quota.
- The user then reported `/usr/bin/quota`, `quota -s` exit code 1 with no text, and `lfs quota -u "$USER" /home`: 199,886,276 KiB used, 104,857,600 KiB soft quota, 209,715,200 KiB hard limit, and no file-count quota. This is about 190.6 GiB used against a 200 GiB hard limit, leaving about 9.4 GiB; the home soft quota is already exceeded. Avoid placing raw copies, processed datasets, sequences, or large checkpoints in home until an approved storage location is identified.
- User preference: keep the mandatory research documents in the local repository and upload selected code to HPC. This is fine as long as the docs continue to be maintained locally and each run's configs/logs/checkpoints are retained in the approved remote storage area.
- Do not train on `mgmt01`. The Phase 1 profiler job is reported running on a compute node; see the status below.

## Phase 1 profiling status

The local repository contains `scripts/profile_dataset.py`, a chunked, read-only profiler. The user reports that it has been uploaded to the HPC project. It requires Pandas and NumPy; the cluster lists a `pandas1.5.3` environment. It writes only compact reports and refuses to overwrite its three known report files. The user-provided `qstat -ans` shows job `48670.mgmt01` running on `gpu01` with one CPU, started 2026-11-25 at 15:42. Do not submit a duplicate.

The user ran the script's `--help` command successfully under `/home/soft/anaconda3/envs/pandas1.5.3/bin/python`. The attached UPES guide confirms the PBS `select` syntax, `qsub`, `qstat -ans`, and that both `gpu` and `workq` can access GPUs. The guide does not state site walltime or memory defaults.

The profiler scans only the supplied dataset root plus any explicitly supplied `--additional-csv` files. To discover other CSV candidates without reading contents, run:

```bash
find "$HOME/ayushminor" -type f -iname '*.csv' \
  ! -path "$HOME/ayushminor/dataset/*" \
  ! -path "$HOME/ayushminor/ddos_detection_v2/*" \
  -printf '%p\t%s bytes\n' | sort
```

Review candidate paths before profiling them; pass confirmed candidates with repeatable `--additional-csv` arguments. The local `hpc/jobs/phase1_profile.pbs` requests one CPU in `workq` and no GPU, using the tested `pandas1.5.3` Python path and a 10,000-row chunk size. Monitor the running job with `qstat -ans`; use `qstat -f 48670.mgmt01` for details. The default PBS log is written in the submission directory. After completion, collect the log and the three reports under `reports/dataset/phase1/run_20261125_001/`. Do not run a full scan on `mgmt01`. Do not copy or consolidate source CSVs. The home quota is nearly at its hard limit, so avoid large intermediate/checkpoint writes and identify approved storage before training.

## Read-only capture and flow overlap inspection (prepared)

Upload `scripts/inspect_capture_overlap.py` and `hpc/jobs/phase1_overlap.pbs` to the project root on HPC. Before submission, check the current `workq` walltime policy because this job makes another full pass over the large CSV sources. Submit with:

```bash
qsub hpc/jobs/phase1_overlap.pbs
qstat -ans
```

The script reads only the Flow ID and timestamp columns in chunks. It reports file timestamp ranges and approximate pairwise Flow ID overlap using bounded bottom-k/KMV sketches; it never modifies the source data. Zero observed sketch overlap is inconclusive, and timestamp ranges alone do not prove capture identity. Reports are written to `reports/dataset/phase1/flow_overlap_20261126_001/`. Do not treat approximate results as proof of no leakage; use them to determine whether exact follow-up checks or a more conservative grouping strategy are needed.

## Targeted Flow ID sample audit (prepared)

The approximate report identified `CSV-01-12/01-12/DrDoS_DNS.csv` and `DrDoS_SNMP.csv` as a high-overlap pair. To verify exact ID strings among the deterministic bottom-k samples, upload `scripts/audit_flow_id_pair.py` and `hpc/jobs/phase1_audit_dns_snmp.pbs`. The job rereads each target file twice, counts sampled shared IDs by raw label and timestamp, and writes a small JSON report under `reports/dataset/phase1/exact_flow_sample_dns_snmp_20261126_001/`. It does not create a full exact index or modify source files. Check queue walltime before submission and run from project root:

```bash
qsub hpc/jobs/phase1_audit_dns_snmp.pbs
qstat -ans
```

The report verifies exact equality only for IDs present in both bounded samples. It is not an exact full-file overlap count. Flow ID semantics remain to be confirmed.

## November 3 temporal label profile (prepared)

Upload `scripts/profile_temporal_label_blocks.py` and `hpc/jobs/phase1_temporal_labels_nov03.pbs` to the HPC project. This read-only job scans only `~/ayushminor/dataset/CSV-03-11/03-11/` and writes 5-minute raw-label and binary-label counts outside the dataset tree to `reports/dataset/phase1/temporal_labels_nov03_20261128_001/`. It helps choose a chronological validation boundary inside the November 3 date group; it does not create a split. Check current `workq` walltime, then submit from the project root:

```bash
qsub hpc/jobs/phase1_temporal_labels_nov03.pbs
qstat -ans
```

## Binary split assignment audit (prepared)

Upload `scripts/audit_binary_split.py` and `hpc/jobs/phase2_binary_split_audit.pbs` to the HPC project. The job makes a read-only pass through the CSVs and writes compact split assignment counts only. It does not duplicate, modify, or train on the source data. The rules are November 3 before 15:55 UTC for train, November 3 from 15:55 UTC for validation, and December 1 for test. Missing/invalid timestamps, path/date mismatches, and unrecognized labels are counted for review. Check queue walltime and submit from the repository root:

```bash
qsub hpc/jobs/phase2_binary_split_audit.pbs
qstat -ans
```

Reports are written to `reports/dataset/phase2/split_audit_binary_v1_20261128_001/`. Compare actual report counts to the Phase 1 expected counts. This is not a training job and creates no row-level split files.

## Phase 3 training-only EDA (prepared)

Upload `scripts/eda_training_split.py` and `hpc/jobs/phase3_training_eda.pbs`. This read-only job summarizes numeric quality and class-conditional feature distributions for November 3 training rows only. It streams later November 3 rows to apply the time cutoff but excludes them from feature statistics; December 1 test files are not opened. It writes only compact JSON/CSV reports outside the dataset root, never cleaned data or checkpoints. Check current walltime, then submit from the project root:

```bash
qsub hpc/jobs/phase3_training_eda.pbs
qstat -ans
```

Reports are written to `reports/dataset/phase3/eda_binary_train_20261128_001/`. The quantiles are estimated from deterministic-seed class-stratified samples; other numeric counts and moments stream across the full training partition. Review this report before deciding cleaning, preprocessing, or feature selection.
