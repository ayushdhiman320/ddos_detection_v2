# Phase 0 — Environment and Repository Inspection

**Inspection dates:** 2026-11-04 and refreshed 2026-11-17 (local session)  
**Scope:** Read-only inspection plus initial project documentation. No model training, CSV content profiling, or original dataset modification.

## Findings

### Workspace

- Workspace: `E:\ddos_detection_v2`.
- It existed and was empty at inspection time; it was not a Git repository.
- No older project files were present in this workspace.
- The five Phase 0 documents now in this workspace were created by this task.

### Local software and hardware

| Check | Observed result |
|---|---|
| Python | 3.14.6 at `C:\Users\ayush\AppData\Local\Python\pythoncore-3.14-64\python.exe` |
| PyTorch | Not importable / not installed in this Python environment |
| pandas, Polars, NumPy | Not importable / not installed in this Python environment |
| Conda command | Not found on PATH |
| `nvidia-smi` | Available; NVIDIA GeForce GTX 1650, 4 GiB reported, driver 592.82, CUDA driver capability 13.1 |
| PBS `qsub` | Not found locally |
| SSH | Windows OpenSSH 9.5p2 available |

These are workstation facts only and do not establish HPC software versions or GPU resources.

### Dataset paths and metadata-only inventory

- The specification names the authoritative HPC source `~/ayushminor/dataset/`; it could not be inspected remotely.
- A local candidate exists at `E:\ayushminor\dataset`.
- Metadata-only recursive inventory found these 18 CSV files:

| Relative path | Bytes |
|---|---:|
| `CSV-01-12\01-12\DrDoS_DNS.csv` | 2,133,307,948 |
| `CSV-01-12\01-12\DrDoS_LDAP.csv` | 917,302,277 |
| `CSV-01-12\01-12\DrDoS_MSSQL.csv` | 1,889,181,756 |
| `CSV-01-12\01-12\DrDoS_NetBIOS.csv` | 1,697,479,829 |
| `CSV-01-12\01-12\DrDoS_NTP.csv` | 645,008,606 |
| `CSV-01-12\01-12\DrDoS_SNMP.csv` | 2,172,579,815 |
| `CSV-01-12\01-12\DrDoS_SSDP.csv` | 1,252,689,219 |
| `CSV-01-12\01-12\DrDoS_UDP.csv` | 1,506,039,371 |
| `CSV-01-12\01-12\Syn.csv` | 637,312,127 |
| `CSV-01-12\01-12\TFTP.csv` | 9,302,011,115 |
| `CSV-01-12\01-12\UDPLag.csv` | 157,968,770 |
| `CSV-03-11\03-11\LDAP.csv` | 871,398,918 |
| `CSV-03-11\03-11\MSSQL.csv` | 2,386,225,228 |
| `CSV-03-11\03-11\NetBIOS.csv` | 1,418,461,105 |
| `CSV-03-11\03-11\Portmap.csv` | 78,611,080 |
| `CSV-03-11\03-11\Syn.csv` | 1,877,370,658 |
| `CSV-03-11\03-11\UDP.csv` | 1,792,797,298 |
| `CSV-03-11\03-11\UDPLag.csv` | 319,793,413 |

**Total local candidate size:** 31,055,543,940 bytes (about 31.1 GB decimal).

This confirms local filenames and sizes only. It does not verify actual labels, benign records, row counts, content identity, schema compatibility, capture properties, or equality with the HPC copy. CSV contents were not read.

### HPC and remote project paths

- Initial direct probes from this workstation to the blueprint's address `10.16.1.50` were denied, and the official resources URL was inaccessible through the browsing tool. The project owner subsequently uploaded the Phase 0 files and ran `hpc/phase0_inspect.sh` on the cluster.
- The inspection ran on login/management host `mgmt01`, account `richa.kumari`, home `/home/richa.kumari`, at 2026-11-17 15:31–15:32 +05:30. Confirm the account is the intended one for the project.
- `/home/richa.kumari/ayushminor/dataset` exists and contains the 18 expected CSV filenames. The listed sizes match the local candidate; this is metadata evidence, not content identity. The inventory found no additional CSV inside this dataset directory, but did not search outside it for benign traffic.
- `/home/richa.kumari/ayushminor/ddos_detection_v2` exists (directory metadata timestamp 2026-11-17 15:29). It was not created by this session. Inspect its contents before further upload or creation; do not overwrite it.
- The mounted `/home` filesystem reports 166T size, 79T available at inspection time. This is not an account quota.
- PBS clients `qsub`, `qstat`, `qdel`, and `pbsnodes` are present under `/opt/pbs/bin`. `qstat -Q` reported `workq` and `gpu` queues enabled/started. `qstat -Bf` reported server `mgmt01`, default queue `workq`, defaults of 1 CPU, PBS 23.06.06. A subsequent `qstat -Qf` showed both queues enabled/started with `max_user_run = 2`. Queue `resources_assigned` values are aggregate live usage, not capacities. The output did not establish per-job GPU/memory limits, walltime, GPU availability, or a safe resource request.
- Modules reported `cuda/12.8`. Conda lists the shared `pytorch-gpu` environment and a user environment `ddos_env`, among others. The current `/usr/bin/python` is Python 3.9.21 with PyTorch 2.5.1+cu121; the documented environment is Python 3.10.16/PyTorch 1.11.0 with CUDA build 11.1.
- On `mgmt01`, both Python environments report no CUDA device, and `nvidia-smi` cannot communicate with a driver. This is expectedly insufficient to validate compute-node GPU availability; do not run training on the management/login node.
- No compute job was submitted. The original dataset files remain untouched.

