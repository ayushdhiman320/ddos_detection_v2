# Decision Log

This file records project decisions chronologically. Proposed items are not implementation facts; update status only when supported by evidence.

## Decision ID: D001

Date: 2026-11-04

Phase: 0 — Environment and Repository Inspection

Component: Workspace initialization

Decision: Use the existing, empty `E:\ddos_detection_v2` directory as the new V2 workspace. Do not reuse or modify any older project directory. The directory is not currently a Git repository.

Reason: The requested workspace exists and inspection found no files or existing project content to overwrite.

Alternatives Considered: Creating a differently named sibling directory; using an existing project. Neither is justified by current inspection.

Impact: Initial Phase 0 documents can be created here. Repository version-control initialization remains a separate action.

Files Affected: `Decision.md`, `flow.md`, `important_paper.md`, `reports/phase0_environment_report.md`, `hpc/README.md`.

Validation / Evidence: `Get-ChildItem -Force` returned no children; `git status --short --branch` reported that this directory is not a Git repository.

Status: Validated

## Decision ID: D002

Date: 2026-11-04

Phase: 0 — Environment and Repository Inspection

Component: Dataset protection and discovery boundary

Decision: Treat `E:\ayushminor\dataset` as a local candidate copy only. Preserve it as read-only. Do not infer that it is the authoritative HPC dataset or inspect CSV contents in Phase 0.

Reason: The local directory exists and contains 18 CSVs in the two expected relative directory trees. The authoritative path in the specification is remote (`~/ayushminor/dataset/`), and this session cannot reach the HPC endpoint.

Alternatives Considered: Assume the local copy is identical to the HPC copy; begin profiling its CSVs now. Both would exceed available evidence or Phase 0 scope.

Impact: Phase 1 must verify the remote inventory, labels, schemas, benign traffic, and content-level details before data preparation decisions. File metadata can guide storage planning only.

Files Affected: `Decision.md`, `reports/phase0_environment_report.md`, `hpc/README.md`.

Validation / Evidence: Recursive metadata-only enumeration found 18 CSV files under `CSV-01-12/01-12/` and `CSV-03-11/03-11/`; no contents were read or written.

Status: Validated (local inventory only)

## Decision ID: D003

Date: 2026-11-04

Phase: 0 — Environment and Repository Inspection

Component: HPC environment

Decision: Mark all HPC configuration and remote filesystem details as unverified until an authorized SSH session or administrator-provided inspection is available. Do not create a remote project directory or submit jobs from this session.

Reason: A read-only SSH probe to the specification's host `10.16.1.50` failed with `Permission denied`; no SSH config file or alias is present. A failed connection cannot establish the remote state.

Alternatives Considered: Assume the guide's queue, environment, or paths remain current; retry using guessed credentials or hosts. Rejected because these are not verified and credentials/host guesses are unavailable.

Impact: Obtain working authorized access or a current HPC inspection transcript before finalizing job resources and the remote directory plan. No login-node workloads are authorized by this decision.

Files Affected: `Decision.md`, `reports/phase0_environment_report.md`, `hpc/README.md`.

Validation / Evidence: `ssh -o BatchMode=yes -o ConnectTimeout=8 10.16.1.50 ...` returned `connect to host 10.16.1.50 port 22: Permission denied`.

Status: Validated (access failure); remote facts unresolved

## Decision ID: D004

Date: 2026-11-04

Phase: 0 — Environment and Repository Inspection

Component: Sequence and modeling assumptions

Decision: Keep the specified shared CNN-BiLSTM and staged classification design as the research target, while leaving sequence construction, preprocessing, training settings, attention use, and HPC resource requests undecided pending data and environment evidence.

Reason: The specification requires temporal integrity and empirical comparisons; no CSV profiling, capture analysis, model work, or cluster verification has occurred.

Alternatives Considered: Choose specific windows, feature lists, split ratios, hyperparameters, or PBS resources now. These would be unsupported assumptions.

Impact: Phase 1 and later evidence gates must resolve these choices before implementation or training.

Files Affected: `Decision.md`, `flow.md`, `important_paper.md`, `reports/phase0_environment_report.md`, `hpc/README.md`.

Validation / Evidence: These choices depend on source contents, capture provenance, system versions, queue policies, and available compute resources, none of which are verified yet.

Status: Proposed

## Decision ID: D005

Date: 2026-11-17

Phase: 0 — Environment and Repository Inspection (refresh)

Component: Revalidation of local and HPC inspection evidence

Decision: Keep the local candidate inventory as metadata-only evidence and continue to treat HPC state as unknown. Refresh the workstation report with the current tool and GPU output. Do not start Phase 1 or create remote paths until remote access and the user's approval are in place.

Reason: The local candidate still contains the same 18 CSV paths and totals 31,055,543,940 bytes. Python is still 3.14.6 without PyTorch, pandas, Polars, or NumPy; Conda and `qsub` are unavailable locally. `nvidia-smi` now reports a GTX 1650 with 4 GiB, driver 610.91 and CUDA UMD 13.3. A second SSH probe to the documented endpoint again failed with permission denied, and the official HPC resources page could not be opened through the available web tool.

Alternatives Considered: Infer cluster settings from local hardware or the blueprint; profile the local CSV contents as though they were the authoritative HPC data. Neither is supported by current evidence.

Impact: Phase 0 is locally refreshed but the required live HPC inspection remains incomplete. Phase 1 dataset profiling and any HPC resource configuration remain gated.

Files Affected: `Decision.md`, `reports/phase0_environment_report.md`, `hpc/README.md`.

Validation / Evidence: Read-only PowerShell metadata inventory, Python module-availability checks, `nvidia-smi`, and a batch-mode SSH probe performed on 2026-11-17. No CSV content was opened and no PBS command was run.

Status: Validated (local facts); remote environment unresolved

## Decision ID: D006

Date: 2026-11-17

Phase: 0 — Environment and Repository Inspection

Component: HPC transfer and environment verification

Decision: The project owner will upload the local project to HPC. Provide a project-owned, read-only inspection script for the owner to run there; do not attempt to upload files or connect remotely from this session.

Reason: The owner stated they will handle transfer, while this session still cannot reach the documented host. A read-only script lets the owner capture actual cluster facts without sharing credentials.

Alternatives Considered: Ask the owner to share cluster credentials; keep retrying SSH; assume the guide's environment details are current. These are unnecessary or unsupported.

Impact: The live Phase 0 environment evidence remains pending until the script output is reviewed. Phase 1 still requires the user's explicit approval.

Files Affected: `Decision.md`, `hpc/README.md`, `hpc/phase0_inspect.sh`.

Validation / Evidence: Script contents reviewed for metadata-only discovery and stdout-only commands; it does not call dataset readers or write to files.

Status: Implemented (inspection helper); cluster facts pending

## Decision ID: D007

Date: 2026-11-17

Phase: 0 — Environment and Repository Inspection

Component: HPC inspection results and GPU verification

Decision: Treat the pasted inspection output as verified login-node and filesystem metadata only. Record the 18-file cluster inventory and PBS software/queue presence, but do not mark GPU availability or per-job resources as verified until checked on a compute node and against queue policy.

Reason: The script ran on `mgmt01` under `/home/richa.kumari`. Both installed PyTorch environments reported no available CUDA devices, and `nvidia-smi` could not communicate with a driver. PBS client/server and enabled queue state were visible, but queue listings do not show complete limits.

Alternatives Considered: Treat the CUDA-enabled PyTorch build or the `gpu` queue name as proof that GPU training is available. Rejected because login-node runtime checks found no GPU and queue-specific limits were not inspected.

Impact: Do not run training on `mgmt01` or choose PBS resource requests yet. A brief approved compute-node check and policy/quota inspection are still needed in Phase 0. The remote `ddos_detection_v2` directory already exists and must be inspected before any further upload.

Files Affected: `Decision.md`, `reports/phase0_environment_report.md`, `hpc/README.md`.

Validation / Evidence: User-provided stdout from `hpc/phase0_inspect.sh` on 2026-11-17; source data file contents were not read.

Status: Validated (login-node/PBS/dataset metadata); compute GPU and limits unresolved

## Decision ID: D008

Date: 2026-11-17

Phase: 0 — Environment and Repository Inspection

Component: Queue and storage-limit inspection

Decision: Extend the read-only inspection helper to query `qstat -Qf gpu`, `qstat -Qf workq`, and `quota -s` when available. Do not submit a PBS job until the returned constraints are reviewed.

Reason: The pasted output listed queue state and server defaults but not queue-specific resource policies, walltime, GPU request constraints, or the account quota.

Alternatives Considered: Infer limits from the queue summary or submit the guide's illustrative GPU job request immediately. Those would be unverified.

Impact: The owner can rerun the helper from the repository root or `hpc` directory to gather remaining read-only constraints. A compute-node GPU check remains pending.

Files Affected: `Decision.md`, `hpc/README.md`, `hpc/phase0_inspect.sh`.

Validation / Evidence: Script changes only add read-only PBS queue queries and quota reporting; no job submission or filesystem modification was added.

Status: Implemented; results pending

## Decision ID: D009

Date: 2026-11-17

Phase: 0 — Environment and Repository Inspection

Component: Queue configuration interpretation

Decision: Record `max_user_run = 2` for the enabled/started `gpu` and `workq` queues as the only queue-specific policy shown so far. Treat `resources_assigned` values as aggregate current usage, not capacity or per-job limits.

Reason: The user's rerun included `qstat -Qf gpu` and `qstat -Qf workq`. It reported both queues active and a max running job count per user, but did not show a walltime, per-job memory/GPU limit, or account quota.

Alternatives Considered: Infer GPU capacity or per-job resource limits from live aggregate assigned resources. Rejected because those values describe changing usage, not limits.

Impact: PBS availability is confirmed, but resource requests remain undecided. A compute-node GPU check and user quota check remain outstanding.

Files Affected: `Decision.md`, `reports/phase0_environment_report.md`, `hpc/README.md`.

Validation / Evidence: User-provided `qstat -Qf` output from `mgmt01`, 2026-11-17.

Status: Validated (visible queue settings only); resource limits unresolved

## Decision ID: D010

Date: 2026-11-25

Phase: 0 — Environment and Repository Inspection

Component: Remote project staging and quota evidence

Decision: Treat the remote project tree as not fully staged based on the latest listing, and treat quota as unknown. Do not infer no quota from blank `quota -s` output.

Reason: The user-provided listing from the remote project root showed only `hpc/phase0_inspect.sh` within depth 2. The subsequent quota command produced no visible output and no exit status.

Alternatives Considered: Assume the documentation exists deeper in the tree or that empty quota output means no quota. Neither conclusion is supported by the shown commands.

Impact: Verify/upload the Phase 0 documents in the remote project if HPC staging is intended. Check `command -v quota`, capture the command exit status, and consult cluster quota guidance if needed. No dataset contents were read and no remote files were changed by this session.

Files Affected: `Decision.md`, `reports/phase0_environment_report.md`, `hpc/README.md`.

Validation / Evidence: User-provided terminal output from 2026-11-25; the project listing shows one file and no visible quota report.

Status: Validated (listing/output); remote staging and quota unresolved

## Decision ID: D011

Date: 2026-11-25

Phase: 0 — Environment and Repository Inspection

Component: Home storage quota and documentation location

Decision: Keep `Decision.md`, `flow.md`, and `important_paper.md` maintained in the local project repository; the user may upload only selected runtime code to HPC. Treat HPC home storage as nearly full and do not place large generated data/checkpoints there until an approved storage area is identified.

Reason: The user prefers to upload code files rather than research documents. The reported Lustre quota is 199,886,276 KiB used against a 209,715,200 KiB hard limit, with the 104,857,600 KiB soft quota exceeded.

Alternatives Considered: Require all research docs to be copied into HPC immediately; treat the 79T filesystem free space as the user's available capacity. Neither is necessary or supported.

Impact: Preserve research traceability locally. Remote training must save its exact configuration and outputs in an approved location with enough quota; avoid copying the raw dataset or materializing large intermediate files into home.

Files Affected: `Decision.md`, `reports/phase0_environment_report.md`, `hpc/README.md`.

Validation / Evidence: User-provided `quota -s` exit status and `lfs quota -u "$USER" /home` output, 2026-11-25.

Status: Validated (quota figures); storage destination unresolved

## Decision ID: D012

Date: 2026-11-25

Phase: 1 — Dataset Discovery and Profiling

Component: Read-only source profiling

Decision: Implement a chunked Pandas profiler that discovers CSVs recursively under an explicit dataset root, records raw labels and schemas, computes streaming numeric/timestamp summaries, and writes compact reports outside the source tree. Report within-chunk duplicates as lower bounds, not dataset-wide exact counts.

Reason: The 18 source CSVs total about 31 GB, so full in-memory reads are inappropriate. The source must remain untouched, and the account home is close to its hard quota. Exact cross-chunk/cross-file duplicate indexing could require substantial resources and storage that are not yet approved.

Alternatives Considered: Load all files at once; write a full duplicate index into home; silently present chunk-local duplicate counts as global counts. Rejected for memory, storage, or accuracy reasons.

Impact: The first Phase 1 run can produce row/label/schema/quality/timestamp reports with bounded memory and small outputs. Duplicate overlap, capture provenance, and benign discovery outside the dataset root still need separate evidence.

Files Affected: `scripts/profile_dataset.py`, `flow.md`, `important_paper.md`, `hpc/README.md`.

Validation / Evidence: Implementation reviewed against the approved Phase 1 scope and 18-file metadata inventory. It has not been executed on the source data; no test suite was run.

Status: Implemented locally; HPC run pending

## Decision ID: D013

Date: 2026-11-25

Phase: 1 — Dataset Discovery and Profiling

Component: Profiler staging

Decision: Record the user's report that `scripts/profile_dataset.py` has been uploaded to the HPC project. Verify the interpreter and script entry point before starting a full dataset scan.

Reason: The script has not yet been run against source data, and the execution environment and resource policy must be confirmed first.

Alternatives Considered: Start scanning all 18 large files immediately on the management node. Rejected because it is a large workload and the management node has no visible GPU and is not the approved compute path.

Impact: Next action is a lightweight `--help` invocation under the listed `pandas1.5.3` Python environment. Full profiling remains pending PBS resource/storage guidance.

Files Affected: `Decision.md`, `flow.md`, `hpc/README.md`, `reports/phase0_environment_report.md`.

Validation / Evidence: User statement that the script upload is complete; remote file listing and runtime check are pending.

Status: User-reported upload; runtime unverified

## Decision ID: D014

Date: 2026-11-25

Phase: 1 — Dataset Discovery and Profiling

Component: PBS profile job

Decision: Prepare a CPU-only PBS job using the guide's `select` syntax, one CPU in `workq`, and the verified `pandas1.5.3` Python path. Do not request a GPU for dataset profiling.

Reason: The user confirmed the profiler launches with `--help` in that environment. The attached guide confirms `qsub`, `qstat -ans`, and `select` syntax and says both queues can access GPUs. This scan is CPU and storage I/O work. No site walltime/memory defaults were provided.

Alternatives Considered: Run the 31 GB scan on `mgmt01`; use the guide's 5-CPU/1-GPU example unchanged; guess a walltime. Rejected because the login node is not the compute path, profiling does not need a GPU, and the guide gives no walltime limit.

Impact: A PBS wrapper is available at `hpc/jobs/phase1_profile.pbs`. The user can submit it from the project root; if PBS rejects the request or applies an insufficient default walltime, share that scheduler output before retrying. The job writes compact reports in a unique project-owned directory and does not copy source data.

Files Affected: `hpc/jobs/phase1_profile.pbs`, `hpc/README.md`, `flow.md`, `reports/phase0_environment_report.md`.

Validation / Evidence: User-provided successful `--help` output and attached HPC User Guide. The job script has not been run or submitted.

Status: Prepared locally; HPC submission pending

## Decision ID: D015

Date: 2026-11-25

Phase: 1 — Dataset Discovery and Profiling

Component: Profiling job status

Decision: Record that the user submitted the Phase 1 profiling PBS job and it is currently queued. Do not submit a duplicate while it is pending.

Reason: The user reported that the job is in the queue.

Alternatives Considered: Submit another copy or start a parallel scan. Rejected to avoid duplicate source reads and competing resource use.

Impact: Wait for this job to run and complete. Then review its PBS log and generated reports before further dataset decisions.

Files Affected: `Decision.md`, `hpc/README.md`, `reports/phase0_environment_report.md`.

Validation / Evidence: User status update; job ID and scheduler details were not provided.

Status: User-reported queued

## Decision ID: D016

Date: 2026-11-25

Phase: 1 — Dataset Discovery and Profiling

Component: Profiling job runtime status

Decision: Record the profiler job as running and allow the existing job to finish; do not resubmit it.

Reason: User-provided `qstat -ans` shows job `48670.mgmt01`, queue `workq`, state `R`, one CPU, running on compute node `gpu01` since 15:42 on 2026-11-25.

Alternatives Considered: Submit a duplicate or interrupt the scan. Rejected because the current job is executing on a compute node and no failure was reported.

Impact: Wait for completion, then review its PBS log and generated reports before further dataset decisions.

Files Affected: `Decision.md`, `hpc/README.md`, `reports/phase0_environment_report.md`.

