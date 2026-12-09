# Phase 6.3 Synthetic HPC Benchmark Results

**Review date:** 2026-12-09  
**Disposition:** **Accepted as synthetic engineering evidence only.** The benchmark supports preparing the bounded single-CPU real-audit configuration; it does not establish real-data performance or authorize real-data execution.

## Evidence verification

The downloaded archive `phase6_synthetic_benchmark_51193.mgmt01.tar.gz` independently hashes to `1ed4f4ec5481a9e87edc6cdc0f204c8d817765425816be0a97b96cb6fcc69f85` (9,219 bytes), matching both the supplied digest and sidecar. Its six required outputs, application log, and scheduler accounting were inspected. The tar members match the extracted files byte-for-byte. The four worker JSON records exactly match their corresponding summary JSON records. All 116 scalar metrics in `benchmark_summary.csv` reconcile to the summary JSON. The application log contains four successful workload completion events, `BENCHMARK_EXIT_STATUS=0`, and the completion marker. Scheduler accounting records a finished job with `Exit_status=0`, one CPU, 8 GiB allocated memory and 30-minute walltime request.

The run used Python 3.11.11, pandas 1.5.3, NumPy 1.26.4, 20,000-row chunks and synthetic fixtures only. The raw archive, scheduler log and application log remain under ignored `hpc/results/phase6/`; they are preserved locally and excluded from GitHub. Sanitized derived measurements and provenance are saved under [`reports/figures/data/20261209_phase6_3_synthetic_benchmark_51193_001/`](../../figures/data/20261209_phase6_3_synthetic_benchmark_51193_001/).

The operator separately reports that v5 target-HPC verification passed: checksum, ZIP integrity, isolated extraction, exact target versions, Phase 5 84/84, Phase 6 48/48, combined 132/132 in 5.666 seconds, compilation, three PBS syntax checks, disabled-runner assertion and both bounded smoke workloads. These v5 target results are owner-reported; their raw terminal transcript was not part of the downloaded benchmark evidence. The benchmark archive itself provides independently inspected execution evidence for Job 51193.

## Workload measurements

| Mode | Synthetic rows | Unique stream rows/s | Stream (s) | Statistical finalization (s) | Total workload (s) | Worker peak RSS (GiB) |
|---|---:|---:|---:|---:|---:|---:|
| Collector | 20,000 | 11,957.04 | 1.673 | 11.631 | 14.095 | 0.245 |
| Adapter | 20,000 | 8,124.71 | 2.462 | 20.213 | 24.499 | 0.306 |
| Collector | 100,000 | 11,496.53 | 8.698 | 35.049 | 47.125 | 0.827 |
| Adapter | 100,000 | 7,451.76 | 13.420 | 62.581 | 84.326 | 1.075 |

Each collector workload traversed its generated source rows once. Each adapter workload also traversed each unique synthetic source record once, then routed it to Fold 1 and Fold 2. The fold populations overlap by design; do not add both fold counts and call the sum unique source rows. The largest integrated adapter stream rate was **7,451.76 unique rows/s** at 100,000 synthetic rows.

### Runtime components and scaling

Statistical finalization took longer than source streaming in every workload. At 100,000 rows it was 35.049 seconds for the collector and 62.581 seconds for the integrated adapter. Within finalization, pairwise-complete Spearman took 17.906 seconds (collector) and 34.941 seconds (adapter); distribution summaries took 11.369 and 21.164 seconds; MI took 4.705 and 4.667 seconds. Fold 1 remains descriptive and has no MI ranking; the adapter's MI component is the Fold 2 calculation. Serialization took 0.126 seconds and 0.240 seconds, respectively.

Increasing synthetic input size from 20,000 to 100,000 rows (5×) changed source-stream time by 5.20× for the collector and 5.45× for the adapter. Statistical-finalization time changed by 3.01× and 3.10×; total workload time changed by 3.34× and 3.44×. Worker RSS changed by 3.38× and 3.51×. This is only a two-size synthetic comparison, not a scaling law.