### Refreshed workstation checks (2026-11-17)

- Python remains 3.14.6; PyTorch, pandas, Polars, and NumPy are still not importable in that interpreter.
- Conda and PBS `qsub` remain unavailable locally.
- `nvidia-smi` reports an NVIDIA GeForce GTX 1650 with 4 GiB memory, NVIDIA driver 610.91, and CUDA UMD version 13.3. This is local hardware only.
- The dataset candidate still has 18 CSVs with the same listed file metadata and a total size of 31,055,543,940 bytes.
- The workspace remains without Git metadata; existing Phase 0 documentation is present.

### Remaining Phase 0 checks

1. Confirm `richa.kumari` is the intended project account, since the pasted HPC output shows that login and home path.
2. Inspect the contents of the already-existing remote project directory before any further upload; the metadata-only script did not enumerate project files.
3. Verify GPU and PyTorch CUDA availability in an approved short PBS compute job. The current evidence is from `mgmt01` only.
4. Inspect job walltime and memory rules and GPU request syntax/capacity before proposing job requests. `qstat -Qf` output so far does not show those limits. Home quota is now known and nearly at its hard limit; identify an approved project/scratch storage area before generating large artifacts.
5. Search the broader intended dataset area for benign CSVs during Phase 1; the script only inventoried CSVs within `~/ayushminor/dataset`.

### Latest user-provided project and quota check (2026-11-25)

- From `/home/richa.kumari/ayushminor/ddos_detection_v2`, `find . -maxdepth 2 -type f -printf '%P\n' | sort` listed only `hpc/phase0_inspect.sh`. The Phase 0 docs were not visible at this depth; verify/upload them if this remote tree is intended to contain the full project documentation.
- `command -v quota` found `/usr/bin/quota`; `quota -s` returned no text and exit code 1. The Lustre query `lfs quota -u "$USER" /home` reported 199,886,276 KiB used, a 104,857,600 KiB soft quota, and a 209,715,200 KiB hard limit. This is about 190.6 GiB used against a 100 GiB soft quota and 200 GiB hard limit, leaving about 9.4 GiB before the hard limit. File-count quota fields were zero. This is account-wide home usage, not project-specific usage.
- The shell output continues to show account `richa.kumari`; explicit confirmation this is the intended project account is still pending.
- The user prefers to upload code files to HPC and keep Phase 0 research documents locally. The required research documents will remain maintained in the local project; remote execution should retain the exact configs, logs, checkpoints, and artifacts needed to reproduce each run.

### Dataset directory listing confirmation (2026-11-25)

- The user ran `pwd` and `ls -R` from `/home/richa.kumari/ayushminor/dataset`. The output confirms the two expected directory trees (`CSV-01-12/01-12/` and `CSV-03-11/03-11/`) and all 18 named attack CSV files are present.
- The listing showed no benign-named CSV inside this dataset directory. This does not rule out benign traffic elsewhere in the account's dataset area, and the file contents and labels remain uninspected.
- No data files were read or changed as part of this confirmation.

## Proposed final repository structure

This proposal adapts the authoritative blueprint. It is not all created yet; large data/artifacts stay outside version control. The structure can be refined when profiling shows which modules and reports are needed.

```text
ddos_detection_v2/
├── configs/                 # dataset, labels, features, preprocessing, sequence, model, experiments
├── data/                    # project-owned interim/processed data only; raw source remains external/read-only
├── src/
│   ├── data/                # discovery, manifest, profiler, ingestion, cleaning, label mapping
│   ├── preprocessing/       # feature engineering/selection, splitting, normalization
│   ├── sequence/            # grouping, sequence generation, integrity validation
│   ├── models/              # CNN, BiLSTM, optional attention, flat and hierarchical models
│   ├── training/            # losses, trainer, checkpoints, experiment runner
│   ├── evaluation/          # metrics, comparisons, ablations, robustness
│   ├── realtime/            # packet/flow adapter, windowing, inference
│   ├── decision/            # alert/decision policy
│   └── utils/               # configuration, logging, reproducibility, device helpers
├── scripts/                 # explicit profiling, preparation, sequence, train/evaluate entry points
├── hpc/                     # verified PBS jobs, README, logs location (generated logs ignored)
├── experiments/             # run-specific E1–E5 configurations and outputs (artifacts ignored)
├── checkpoints/             # generated checkpoints; ignored by version control
├── reports/                 # dataset, training, evaluation, deployment evidence
├── tests/                   # data, preprocessing, sequence, model, training, realtime tests
├── Decision.md
├── flow.md
├── important_paper.md
├── README.md
├── requirements.txt or environment.yml  # choose after HPC environment inspection
└── .gitignore
```