Validation / Evidence: User-provided `qstat -ans` output, 2026-11-25.

Status: User-provided scheduler evidence; running

## Decision ID: D017

Date: 2026-11-26

Phase: 1 — Dataset Discovery and Profiling

Component: Initial binary target and leakage-aware partition plan

Decision: For the first binary detection experiment, preserve the source `Label` value and derive a separate target as `BENIGN` when the trimmed source label equals `BENIGN`, otherwise `ATTACK`. Do not perform a row-wise random split. Before selecting partitions, verify capture/session provenance and cross-file flow overlap; prefer grouping records from the same capture/session or flow together. If provenance is insufficient, compare a chronological block split within verified capture boundaries and document its limitations. Keep the evaluation partitions at their natural class prevalence; any undersampling or weighting applies to training only.

Reason: Phase 1 reports show 70,427,637 rows across 18 source CSVs, including 113,828 `BENIGN` rows (0.1616%). Labels are already present, but some files contain multiple attack labels, label variants (`UDP-lag`/`UDPLag`), and 439 `WebDDoS` rows. A binary target can use the existing label column without collapsing or overwriting its raw values. Random row splitting risks putting related flows or adjacent capture traffic in both training and evaluation partitions.

Alternatives Considered: Relabel from filenames; discard mixed-label rows; merge attack-family spellings now; use a stratified random row split; balance validation/test to match training. Rejected because filenames do not consistently match row labels, raw labels should remain auditable, family mappings need separate evidence, random splitting can leak related traffic, and altered evaluation prevalence would hide operational false-positive behavior.

Impact: This establishes a target mapping and a split-design rule, not a processed dataset or training run. Exact grouping keys, split boundaries/percentages, feature exclusions, and training-only imbalance treatment remain pending capture/provenance and leakage analysis. Treat any previously unseen non-empty label as unresolved until its mapping is reviewed; do not silently map future labels.

Files Affected: `Decision.md`, `flow.md`, `important_paper.md`.

Validation / Evidence: User-reviewed Phase 1 reports in `reports/dataset/phase1/run_20261125_001`: all 18 files read successfully; 88 ordered columns per file; zero timestamp parse failures; 70,427,637 row total; 113,828 `BENIGN`; mixed attack labels occur in `LDAP.csv`, `MSSQL.csv`, `UDP.csv`, and both `UDPLag.csv` files. Within-chunk duplicate flow-ID counts are lower bounds and do not establish global uniqueness or overlap.

Status: Proposed and documented; dataset preparation and model training not started

## Decision ID: D018

Date: 2026-11-26

Phase: 1 — Dataset Discovery and Profiling

Component: Capture/time and cross-file Flow ID overlap inspection

Decision: Prepare a second read-only, chunked HPC scan that records per-file timestamp ranges and estimates pairwise overlap of trimmed Flow ID values with deterministic bounded-memory bottom-k/KMV sketches. It writes only project-owned JSON/CSV reports outside the dataset root. Treat estimates and zero sketch intersections as inconclusive; use results to guide exact follow-up or conservative split grouping.

Reason: The first profile has per-file timestamps and within-chunk duplicate flow-ID lower bounds, but no global cross-file comparison or capture/session key. Exact cross-file indexing across approximately 70 million records could require substantial temporary storage, which is not established as available under the nearly full home quota.

Alternatives Considered: Assume filenames identify captures; infer no cross-file overlap from non-overlapping timestamp ranges; build a full exact index in home. Rejected because the first two are not proof of grouping boundaries and the latter may exceed available storage.

Impact: `scripts/inspect_capture_overlap.py` and `hpc/jobs/phase1_overlap.pbs` are prepared locally for the user to upload and submit through PBS. The scan is CPU and I/O work, requests one CPU with no GPU, and performs another full source read. Verify the current queue walltime before submission. No data split or model training is authorized by this inspection plan.

Files Affected: `scripts/inspect_capture_overlap.py`, `hpc/jobs/phase1_overlap.pbs`, `flow.md`, `hpc/README.md`, `Decision.md`.

Validation / Evidence: Static review of paths, read-only Pandas CSV access, bounded per-file sketch design, output paths outside dataset root, and overwrite refusal. The helper has not been run against HPC data; approximate estimates remain subject to statistical error and cannot rule out small overlaps.

Status: Prepared locally; HPC upload and run pending

## Decision ID: D028

Date: 2026-12-01

Phase: 3 — Exploratory Data Analysis

Component: Training-only EDA completion and interpretation

Decision: Mark the Phase 3 EDA execution complete based on the downloaded reports. Record the verified counts and limitations; keep all final cleaning and feature allowlist decisions pending. Do not modify the source dataset or write a transformed dataset.

Reason: The report scan covers 7/7 November-group files and 20,356,746 rows (50,358 BENIGN; 20,306,388 ATTACK), matching the Phase 2 assignment audit. It reports zero missing/invalid timestamps, date mismatches, and unresolved training labels. Validation rows were excluded from feature statistics; December test rows were not read; source files were not modified.

Alternatives Considered: Treat Phase 3 as still processing; infer cleaning behavior directly from aggregate profiles; use December statistics to resolve development feature decisions. Rejected because the reports exist and reconcile, aggregate statistics do not establish row-level causes, and the December holdout restriction remains active.

Impact: `EDA_INTERPRETATION.md` and the full 82-row `feature_decision_table.csv` are available beside the raw EDA reports under `reports/dataset/phase3/eda_binary_train_20261128_001/`. A focused read-only audit was proposed for remaining ambiguities; the project owner later approved it under D029 and the script/PBS wrapper are now prepared locally. It has not been uploaded, submitted, or executed. No preprocessing or feature selection has been implemented.

Files Affected: `PROJECT_STATUS.md`, `RESEARCH_LOG.md`, `Decision.md`, `reports/dataset/phase3/eda_binary_train_20261128_001/EDA_INTERPRETATION.md`, `reports/dataset/phase3/eda_binary_train_20261128_001/feature_decision_table.csv`.

Validation / Evidence: `training_eda.json` states that counts match the split audit, test rows were not read, source files were not modified, and no transformed dataset was written. `training_feature_summary.csv` provides class-conditional feature summaries. The EDA quantiles are deterministic sample estimates; infinity signs and rowwise relationships are absent.

Status: EDA execution validated; interpretation recorded; cleaning decisions pending

## Decision ID: D029

Date: 2026-12-01

Phase: 3 — Exploratory Data Analysis / quality investigation

Component: Proposed focused feature-quality audit

Decision: The project owner approved the focused chunked, read-only audit restricted to November-group training rows before the existing cutoff. The user submitted the prepared HPC job and returned the output reports; results are recorded under D030.

Reason: Existing aggregates do not report positive versus negative infinity counts, unique rowwise overlap of the two rate features, association with zero flow duration, exact `-1` counts, exact rowwise equality of `Fwd Header Length` and `Fwd Header Length.1`, or the raw token categories behind 1,530 nonnumeric `SimillarHTTP` observations. These details determine whether values are invalid, sentinel-coded, duplicate exports, or reconstructable rates.

Alternatives Considered: Rerun complete EDA; begin replacing infinities/negatives; drop affected rows or columns. Rejected because none supplies missing causal relationships without unnecessary scans or irreversible assumptions.

Impact: `scripts/audit_training_feature_quality.py` and `hpc/jobs/phase3_feature_quality_audit.pbs` were prepared for one pass over only timestamp, label, duration, rates, packet/byte totals, suspicious negative fields, paired header columns, constant candidates, and `SimillarHTTP`. The user uploaded/submitted the job and returned reports. No December access, source writes, cleaned data, feature selection, or model training occurred.

Files Affected: `scripts/audit_training_feature_quality.py`, `hpc/jobs/phase3_feature_quality_audit.pbs`, `PROJECT_STATUS.md`, `RESEARCH_LOG.md`, `Decision.md`, `reports/dataset/phase3/eda_binary_train_20261128_001/EDA_INTERPRETATION.md`, `reports/dataset/phase3/eda_binary_train_20261128_001/feature_decision_table.csv`.

Validation / Evidence: The pre-audit EDA report lacked the targeted details; the downloaded focused-audit outputs are reviewed and summarized under D030.

Status: Approved and executed; results reviewed under D030.

## Decision ID: D030

Date: 2026-12-01

Phase: 3 — Exploratory Data Analysis / quality investigation

Component: Focused audit results and binary cleaning recommendations

Decision: Mark the focused audit complete based on the downloaded JSON/CSV reports. Record evidence-based binary cleaning recommendations, but do not implement preprocessing until the owner reviews/approves them. Preserve the December holdout restriction and retain all original source data.

Reason: Seven November-group files were scanned in 690.3 seconds. The 20,356,746 training rows (50,358 BENIGN; 20,306,388 ATTACK) reconcile with the split audit. Validation feature statistics and December data were excluded. Rate infinities and unique affected rows reconcile; positive-duration finite rates reconstruct with 100% agreement at the documented tolerance. The duplicate forward-header column is exactly equal on every training row; all 13 constant candidates were verified. The report also quantifies negative and sentinel-like observations.

Alternatives Considered: Repeat a full scan to correct every diagnostic; replace nonfinite/negative values immediately; drop affected rows. Rejected because the audit already provides sufficient evidence for proposed binary exclusions/handling, a direction-key reporting defect affects only the `min_seg_size_forward` packet-context breakdown, and source-preserving train-only preprocessing decisions have not yet been approved.

Impact: `feature_decision_table.csv` and `EDA_INTERPRETATION.md` now incorporate the audit evidence. Proposals include excluding 12 truly constant zero features, `SimillarHTTP` and its missingness indicator, duplicate `Fwd Header Length.1`, and highly corrupted `Fwd Header Length`/`min_seg_size_forward` from the binary model input; keeping finite rate observations and treating zero-duration rates as undefined in later training-only preprocessing; preserving initial-window -1 as a distinct sentinel candidate; and masking/reviewing negative `Bwd Header Length` observations. These remain proposals. The `min_seg_size_forward` packet-context output in JSON is invalid because the executed script joined it to backward packet counts; no forward-packet relationship is claimed. The local script's direction mapping was corrected after the run, but downloaded reports remain unaltered and no rerun was performed. No additional scan is currently planned because it would not change the proposed exclusion. No source data was changed, no cleaned dataset was written, and no model was trained.

Files Affected: `PROJECT_STATUS.md`, `RESEARCH_LOG.md`, `Decision.md`, `reports/dataset/phase3/feature_quality_audit_v1_20261201_001/feature_quality_audit.json`, `reports/dataset/phase3/feature_quality_audit_v1_20261201_001/feature_quality_summary.csv`, `reports/dataset/phase3/eda_binary_train_20261128_001/EDA_INTERPRETATION.md`, `reports/dataset/phase3/eda_binary_train_20261128_001/feature_decision_table.csv`.

Validation / Evidence: JSON reports all seven files successful, exact expected train/class counts, zero unresolved/timestamp/date issues, no December access, no source modification, no transformed dataset, and runtime 690.260 seconds. It reconciles 1,613,624 attack + 1,158 benign infinite field values; 807,455 unique zero-duration affected rows. All 19,549,291 finite positive-duration rate comparisons fall within the stated tolerance. Header duplicate compares equal in all 20,356,746 rows. No PBS stdout/log or scheduler exit code was included with the downloaded artifacts.

Status: Audit execution complete; evidence reviewed; cleaning proposals pending owner approval

## Decision ID: D031

Date: 2026-12-01

Phase: 3 closure / Phase 4 research planning

Component: Binary cleaning proposal and taxonomy/split checkpoint

Decision: Close Phase 3 data-quality investigation and record the owner-submitted final proposed Protocol A cleaning method. Verify that the feature inventory contains 82 candidates and that 16 proposed exclusions leave 66 eligible candidates. Prepare a Phase 4 evidence-based taxonomy and split-design checkpoint from prior reports and official CIC sources. Do not implement cleaning or use December source data.

Reason: The focused audit reconciles counts and provides sufficient evidence for the listed exclusions and treatments. Its only identified contextual defect affects the backward-packet association for `min_seg_size_forward`, not the valid negative counts supporting exclusion. The downloaded report lacks PBS stdout and exit code; neither is inferred. Existing reports provide label counts by dataset group, while the official CIC page provides candidate mechanism evidence and also contains inconsistencies requiring caution.

Impact: `EDA_INTERPRETATION.md` and `feature_decision_table.csv` now state the 16 exclusions, 66 remaining candidates, proposed rate imputation order, Bwd Header Length masking/imputation, `-1` preservation, metadata exclusions, and port/protocol provisional status. `reports/dataset/phase4/phase4_taxonomy_split_checkpoint.md` and `taxonomy_label_inventory.csv` record candidate mappings and counts, unresolved UDP distinctions, WebDDoS support, Protocol A/B alternatives, holdout implications and compute scope. All mappings and preprocessing remain pending owner approval. No December CSV, preprocessing, feature selection, split generation, training, or new HPC audit occurred.

Alternatives Considered: Start preprocessing immediately; merge labels by filename prefix; use a random row split; develop Protocol B on December while retaining it as final test. Rejected because the methodology is explicitly pending approval, label mechanisms and cross-group equivalence are not fully established, row correlation risks leakage, and development use would consume the current holdout.

Files Affected: `PROJECT_STATUS.md`, `RESEARCH_LOG.md`, `Decision.md`, `reports/dataset/phase3/eda_binary_train_20261128_001/EDA_INTERPRETATION.md`, `reports/dataset/phase3/eda_binary_train_20261128_001/feature_decision_table.csv`, `reports/dataset/phase4/phase4_taxonomy_split_checkpoint.md`, `reports/dataset/phase4/taxonomy_label_inventory.csv`.

Validation / Evidence: Feature CSV parsed with 82 rows; the exclusion inventory has 16 distinct features; arithmetic yields 66. Taxonomy counts were aggregated from the existing `binary_split_counts.csv` report; November partition label counts match the existing EDA report. Official CIC dataset page and cited IEEE paper DOI are referenced in the checkpoint.

Status: Phase 3 investigation complete; cleaning approval pending; Phase 4 research proposal prepared.

## Decision ID: D032

Date: 2026-12-02

Phase: 3 closure / Phase 5 design

Component: Accepted Protocol A binary cleaning and evaluation direction; preprocessing prototype design gate

Decision: The owner accepts Phase 3 as complete and approves the Protocol A binary cleaning methodology: the 16 listed feature exclusions leave 66 eligible candidates; retain both rate features, convert undefined rates to NaN, preserve valid zero durations and rows, fit median imputation on training-fit data only, mask invalid negative Bwd Header Length values, preserve initial-window -1 provisionally, exclude metadata, retain ports/protocol provisionally, and do not clip arbitrary outliers. Reassess these rules for Protocol B. Protocol A is November-only binary development with its existing split unchanged and December reserved for temporal generalization. Protocol B remains pending explicit approval. Do not access December source data or train models.

Reason: The owner explicitly approved the Phase 3 evidence-based cleaning proposal and described the two-protocol evaluation direction. The prototype should be reusable across protocols, but the current hierarchical taxonomy/split and December holdout role remain unresolved for Protocol B.

Impact: Update `MASTER_BLUEPRINT.md`, `PROJECT_STATUS.md`, `EXPERIMENT_PLAN.md`, and `RESEARCH_LOG.md` to distinguish approved Protocol A cleaning from pending Protocol B design. The approved preprocessing is not yet implemented. Before coding, present a reusable config-driven architecture, file layout, inner validation design, fit-only preprocessing strategy, artifact lifecycle, verification plan, HPC requirements and Protocol B reuse plan. No source files, full cleaned dataset, December data, or model training are authorized by this decision.

Proposed prototype design: keep the existing outer Protocol A assignment unchanged; create an approximately 85/15 chronological inner fit/validation partition entirely inside the existing November training interval; freeze the exact timestamp boundary before fitting; fit imputer and optional scaler only on inner-fit rows; transform validation with saved parameters. Use chunked CSV reading and synthetic fixtures, followed by a small November-only smoke sample. The 85/15 ratio and exact boundary are proposals for review, not a completed split. Keep scaling configurable; no model-experiment scaling profile has been chosen.

Files Affected: `MASTER_BLUEPRINT.md`, `PROJECT_STATUS.md`, `EXPERIMENT_PLAN.md`, `RESEARCH_LOG.md`, `Decision.md`.

Validation / Evidence: Prior reports establish the Phase 3 row/feature evidence and the current split. Existing November temporal-block reports are available for selecting an inner chronological boundary without another full EDA scan. No December source CSV was accessed.

Status: Protocol A cleaning approved; reusable pipeline design prepared for review; implementation and Protocol B pending.

## Decision ID: D033

Date: 2026-12-02

Phase: 5 — partition-aware preprocessing prototype

Component: Reusable Protocol A preprocessing implementation and inner split assessment

Decision: Implement the approved configuration-driven Protocol A preprocessing/data-loader prototype with chunked reading, strict schema checks, raw-label preservation, target/metadata separation, approved invalid-value handling, training-fit-only imputation, configurable scaling, versioned immutable artifacts and synthetic tests. Keep Protocol B inactive. Do not access December, create a full cleaned dataset, submit an HPC job or train models. Require a reviewed split manifest with status `approved_frozen` before any real-data fit.

