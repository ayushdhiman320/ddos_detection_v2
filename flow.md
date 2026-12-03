# Project Flow

## Revised proposed architecture (2026-11-30; not yet implemented)

The revised master specification proposes BAH-CNN-BiLSTM: five operational phases (data preparation, binary detection, mechanism-family classification, behavior-driven reflection subfamily identification, specific attack type) with asymmetric early exits and a maximum of four classification stages. This is an architectural proposal. Taxonomy, learned reflection groups, experiment mapping, and any conflict with the existing December 1 test restriction remain pending approval. See `MASTER_BLUEPRINT.md`; do not infer implementation from this flow description.

## Documentation status

This document separates implemented inspection/profiling from planned application flows. The user ran the Phase 1 profiler on HPC and downloaded the reports; the initial label mapping and split design are documented below. No cleaned dataset, model, training run, or real-time module exists yet.

## Phase 0 inspection flow (performed)

```mermaid
flowchart TD
    A[Read authoritative blueprint] --> B[Inspect workspace metadata]
    B --> C[Inspect local candidate dataset paths and file metadata only]
    B --> D[Check local Python, libraries, GPU, PBS and SSH tools]
    D --> E[Attempt read-only SSH probe to documented HPC endpoint]
    C --> F[Record verified facts and unresolved questions]
    E --> F
    F --> G[Create Phase 0 documentation]
```

## Phase 1 profiling and review (completed initial scan; follow-up analysis pending)

Entry point: `scripts/profile_dataset.py`.

The helper discovers CSVs recursively beneath an explicit dataset root and reads each source in Pandas chunks. It writes `dataset_manifest.json`, `schema_comparison.json`, and `source_file_report.csv` under a separate project-owned output directory. It refuses to overwrite those report filenames if present. Optional `--additional-csv` arguments allow explicit candidates outside the main dataset root to be profiled and preserve their absolute paths.

The downloaded run is `reports/dataset/phase1/run_20261125_001`. It covers 18 CSVs, 70,427,637 rows, and 31,055,543,940 source bytes. Each file has 88 columns with matching names/order; timestamps parsed without failures. There are 249,152 rows with at least one blank cell. Infinite values occur in flow-rate fields. The reports count 113,828 `BENIGN` rows (0.1616%) mixed into these files. Mixed attack labels and `UDP-lag`, `UDPLag`, and `WebDDoS` values require explicit treatment for any family task. Within-chunk duplicate figures are lower bounds, not global duplicate checks. Source files were read-only.

The scan does not establish capture identity, global flow overlap, exact duplicate counts across chunks/files, or a cleaned dataset. The profiler does not normalize labels, merge files, or build sequences.

### Read-only capture and flow overlap helper (prepared; HPC run pending)

`scripts/inspect_capture_overlap.py` reads each source CSV in chunks, using only the `Flow ID` and timestamp columns. It reports per-file timestamp ranges and estimates pairwise overlap between trimmed Flow IDs with deterministic 64-bit bottom-k/KMV sketches. The sketch size is bounded per file and the helper writes only `capture_overlap.json` and `capture_overlap_pairs.csv` outside the dataset tree. A zero estimated/sketched overlap does not prove there are no shared IDs; exact overlap may require a separate, storage-intensive method. The helper does not establish capture identity by itself.

The prepared PBS wrapper is `hpc/jobs/phase1_overlap.pbs`. After uploading both files, submit from the project root with `qsub hpc/jobs/phase1_overlap.pbs` and monitor with `qstat -ans`. It performs another full read-only scan of the source CSVs, requests one CPU from `workq`, and does not request a GPU. Check the queue's current walltime policy before submission. Reports are directed to `reports/dataset/phase1/flow_overlap_20261126_001/`.

The completed run scanned all 18 files with zero timestamp parse failures. Of 153 file pairs, the bottom-k sketches contained shared hashes for 43/55 pairs within `CSV-01-12`, 13/21 pairs within `CSV-03-11`, and 7/77 cross-date pairs. The largest estimate was about 588,634 shared unique Flow IDs (estimated Jaccard 0.0742) for `DrDoS_DNS.csv` vs `DrDoS_SNMP.csv`; this is still an estimate, not an exact count. The small cross-date sketch hits are especially uncertain. These results warn against random row splitting and filename-only assumptions, but do not prove identical flow events or establish the right group key. Verify exact sampled ID matches/semantics before selecting a split.