## Environment and dataset inspection plan

### Authorized, read-only HPC inspection (before Phase 1)

1. Obtain authorized SSH access details through the user's established access method or current HPC administrator documentation; do not guess credentials.
2. Record `hostname`, user, current directory, OS/kernel, and filesystem mount/space information relevant to the user's account.
3. Inspect `~/ayushminor/` and `~/ayushminor/dataset/` using metadata/listing commands only; verify both existing project directories and never overwrite them.
4. Inventory recursive CSV paths, sizes, timestamps, permissions, and directory structure. Do not write into the source dataset.
5. Inspect available modules, Conda installation/environments, Python/PyTorch/CUDA versions, GPU visibility and memory, PBS client/server/queues, queue policy, storage quotas, and documented resource limits.
6. Confirm the exact new project path is absent or safely identifiable before creating it. Use only a new dedicated directory; stop if it already contains material.
7. Capture command outputs and date in a report; keep credentials and private key material out of reports.

### Phase 1 dataset profiling (after Phase 0 approval)

1. Enumerate all CSV candidates recursively, including files outside expected directories; do not assume the 18 names are exhaustive.
2. Inspect headers and sampled/raw label values before full content profiling; process very large files with chunked reads on an approved compute resource.
3. Produce per-file schema, row/label counts, missing/infinite/negative/duplicate metrics, timestamp and duration checks, and provenance/capture findings.
4. Validate benign traffic and label mappings from actual contents. Compare duplicate/overlap and schema compatibility without modifying originals.
5. Publish a manifest with source paths, counts, label mappings, duplicate information, merge/exclusion rationale, and unresolved questions. Do not silently discard sources.

## Unresolved assumptions and blockers

1. Can this user/session access the UPES HPC, and what is the supported connection method? The endpoint probe was denied.
2. Does the remote `~/ayushminor/dataset/` match the local candidate at `E:\ayushminor\dataset`? No checksum or content comparison has been made.
3. Is benign traffic present, and where? Filename and location remain unknown.
4. Are all 18 listed source files present remotely, and are there additional CSVs?
5. What are the actual labels, schemas, duplicate/overlap rates, timestamps, capture boundaries, and class counts?
6. Does the cluster still provide the software, queues, GPU devices and paths stated in the blueprint? What are the current quota and walltime/resource rules?
7. Can temporal capture/group identifiers support leakage-safe partitions and meaningful real-time causal sequences?
8. Should local documentation be committed to a newly initialized Git repository? Workspace currently has no `.git` metadata.
9. Should the local dataset be used for later profiling, or must Phase 1 operate only on the HPC source? No content access was taken in Phase 0.

## Phase 0 boundary

No original dataset file was modified. No dataset content was read, no training was started, and this session did not change any remote directory. The project owner uploaded Phase 0 files and the remote project directory is now present. At the time of the initial Phase 0 report, Phase 1 awaited user approval; the user approved Phase 1 on 2026-11-25. Full profiling is still pending approved PBS resource/storage details and execution on HPC.

## Phase 1 status (approved 2026-11-25)

- The user approved Phase 1. A chunked read-only profiling helper is implemented at `scripts/profile_dataset.py`; the user reports uploading it to HPC, but it has not been run against the source files.
- The user confirmed its `--help` output works under the cluster's `pandas1.5.3` interpreter. The user-provided `qstat -ans` shows CPU-only profile job `48670.mgmt01` running on compute node `gpu01` with one CPU, started 2026-11-25 at 15:42. The job has not completed; reports are pending.
- The user-provided HPC User Guide documents `qsub`, `qstat -ans`, PBS `select=1:ncpus=...:ngpus=...` syntax, and says both queues can access GPUs. It does not state default or maximum job walltime/memory. The profiler needs no GPU.
- The user's `ls -R` confirms 18 attack filenames in the remote dataset root. No benign filename appears there; a metadata-only search of the broader `~/ayushminor` area is the next discovery step.
- No source labels, schemas, row counts, quality metrics, timestamps, duplicates, or capture provenance have been profiled yet. No taxonomy validation or data manifest is available yet.
- The script reports chunk-local duplicate lower bounds and does not claim cross-file or cross-chunk deduplication. It refuses to overwrite report files and keeps output outside the source tree.
- Full profiling must be run via an approved PBS compute workload after walltime/memory/resource rules are confirmed. It must not run on `mgmt01`; no GPU is needed for profiling.