Reason: The user approved implementation and asked for synthetic tests and a split-coverage check before freezing. Existing November 5-minute counts show that the nearest single-cutoff 85% row target has validation containing only BENIGN and Syn. Freezing that candidate would not meet the requested raw attack coverage review.

Impact: Added `configs/data/protocol_a_binary.json`, an inactive Protocol B template, reusable modules under `src/ddos_detection_v2/data/`, `scripts/prepare_dataset.py`, and 25 synthetic tests. Added a candidate report and a Phase 5 checkpoint. Median is exact for per-feature fit counts up to 25,000; beyond that the deterministic uniform row reservoir yields a reported approximate median. Standard scaling uses incremental float64 Welford statistics on imputed fit values; robust scaling uses deterministic reservoir quantiles; zero variance/IQR uses scale 1.0. Artifacts include the frozen split definition and state/config checksums and refuse overwrite. Frozen manifests require explicit binary-class, raw-label, boundary-flow, causal-sequence and owner review flags. No real source rows were processed; no fitted artifact exists.

Internal split evidence: closest 5-minute cutoff is 2018-11-03 11:35 parser-convention UTC. Fit is 18,602,481 rows (91.38%): BENIGN 21,747; LDAP 1,915,122; MSSQL 5,787,453; NetBIOS 3,657,497; Portmap 186,960; Syn 3,164,674; UDP 3,867,155; UDPLag 1,873. Validation is 1,754,265 rows (8.62%): BENIGN 28,611 and Syn 1,725,654. LDAP, MSSQL, NetBIOS, Portmap, UDP and UDPLag are absent. The boundary is not frozen and Flow ID overlap has not been checked around it. A rolling-origin grouped 5-minute block alternative with one-block embargo is proposed for review; no group manifest is created.

Validation / Evidence: `python scripts/prepare_dataset.py verify` passed 25 synthetic tests under local Python 3.14.6 using the standard library; `python -m compileall -q scripts src tests` passed. The split candidate report was derived from the existing temporal block report only. No source CSV, particularly no December CSV, was read. No HPC job was submitted.

Files Affected: `configs/data/protocol_a_binary.json`, `configs/data/protocol_b_hierarchical.template.json`, `src/ddos_detection_v2/`, `scripts/prepare_dataset.py`, `tests/data_pipeline/`, `reports/dataset/phase5/internal_split_candidate_20261202.json`, `reports/dataset/phase5/preprocessing_prototype_checkpoint.md`, and project status/plan/decision/log documents.

Status: Prototype implemented; synthetic tests passed; internal split and real-data fitting remain pending.

## Decision ID: D034

Date: 2026-12-02

Phase: 5 — grouped temporal validation design

Component: Rolling-origin fold planning, boundary audit and preprocessing isolation

Decision: The owner approves the rolling-origin grouped temporal direction with three folds as the initial target, whole five-minute blocks, chronological fit-before-validation ordering, non-overlapping validation intervals where practical, at least one five-minute embargo block, both BENIGN and ATTACK in every fit and validation partition, and maximum raw-label coverage over the validation union. Do not force every raw attack label into both sides. Up to four folds may be considered only if verified aggregate evidence shows meaningful additional coverage. The exact manifest, embargo width and boundary intervals remain pending review; do not freeze or fit yet.

Aggregate-only candidate evidence: `coverage_priority_3fold` validation intervals cover all seven November raw attack types over 15,747,224 unique validation rows (77.356% of the original November training partition). Fold fit rows are 5,167, 6,473,835 and 14,556,097. Fold 1 has only 5,167 fit rows (3,867 BENIGN / 1,300 ATTACK), so it is a low-data early generalization check and not representative of full-scale training. Its validation has 5,764,656 rows; folds 2 and 3 have 5,092,330 and 4,890,238 validation rows. Embargo rows are 642, 2,989,932 and 875,240. A larger-fit three-fold alternative starts with 1,734,559 fit rows but lacks Portmap in the validation union and contains 96 NetBIOS validation rows. Three folds already achieve 7/7 label coverage, so no fourth fold is recommended now. Complete exact intervals and raw-label counts are in `reports/dataset/phase5/rolling_origin_candidates_20261202/`.

Reason: Existing verified five-minute aggregates show attack types occur in sequential capture intervals. The single chronological 11:35 cutoff was rejected because validation contains only BENIGN and Syn. A coverage-oriented grouped design reveals unseen-attack generalization while retaining binary support. One block is a candidate embargo only; it does not guarantee independence. Flow ID recurrence is not proof of duplicate events.

Impact: Added `scripts/plan_temporal_folds.py` and aggregate-only fold JSON/CSV; added `validate_fold_collection`, minimum embargo coverage checks, fold IDs to independent preprocessing artifacts, and a guarded `final_refit` manifest role requiring model-selection lock and separate final-refit approval. Added synthetic tests for fold collection overlap, embargo enforcement, artifact fold IDs/cross-fold state reuse and final-refit gating. Prepared `scripts/audit_temporal_fold_boundaries.py` and `hpc/jobs/phase5_boundary_flow_audit.pbs`; they have not run/submitted. The audit reads four columns from the seven November sources in one pass, checks all candidate boundaries, considers both timestamp start/end interpretations, and reports hashed Flow ID recurrence as screening evidence. Do not access December or train models.

Historical validation status as of 2026-12-02: candidate counts came from `temporal_label_blocks.csv`; no source CSV was read and the HPC check had not yet been run. Later operator-reported verification is recorded in D038; later boundary results are recorded in D037.

Status: Three-fold direction approved; coverage-priority candidate recommended for boundary review; exact manifest and audit pending.

## Decision ID: D035

Date: 2026-12-02

Phase: All phases — permanent research visualization and result logging

Component: Paper-ready figures, numerical provenance and future experiment records

Decision: Apply `VISUALIZATION_PLAN.md` at every development phase. Generate figures/tables when meaningful results are produced, save numerical values and provenance, use Matplotlib Agg and consistent publication standards, store versioned phase/run directories, and maintain `reports/figures/FIGURE_INDEX.csv`. Preserve numerical outputs and offer a separate plot command if plotting dependencies are unavailable. Never fabricate results or silently overwrite final figures. Every future training run must retain enough versioned metrics/history/curve coordinates and resource data to regenerate its figures without retraining.

Impact: Added `VISUALIZATION_PLAN.md`, root `AGENTS.md`, `scripts/generate_research_figures.py`, a figure index header and 13 report-derived figure-data CSVs plus provenance under `reports/figures/data/20261202_001/`. Updated `MASTER_BLUEPRINT.md`, `EXPERIMENT_PLAN.md`, `PROJECT_STATUS.md`, the Phase 5 checkpoint and research log. No source scan, December source access, preprocessing fit, training or job submission was authorized or performed.

Validation / Evidence: The current Windows Python environment has no Matplotlib or Seaborn. The data-only exporter created 13 CSVs and provenance from existing reports; no figure files are claimed. The separate Matplotlib rendering command is ready for a verified plotting environment. December aggregate split counts are limited to descriptive retrospective visuals and were not used to tune or select fold candidates.

Status: Permanent policy adopted; numerical inputs exported; plots pending a Matplotlib-capable environment.

## Revised blueprint synchronization — 2026-11-30

Status: PROPOSED / PENDING approval where changes conflict with existing decisions.

The user supplied a revised master specification proposing the Behavior-Driven Asymmetric Hierarchical CNN-BiLSTM (BAH-CNN-BiLSTM), five operational phases, up to four classification stages, a 14-core/two-optional experiment scope, and a behavior-driven reflection hierarchy. Preserve this as a new proposed research direction; do not overwrite earlier decisions or imply it is fully approved.

Explicitly retain the prior December 1 test-data restriction. The revised document also proposes hierarchical split protocols and taxonomy changes; these conflict with or extend prior binary split decisions and require explicit methodology approval before implementation or December data access. In particular, the verified binary audit D026 is an existing count audit, not permission to use December data for development or to construct a hierarchical split.

Historical note as of 2026-11-30: the revised specification stated that the Phase 3 EDA job was processing, and outputs were not yet verified during that documentation synchronization. Superseded on 2026-12-01 by Decision D028 after the downloaded reports were inspected and reconciled. Phase 3 execution is complete; feature-quality follow-up and final cleaning choices remain pending.

The prior split plan D024, audit D026, raw-label findings, and Flow ID caveats remain historical evidence. The revised architecture does not erase those findings. No training has occurred.

## Decision ID: D026

Date: 2026-11-28

Phase: 2 — Split Preparation (audit only)

Component: Split assignment audit results

Decision: Validate the D024 timestamp/date assignment rules for the current 18 source files: train 20,356,746 rows (50,358 benign; 20,306,388 attack), validation 7,779 rows (6,607 benign; 1,172 attack), and December 1 test 50,063,112 rows (56,863 benign; 50,006,249 attack). The audit found zero missing/invalid timestamps, date mismatches, unresolved labels, or unassigned rows. Keep the split plan, but scope validation claims to a late-period false-alarm check and Syn attack positives because all validation attack rows have raw label `Syn`.

Reason: The downloaded split audit scanned all 18 files and exactly reconciled with Phase 1 row totals. The JSON reports cutoff `2018-11-03T15:55:00+00:00`, `source_files_modified: false`, and `split_datasets_written: false`. Validation's attack-family support is narrow even though both binary classes are present.

Alternatives Considered: Describe the validation window as broad attack validation; treat successful assignment audit as creation of split data; tune against the December 1 test set. Rejected because only Syn is represented among validation attacks, the audit writes counts rather than row partitions, and test data must remain untouched during model selection.

Impact: The provisional split assignment is verified for the current source inventory. No row-level train/validation/test files were created and no training ran. Next work is Phase 3 EDA and preprocessing design using the frozen assignments: detailed training-feature quality/leakage analysis, cleaning rules, feature policy, and train-fitted transformations. Preserve test for final evaluation.

Files Affected: `Decision.md`, `flow.md`, `important_paper.md`.

Validation / Evidence: `reports/dataset/phase2/split_audit_binary_v1_20261128_001/binary_split_audit.json` and `binary_split_counts.csv`; 18/18 files scanned, no errors, zero unassigned rows. The source data remain read-only.

Status: Validated assignment counts; row-level split implementation pending

## Decision ID: D027

Date: 2026-11-28

Phase: 3 — Exploratory Data Analysis

Component: Training-only feature quality and distribution profile

Decision: Prepare a read-only, chunked EDA pass over November 3 training rows only, using the D024 cutoff. Stream later rows from the same November 3 files only to route by timestamp; exclude those validation rows from feature statistics and do not open December 1 test files. Report exact missing/nonnumeric/infinite counts and streaming moments, plus approximate quantiles from a deterministic class-stratified row sample. Exclude Flow ID, endpoint IPs, timestamp, Label, and index-like columns from candidate feature statistics; keep ports, protocol, and other flow features for review rather than preemptively dropping them.

Reason: The split audit verified the assignment counts and confirmed the original CSVs remain untouched. EDA must guide cleaning and feature decisions without using the held-out test distribution for model choices. The training partition has severe binary imbalance, so quantile sampling is stratified and explicitly labeled as approximate.

Alternatives Considered: Profile train, validation, and test together for feature selection; create a cleaned copy during EDA; decide the feature allowlist before examining training feature quality. Rejected to protect the test set, preserve the original data, and base decisions on observed training evidence.

Impact: `scripts/eda_training_split.py` and `hpc/jobs/phase3_training_eda.pbs` are prepared locally for upload. They write only small JSON/CSV reports outside the source tree; no processed data, split copies, or model artifacts are produced. The output will inform later cleaning and preprocessing rules, which remain unimplemented.

Files Affected: `scripts/eda_training_split.py`, `hpc/jobs/phase3_training_eda.pbs`, `flow.md`, `hpc/README.md`, `Decision.md`.

Validation / Evidence: Static review of read-only chunked CSV input, train timestamp cutoff, feature exclusions, deterministic stratified quantile sampling, output containment, and overwrite refusal. The EDA script has not run on HPC.

Status: Prepared locally; HPC upload and run pending

## Decision ID: D021

Date: 2026-11-28

Phase: 1 — Dataset Discovery and Profiling

Component: Exact sampled Flow ID pair audit interpretation

Decision: Record that the DNS/SNMP audit found 2,723 exact shared Flow ID strings in the two 20,000-ID deterministic samples. For these sampled IDs, DNS has 3,298 rows labeled `DrDoS_DNS` and SNMP has 3,312 rows labeled `DrDoS_SNMP`; sampled ID timestamp intervals are disjoint, with the SNMP interval 44.27–83.72 minutes after the DNS interval (median 66.49 minutes). Treat this as evidence of identifier recurrence across time, not as proof that identical flow events were duplicated. Exclude Flow ID itself from model inputs and do not use it alone as a split group key.

Reason: Exact string equality was checked for the sampled common IDs, but the intervals are separated by tens of minutes and the per-file labels differ as expected for these attack files. This makes a reusable tuple/key interpretation plausible, while the audit still does not establish the exact field semantics or the overlap across every unique ID in both files.

Alternatives Considered: Treat every matching Flow ID as the same event and group all such rows together; regard matching IDs with different attack labels as label errors; consider the sampled audit a full-file exact overlap count. Rejected because separate timestamps show the matches are not simultaneous sampled events, distinct attack labels are expected across the two files, and only bounded samples were audited.

Impact: Keep row-wise random splitting excluded. Do not group solely by Flow ID. Evaluate temporal/date/capture-block splits and document the generalization question each split answers. Exact split boundaries, leakage controls for other identifiers/features, and a broader overlap audit remain pending. No split or training dataset has been created.

Files Affected: `Decision.md`, `flow.md`, `important_paper.md`.

Validation / Evidence: Downloaded `reports/dataset/phase1/exact_flow_sample_dns_snmp_20261126_001/flow_id_pair_audit.json`: 2,723 exact shared strings across samples; 2,723 paired fingerprints; 0 timestamp parse failures; 0 overlapping per-ID time intervals; 2,723 IDs have a single raw label in each file. The audit does not disclose raw Flow ID values and is not a full-file index.

Status: Validated for audited samples; full-file overlap and Flow ID semantics unresolved

## Decision ID: D022

Date: 2026-11-28

Phase: 1 — Dataset Discovery and Profiling

Component: Provisional chronological split evaluation and label-bucket inspection

Decision: Prepare a read-only 5-minute label-bucket profile for the November 3 source files. Use the results to assess whether a chronological validation cutoff within that date group preserves both binary classes. The provisional evaluation is train/validation on November 3 and a later-date test on December 1; do not fix the cutoff, build partitions, or train until bucket counts and temporal integrity are reviewed.

Reason: The date folders contain 56,965 `BENIGN` rows among 20,364,525 rows on November 3 and 56,863 `BENIGN` rows among 50,063,112 rows on December 1. The binary classes exist on both dates, while their natural benign prevalence differs. The exact sampled Flow ID audit indicates recurrence across non-overlapping time intervals, so a later-date evaluation is more meaningful than a row-wise random split, but the November 3 label distribution over time is needed before choosing the internal validation window.

Alternatives Considered: Randomly split rows; choose an arbitrary percentage-based time cutoff now; use Flow ID as the sole grouping key. Rejected because random rows can mix time-related identifiers, the time/class support by bucket has not yet been measured, and Flow ID recurs across separated attack periods.

Impact: `scripts/profile_temporal_label_blocks.py` and `hpc/jobs/phase1_temporal_labels_nov03.pbs` are prepared locally for user upload and PBS submission. The job reads only timestamp and label columns from November 3 CSVs, writes compact reports outside the dataset, requests one CPU/no GPU, and does not create a split. Review natural per-date class prevalence in final evaluation.

Files Affected: `scripts/profile_temporal_label_blocks.py`, `hpc/jobs/phase1_temporal_labels_nov03.pbs`, `flow.md`, `hpc/README.md`, `important_paper.md`, `Decision.md`.

Validation / Evidence: Dataset profiler manifests report the date-group row and benign counts above. The helper and PBS wrapper were reviewed statically for chunked read-only input, output-directory protection, and refusal to overwrite report files. No split or training data has been generated.

Status: Proposed; temporal bucket scan pending

## Decision ID: D023

Date: 2026-11-28

Phase: 1 — Dataset Discovery and Profiling

Component: November 3 temporal label distribution

Decision: Record the completed temporal profile as evidence that a chronological validation block can contain both classes, while noting attack counts are concentrated in early bursts. Use 15:55 UTC as a candidate cutoff for discussion only: rows before it contain 20,356,746 rows (50,358 benign; 20,306,388 attack); rows at/after it contain 7,779 rows (6,607 benign; 1,172 attack). Do not call this an 80/20 row split or materialize it until the validation purpose, chronology policy, and source timezone assumption are confirmed.

Reason: The report covers 7 files and 20,364,525 rows with no missing labels, missing timestamps, or parse failures. Both classes appear in all 101 five-minute buckets. However, 50% of attacks occur by 10:40 UTC and 99% by 11:35 UTC, so a time-based split yields a drastically different row distribution and class prevalence than a random or row-count split.

Alternatives Considered: Choose a random row split; use a fixed duration fraction and describe it as the same fraction of rows; immediately commit to the late 21-bucket validation tail. Rejected because of temporal leakage risk, the burst-skewed event distribution, and the validation claim/cutoff still needing review.