`total_elapsed_seconds` includes synthetic fixture generation, support-reference preparation where applicable, streaming, finalization and serialization. The legacy field `collection_wall_including_finalize_seconds` is inconsistent: for collector workloads it equals the source-stream field, while for adapter workloads it approximately includes streaming plus finalization. The original JSON/CSV were not altered. Derived comparisons use `source_stream_wall_seconds` and `statistical_finalization_seconds`.

An illustrative streaming-only division of the historical 20,364,525-row November population by 7,451.76 rows/s gives about **45.5 minutes**. This is not a measured or guaranteed audit runtime: actual files, filesystem, labels, fold eligibility, statistical populations, quota state and scheduler conditions differ. It excludes unmeasured real-input effects and must not be used as a promise or walltime estimate.

### Memory and scheduler accounting

The largest worker `resource.ru_maxrss` was 1,154,662,400 bytes (1.075 GiB), about 13.4% of the 8 GiB allocation. PBS separately recorded `resources_used.mem=1,040,000kb` (about 0.992 GiB if interpreted as KiB), CPU utilization 81%, CPU time 172 seconds and walltime 175 seconds. Worker peak RSS and PBS scheduler memory are different measurements with different reporting scopes; they are not interchangeable. Synthetic measurements do not guarantee production memory usage.

The scheduler reports `Stageout_status=1` although the application exited 0, printed its completion marker, and the transferred archive and extracted files verify. The cause is unresolved. The scheduler start timestamp is about 11 minutes after the application-log start timestamp; its later accounting/obit time is about 12 minutes after the application finish timestamp, while its walltime and the application elapsed counter both report 175 seconds. Treat the timestamp mismatch as an unresolved scheduler/compute clock or event-time discrepancy; do not infer a precise clock offset from these different event fields.

## Synthetic fold support and sampling

All assigned/eligible/excluded identities held in each synthetic fold view:

| Rows per generated source | Mode / fold | Assigned | Eligible | Excluded | Eligible inner-fit |
|---:|---|---:|---:|---:|---:|
| 20,000 | Collector / Fold 2 | 20,000 | 17,000 | 3,000 | 15,000 |
| 20,000 | Adapter / Fold 1 | 20,000 | 14,000 | 6,000 | 12,000 |
| 20,000 | Adapter / Fold 2 | 20,000 | 17,000 | 3,000 | 15,000 |
| 100,000 | Collector / Fold 2 | 100,000 | 85,000 | 15,000 | 75,000 |
| 100,000 | Adapter / Fold 1 | 100,000 | 70,000 | 30,000 | 60,000 |
| 100,000 | Adapter / Fold 2 | 100,000 | 85,000 | 15,000 | 75,000 |

At the largest size, natural-fit samples were 60,000 (Fold 1) and 75,000 (Fold 2), below the 100,000 natural sample cap. Attack samples reached the 25,000 class cap. Descriptive raw-label samples reached 5,000 for each of the five synthetic attack labels. The largest MI raw-label state was 12,000 for Fold 1 (71.3% of its 16,830 cap) and 14,000 for Fold 2 (83.2%); no MI raw-label state saturated that cap. Thus several sampling states reached capacity while others did not. Both seeds, 20261205 and 20261206, produced identical realized sample sizes in these fixtures; the two seed computations remain separately recorded.

## Required synthetic figures

The PNG figures are rendered at 320 DPI; vector PDF versions and captions are alongside them. The plotting command reads only the downloaded benchmark evidence, never dataset CSVs.

### Source-stream throughput

![Synthetic source-stream throughput](../../figures/phase6_feature_engineering/20261209_phase6_3_synthetic_benchmark_51193_001/20261209_phase6_3_synthetic_benchmark_51193_001_source_stream_throughput.png)

### Runtime components