### Targeted exact-sample pair audit (prepared; HPC run pending)

`scripts/audit_flow_id_pair.py` re-creates deterministic bottom-k Flow ID samples for two specified CSVs, intersects candidate values by exact string equality, then rereads those files to count occurrences, raw labels, and timestamp ranges for each sampled shared ID. The report excludes raw Flow ID strings and includes stable fingerprints. It verifies exact equality only within the two bounded samples; it does not count every shared unique ID across the full files. The prepared PBS job targets `DrDoS_DNS.csv` and `DrDoS_SNMP.csv` and writes to `reports/dataset/phase1/exact_flow_sample_dns_snmp_20261126_001/`.

After uploading the helper and `hpc/jobs/phase1_audit_dns_snmp.pbs`, check current `workq` walltime and submit from the project root with `qsub hpc/jobs/phase1_audit_dns_snmp.pbs`. The job scans each of the two large files twice; it makes no source changes and requests no GPU.

The downloaded audit report verifies **2,723 exact shared Flow ID strings within the two 20,000-ID samples**. For those sampled IDs, DNS has 3,298 rows (all `DrDoS_DNS`) and SNMP has 3,312 rows (all `DrDoS_SNMP`); no sampled ID has multiple labels within either file. The timestamp intervals do not overlap: the SNMP time for a shared ID is 44.27–83.72 minutes after its latest sampled DNS time (median gap 66.49 minutes). This pattern is consistent with Flow ID reuse across separate time periods, rather than proof of duplicate events. It remains a sample audit and does not determine the full-file overlap or exact Flow ID semantics. Keep Flow ID out of model features, and do not use it alone as the group key until its structure and intended generalization target are decided.

## Temporal label-bucket profile (prepared; HPC run pending)

`scripts/profile_temporal_label_blocks.py` counts existing raw labels and the D017 binary target in fixed 5-minute timestamp buckets. It produces per-file and combined bucket counts, including missing/unparseable timestamp and missing-label totals. The prepared PBS job scans only `CSV-03-11/03-11/` (the November 3 files) and writes reports under `reports/dataset/phase1/temporal_labels_nov03_20261128_001/`. Upload the helper and `hpc/jobs/phase1_temporal_labels_nov03.pbs`, check current `workq` walltime, then submit from the project root with `qsub hpc/jobs/phase1_temporal_labels_nov03.pbs`.

The report is intended to show whether a chronological training/validation cut within November 3 leaves both binary classes represented. It does not create a split or training data. The provisional forward-date test group remains December 1, subject to confirming temporal bucket counts and label coverage first.

The downloaded November 3 report covers 7 files and 20,364,525 rows: 56,965 `BENIGN`, 20,307,560 `ATTACK`, with no missing labels, missing timestamps, or timestamp parse failures. All 101 five-minute buckets contain both classes. Counts are highly time-concentrated: 50% of attack rows have appeared by 10:40 UTC and 99% by 11:35 UTC. A cutoff at 15:55 UTC (80% of elapsed capture time) leaves only 7,779 later rows (6,607 benign, 1,172 attack), while the earlier period contains 20,356,746 rows (50,358 benign, 20,306,388 attack). This can serve as a candidate chronological validation block, but it is not an 80/20 row split and its class prevalence differs sharply from both training and the December 1 test group. Timestamp strings have no explicit timezone; the profiler treats them as UTC, so preserve that as a parser assumption until source timezone metadata is confirmed.

## Provisional binary evaluation split (selected for planning; no files materialized)

- **Train:** November 3 records with parsed timestamp `< 2018-11-03 15:55:00` under the profiler's UTC convention.
- **Validation:** November 3 records with parsed timestamp `>= 2018-11-03 15:55:00`; this is the late-period window described above (7,779 rows; 1,172 attack, 6,607 benign).
- **Test:** all December 1 records, untouched during model selection (50,063,112 rows; 50,006,249 attack, 56,863 benign).