Impact: The proposed forward-date test remains December 1, with November 3 used for training and validation. The last 105 minutes on November 3 are a candidate validation segment (15% attack, 85% benign), while earlier November 3 is about 99.75% attack. Keep validation/test at natural prevalence and perform any imbalance treatment only on training. Raw timestamps lack timezone offsets; the helper's UTC interpretation is a parser assumption. No split files or training data have been generated.

Files Affected: `Decision.md`, `flow.md`, `important_paper.md`.

Validation / Evidence: Downloaded `reports/dataset/phase1/temporal_labels_nov03_20261128_001/temporal_label_blocks.json` and `.csv`; all 7 files scanned successfully, 101 combined buckets, 0 missing timestamps, 0 parse failures, 0 missing labels.

Status: Validated temporal-profile findings; split cutoff remains provisional

## Decision ID: D024

Date: 2026-11-28

Phase: 1 — Dataset Discovery and Profiling

Component: Provisional binary train/validation/test time boundaries

Decision: Adopt the following split plan for the first binary evaluation, without materializing data yet: train on November 3 rows with parsed timestamp earlier than `2018-11-03 15:55:00` (UTC parser convention); validate on November 3 rows at or after that cutoff; test on all December 1 rows. Treat the late November 3 validation window as a quiet-period/false-alarm check, not as a representative random sample or 20% of records. Keep test data untouched during model selection.

Reason: The time-bucket report shows the final 105 minutes have both classes and contain 6,607 benign plus 1,172 attack rows. This is enough class support for an initial binary validation check, while directly testing behavior after the major attack bursts. The earlier November 3 segment contains 20,306,388 attack and 50,358 benign rows. December 1 contains 50,006,249 attack and 56,863 benign rows and is the later date group, supporting a forward-date test. Each set retains its natural prevalence.

Alternatives Considered: Randomly sample rows across dates; use elapsed-time fractions as row-count fractions; select the late block as a representative generalization estimate; tune on the December 1 test. Rejected because rows are concentrated in attack bursts, the tail is much more benign than the training distribution, and the later date must remain untouched for the planned test.

Impact: The split policy and boundaries are defined for planning only. Before creating partitions, implement timestamp-based assignment without changing source files, exclude `Flow ID` from model features, decide endpoint/identifier feature policy, and confirm source timezone semantics. Do not materialize large copies under `/home`, which is near quota; prefer on-the-fly filtering or an approved storage area. Build sequences separately inside train, validation, and test so no sequence crosses a boundary. No split data or training run has been created.

Files Affected: `Decision.md`, `flow.md`, `important_paper.md`.

Validation / Evidence: `reports/dataset/phase1/temporal_labels_nov03_20261128_001/temporal_label_blocks.json` and `.csv`; 101 five-minute buckets have both binary classes, no timestamp/label missingness was reported, and the candidate partition counts are 20,356,746 train rows, 7,779 validation rows, and 50,063,112 later-date test rows before any filtering. Timestamp source values lack offsets; `UTC` follows the current parser convention.

Status: Split boundaries selected provisionally; implementation and feature policy pending

## Decision ID: D025

Date: 2026-11-28

Phase: 2 — Split Preparation (audit only)

Component: Read-only split assignment validation

Decision: Prepare a chunked HPC audit of which rows would enter the D024 train, validation, and test partitions. Compare source path/date, parsed timestamp, raw label mapping, and counts; route rows with unknown path/date, missing/unparseable timestamps, or unrecognized labels to unresolved audit totals. The job writes only compact project-owned reports and does not materialize partitions or train a model.

Reason: D024 defines the candidate cutoff from Phase 1 evidence, but exact full-source assignment counts and any exclusions must be verified against the raw HPC CSVs before implementing a training loader. The original dataset must remain unchanged, and large duplicate split files are unnecessary for this audit.

Alternatives Considered: Begin training directly from assumptions; create full train/validation/test copies before counting unresolved rows; make a row-wise random split. Rejected because split integrity must first be verified, copying source data is unnecessary, and random assignment would weaken temporal evaluation.

Impact: `scripts/audit_binary_split.py` and `hpc/jobs/phase2_binary_split_audit.pbs` are prepared locally for upload. The CPU job scans source CSVs in chunks, writes a small JSON and CSV summary outside the dataset root, and requests no GPU. Review the audit output before any training data loader or training job is implemented.

Files Affected: `scripts/audit_binary_split.py`, `hpc/jobs/phase2_binary_split_audit.pbs`, `flow.md`, `hpc/README.md`, `Decision.md`.

Validation / Evidence: Static review of read-only chunked input, expected path/date rules, timestamp cutoff, existing observed-label allowlist, output containment, and report overwrite refusal. The helper has not been run on HPC.

Status: Prepared locally; HPC upload and run pending

## Decision ID: D019

Date: 2026-11-26

Phase: 1 — Dataset Discovery and Profiling

Component: Initial interpretation of Flow ID overlap scan

Decision: Record the completed scan as approximate evidence that Flow ID strings recur across many files, particularly within each date directory. Do not use the estimates as exact overlap counts or treat a zero sketch intersection as no overlap. Do not finalize train/validation/test groups until representative exact Flow ID matches and the identifier's semantics are checked.

Reason: The downloaded report scanned all 18 files and found shared sketch hashes in 43/55 pairs within `CSV-01-12`, 13/21 pairs within `CSV-03-11`, and 7/77 cross-date pairs. Its largest estimated pair is `DrDoS_DNS.csv` vs `DrDoS_SNMP.csv`, with about 588,634 shared unique IDs and Jaccard 0.0742. A 20,000-item bottom-k/KMV estimate is not an exact index; small sketch intersections have considerable uncertainty. The per-file timestamp ranges are valid with zero parsing failures but cannot identify capture/session boundaries alone.

Alternatives Considered: Treat every file as an independent group; infer no leakage from timestamp order; use the estimates as exact repeated-event counts; merge all rows sharing a Flow ID without checking its meaning. Rejected because filenames/times do not establish independence, and a matching identifier may represent a repeated 5-tuple rather than the same event.

Impact: Use the signal to reject row-wise random splitting as the default. The next evidence step is a targeted exact check of shared Flow ID values and labels for representative high-overlap pairs, plus a determination of what the Flow ID field encodes. Split boundaries remain undecided. No processed data or training run has started.

Files Affected: `Decision.md`, `flow.md`, `important_paper.md`.

Validation / Evidence: Downloaded `reports/dataset/phase1/flow_overlap_20261126_001/capture_overlap.json` and `capture_overlap_pairs.csv`; remote job log `ddos_v2_overlap.o48829` reports successful completion on `gpu01` and states source CSVs were not modified.

Status: Validated as approximate overlap evidence; exact matches and grouping unresolved

## Decision ID: D020

Date: 2026-11-26

Phase: 1 — Dataset Discovery and Profiling

Component: Exact-value audit for a high-overlap Flow ID pair

Decision: Prepare a read-only audit of the deterministic bottom-k Flow ID samples from `DrDoS_DNS.csv` and `DrDoS_SNMP.csv`. Intersect sampled IDs by exact trimmed string equality, then reread those two files to count each sampled shared ID's rows, source labels, and timestamp range. Do not claim a complete exact overlap count for the entire files.

Reason: The approximate scan flagged this pair with the strongest overlap estimate (about 588,634; Jaccard 0.0742). A bounded sample audit can verify exact shared values and whether sample IDs have consistent labels/times without creating a multi-million-ID index in the nearly full home filesystem.

Alternatives Considered: Treat the sketch estimate as exact; build a full in-memory or disk-backed index in home; infer flow-event identity from a matching identifier. Rejected because the estimate has statistical error, full exact indexing may require substantial memory/storage, and Flow ID may be a reusable tuple key.

Impact: `scripts/audit_flow_id_pair.py` and `hpc/jobs/phase1_audit_dns_snmp.pbs` are prepared locally. The job scans each target CSV twice, requests one CPU/no GPU, and writes a compact JSON report outside the source tree. Verify the current queue walltime before submission. The result will validate exact matches only among the sampled shared IDs; group selection remains pending.

Files Affected: `scripts/audit_flow_id_pair.py`, `hpc/jobs/phase1_audit_dns_snmp.pbs`, `flow.md`, `hpc/README.md`, `Decision.md`.

Validation / Evidence: Static review confirms deterministic sampling uses the same Flow ID hash and trimming rules as the completed overlap helper; the audit compares retained strings directly and uses read-only CSV readers. It has not been run against HPC data.

Status: Prepared locally; HPC upload and run pending

## Decision ID: D036

Date: 2026-12-02

Phase: Phase 5 rolling-origin roles, score aggregation, and audit gate

Decision: The owner approves the `coverage_priority_3fold` role assignment for continued boundary review. Fold 1 is a low-data/unseen-attack stress fold; Folds 2 and 3 are primary model-selection folds. Report all three folds individually. Exclude Fold 1 from the primary aggregate and do not add a fourth fold. The exact split intervals remain provisional pending boundary evidence and explicit freezing of the manifest.

Evaluation rule: Before training, document and freeze the metric, decision threshold/rule, and aggregation. The current proposal is an equal arithmetic mean of the same per-fold metric on Folds 2 and 3. Show both individual fold values; report Fold 1 separately. Metric choice and threshold policy remain open and no model score exists.

Training-sample proposal: Fit preprocessing on the complete eligible fit partition. For an initial model pilot, propose a deterministic maximum of 50,000 training examples per fold, using all 5,167 Fold 1 rows; protect up to 10,000 BENIGN examples and at least 500 per available raw attack label; allocate remaining slots iteratively proportional to square-root stratum counts, capped at availability with unfilled slots redistributed. Break integer remainders by sorted raw-label name and select rows by a stable hash of seed, relative file path and source row number. Record row keys, seed, availability, selected counts and ratios. Exact quotas and allocation remain unfrozen. Primary validation for Folds 2 and 3 uses all rows at natural prevalence and streaming evaluation; a sampled validation subset may only support a labeled runtime smoke check.

Validation: Synthetic seven-file audit fixture confirmed one start-convention and one completion-convention event spanning Fold 1's full five-minute gap, one repeated Flow ID group around 09:55, and correct maximum duration 720,000,000 microseconds. The fixture also verified gap counts are not multiplied by the number of boundaries. The audit normalizes timestamp resolution to nanoseconds to support pandas versions that return microsecond-resolution datetimes. 29 synthetic project tests and `compileall` pass locally. No source CSV, December source, actual HPC environment, or real model fit was accessed.

Historical impact as of 2026-12-02: fold roles and score gates were recorded; the boundary audit and HPC compatibility checker had not yet run. The actual audit and later operator-reported compatibility result are documented in D037/D038. Corrected figures for the audit are separately indexed under run `20261203_boundary_002`.

Historical open gates as of 2026-12-02: inspect compatibility output and audit findings, freeze intervals, agree on score rules and determine smoke-fit scope. The audit and operator-reported compatibility check have since been reviewed/recorded. Exact split and metric/threshold choices still require owner approval; deterministic training quota allocation remains a later pre-training decision.

Status: Approved roles; implementation/read-only preparation complete; audit and model execution pending.

## Decision ID: D037

Date: 2026-12-03

Phase: Phase 5 — rolling-origin boundary evidence

Component: HPC boundary audit for `coverage_priority_3fold`

Decision: Record the completed audit as evidence that no measured flow-duration interval spans both edges of any of the five provisional gaps, under either tested timestamp convention. Keep `coverage_priority_3fold` provisional and do not freeze or approve exact split intervals based on this audit alone.

Reason: The audit completed successfully and scanned all 20,364,525 rows of the seven November capture files. It found a maximum valid duration of 119,997,515 µs, zero parse/invalid-duration failures, and zero complete-gap crossings in both `[Timestamp, Timestamp + Duration]` and `[Timestamp - Duration, Timestamp]` checks. Boundary-local crossings and substantial bounded Flow ID recurrence around 10:35–10:40 remain inconclusive. Source timestamp timezone/semantics are unconfirmed, and Flow ID recurrence does not prove same-event identity or leakage.

Alternatives Considered: Treat no complete-gap crossings as proof of statistical independence or automatically freeze the candidate; reject the candidate based only on recurring Flow IDs. Both are rejected because neither inference is supported by this audit.

Impact at the time of D037: preserve the current outer Protocol A assignment and keep the inner-fold manifest unfrozen. The operator subsequently reported that the separate synthetic HPC compatibility probe passed (D038). Exact intervals and scoring policy still require owner approval before any source-data fit. No December access, real-data preprocessing fit, or model training is authorized by this evidence record.

Files Affected: `reports/dataset/phase5/boundary_audit_20261203T093921Z_50192.mgmt01/`, `reports/figures/`, `PROJECT_STATUS.md`, `EXPERIMENT_PLAN.md`, `MASTER_BLUEPRINT.md`, `RESEARCH_LOG.md`.

Validation / Evidence: PBS log `ddos_v2_boundary_audit.o50192` records exit status 0. Downloaded `boundary_audit.json` has status `boundary_evidence_only_not_split_approval` and candidate status `provisional_not_frozen`. Interpretation is in `boundary_audit_interpretation.md`.

Status: Evidence recorded; split freeze pending owner review

## Decision ID: D038

Date: 2026-12-03

Phase: Phase 5 — split-freeze readiness

Component: HPC synthetic compatibility verification

Decision: Record successful compatibility verification as operator-reported evidence. The operator reports Python 3.11.11, pandas 1.5.3, NumPy 1.26.4, SQLite 3.45.3, all 29 synthetic preprocessing tests passed, and the checker explicitly reported success. Codex did not independently rerun the checker or tests; no checker transcript was supplied for this review.

Impact: Treat the synthetic pipeline compatibility gate as satisfied by operator report, while keeping full-data resource/runtime behavior and model/GPU compatibility unverified. This does not authorize source-data preprocessing, fit, training, or change split status.

Evidence: `reports/dataset/phase5/hpc_compatibility_20261203_operator_verified.md`.

Status: Operator-reported verification recorded; independent re-execution not performed

## Decision ID: D039

Date: 2026-12-03

Phase: Phase 5 — proposed split and binary evaluation policy

Component: `coverage_priority_3fold` readiness

Decision: Keep the exact fold collection proposed and unfrozen. Recommend macro-F1 per validation fold, unweighted mean of Fold 2 and Fold 3 as the primary selection score, separate reporting of both primary folds and Fold 1, and a fixed initial ATTACK score threshold of 0.5 where usable probability-like scores exist. Any calibration or alternate threshold must be selected using training-fit-only temporally/grouped out-of-fold predictions. No metric tuning, threshold tuning, model training, or source-data fit is authorized by this proposal.

Reason: Validation attack mixtures differ sharply across time; F3 is nearly all Syn, F2 is MSSQL/UDP, and F1 is LDAP/NetBIOS/Portmap. Equal-fold macro-F1 averaging describes two distinct temporal conditions and must not be interpreted as IID pooled or attack-type-balanced performance. The boundary audit found no complete-gap duration crossings, but unresolved timestamp semantics and bounded Flow ID recurrence prevent claims of statistical independence.

Impact: Review `reports/dataset/phase5/split_freeze_readiness_20261203.md` and `configs/splits/protocol_a_inner_coverage_priority_3fold_v1.proposed.json`. Owner approval is required before producing `approved_frozen` per-fold manifests and any source-data fit. Current `PartitionPlan` consumes one frozen fold manifest at a time; the proposal includes per-fold consumer-shaped objects but remains deliberately rejected by the fit gate.

Status: Historical proposal; superseded by owner approval in D040; causal freeze blocker remains

## Decision ID: D040

Date: 2026-12-03

Phase: Phase 5 — Protocol A binary split and evaluation policy

Decision: The owner accepts the exact `coverage_priority_3fold` half-open intervals for Protocol A binary detection only; Fold 1 remains a separate low-data/unseen-attack stress result and Folds 2–3 are primary model-selection folds. Freeze binary macro-F1 per fold and the unweighted arithmetic mean of Fold 2 and Fold 3 macro-F1. Report all fold results, ATTACK recall, BENIGN FPR, balanced accuracy, confusion matrices and raw attack-label recall/support. Use a fixed 0.5 ATTACK probability-like score threshold where applicable. Calibration or alternate thresholds must use fit-only temporal/grouped out-of-fold data, never held-out fold-validation labels. Accept five-minute fit-to-validation gaps as supported by measured duration evidence without claiming independence or Flow ID disjointness. Preserve timestamp/Flow ID limitations, per-fold artifacts, fit-only preprocessing, sequence safeguards, the current outer November diagnostic and locked December group. This approval does not extend to multiclass/hierarchical work or Protocol B.

Freeze gate: Do **not** set `status=approved_frozen` yet. `causal_sequence_boundary_reviewed` remains false. No sequence/window builder or prediction-time policy exists to inspect, and full-flow feature availability depends on whether prediction occurs at flow completion or earlier. The current `PartitionPlan` requires this check true before it accepts a frozen manifest. The three per-fold files therefore use status `owner_approved_pending_causal_sequence_review`, with the causal flag explicitly false. This unresolved check blocks preprocessing fit, not the owner-approved interval/metric decisions.