![Synthetic runtime component comparison](../../figures/phase6_feature_engineering/20261209_phase6_3_synthetic_benchmark_51193_001/20261209_phase6_3_synthetic_benchmark_51193_001_runtime_components.png)

### Worker peak RSS

![Synthetic benchmark peak RSS](../../figures/phase6_feature_engineering/20261209_phase6_3_synthetic_benchmark_51193_001/20261209_phase6_3_synthetic_benchmark_51193_001_peak_rss.png)

### Streaming scalability

![Synthetic streaming scalability](../../figures/phase6_feature_engineering/20261209_phase6_3_synthetic_benchmark_51193_001/20261209_phase6_3_synthetic_benchmark_51193_001_streaming_scalability.png)

### Fold support conservation

![Synthetic fold support conservation](../../figures/phase6_feature_engineering/20261209_phase6_3_synthetic_benchmark_51193_001/20261209_phase6_3_synthetic_benchmark_51193_001_fold_support_conservation.png)

### Sampling capacity utilization

![Synthetic sampling capacity utilization](../../figures/phase6_feature_engineering/20261209_phase6_3_synthetic_benchmark_51193_001/20261209_phase6_3_synthetic_benchmark_51193_001_sampling_capacity_utilization.png)

## Phase 5 references and real-audit readiness review

The actual frozen manifests, independent support references, reviewed Phase 5 support CSV and saved artifacts were verified locally with project loaders; no source CSV was opened. The seven-file November scan count in the accepted Phase 5 aggregate report is 20,364,525 rows. The support CSV checksum matches the hard-coded reviewed reference digest, and its before/after support reconciles to both independent JSON references. Assigned = eligible + excluded, and binary/raw-label supports reconcile in all four inner-fit/inner-validation partitions.

| Fold / partition | Assigned | Eligible | Excluded | Eligible BENIGN / ATTACK | Eligible raw attacks |
|---|---:|---:|---:|---:|---|
| Fold 1 fit | 5,167 | 5,144 | 23 | 3,846 / 1,298 | Portmap 1,298 |
| Fold 1 validation | 5,764,656 | 5,764,646 | 10 | 6,717 / 5,757,929 | LDAP 1,914,811; NetBIOS 3,657,497; Portmap 185,621 |
| Fold 2 fit | 6,473,835 | 6,473,810 | 25 | 12,047 / 6,461,763 | LDAP 1,915,122; MSSQL 702,184; NetBIOS 3,657,497; Portmap 186,960 |
| Fold 2 validation | 5,092,330 | 5,091,667 | 663 | 3,275 / 5,088,392 | MSSQL 2,096,790; UDP 2,991,602 |

Raw-label exclusions also reconcile: Fold 1 fit excludes BENIGN 21 and Portmap 2; Fold 1 validation excludes BENIGN 8, LDAP 1 and Portmap 1. Fold 2 fit excludes BENIGN 6 and MSSQL 19; Fold 2 validation excludes BENIGN 13, MSSQL 28 and UDP 622. These are fold-specific overlapping partitions; they must not be summed as unique November rows.

Verified Fold 2 artifact (the sole existing fitted artifact used for MI medians): `artifacts/preprocessing/protocol_a/fold-2/fold2_preprocessing_50426.mgmt01/preprocessing_artifact.json`; SHA256 `ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1`; fitted-state SHA256 `09d8ef1db0f46887b00c79602bd221d52ea03908156d6c769b4c1b23937f8cff`. It passed `preflight_phase5_artifact_identity` for Protocol A Fold 2, the frozen manifest `protocol_a_binary_coverage_priority_3fold_fold_2_frozen_v1_20261204`, the exact 66-feature order, resolved config SHA256 `d2039d2a8bad568bb1b12939835851f68af98de58986a5008f1d65ca67202b7e`, schema SHA256 `1f40a6a3c755ef0fe81585b51992f586a51ef996f50c21805c3e3d4281a82405`, interval SHA256 `59e1ece5d5db81bf9b1cdb7b834f5c325d8dabd219b76056ffdf36da0bed22c1`, and containment-policy SHA256 `546a29ceaba60fdaa82fc6474ea408745ffc1db7e41310dbde12410ff837a563`. Fold 1 accepted artifact SHA256 is `a142f949c11fb95bc925acc3bf250c8a0b693d239c9066d5b84179e28d90ce8a`; the audit adapter does not use Fold 1 medians and prohibits MI for Fold 1.