This is a forward-date test with a late-period validation check. The validation window is suitable for checking behavior after the large attack bursts and false alarms during a quieter period; it is not a representative estimate of average performance across the full November 3 date. Keep the natural class prevalence for validation and test, and apply any imbalance handling only to training. Assign rows by timestamp at read time or to project-owned output storage; never rewrite the source CSVs. Build sequences independently within each partition and keep identifiers out of model inputs. Source timezone semantics and endpoint-identity feature leakage still need explicit review. This is a split plan only; no split data has been created.

### Split assignment audit (completed; split data not materialized)

`scripts/audit_binary_split.py` streams all source CSVs and counts which rows would be assigned to train, validation, or test under the plan above. It checks expected directory/date membership, missing or invalid timestamps, labels, and raw-label counts. It writes only `binary_split_audit.json` and `binary_split_counts.csv`; it does not write row data or split datasets. The prepared PBS wrapper is `hpc/jobs/phase2_binary_split_audit.pbs`. After uploading both files and checking current `workq` walltime, submit from the project root with `qsub hpc/jobs/phase2_binary_split_audit.pbs`. Reports are written under `reports/dataset/phase2/split_audit_binary_v1_20261128_001/`.

Review the actual counts against the Phase 1 expected counts before implementing a training loader. Do not start training from the audit job.

The downloaded audit scanned all 18 files. It assigned 20,356,746 rows to training (50,358 benign; 20,306,388 attack), 7,779 to validation (6,607 benign; 1,172 attack), and 50,063,112 to the December 1 test set (56,863 benign; 50,006,249 attack). It reported zero missing/invalid timestamps, zero date mismatches, zero unresolved labels, and zero unassigned rows; source files were not modified and no split datasets were written. All validation attack rows are `Syn`, so this validation window is a late-period/false-alarm check with Syn positives, not a broad attack-family validation. The timestamp boundary in the JSON is `2018-11-03T15:55:00+00:00` under the parser's UTC convention.

## Phase 3 training-only EDA (prepared; HPC run pending)

`scripts/eda_training_split.py` streams November 3 files and computes statistics only for rows assigned to training (`timestamp < 2018-11-03 15:55 UTC`). It reads the later November 3 rows only to assign the cutoff and excludes their feature values from EDA statistics; it does not open December 1 test files. It reports exact training-row missing/nonnumeric/infinite counts, finite means/standard deviations/min/max, class-conditional summaries, and sampled approximate quantiles. Flow ID, IPs, timestamp, label, and index-like columns are excluded from candidate feature statistics; ports, protocol, and all other flow columns remain under review. Reports go to `reports/dataset/phase3/eda_binary_train_20261128_001/`; no source or processed dataset is written.

The PBS wrapper `hpc/jobs/phase3_training_eda.pbs` requests one CPU and uses 10,000-row chunks. Upload the helper and wrapper, check current `workq` walltime, and submit from the project root using `qsub hpc/jobs/phase3_training_eda.pbs`. Review the numeric coverage and missing/infinite patterns before defining cleaning and feature rules. No preprocessing or training is part of this job.

PBS submission file: `hpc/jobs/phase1_profile.pbs`. It requests one CPU from `workq`, no GPU, and uses a 10,000-row chunk size. The user-provided guide confirms the `select=1:ncpus=...` syntax and `qsub`/`qstat -ans`, but does not state default or maximum walltime/memory. Confirm the site's defaults permit the full scan before submitting.

Submit from the project root with `qsub hpc/jobs/phase1_profile.pbs`; monitor using `qstat -ans`. The output reports are placed under a unique run directory in the project tree. No source CSV or report will be overwritten.

Equivalent Python command inside the PBS job:

```bash
/home/soft/anaconda3/envs/pandas1.5.3/bin/python scripts/profile_dataset.py \
  --dataset-root "$HOME/ayushminor/dataset" \
  --output-dir "$HOME/ayushminor/ddos_detection_v2/reports/dataset/phase1/run_001" \
  --chunksize 10000
```