Evidence: `reports/dataset/phase5/split_freeze_gate_report_20261203.md`, parent record `configs/splits/protocol_a_inner_coverage_priority_3fold_v2.owner-approved-pending-causal-review.json`, and standalone fold candidates under `configs/splits/approved_candidates/`. Structural interval review confirms the current API shape and the exact five-minute gaps. Direct API calls reject the current candidates at the status gate as intended. No source files were read; no fit/transform, model training, or HPC job was run.

Status: Protocol A binary decisions approved; frozen-manifest and fit gate blocked pending causal review

## Decision ID: D041

Date: 2026-12-03

Phase: Phase 5 — completed-flow prediction-time and causal gate review

Decision: Adopt completed-flow detection as the Protocol A binary planning contract. A prediction consumes one exported completed-flow record only after flow completion, feature finalization/export, and record availability. Do not claim packet-instantaneous, early-flow, or pre-completion detection. Distinguish flow start, completion, feature availability and inference; report inference latency separately from start-to-alert detection delay. Preserve both `Timestamp`-is-start and `Timestamp`-is-completion scenarios because the historical extractor version/semantics for this dataset are not established by the current public source.

Temporal window design: Future Phase 9 windows may contain only available, completed records strictly earlier than the current flow; each window must remain within one fold, partition, and reviewed context. Labels and attack-specific filenames cannot select, order, or group windows. Handle ties deterministically without claiming causal order within a tie; late records cannot retroactively change predictions; cold-start behavior and configurable window/context policy require explicit implementation review. A BiLSTM may be bidirectional only within the already available window. Do not implement the production sequence builder or train a model under this decision.

Evidence and status: Added `CAUSAL_PREDICTION_CONTRACT.md`, `reports/dataset/phase5/causal_review_20261203/causal_gate_review.md`, a feature availability inventory, and a minimal synthetic-only boundary/availability helper. The helper passed 12 targeted synthetic tests. Current CICFlowMeter source writes the start-time field and computes duration from first/last packet times; this does not identify the historic CICFlowMeter-V3 build used for the actual files or the feature export availability time. Existing aggregate audit evidence shows nonzero crossing records at individual partition boundaries in both timestamp scenarios. Applying conservative containment would change effective support, which is not exactly known from overlapping aggregate counts and requires separate authorization/audit.

Gate disposition: Do **not** set `causal_sequence_boundary_reviewed=true`, activate manifests, or fit preprocessing. The current gate is broader than scalar row-wise preprocessing because it also stands in for Phase 9 sequence review, but the row-level gate is not currently satisfied either: routing uses Timestamp alone and the required containment/support evidence is absent. For owner review only, propose distinct Phase 5 completed-flow row-boundary, Phase 9 sequence implementation/real-data validation, and deployment feature-availability gates. Keep `PartitionPlan` unchanged and closed; preserve the accepted split endpoints and outer assignment. No source CSV, December source, preprocessing fit/transform, feature selection, training, or HPC job was run.

Scope: Protocol A binary only. The 66 approved candidate features and the locked December group are unchanged. No extension to hierarchical/multiclass experiments or Protocol B.

Status: Completed-flow planning contract documented; synthetic helper verified; row preprocessing, sequence and deployment gates remain blocked/pending owner review

## Decision ID: D042

Date: 2026-12-04

Phase: Phase 5 — completed-flow row-boundary audit preparation

Decision: Separate the row-wise Phase 5 gate from Phase 9 sequence implementation/validation and deployment feature-availability/timing. For Protocol A binary only, prepare a conservative support audit that retains a row in fit/validation only when both candidate flow intervals—`[Timestamp, Timestamp + Flow Duration]` and `[Timestamp - Flow Duration, Timestamp]`—are fully contained in the timestamp-assigned interval. Preserve approved fold endpoints, five-minute embargoes, outer diagnostic, and locked December holdout. Use half-open partition bounds; a flow completion at the exclusive end is rejected; zero-duration rows at an inclusive start are eligible after timestamp routing. Exclude crossings from fit/validation and report them separately with one unique primary boundary reason; scenario-specific failure counts remain nonexclusive.

Gate state: `completed_flow_row_boundary_reviewed=false`, `temporal_sequence_implementation_reviewed=false`, and `deployment_feature_availability_verified=false`. The row gate remains closed until the seven-file November-only audit runs, its aggregate results and limitations are reviewed, and the owner explicitly activates the gate. No manifest is set to `approved_frozen`. This approval does not extend to Protocol B or hierarchical/multiclass work.

Implementation prepared: `scripts/audit_completed_flow_support.py`, `src/ddos_detection_v2/data/support_audit.py`, synthetic-only tests, `hpc/jobs/phase5_completed_flow_support_audit.pbs`, aggregate schema, optional evidence plotter, and the operator runbook. The audit reads only Timestamp, Flow Duration, and Label, writes aggregate project reports outside the dataset, checks per-fold conservation and source file size/mtime stability, and never writes source rows or identifiers. No real source scan, preprocessing, fit/transform, model training, or HPC job submission was performed.

Status: Approved audit design; pending HPC audit, review, and explicit row-gate activation

## Decision ID: D043

Date: 2026-12-04

Phase: Phase 5 — completed-flow support audit result review

Decision: Treat HPC audit `completed_flow_support_50289.mgmt01` as successfully completed aggregate evidence for Protocol A binary owner review. All seven November allowlisted files and 20,364,525 rows reconcile to the existing November development population plus the 7,779-row outer diagnostic. Source sizes/mtimes were stable; audited quality counters were zero; row, class and raw-label conservation passed; support keys are unique. Containment excluded 33, 688 and 726 fit/validation rows in Folds 1–3. Retain Fold 1 as stress-only and Folds 2–3 as the primary model-selection folds. The aggregate evidence supports the intervals' binary support suitability and shows no represented class or raw attack label removed by containment.

Gate state: `completed_flow_row_boundary_reviewed=false`; no candidate manifest is frozen or activated. The current preprocessing iterator and fit path do not enforce the audited containment predicate. This is a blocker before the first real-data fit. Timestamp timezone/export semantics and Flow ID recurrence remain limitations; this evidence does not establish independence, Flow ID disjointness, or Phase 9/deployment readiness.

Next required work: implement the shared two-scenario, half-open interval eligibility rule in partition-aware row routing; ensure fit receives eligible inner-fit rows only and validation/test transformations use the same eligibility rule with fit-only artifacts; report exclusion/conservation aggregates; validate exact boundaries, zero/invalid durations, chunk invariance and fold routing on synthetic fixtures; then obtain owner review and explicit approval. No real-data fit, transform, feature selection, model training, December access, or HPC job is authorized by this result.

The interpretation is saved at `reports/dataset/phase5/completed_flow_support_50289.mgmt01/AUDIT_INTERPRETATION.md`. The raw execution logs are not committed because they contain the HPC account path. Local figure rendering was unavailable because the active Windows Python lacks NumPy, pandas and Matplotlib and package downloads could not reach PyPI; no substitute measurements or figures were fabricated.

### D042 implementation addendum — pre-submission corrections

The audit's chunk processor has been vectorized, with one parse per chunk shared across folds and a scalar reference used only for synthetic equivalence tests. The support output has unique keys, explicit `NA` semantics for non-applicable containment, and separate outer-diagnostic contained support. Successful completion now requires explicit source quality/stability reporting, required report presence, and row/class/raw-label conservation. The PBS wrapper includes provenance/progress/exit logging. These are implementation and reporting clarifications; they do not change the approved conservative containment methodology or activate any gate.

## Decision ID: D044

Date: 2026-12-04

Phase: Phase 5 — completed-flow containment implementation review checkpoint

Decision: Implement shared Protocol A binary completed-flow eligibility in the existing partition-aware preprocessing pipeline. Route timestamps to the exact assigned half-open interval before applying both audited containment scenarios; require finite nonnegative duration and known raw label; preserve zero-duration rows when both scenarios fit. Only eligible `inner_fit` rows may affect imputation/scaling or training selection. Validation and explicitly enabled November outer diagnostic rows must pass the same fold-specific eligibility rule and use that fold's fit-only artifact. Keep aggregate counts by fold/partition/class/raw label/disposition/reason with conservation checks, and bind artifacts to policy version/hash and interval fingerprint.

Verification: 63 local synthetic tests pass, including scalar/vector audit parity, exact boundaries, timestamp scenarios, invalid duration, embargo, disjoint intervals, unknown labels, chunk-size independence, fold/artifact isolation, fit-only statistics, outer diagnostic opt-in, December rejection and pending-manifest rejection. The expanded compatibility checker passes locally on Python 3.14.6/pandas 3.1.2/NumPy 2.5.5. This is not a target-HPC compatibility result; the actual Python 3.11/pandas 1.5.3/NumPy 1.26.4 probe remains pending.

Gate state: This decision records implementation readiness only. `completed_flow_row_boundary_reviewed` remains false, manifests remain unfrozen, and no Phase 9 sequence or deployment availability gate is activated. No source dataset was opened or transformed. No approval is inferred from this implementation record. Timestamp timezone/export semantics and Flow ID recurrence remain limitations.

Figures: five figures derived only from the saved aggregate audit reports are rendered and indexed in version `20261204_support_audit_002`; prior layout attempt `001` is superseded. No measured report was modified.

## Decision ID: D045

Date: 2026-12-04

Phase: Phase 5 — Protocol A binary split freeze and Fold 2 preprocessing preparation

Decision: Following the owner's explicit approval, activate `completed_flow_row_boundary_reviewed` for Protocol A binary tabular preprocessing and freeze three independently versioned `coverage_priority_3fold` manifests. Preserve all approved temporal endpoints, embargo intervals, outer November diagnostic assignment, Fold 1 stress role, Fold 2/3 primary selection role, unweighted Fold 2/Fold 3 binary macro-F1 mean, ATTACK score threshold 0.5 and fit-only calibration restrictions. Freeze scope is binary tabular evaluation only.

Frozen manifests:

- `configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_1_v1_20261204.approved_frozen.json` — `protocol_a_binary_coverage_priority_3fold_fold_1_frozen_v1_20261204` — interval fingerprint `d0c95549aef2550b6c9d905da0d879c867f5a0f88d7faaf124be2e10dd30b40f`.
- `configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_2_v1_20261204.approved_frozen.json` — `protocol_a_binary_coverage_priority_3fold_fold_2_frozen_v1_20261204` — interval fingerprint `59e1ece5d5db81bf9b1cdb7b834f5c325d8dabd219b76056ffdf36da0bed22c1`.
- `configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_3_v1_20261204.approved_frozen.json` — `protocol_a_binary_coverage_priority_3fold_fold_3_frozen_v1_20261204` — interval fingerprint `343179fc13b7cd9180c03c23e37f6d0f902a52402db10e32c3533ba9404b7a17`.

Each manifest records the current containment policy version/hash, completed-flow audit reference, approval evidence, and independent Phase 9/deployment state. `PartitionPlan` verifies embedded policy and interval fingerprints when present. The three frozen manifests load as a validated fold collection; the previous pending candidates remain unchanged and rejected. Runtime synthetic checks confirm no December access or implicit sequence/deployment approval.

HPC evidence: the owner reports the `e0895e2a709eb44d1509c04fae63c86fe81315d0` commit passed 63 synthetic tests and compilation under Python 3.11.11/pandas 1.5.3/NumPy 1.26.4. This evidence is recorded in `reports/dataset/phase5/hpc_containment_verification_20261204.md`. It does not cover this follow-up's manifests, support-reference validation or single-pass calculation; rerun the current transfer bundle's synthetic compatibility probe before any data fit.

No real CSV was read, no real preprocessing fit or transform was run, no model was trained, and no HPC job was submitted. Phase 9 sequence implementation and deployment feature availability remain false. Protocol B remains inactive; December remains locked.
## Decision ID: D046

**Date:** 2026-12-05

**Phase:** Phase 5 — Protocol A binary Fold 2 preprocessing result acceptance

**Decision:** Accept the first real-data Fold 2 preprocessing artifact and bounded 5,000-row validation transformation preview. The run exited 0; downloaded component checksums and artifact integrity verification passed; frozen config/manifest/containment fingerprints matched; independent support reference parity was exact; all 66 imputation/scaler parameter sets were finite with positive scales; the preview was finite, correctly ordered, and did not mutate the artifact or eligibility report. Accept this result for preprocessing-artifact readiness only.

**Measured support:** fit 6,473,835 assigned, 25 excluded, 6,473,810 eligible (12,047 BENIGN; 6,461,763 ATTACK); validation 5,092,330 assigned, 663 excluded, 5,091,667 eligible (3,275 BENIGN; 5,088,392 ATTACK). The full interpretation and label/exclusion tables are in `reports/dataset/phase5/FOLD2_PREPROCESSING_RESULTS_20261205.md`.

**Caveats:** all medians are approximate seeded reservoir estimates; validation figures are a nonrandom source-order prefix; Flow Bytes/s/Flow Packets/s medians and the observed preview extremes are Phase 6 diagnostics only. No feature was removed or clipped. Exact fold-specific zero-duration rate counts and initial-window sentinel prevalence were not emitted. Timestamp semantics and Flow ID recurrence remain limitations. This decision does not complete Phase 5, authorize model training, approve hierarchical/Protocol B work, or unlock December.

**Next gate:** owner review/approval is required before preparing and submitting independent Fold 1 and Fold 3 preprocessing jobs. Preserve Fold 1's stress role and Folds 2/3's primary model-selection roles. No remaining-fold job was submitted.

**Status:** Fold 2 preprocessing result accepted; remaining fold fits and all training gates remain pending.

## Decision ID: D047

**Date:** 2026-12-05

**Phase:** Phase 5 — preparation of remaining Protocol A binary preprocessing fits

**Decision:** The owner approved the Fold 2 acceptance and authorized preparation of independent Fold 1 and Fold 3 preprocessing jobs. Preserve the frozen manifests, 66 ordered candidates, existing exclusions, completed-flow containment, fit-only median/scaler fitting, standard scaling, seed, chunk size and 5,000-row validation preview. Do not reuse Fold 2 fitted parameters. Fold 1 remains a separate low-data/unseen-attack stress evaluation; Fold 3 remains a primary model-selection fold.

**Evidence:** New references derived from the saved completed-flow support audit exactly match the user-provided assigned/excluded/eligible and BENIGN/ATTACK counts for all four fit/validation partitions, as well as raw-label support, unique exclusion reasons, frozen manifest IDs and interval fingerprints. Two fold-specific PBS wrappers reuse the Fold 2 implementation. Synthetic tests cover reference-to-audit parity, wrong-fold rejection, cross-fold artifact isolation, exact medians for a 5,144-row synthetic fit, zero-variance scaling and fail-closed all-missing features.

**Execution gate:** This decision authorizes preparation and synthetic verification only. It does not authorize a real-data fit or qsub. Obtain explicit approval for Fold 3 execution, review its operational result, and obtain approval before Fold 1 execution. No job was submitted. No source data, December source, Protocol B, feature selection or model training was accessed/run.

**Status:** Fold 1/Fold 3 preparation complete; target-HPC compatibility verification and owner authorization for real-data execution remain pending.

## Decision ID: D048

**Date:** 2026-12-05

**Phase:** Phase 5 — Protocol A binary Fold 3 preprocessing result acceptance

**Decision:** Accept the independently fitted Fold 3 preprocessing artifact and bounded 5,000-row validation transformation preview for preprocessing readiness only. Do not treat this as model evaluation or Phase 5 completion.

**Evidence:** The downloaded archive SHA256 matched the supplied value; all six artifact/report/preview component checksums passed. The project artifact loader verified fitted-state integrity and stored quality flags. Frozen Fold 3 manifest, interval, configuration, schema and containment fingerprints matched. The independent completed-flow support reference matched exactly, including row/class/raw-label conservation. All 66 ordered features were retained; fit-only approximate median imputation and standard scaling were finite with positive scales. The 5,000 × 66 validation preview was finite, ordered, metadata-aligned with unique row keys, and left the artifact and eligibility report unchanged.

**Measured support:** Fit: 14,556,097 assigned, 633 excluded, 14,555,464 eligible (16,830 BENIGN; 14,538,634 ATTACK). Validation: 4,890,238 assigned, 93 excluded, 4,890,145 eligible (4,922 BENIGN; 4,885,223 ATTACK). Syn and UDPLag are absent from fit but present in validation; this is an attack-label shift relevant to later binary generalization assessment, not evidence of model performance.

**Caveats:** Medians are approximate seeded reservoir estimates. The deterministic validation preview is nonrandom and its 5,000 rows are all Syn; its extreme-value counts are not full-validation estimates. Exact zero-duration rate and initial-window sentinel prevalence were not separately reported. Timestamp semantics and Flow ID recurrence remain limitations. PBS logs show a timestamp offset and `Stageout_status = 1` alongside PBS/application exit 0 and verified outputs; cause remains unresolved. The 84-test/current-HPC verification is operator-reported in the supplied project checkpoint, while no raw transcript for that latest check is in the downloaded result bundle. No model was trained or scored.

**Artifacts:** Formal review `reports/dataset/phase5/FOLD3_PREPROCESSING_RESULTS_20261205.md`; safe aggregate tables `reports/dataset/phase5/fold3_results_20261205_001/`; nine figures `20261205_fold3_results_002`; preliminary five-figure Fold 2/Fold 3 comparison `20261205_fold2_fold3_comparison_001`.