The production path validates each normalized CSV header against the exact required configured feature/exclusion/metadata schema (rejecting missing, unexpected or normalized duplicate columns), computes the seven-file normalized schema fingerprint, compares it to the verified Fold 2 artifact, and checks file size/mtime snapshots before and after traversal. This is source code review only; no November CSV headers or real-data preflight were read in this work.

Code review confirms the current runner has `REAL_DATA_EXECUTION_ENABLED = False`; `--assert-disabled` exits before reading paths. The adapter permits exactly the two frozen Protocol A folds and seven November filenames, rejects December paths and other protocols, verifies the support-report digest and fold references, uses existing Fold 2 fit-only medians for balanced MI with both seeds, and routes feature statistics/sampling only from eligible `inner_fit` rows. Validation and outer diagnostic rows are counted for authorized support/routing checks and return before feature values, cleaning counters, sampling or MI are inspected. Fold 1 is descriptive only; Fold 3 and December remain blocked. Source snapshots are size/mtime checks, not full content hashes. Outputs are created in new immutable run directories and use aggregate serializers without row-level samples. Progress logs and nonzero verification failures are implemented.

**Remote artifact presence is not independently rechecked in this preparation:** the verified artifact is present in the synchronized local project at the path above; the expected HPC absolute path is `/home/richa.kumari/ayushminor/ddos_detection_v2/artifacts/preprocessing/protocol_a/fold-2/fold2_preprocessing_50426.mgmt01/preprocessing_artifact.json`. Run a read-only `test -f` and SHA256 comparison at the authorized HPC verification stage before submission. The saved Phase 5 artifacts and support references themselves are located and identity-verified locally. The Phase 6.3 real statistical audit has not run and is not accepted as complete.

## Accepted resource configuration and scope

Prepare the later single audit with `workq`, one CPU, 8 GiB RAM, eight-hour walltime, no GPU, chunk size 20,000, and `/home/soft/anaconda3/envs/pandas1.5.3/bin/python` (Python 3.11.11, pandas 1.5.3, NumPy 1.26.4). This is an engineering resource choice supported by the bounded synthetic run, not a guaranteed production resource envelope.

The planned real audit is Protocol A binary, Fold 1/Fold 2, the exact seven November CSVs, the frozen manifests and 66 ordered features, approved completed-flow containment, independent fold collectors, one shared source traversal and immutable aggregate-only outputs. Existing fit parameters are not refit. Fold 1 has descriptive summaries without MI; Fold 2 is the feature-decision population and uses balanced fit-only MI with both approved seeds. The plan changes no feature, split, containment, metric, or model decision.

The target-HPC compatibility and synthetic benchmark are accepted for preparation. Explicit owner authorization and a separately reviewed code-gate activation remain absent. No real audit, real-data preflight, source CSV read, December access, Fold 3 release, feature engineering/selection, or model training occurred. The real-data gate remains closed.

## Reproduction

From the project root, with the downloaded evidence preserved in `hpc/results/phase6/` and Matplotlib available:

```powershell
.\.venv-plot\Scripts\python.exe scripts\prepare_phase6_3_benchmark_results.py
```

The script checks the archive SHA, archive/extraction member equality, JSON/CSV/worker/application/scheduler consistency and support conservation before writing versioned numerical aggregates and figures. It refuses to overwrite an existing run ID. It never reads dataset source files.