The scan has completed successfully. An additional candidate can still be profiled with `--additional-csv /absolute/path/to/candidate.csv` if later evidence identifies one. PBS default walltime/memory and approved storage for large artifacts remain unresolved.

## Dataset profiling and preparation (remaining work planned)

```mermaid
flowchart LR
    A[Recursive CSV discovery] --> B[Inventory and provenance]
    B --> C[Schema and label inspection]
    C --> D[Timestamp, quality, duplicate and capture profiling]
    D --> E[Documented cleaning and label normalization]
    E --> F[Feature analysis and selection]
    F --> G[Capture/group-aware split]
    G --> H[Fit transformations on training partition]
    H --> I[Construct causal sequences within capture and split]
    I --> J[Validate and report]
```

The initial scan and report review are complete. Follow-up work is to verify capture/session provenance and cross-file flow overlap, assess missing/infinite values, define the feature allowlist, and then finalize split boundaries. No cleaning, consolidation, feature selection, split generation, or sequence generation has been implemented.

## Initial binary target and split plan (documented; not implemented)

- Keep each original raw label unchanged. Derive a separate target: trimmed `BENIGN` maps to `BENIGN`; every other observed non-empty label maps to `ATTACK`. Unknown future labels must be reviewed rather than silently mapped.
- Do not split individual rows randomly. First verify capture/session and flow relationships; keep related records together. Prefer capture/session groups when supported by evidence. If these are unavailable, evaluate chronological blocks within verified capture boundaries and state the weaker generalization claim.
- Do not choose a ratio until group sizes and per-partition label support are known. Keep validation/test prevalence natural. Address imbalance only in training, using a measured strategy such as class weighting or training-only sampling.
- Exclude identifiers and direct target proxies from model features after review. Fit all learned preprocessing only on the training partition.
- Before training, check group disjointness, temporal boundaries, label mapping counts, and class support in every partition.

The detailed target and its evidence are recorded as D017 in `Decision.md`. This is a plan, not an implementation or training authorization.

## Training flow (target, not implemented)

```mermaid
flowchart LR
    A[Input sequence] --> B[Shared CNN-BiLSTM backbone]
    B --> C[Forward pass through task heads]
    C --> D[Task losses]
    D --> E[Backpropagation]
    E --> F[Optimizer update]
    F --> G[Validation]
    G --> H[Checkpoint and experiment record]
```

The selected multitask loss and training schedule remain to be specified from evidence. This diagram is a target workflow, not a claim of implemented behavior.

## Hierarchical inference flow (target, not implemented)

```mermaid
flowchart LR
    A[Input sequence] --> B[Shared CNN-BiLSTM backbone]
    B --> C[Binary head]
    C -->|BENIGN| D[Return BENIGN]
    C -->|ATTACK| E[Learned family head]
    E --> F{Predicted family}
    F -->|REFLECTION| G[Reflection type head]
    F -->|FLOOD| H[Flood type head]
    F -->|PROTOCOL| I[Protocol type head]
    F -->|SERVICE| J[Service type head]
    G --> K[Type decision]
    H --> K
    I --> K
    J --> K
```

The family is a separately learned stage and is not looked up from the predicted attack type.

## HPC and real-time flows

The HPC flow (login → project directory → verified environment → PBS submission → compute execution → logs/checkpoints) and real-time flow (packet → flow → causal window → identical preprocessing → model → decision → alert/log) are targets only. They cannot be documented as actual operation until access and implementations are verified. See `hpc/README.md` for the current HPC verification status.

## Planned data and artifact boundaries

- Original dataset: read-only source; never write generated files beside it.
- Interim and processed artifacts: future project-owned locations, exact paths pending Phase 1.
- Reports: `reports/dataset/`, `reports/training/`, `reports/evaluation/`, `reports/deployment/` (proposed).
- Checkpoints and experiments: project-owned, run-specific locations (proposed); large artifacts excluded from version control.
- Current code entry point: `scripts/profile_dataset.py` (Pandas/NumPy required; available Conda environment listed as `pandas1.5.3`). No model/training entry point exists yet.