**Next gate:** Fold 1 remains the separately reported low-data/unseen-attack stress fit. Confirm current target-HPC verification evidence and obtain explicit execution approval before submitting its prepared job. Do not include Fold 1 in the primary Fold 2/Fold 3 macro-F1 mean. Protocol B, December source access, sequence/deployment gates and training remain outside this decision.

**Status:** Fold 3 preprocessing artifact and bounded preview accepted; Phase 5 remains open; Fold 1 and model experiments remain pending.

## Decision ID: D049

**Date:** 2026-12-05

**Phase:** Phase 5 — Protocol A binary preprocessing acceptance and closure

**Decision:** Accept the independently fitted Fold 1 preprocessing artifact and bounded 5,000-row validation preview for artifact readiness only. Fold 1 remains a separately reported low-data/unseen-attack stress evaluation; Folds 2 and 3 remain the primary model-selection folds. Close Phase 5 for the frozen Protocol A binary split, completed-flow row eligibility, and all three independent fit-only preprocessing artifacts/bounded previews.

**Fold 1 evidence:** Download archive SHA256 and all six component checksums passed. The project artifact loader verified fitted-state integrity and all stored quality flags. Frozen manifest, config, schema, interval, containment policy and independent support reference fingerprints matched. Fit support was 5,167 assigned / 23 excluded / 5,144 eligible (3,846 BENIGN; 1,298 ATTACK). Validation support was 5,764,656 / 10 / 5,764,646 (6,717 BENIGN; 5,757,929 ATTACK). Raw label support and row/class conservation matched the independent audit. All 66 ordered features remain. All 66 Fold 1 medians were exact where values existed; there were no all-missing, zero-variance or zero-IQR features. All scale parameters were finite and scales positive. The finite, ordered 5,000 × 66 validation preview had unique aligned metadata keys and left artifact/eligibility fingerprints unchanged.

**Consolidated disposition:** Fold 2 and Fold 3 remain accepted under D046/D048. All three support references, manifest/artifact identities and preview invariants passed. Fold 2/3 medians are approximate seeded row-reservoir estimates; Fold 1 medians are exact over valid fit observations. The 66-feature baseline and approved cleaning rules are unchanged. The final report is `reports/dataset/phase5/PHASE5_PREPROCESSING_FINAL_REPORT_20261205.md`; Fold 1 and three-fold aggregate reports/figures are linked there. The Fold 3 normalized missing-cell rate prose was corrected to 70,198.38395 and 64,356.58801 feature cells per million fit rows for Folds 2/3 respectively; no artifact or methodology changed.

**Limitations:** Fold 1 is not a model generalization result. Timestamp semantics and timezone remain unresolved; the five-minute gaps do not establish independence; Flow ID recurrence is not proof of duplicates/leakage. Bounded previews are deterministic traversal prefixes, including an all-Syn Fold 3 preview. Fold 1 scheduler timestamps differ from compute-log timestamps and `Stageout_status = 1` is unresolved, although PBS/application exits are zero and downloaded outputs pass checksums. HPC preflight compatibility and 84-test evidence are operator-reported; downloaded results independently verify runtime and output records.

**Scope exclusions:** No feature selection, full transformed dataset, model training, performance evaluation, Protocol B work, December source access, Phase 9 sequence implementation, or deployment availability approval. The approved 14 core plus 2 optional configuration budget and BAH-CNN-BiLSTM direction are unchanged. The December holdout remains locked; Phase 9 and deployment gates remain false.

**Status:** Phase 5 preprocessing closure complete. Phase 6 planning is the next handover; do not implement new transformations or feature selection until separately reviewed/authorized.

## Decision ID: D050

**Date:** 2026-12-05

**Phase:** Phase 6.1 approval and Phase 6.2 semantics/availability audit

**Decision:** Approve the Phase 6.1 methodology with the refinements recorded in `reports/dataset/phase6/PHASE6_FEATURE_ENGINEERING_SELECTION_PLAN.md`. Authorize Phase 6.2 documentation/inventory only. Accept Phase 6.2 as complete after its structural inventory check: 66 unique feature rows in exact frozen-config order, all 24 required fields populated. No feature list, order, cleaning, artifact, split, model, or experiment budget changed.

**Selection methodology approved in principle for future gated work:** semantic/operational screening; Spearman redundancy investigation where `abs(rho) >= 0.95` is an investigation cue only; fit-only class-balanced mutual information; and descriptive Fold 2/Fold 3 ranking stability only after a shared schema selected from Fold 2 inner-fit evidence is frozen. No model-based importance, RFE, PCA, genetic algorithm, SHAP-based selection, engineered feature, or final subset is approved.

**Cross-fold and exposure controls:** A shared reduced schema, if later approved, must be derived from Fold 2 inner-fit evidence only, fingerprinted and frozen before Fold 2 validation outcomes or Fold 3 summaries are opened. Fold 3 is descriptive stability evidence only after the freeze and cannot revise the Fold 2 choice. Previous Phase 5 bounded validation preview diagnostics were exposed in reports; do not claim complete validation blindness or use further validation-driven feature selection/tuning. Independent fold preprocessing remains mandatory.

**Phase 6.2 record:** `reports/dataset/phase6/PHASE6_FEATURE_SEMANTICS_AUDIT.md` and `reports/dataset/phase6/feature_semantics_availability_inventory_v1.csv`. The audit distinguishes public current-source interpretations from unverified historical CICFlowMeter-V3 exporter semantics, and dataset export availability from deployment availability. Inbound, initial-window `-1`, flag behavior, exact rate formulas/zero-duration behavior, byte layer/direction, and historical publication time remain unresolved where evidence is insufficient.

**Phase 6.3 status:** The proposed statistical contract is `reports/dataset/phase6/PHASE6_STATISTICAL_AUDIT_SPECIFICATION.md`. It is not approved for execution. No collector was implemented; no source CSV or statistical feature calculation was accessed/run; no feature engineering/selection, model training, December access, or HPC job occurred. Obtain a separate owner approval of the exact specification and any synthetic-verification-driven changes before implementation or source-data work.

**Unchanged scope:** Protocol A binary only; 66 features and 16 exclusions; frozen rolling-origin manifests and containment; Fold 1 stress-only, Folds 2/3 primary; natural validation prevalence and binary macro-F1; December locked; Protocol B inactive; Phase 9 sequence/deployment gates false; BAH-CNN-BiLSTM direction and 14 core + 2 optional configuration budget retained.

**Status:** Phase 6.1 approved and Phase 6.2 completed. Phase 6.3 remains pending separate approval.

## Decision ID: D051

**Date:** 2026-12-06

**Phase:** Phase 6.3 statistical contract correction and synthetic-only collector

**Decision:** Accept the corrected Phase 6.3 statistical contract and authorize implementation and verification on synthetic fixtures only. This decision does not authorize opening November or December source CSVs, real-data fitting/transformation, feature selection/removal, figure generation from measured data, model training, HPC submission, dependency installation, or changes to frozen manifests, active configs or fitted artifacts.

**Methodology clarifications:** Keep the prescribed seeds and sampling/statistical settings. The canonical stable-hash key uses literal pipe-delimited UTF-8 fields and rejects ambiguous or unsafe paths; collision order is priority, path bytes, row ordinal. Maintain bounded per-attack-label state up to the maximum MI quota, separately from the 5,000-row descriptive view. Describe the nonnegative first-order Miller–Madow-style quantity as an approximate bias adjustment with sparse-table limitations. MI rank ties use frozen feature order. The sequential Fold 3 release design is required: Fold 1/Fold 2 evidence first; owner review and lock of the Fold 2 decision; then a matching owner release token and separate Fold 3 authorization. The token is a workflow check, not cryptographic authentication.

**Implementation evidence:** `reports/dataset/phase6/collector_implementation_checkpoint_20261206.md`. Twenty-two synthetic tests passed; compileall passed. A 20,000-row generated temporary CSV benchmark completed in 76.641 seconds at 261 rows/s and peak RSS 237.6 MiB on local Python 3.14.6/pandas 3.1.2/NumPy 2.5.5. This is not target-HPC compatibility evidence or a real-data runtime estimate. The target compatibility probe is prepared but not run or transferred.

**Scope and gates:** No real source file was read, no dataset/artifact/manifest/config was modified, and no measured research plot was created. Before a real Fold 1/Fold 2 scan, run and review the target-HPC synthetic compatibility probe in the existing environment and obtain separate explicit authorization. Fold 3 remains separately gated after the Fold 2 decision lock. December remains locked; Protocol B, feature selection, model training, Phase 9 sequence and deployment gates are unchanged.

**Status:** Synthetic implementation complete. Real-data processing remains unauthorized.

## Decision ID: D052

**Date:** 2026-12-07

**Phase:** Phase 6.3 collector hardening and HPC preparation

**Disposition:** Preserve all approved methodology and frozen project assets. Record the exact-rank vectorization, synthetic benchmark coverage, verified-artifact loading helper, strict support/MI completeness guards, expanded report provenance and unit corrections described in `reports/dataset/phase6/collector_hardening_checkpoint_20261207.md`. Prepare, but do not run, the HPC synthetic compatibility probe and fail-closed PBS wrapper.

**Verification:** The current Phase 5 suite has 84 passing tests and Phase 6 suite has 27 passing tests locally. The target-HPC probe has not run; local software versions differ. Generated synthetic 20,000- and 100,000-row benchmarks were run with Fold 2 routing, four attack labels, missingness, categories, MI, Spearman and report serialization. Batched Chan/Welford moment accumulation passed scalar-reference parity. The 100k case saturated the planned per-label sampler states at 16,830 and used 899.7 MiB peak local RSS. These are synthetic engineering checks, not real-data runtime evidence. See checkpoint for stage timings, comparison caveat and run commands.

**Artifact and report gates:** MI medians must be obtained from `load_verified_phase5_medians`, which uses the project's actual integrity-checking artifact loader and binds file, state, schema, configuration, feature order, interval and containment fingerprints. Strict primary-fold mode requires matching independent support, expected BENIGN census and complete MI for both seeds. Synthetic fixtures have their own explicit identity mode and cannot satisfy strict production verification.

**Semantic inventory:** Unit labels for `Total Length of Fwd Packets`, `Total Length of Bwd Packets`, `Subflow Fwd Bytes`, `Subflow Bwd Bytes`, and `Average Packet Size` now reflect bytes/byte-volume with exporter-layer uncertainty retained. No figure was regenerated because existing derived figures do not encode units.

**HPC preparation:** The transfer archive/checksum and upload/synthetic-verification instructions are recorded in `runbooks/phase6_3_hpc_preparation_runbook_20261207.md`. The PBS wrapper is preparation-only and requests one CPU, 8 GiB/no GPU, eight hours; it stops before source paths. It must not be submitted.

**Blockers and non-actions:** The source-enabled row adapter has not been implemented; this is a blocker before any November scan. No archive was uploaded, HPC was accessed, packages were installed, jobs submitted, source data opened, real preprocessing/stats run, manifests/configs/artifacts changed, features selected, or models trained. Obtain target-HPC synthetic compatibility evidence and separate owner authorization before later production implementation/execution. No Fold 3 job exists; its sequential token gate remains. December remains locked.

**Status:** Synthetic hardening/transfer preparation complete; real-data Phase 6.3 remains unauthorized and not executable.

## Decision ID: D053

**Date:** 2026-12-07

**Phase:** Phase 6.3 production-adapter integration and HPC verification preparation

**Disposition:** Implement a bounded one-pass Fold 1/Fold 2 source adapter using only existing Protocol A parsing, schema normalization, routing, completed-flow eligibility and feature-cleaning code. Preserve fold-isolated collectors, exact 66-feature ordering, all 16 exclusions, existing preprocessing artifacts, MI settings, frozen manifests and source allowlist. The work is authorized for synthetic fixtures and implementation only; no real November or December source read, audit, feature selection, model training, or HPC job is authorized.

**HPC evidence scope:** The owner reports that archive v2 SHA256 `8735143bdb4c8e488318cf1c75f916af761dcfc216536710fa4a34ddd0e676df` passed remote checksum, ZIP integrity, isolated extraction, compilation and PBS syntax checks on Python 3.11.11/pandas 1.5.3/NumPy 1.26.4. The combined compatibility wrapper failed due reused unittest discovery state; Phase 5 (84) and Phase 6 (27) suites each passed when run independently, twice. These are owner-reported results for the previous revision only. They do not verify the corrected wrapper or new adapter.

**Verification:** The wrapper now uses independent unittest loaders and reports suite counts. The adapter reads source rows once for both selected folds, reuses cleaned values only when at least one fold needs fit features, sends values only to each fold's eligible inner-fit collector, snapshots exact source sizes/mtimes, verifies the full assigned/eligible/excluded class/raw-label support from the frozen JSON and aggregate CSV evidence, and binds Fold 2 MI to the integrity-checked existing artifact. It has synthetic multi-file parity, chunk-invariance, validation-mutation, boundary, source-identity, artifact, support, December and disabled-runner checks. Local Phase 5 and Phase 6 totals and archive checksum are in `reports/dataset/phase6/phase6_3_production_adapter_checkpoint_20261207.md`.

**Execution gate:** `REAL_DATA_EXECUTION_ENABLED` remains false; no environment variable or fake owner token can enable it. The PBS wrapper remains preparation-only and must not be submitted. The updated source adapter still requires target-HPC synthetic verification and separate explicit owner authorization before any November scan. Fold 3, December, Protocol B, feature selection, training, Phase 9 sequence and deployment gates remain unchanged.

## Decision ID: D054

**Date:** 2026-12-08

**Phase:** Phase 6.3 final synthetic benchmark and real-audit execution preparation

**Record of owner-reported evidence:** The owner reports successful target-HPC verification for v3 archive SHA256 `94549c830230efca5ebd5a6e9bbca5dcaf8054332788ca018edfdaf0394a2460`: remote checksum, ZIP integrity and isolated extraction passed; target Python 3.11.11/pandas 1.5.3/NumPy 1.26.4; Phase 5 84/84, Phase 6 43/43, combined 127/127 in 2.453 seconds with exit 0; compilation, PBS syntax and disabled-runner checks passed. This evidence is scoped to v3 and is not target-HPC verification of v4.

**Implementation:** Prepare a synthetic-only benchmark of the Phase 6 collector and simultaneous Fold 1/Fold 2 source adapter at 20,000 and 100,000 synthetic rows with 20,000-row chunks. Preserve fixed methodology and report fixture generation, reader/routing/cleaning, collection, finalization, distribution/Spearman/MI, serialization, total time, peak RSS, unique-source throughput, eligible-fit throughput, fold support, sample capacities and versions to JSON/CSV. Prepare a separate one-CPU/no-GPU/8-GiB/30-minute workq benchmark PBS job. Add run-specific owner-record checks, exact environment check, filesystem and Lustre quota headroom preflight, progress logging, immutable aggregate-only outputs, and a distinct eight-hour real-audit PBS wrapper.

**Verification and scope:** Local synthetic-only execution-wiring tests pass; the bounded smoke exercises both paths. The v4 transfer archive is prepared but remains target-HPC-unverified. No HPC job was submitted, no real source CSV or real fitted artifact was opened, and no source-data audit, real benchmark, figure, feature selection or model training was performed. No approval record/token was created. `REAL_DATA_EXECUTION_ENABLED` remains false. The runbook distinguishes the synthetic benchmark submission from the prohibited real-audit submission and documents exact verification, packaging and download steps.

**Gates unchanged:** Frozen Protocol A manifests, 66-feature baseline, containment, sampling and statistics are unchanged. Fold 3 sequential release remains closed; December remains locked; Protocol B, feature selection, training, sequence and deployment work remain inactive. Real-data access requires v4 target-HPC evidence, separate explicit owner authorization bound to exact archive/artifact/paths and expiry, and a separately reviewed code change enabling the still-false runner gate.

## 2026-12-09 Phase 6.3 v4 transfer failure and v5 packaging correction (D055)

The owner reports v4 transferred and extracted successfully but target-HPC compatibility discovery was incomplete: Phase 5 discovered 64 rather than 84 tests, two `_FailedTest` entries came from the absent `scripts/audit_completed_flow_support.py`, and referenced `hpc/jobs/phase5_preprocessing_fit_fold1.pbs` and `configs/data/protocol_b_hierarchical.template.json` were missing. Combined discovery reported 112 tests, four errors and exit 1. These are owner-reported v4 outcomes. The reported v4 120-row synthetic smoke itself passed for collector and adapter; timings, row counts and peak RSS are recorded in `reports/dataset/phase6/phase6_3_v4_hpc_failure_v5_packaging_checkpoint_20261209.md`.

D055 authorizes only a targeted transfer-closure repair. The v5 builder includes complete project Python script/PBS directories, all JSON data/split configuration, tests, and the explicitly referenced aggregate fixtures. The Protocol B template remains inactive and is included only because a regression test checks inactive-protocol rejection. The compatibility probe requires Phase 5=84 and Phase 6=48 tests and no `_FailedTest`; package creation checks the same closure. No processing, split, containment, feature, metric, fitted artifact, or approval logic changes. No real source data or December data was accessed and no HPC job was submitted. The real-data gate remains false. V5 still requires checksum verification and review of target-HPC checks before any future synthetic benchmark submission.

## Decision ID: D056 — accept Phase 6.3 synthetic benchmark evidence and prepare real audit

**Decision:** Accept the owner-reported v5 target-HPC compatibility results, the successful synthetic engineering benchmark, and its checksum-verified evidence transfer for Phase 6.3 preparation. Accept `workq`, one CPU, 8 GiB, eight-hour walltime, no GPU, 20,000-row chunks, and Python 3.11.11/pandas 1.5.3/NumPy 1.26.4 as the planned real-audit engineering configuration. These resource settings are not a production guarantee.

**Evidence:** Locally verified the supplied benchmark tar SHA256 and size, all six expected report members, extracted-member byte identity, worker/summary JSON equality, 116 JSON/CSV scalar reconciliations, four successful application completion records, the completion marker, scheduler exit 0 and resource fields. Full numeric interpretation and limitations: `reports/dataset/phase6/PHASE6_SYNTHETIC_BENCHMARK_RESULTS_20261209.md`. Six synthetic-only figures and numerical provenance are indexed in `reports/figures/FIGURE_INDEX.csv`.

**Scope and gates:** This accepts synthetic HPC compatibility/performance evidence and authorizes preparation only. The real statistical audit is not complete. `REAL_DATA_EXECUTION_ENABLED` remains false. No HPC job, real-data preflight, source CSV read, December access, Fold 3 release, feature engineering/selection, or model training is authorized by D056. A run-specific owner approval and separate reviewed activation change are still required. Before any authorized submission, confirm the Fold 2 artifact path/hash and quota/free-space headroom on HPC. See `runbooks/phase6_3_real_audit_preparation_runbook_20261209.md` and the dated preparation checkpoint.

**Limitations accepted:** Synthetic class distributions differ from frozen real folds; 100,000 rows do not represent the full 20,364,525-row source population; natural and per-label MI sample capacities remain below their limits in the largest run, while attack and descriptive samples do hit caps; `Stageout_status=1` is unexplained; scheduler/application timestamps differ by about 11 minutes; scheduler memory and worker RSS are different metrics; and `collection_wall_including_finalize_seconds` has inconsistent mode semantics. No real-data runtime or resource guarantee is inferred.

## Decision ID: D057 — accept v6 HPC verification and prepare v7 activation release

**Date:** 2026-12-17

**v6 verification acceptance:** Accept the owner-provided HPC transcript for the unchanged v6 archive SHA256 `f66f80c8f1b1bcee68c4266b17d9dac4273673202dae894485205fa3dfcfe352`. It records sidecar and independent checksum passes, ZIP integrity and isolated extraction, Python 3.11.11/pandas 1.5.3/NumPy 1.26.4, Phase 5=84 and Phase 6=48 (132 total, 5.875 seconds), compatibility exit 0, compilation exit 0, all three PBS syntax checks exit 0, and path-free disabled-gate success. The gate declaration was `False`; `--real-data` refused with exit 3 before path access. This is owner-reported terminal evidence, not a Codex execution. V6 is preserved unchanged.

**Authorized v7 implementation scope:** Correct gate assertions so they inspect the actual constant without path access; add a path-free enabled-gate assertion; prepare a separately versioned v7 implementation with the code-level gate enabled but requiring exact run-specific owner approval; bind authorization to the reviewed source commit, v7 release ID, archive SHA256, exact extraction, the existing Fold 2 artifact SHA256, frozen manifests, active feature config and independent support references; explicitly load project modules from the verified release root; forward all PBS values through an explicit `qsub -v` list; and record release identity in aggregate provenance. A deterministic ZIP manifest hashes the complete release file set; the owner record binds the ZIP checksum and identities. Neither manifest nor project code is a digital signature. This mechanism provides tamper detection against the approved archive and extracted files under the owner-controlled workflow; it is not protection against a malicious HPC account owner or a jointly altered approval record.

**Owner approval and execution remain separate:** D057 authorizes preparation and local synthetic verification of v7 only. The private local run record remains `owner_approved: false`; no reviewer, timestamp, approval decision or expiry is invented. V7 target-HPC verification, remote artifact verification, current storage/quota checks, and explicit run-specific owner approval are pending. The gate-enabled release is not approval to execute. Do not submit the PBS job, access CSV contents, read December, calculate Fold 3 statistics, select features or train models under this decision.

**Scientific scope preserved:** Protocol A binary only; seven allowlisted November files; frozen Fold 1/Fold 2 manifests; existing 66-feature order and cleaning; completed-flow eligibility; existing fit-only Phase 5 medians; one shared source traversal and independent fold collectors; Fold 1 descriptive without MI and Fold 2 primary with balanced MI using the accepted seeds; validation/outer rows for routing/support only; immutable aggregate-only outputs. No split, feature, sampling, MI, Spearman, containment, artifact, or benchmark methodology changed. Fold 3, December, Protocol B, feature selection and model training remain blocked/inactive.

## Decision ID: D058 — accept v7 HPC verification/preflight; hold for final code defect

**Date:** 2026-12-17

**Acceptance:** Accept the owner-provided v7 HPC verification and read-only preflight transcript for release `phase6_3_real_audit_activation_v7_20261217`, source commit `7d478b97a734f953bfac0603c67b9f09cdac4b9f`, archive SHA256 `65229d1a5c6a1fe19a104d38648d417b0531841e16b5bd30ae7ba7357ee0e9ee`. Owner-reported checks passed: archive/release/extraction/checksum integrity; Python 3.11.11, pandas 1.5.3, NumPy 1.26.4; Phase 5=84, Phase 6=59, total 143 in 6.199 seconds; compatibility and compilation; all three PBS syntax checks; expected gate states; Fold 2 artifact SHA and internal identity; dataset path existence; unused output; and >=1 GiB storage headroom. The reported Lustre usage is 76.53 GiB against 100 GiB soft and 200 GiB hard quotas, for 23.470 GiB effective quota headroom. These are supplied HPC results reviewed in chat, not commands independently run by Codex. Full report: `reports/dataset/phase6/PHASE6_3_V7_HPC_VERIFICATION_CHECKPOINT_20261217.md`.

**Final code review blocker:** The current v7 CLI validates authorization before calling the source adapter, but `run_protocol_a_fold12_source_audit()` itself only requires `execution_release_identity` to be non-`None`. A direct caller can fabricate that value and invoke source traversal without CLI authorization. Therefore the current release does not enforce the requirement that missing authorization prevents source access across its callable execution API. Do not create an approved authorization record or submit the current v7 package. This decision records the defect; it does not authorize or propose a replacement release.

**Other reviewed safeguards:** The CLI checks timezone-aware review and expiry timestamps, rejects future review times and expired/non-increasing expiry, binds release ID/commit/archive/manifest/index/extraction and critical files, enforces the exact seven-file allowlist and Fold 1/Fold 2 pair, binds the known Fold 2 artifact path/SHA/identity, expected support/resource values, and rejects an existing output directory. The PBS wrapper explicitly forwards all ten run variables with `qsub -v`. On an isolated local copy, compilation generated 70 `.pyc` files and a subsequent archive/extraction verification still passed; the verified ZIP was not changed. The working-tree runbook's extraction root paths were corrected without modifying its packaged copy in the verified archive.

**Execution state:** Owner approval remains pending and the private record remains `owner_approved: false`. No CSV content, December data, Fold 3 statistics, feature selection, or model training was accessed or performed. No HPC job was submitted by Codex. The real audit is blocked pending correction of the direct adapter-call bypass and a separately reviewed release.

## Decision ID: D059 — V8 authorization-boundary correction

**Date:** 2026-12-17
**Phase:** 6.3 real-audit execution preparation
**Disposition:** V7's owner-reported HPC compatibility and read-only preflight remain accepted; V7 real execution is blocked and superseded after finding that direct adapter calls did not independently enforce run-specific authorization. Implement V8 so the CLI, public source adapter and lower-level real collector reload the private owner record and validate the exact release/run context before source headers or rows are accessed. Synthetic fixture execution remains a separate temporary-root-marked path.

**Verification:** Local source changes add a shared file-backed validator; rejection tests instrument header inspection, row iteration and aggregate publication; valid synthetic authorized routing is exercised with temporary fixtures and mocked release/artifact verification. The complete regression suite is 161 tests (Phase 5=84, Phase 6=77). V8 release packaging and local isolated verification are documented in `reports/dataset/phase6/PHASE6_3_V8_AUTHORIZATION_CORRECTION_CHECKPOINT_20261217.md`. V8 target-HPC compatibility verification remains pending.

**Scope:** No approved authorization record was created, no real/December CSV was opened, no Fold 3 statistic was released, no preprocessing was fitted, no feature selection or model training occurred, and no HPC job was submitted. Frozen manifests, feature order, preprocessing artifacts, sampling, MI, support references and containment methodology remain unchanged. Requested PBS resources remain one CPU, 8 GiB, eight hours, no GPU.

**Security limitation:** File-backed authorization is an application-level workflow guardrail. It does not protect against arbitrary Python modification or independent filesystem access by an authorized HPC operating-system user; `owner_approved` is not a cryptographic signature.

**Status:** V8 source correction and synthetic verification complete; V8 archive verification/package handoff pending finalization; real execution unauthorized.
## Decision ID: D060 — record Phase 6.3 real audit analysis pending owner review

**Date:** 2026-12-18
**Status:** Analysis package prepared; no feature-selection or feature-engineering decision is made by this entry.

The V8 Fold 1/Fold 2 aggregate audit completed on HPC under the run-specific approved authorization, as represented by the supplied execution evidence and release provenance. Local review verified the result archive SHA256 and all 23 archive-to-extracted file hashes; support reference checks; Phase 5 Fold 2 artifact SHA256; and aggregate support, feature-quality, sample and MI consistency. The scientific interpretation and independent verification are recorded in `reports/dataset/phase6/PHASE6_3_REAL_STATISTICAL_AUDIT_RESULTS_20261218.md` and `reports/dataset/phase6/independent_verification_20261218.md`.

The preserved scope is Protocol A binary, Fold 1 descriptive stress evidence and Fold 2 primary fit-only evidence. Existing 66 features, their order, and the 16 approved exclusions remain unchanged. No low-MI or high-correlation feature is removed; no engineered feature is approved; validation is support-only; no Fold 3 statistical output or December data informs this analysis. This decision does not close Phase 6 and does not authorize Phase 6.4 work, Fold 3 audit, or model training. Await owner review of the result report before any next-phase activity.

**Recorded unresolved items:** HPC scheduler `Stageout_status=1` despite successful job/application exits and a verified complete download; approximately 11-minute node clock discrepancy; original timestamp timezone/semantics; recurring Flow ID interpretation; exact historical exporter feature semantics/availability; historical Phase 5 validation preview and Fold 3 preprocessing aggregate exposure. No complete historical-blindness claim is made.

## Decision ID: D061 — Phase 6.3 correction checkpoint and Phase 6.4 design

The owner provisionally accepted V8 real-audit results reviewed at 64acd81f87e28c14590b84979b677b15f8984bb5 and authorized aggregate-only report corrections and feature-engineering design. The corrected run and verification are linked in reports/dataset/phase6/PHASE6_3_CLOSURE_CORRECTIONS.md. The design is reports/dataset/phase6/PHASE6_4_FEATURE_ENGINEERING_DESIGN.md. No engineered candidate, final schema, implementation or real-data execution is approved.

D049 and the frozen binary preprocessing remain in force. Retain the 66 features, 16 exclusions, Fold 1 descriptive scope, Fold 2 fit-only decisions, sequential Fold 3 lock, December lock, inactive Protocol B and 14 core plus two optional experiments. No model training, feature selection, preprocessing refit, source scan or HPC submission occurred.

## Decision ID: D062 — Phase 6.3 closure and Phase 6.4 synthetic implementation

The owner accepted the Phase 6.3 correction checkpoint at 16fb23782ad209719e293727ecfa133f8dbe6a1e. Phase 6.3 is closed without another source-data audit. The owner approved Phase 6.4 implementation and synthetic verification of six candidates. The two directional IAT variants remain support screens only. See reports/dataset/phase6/PHASE6_4_IMPLEMENTATION_CHECKPOINT.md.

The 66 ordered baseline features, 16 exclusions, binary experiment methodology and 14 core plus two optional configurations remain in force. The six active formulas are provisional. No final candidate or schema is approved. Fold 2 remains the only primary feature-decision scope. Fold 1 remains descriptive, and Fold 3 statistical and December locks are active. Real execution, target HPC submission, production preprocessing fit, Protocol B, sequence/deployment activation and model training remain unauthorized. No V2.0 model has been trained.

## Decision ID: D063 — Phase 6.4 final hardening and preflight release

The owner provisionally accepted 12b24411c5409d24509ee1779b4bf65e176e1c2a and authorized targeted corrections, preparation of a disabled real path, and one immutable target synthetic verification package. See reports/dataset/phase6/PHASE6_4_PREFLIGHT_CHECKPOINT.md. No real execution, owner authorization record, HPC submission, candidate approval or feature freeze is authorized. Fold 2 alone informs feature decisions. The original baseline, Fold 1 descriptive scope, Fold 3 and December locks, inactive Protocol B, and experiment portfolio are retained.

## Decision ID: D064 — Phase 6.4 target synthetic acceptance and activation preparation

The owner accepted target-HPC synthetic verification of phase6_4_fold2_preflight_v1 at b260ada332c4e61a6b6193584c751afe4da296e4. Independent verification of the downloaded evidence confirms 22 target tests discovered, 21 passed, one optional plotting skip and zero failures under Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4. The real gate was closed in the measured job. See reports/dataset/phase6/PHASE6_4_HPC_SYNTHETIC_VERIFICATION_RESULTS_20261219.md.

The owner authorized separate activation release preparation. The activation root accepts the real pathway only under an explicit time-bounded Phase 6.4-specific authorization that binds the exact archive and extracted bytes and authorized Fold 2 scope. The accepted preflight release is unchanged. Clock discrepancy and scheduler stageout remain unresolved. No operational record, data access, job submission or target activation execution is authorized. The 66-feature baseline, 16 exclusions, Fold 3 and December locks, inactive Protocol B, six full assessments plus directional IAT support-only screens, and experiment budget are unchanged. No candidate or model training is approved.

## Decision ID: D065 — Phase 6.4 run-specific authorization V2

The owner explicitly approved replacing V1's time-dependent run authorization after expiration and unnecessary clock-related operational delays. V2 requires a private, explicit, release-bound approval for one exact output with an atomic claim. Approval and execution timestamps serve as provenance, with elapsed time measured monotonically. No expiry, waiting period or clock diagnostic is required. Earlier clock evidence remains historical. The owner reports the held diagnostic job was cancelled and a subsequent one-CPU PBS smoke succeeded. The cause of the launch failure and Stageout_status=1 are unresolved.

Use phase6_4_fold2_activation_v2 and its separate receipt. V1 records are refused and the V1 release is preserved. The authorization policy is a precedent for later phases where appropriate, subject to explicit phase-specific approval. There is no real source access, dataset assessment, feature selection, candidate approval, feature freeze, or training authorization in this checkpoint. Scientific scope and configuration remain unchanged. See reports/dataset/phase6/PHASE6_4_AUTHORIZATION_V2_CHECKPOINT.md and runbooks/phase64_fold2_activation_v2_runbook.md.

## Decision ID: D066 — Phase 6.4 real Fold 2 assessment evidence for owner review

The separately authorized V2 run completed successfully. The downloaded archive, release binding, split and containment identities, fit support, and all exported MI contingency calculations were checked. See reports/dataset/phase6/PHASE6_4_REAL_FOLD2_ASSESSMENT.md. Recommend carrying duration compression forward for replacement review and examining packet-share redundancy before considering an append. Backward-byte compression is secondary. The other ratio candidates remain deferred for review due to distribution concentration, uneven availability or thin ATTACK support. Directional IAT remains support-screen-only.

These are provisional review recommendations. Formal Phase 6.4 closure, Phase 6.5 feature selection and Phase 6.6 feature configuration freeze require owner decisions. Preserve the 66-feature baseline, 16 exclusions, Fold 1 descriptive role, Fold 2 fit-only feature-decision scope, Fold 3 statistical lock, December lock, inactive Protocol B, and approved experiment budget. No new model configuration or training is authorized.

## Decision ID: D067 — Phase 6.4 accepted and Phase 6.5 preparation authorized

The owner reviewed and accepted the verified real Fold 2 Phase 6.4 V2 assessment at ba6e82893123bbf58f7918b2076971fe5f2f0dc5. Phase 6.4 is closed. Keep the frozen, ordered 66-feature baseline and all 16 exclusions. Prioritize LOG-DURATION for same-column replacement review, retain LOG-BWD-BYTES as the secondary candidate, and review SHARE-PACKETS for redundancy. SHARE-BYTES, ASYM-PACKET-SIZE and CV-IAT-FLOW remain deferred. Directional IAT remains support-screen-only.

Authorization covers Phase 6.5 aggregate evidence review and a provisional representation only. The submitted 59-feature proposal remains unapproved. Maintain the Fold 1 descriptive role, Fold 2 primary eligibility, Fold 3 statistical lock pending explicit owner approval of the exact Fold 2 decision, and the December lock. Preserve the 14 core and two optional configurations. No additional jobs, source CSV access, fit, transformation run, validation-informed selection, model training, Protocol B, sequence or deployment work were authorized. Phase 6.5 remains open and Phase 6.6 remains unfrozen. See reports/dataset/phase6/PHASE6_4_CLOSURE_RECORD.md and reports/dataset/phase6/PHASE6_5_FEATURE_REVIEW_PROPOSAL.md.

## Decision ID: D068 — Owner-approved Fold 2 research decision

The owner accepted the Phase 6.5 evidence package at 3163288f8d48dbfd751c1b96f87f579b6b730c74 and approved its exact ordered 59-feature Representation B as a locked Fold 2 research proposal. The seven nominated omissions and their established representatives are approved for this research scope. LOG-DURATION is the sole estimator-facing replacement and no features are appended. Keep original cleaned duration for routing, containment, rate cleaning and relevant metadata. The unchanged ordered 66-feature Representation A and 16 exclusions remain frozen. Inbound, ports, Protocol and initial-window sentinel features remain in scope for research comparability with unresolved semantic and deployment risks.

The owner approves preparation of the per-fold scale, imputation and scaling method. The scale uses the Type-7 positive median in the deterministic eligible fit sample, reference seed 20261205 and at least 100 positives. The second seed is diagnostic only. No cross-fold or incompatible Representation A artifacts may be borrowed. D068 permits a predeclared descriptive Fold 3 confirmation plan only. The Fold 3 feature-statistical lock remains active until separate approval. Document material contradictions before any onward decision, preserve the prior Phase 5 exposure disclosure, and make no tuning decisions from Fold 3. December and all existing Protocol B, sequence and deployment gates remain in force.

The canonical 14 core plus two optional budget is unchanged. The proposed portfolio crosswalk needs owner acceptance before use. Phase 6.5 closure is ready for owner acceptance and Phase 6.6 operational freeze remains preparatory. This approval does not authorize reading source rows, unlocking Fold 3 artifacts, fitting or transforming real data, submitting HPC jobs, or training. See reports/dataset/phase6/phase65_d068_research_lock_v1/owner_approved_fold2_research_spec_v1.json and reports/dataset/phase6/PHASE6_5_CLOSURE_READINESS_D068.md.

## Decision ID: D069 — Phase 6.5 closure, canonical portfolio and synthetic Representation B implementation

The owner accepted the Phase 6.5 closure record published at c716fd2d4abd91bf398c55347e7ac0be156c553d. Phase 6.5 is formally closed for feature-selection decision acceptance. Preserve the immutable D068 decision and the exact ordered 59-feature Representation B, with seven omissions, LOG-DURATION at the original estimator position and no appends. Representation A retains all 66 features and 16 source exclusions. The owner accepted the predeclared descriptive Fold 3 confirmation, with authorized access limited to preparation of a named artifact proposal. Protected verification and interpretation require separate approval, and confirmation cannot retune the Fold 2 decision.

The owner accepted canonical ML1–ML6, DL1–DL4, H1–H3 and P1 as core and P2/O01 and P3/O02 as optional. Adopt the legacy crosswalk in the portfolio mapping. Use B for ML1–ML3 and DL1–DL2 only after operational and execution approvals. A remains the intended reference for gated multiclass and hierarchical tasks, subject to task-specific revalidation. Preserve matched representations and evaluation views for direct comparisons, and disclose that no controlled A-versus-B predictive ablation is in scope.

Phase 6.6 permits B implementation, generated synthetic tests and one synthetic-only target compatibility release. It permits no real runner, fit authorization, HPC transfer/submission, protected Fold 3 read, December access, transformed real dataset, model training, deployment, Protocol B or temporal sequence activation. Operational freeze, per-fold real artifact generation and ML1 training remain separate decisions.

## Decision ID: D070 — Target synthetic acceptance, opaque Fold 3 verification and batched binary plan

The owner accepted the original Phase 6.6 target synthetic verification conditional on independent checks. The corrected download, old release identity, synthetic artifact and local loader passed. The owner-reported target console evidence remains separately attributed. The production paths and operational B freeze remain unapproved. D068 and D069 are preserved.

The owner authorized opaque verification of exactly two D069 Fold 3 archive members. Both digests and frozen bindings match. Numerical interpretation and any new Fold 3 assessment require separate approval. No protected statistics were interpreted. The one-pass focused collector and two-pass B acquisition adapter may be prepared and tested using generated fixtures, with independent closed CLI and source gates. No run-specific operational authorization, real fit, dataset access, or submission was approved.

Develop ML1–ML3 together and prepare DL1–DL2 and genuine causal sequence construction in a parallel track under future implementation approvals. Eligible independent ML units may run in a batch after common prerequisites and explicit training authorization; ML1 completion is not a prerequisite for other ready ML units. DL still requires Phase 9 and GPU/runtime acceptance. Preserve 14 core and two optional configurations, D040, December, Protocol B and deployment gates.

## Decision ID: D071 — Restricted Fold 3 interpretation and generated-only binary implementation

The owner approved numerical interpretation of only the two D070-verified Fold 3 members within the accepted eligibility/support/fit-quality scope. Historical routing and eligible fit class/raw-label support reconcile to the frozen reference. Pairwise ranks, the positive scale and B-specific diagnostics remain unavailable from this archive. D068 remains locked. The owner accepted the targeted descriptive specification subject to verification of the exact D070 target synthetic evidence and separate real activation release approval. No D070 target result bundle was available for review at this checkpoint.

Implement ML1–ML3 together, and DL1–DL2 alongside a genuine temporal sequence prototype, all with generated-only checks. Preserve the binary D040 metrics and independent batched model/fold execution plan within the approved 14+2 configuration count. The owner has not approved a final fit-sampling policy, hyperparameters or real model run. This checkpoint authorizes no protected excluded reads, original CSV access, December, operational freeze, real preprocessing, real sequence construction, model training on project data, HPC submission, Protocol B, or deployment.

## Decision ID: D072 — D070 target acceptance and dedicated Fold 3 activation candidate

The owner supplied D070 target synthetic evidence and authorized independent verification and preparation of a dedicated Fold 3 activation candidate. The immutable ZIP, result archive, corrected extraction, synthetic confirmation statistics and Representation B loader checks passed. The 22 target terminal tests and completion marker are attributed to the owner. Accept the D070 target environment for the generated paths only.

Prepare a separate review-only release containing the frozen eligible-fit descriptive collector. Preserve D068, the two fixed seeds, seven pairs, one November source pass and aggregate-only publication. Require explicit run-specific owner authorization and extracted byte verification independently in the CLI and adapter. Bind the run, resource limits, source metadata, output claim, storage and support. No waiting period, clock diagnostic, authorization expiry or repeated runs. This checkpoint neither grants real-run approval nor opens any source CSV. The binary inventory diagnostic is read-only. Operational freeze, real B artifacts, Phase 9, Protocol B, December, deployment and all real training remain separately gated.

### D072 follow-up — proposed binary target environment

Propose the installed `ddos_env` as the common model runtime for ML1–ML3 and DL1–DL2. Keep the verified `pandas1.5.3` data-processing runtime. Require a generated cross-environment B bridge and five-model CPU verification on the target, with separate CUDA acceptance for DL. Local tests establish package readiness. D068, D040, the frozen boundary and containment rules, and the 14 core plus two optional portfolio still apply. No gate has been changed. See `reports/dataset/phase6/PHASE7_D072_DDOS_ENV_COMPATIBILITY.md`.

### D072 follow-up — descriptive Fold 3 and synthetic target CPU acceptance

The owner authorized interpretation of the named Fold 3 result. Independent support, availability, signed rank and paired duration checks corroborate D068, with descriptive distribution shifts documented. The target evidence supports `ddos_env` acceptance for generated CPU compatibility. The GPU probe correctly refused eight visible devices under a one-device request. Scheduler binding requires validation independently of the CPU ML path. The pinned plan prepares acquisition and bounded ML review, with production contract, activation release and exact jobs still requiring separate decisions. See `reports/dataset/phase6/PHASE6_6_D072_FOLD3_AND_CPU_ACCEPTANCE.md`.

## Decision ID: D073 — closed B acquisition candidate preparation

The owner accepted the Fold 3 interpretation at `2c9a355ddafae5f967f8939ccacc06d1cab0c3d0`, D068, `ddos_env` generated CPU compatibility and the retained `pandas1.5.3` producer. Approved preparation of the shared two-pass-per-fold acquisition path subject to parity with independent model-specific fits, nine bound generated envelopes, synthetic-only verification and an immutable closed candidate release. A parity failure stops for owner review. No operational freeze, activation, real acquisition or ML run is approved. The 50,000-row methodology is a proposal. D040, Phase 9, GPU isolation and the experiment budget stay in force.

### D073 follow-up — target acceptance and production activation preparation

Accept the exact closed candidate's target results following independent archive, extraction, test, bundle, artifact and consumer verification. Prepare one distinct production activation release and guard each real acquisition with separately reviewed immutable freeze and run records. The prepared release does not grant either approval. Preserve shared two-pass parity, D068 and D040, the producer and model runtimes, and all independent GPU/sequence/training gates. See `reports/dataset/phase6/PHASE6_6_B_PRODUCTION_ACTIVATION_RUNBOOK.md`.

### D073 follow-up — activation target acceptance and operational freeze proposal

Accept target compatibility of the immutable production activation release for generated-only verification after independent checks of all nine members, before/after release markers, 33 tests and fixture parity. PBS allocation and human-readable Lustre logs are point-in-time evidence. Propose the exact public freeze specification and three distinct per-fold private authorization contexts for separate owner decisions. No freeze grant, run approval or training approval has been created. Use Fold 1 first if approved, and reassess live quotas, scheduler limits and I/O before considering overlap. D068, D040, all 16 exclusions, the December lock and the 14 core plus two optional budget remain authoritative. See `reports/dataset/phase6/PHASE6_6_B_OPERATIONAL_FREEZE_REVIEW.md`.

## Decision ID: D074 — owner-approved operational freeze and conditional Fold 1 acquisition

The owner accepted all 33 generated target tests and nine shared-pass parity checks. Approve the operational freeze at review commit `fb15c2c7e4f1ce7b74822db0803062d3da7d3b94` with SHA256 `519e783cf2bf1fcad756d6546f20867aef80104f9dabe7f4b72cd2419d5377ce`. Approve the exact `phase66_b_production_activation_v1` ZIP with SHA256 `9c21f38e3a937d763a073fc4e355e187a471d52f5f87da1c144efd12f1278b85`. The exact freeze grant is prepared privately and kept outside Git.

Authorize exactly one execution of `phase66_b_fold1_acquisition_001` subject to its live preflight. Two passes and 5,144 expected eligible fit rows support three independently model-bound ML1–ML3 states. Verify the run, provenance and checksums before accepting the artifacts. Fold 2 and Fold 3 may be planned for possible overlap after Fold 1 verification and require separate approvals. Preserve D068, D040, frozen split and containment semantics, all exclusions, December lock, Protocol B, GPU isolation, Phase 9, deployment and training gates, and the 14 core plus two optional budget. See `reports/dataset/phase6/PHASE6_6_B_FOLD1_APPROVED_RUNBOOK.md`.

## Decision ID: D075 — dependency-based parallel development

The owner directs preparation on four concurrent tracks for binary ML, temporal DL and GPU binding, taxonomy and hierarchy, and deployment and research documentation. The existing D074 Fold 1 workflow continues under its exact authorization. Model/fold execution units can be batched once their particular upstream artifacts, approvals and live capacity are verified. Batch related reviews and targeted regressions. Reuse accepted evidence for unchanged scope and keep generated verification separate from predictive results.

Retain the Master Blueprint and D068, D069, D074 and D040, all frozen split and containment rules and all execution gates. Preserve ML1–ML6, DL1–DL4, H1–H3 and P1 as the 14 core configurations. Defer P2/P3 until the core and essential deliverables are complete. Protocol B methodology and taxonomy preparation can use authorized existing evidence. Real Protocol B activation, December access, fits, training, GPU/time sequence and deployment approvals remain separate. Behavior-driven grouping requires authorized training-only evidence before freeze. Adopt approximately 15 working days as a conditional planning target. See [the critical-path execution plan](EXPERIMENT_PLAN.md#d075-dependency-based-core-execution-plan).

### D075 follow-up — consolidated CPU release and remaining owner gates

Accept `e18be3b1cad8b965b03daf8ccfddc9fc0192b474` for preparation. Package a single CPU verification session for all nine ML units and the compatible temporal and DL checks. Prepare independent learner bindings and expected grant checks, with activation still closed. Prepare provisional taxonomy and Protocol B review from published authorized aggregates and reuse a hard-routing component that requires explicit user-supplied stage and leaf definitions. No taxonomy mapping, new group, real run, revised feature method or additional model is approved. Preserve the existing acquisition, training, GPU, sequence and December gates. See `reports/dataset/phase6/D075_INTEGRATION_CHECKPOINT.md`.

### D075 follow-up — target CPU acceptance and Fold 1 diagnostics hold

Accept `d075_cpu_integration_v1` only for generated CPU integration based on the independently reconciled target receipt and test log. The owner reported a real Fold 1 failure with PBS exit 271, stageout status 1 and 174 seconds elapsed. No Fold 1 artifact acceptance, retry approval or recovery is recorded. Preserve the D074 release, private approvals, claims and partial artifacts while awaiting scheduler and output diagnostics. Independent production learner, Phase 9 and Protocol B preparation stays within generated fixtures and approved aggregate evidence. Existing authorization gates remain in force.

### D075 follow-up — external Fold 1 termination and recovery review

Accept the D075 target CPU verification and checkpoint `8f9d0ea7ab23af530d71143d57e15c5d9fc6b688` without repeating its verification. The supplied scheduler record confirms external deletion in pass 1. The operator's reason remains unknown. Preserve the immutable D074 release and the entire failed `_001` context. Propose `phase66_b_fold1_acquisition_002` with fresh approval, a separate output and submission claim, and direct diagnostic logging. Administrator clarification and separate owner approval are required before any retry. Added review-only CPU-wave and generated temporal, holdout and hierarchy integration with all real gates closed. Preserve D068, D040, the core budget and deferred options.

### D075 follow-up — consolidated worker, Phase 9 and taxonomy review

Accept `bd5755bcd4d81aaaa572ff685f3dd4d411b40f1d` for continued preparation. Preserve the Fold 1 retry hold. The consolidated checkpoint prepares individual learner units and a production-format input check, a bounded ordering and coverage path for Phase 9, exact Protocol B owner decisions and fit-only routing targets for the existing hierarchy. No real data, grant, model, experiment slot, optional enhancement or activation is approved. See `reports/dataset/phase6/D075_INTEGRATION_CHECKPOINT.md` and `reports/dataset/phase4/D075_PROTOCOL_B_OWNER_REVIEW.md`.

### D074 follow-up — conditional preparation of Fold 1 retry

Prepare only `phase66_b_fold1_acquisition_002` against the existing immutable activation release and approved operational freeze. Require administrator clearance and a successful live preflight before preparing the run-specific private record and manually submitting. Use an independent output path and exclusive submission claim. Write the direct application log outside scheduler stageout and the extracted release. Preserve all failed-run evidence from job 54060. The [retry runbook](reports/dataset/phase6/PHASE6_6_B_FOLD1_RECOVERY_002_RUNBOOK.md) records the exact environment-specific commands and targeted verification.

### D074 follow-up — one controlled retry under existing HPC authorization

The owner confirms authorized college HPC access and explicitly approves one ordinary PBS retry, `phase66_b_fold1_acquisition_002`, if current cluster policies permit resubmission, no administrative prohibition is known and live preflight passes. This supersedes the prior project precaution requiring individual administrator clearance. The reason for the first deletion remains unknown. The operator records the policy check and owner approval without claiming an administrator approved the retry. Preserve D074, `_001` evidence, the original resource and scientific constraints, and all separate downstream gates. If an administrator terminates the retry, pause further workflow submissions pending clarification. The [active retry runbook](reports/dataset/phase6/PHASE6_6_B_FOLD1_RECOVERY_002_RUNBOOK.md) provides the manual commands.

### D075 follow-up — implementation while Fold 1 is queued

Record the owner's report that the authorized `_002` job is queued for node availability. Preserve its submission and private claim. Advance generated CPU wave orchestration, independent sequence support checking, shared binary DL interfaces and hierarchy specialist evaluation under unchanged gates. Keep the pilot proposal and Protocol B scope pending. See the [consolidated dependency review](reports/dataset/phase6/D075_INTEGRATION_CHECKPOINT.md#dependency-checkpoint-while-fold-1-is-queued).

### D075 follow-up — production pilot preparation

Accept `0b273855435f0764a9cf502f406b19c87e4ceba8` and the existing pilot sampling, presets, resources and D040 for production preparation. Build and independently check one immutable learner candidate with a maximum of two CPU units subject to availability. Separate owner run approval and accepted D074 preprocessing remain prerequisites. Phase 9 coverage-only and Protocol B data scope are proposals. Preserve the existing Fold 1 job and every real source, training, sequence and GPU gate. See the [execution-readiness package](reports/dataset/phase6/D075_EXECUTION_READINESS.md).
