# DDoS Detection V2.0 — Research Knowledge Base

## Status and provenance

This is a planning draft based on the user-provided Master Project Blueprint and the initial Phase 1 profiler reports. No model has been implemented and no experiments have run. Sections marked planned are research intentions, not findings. References are intentionally left for verified literature review; no citations or results are fabricated here.

The user supplied a revised master blueprint on 2026-11-30 proposing the Behavior-Driven Asymmetric Hierarchical CNN-BiLSTM (BAH-CNN-BiLSTM). It is recorded in `MASTER_BLUEPRINT.md` as the current proposed direction, not a completed or fully approved architecture. Existing test-data restrictions remain in force pending explicit approval of any conflicting protocol. No training or novelty validation has occurred.

## Project title

Real-Time DoS/DDoS Detection and Hierarchical Attack Classification Using a Shared CNN-BiLSTM Architecture

## Abstract draft — planned

This project will investigate flow-level DoS/DDoS detection and attack classification using CIC-DDoS2019. The planned comparison includes flat and hierarchical classification with a shared CNN-BiLSTM feature extractor, with temporal attention evaluated as an optional experimental component. The work will first establish source-file labels, schemas, capture provenance, and valid temporal grouping; then evaluate leakage-aware partitioning, classification quality, robustness, and real-time latency. No performance claim is available until the methodology and experiments are completed.

## Problem and motivation — planned

The research target is to distinguish benign from attack traffic, identify an attack family through a learned stage, and then predict an attack type with a family-specific head. Practical value depends on reliable data handling, meaningful temporal context, generalization across captures, and inference latency. Whether the proposed hierarchy or attention improves results is an empirical question.

## Objectives and research questions

- Build a reproducible flow-data profiling and preparation methodology.
- Investigate meaningful temporal sequence construction without arbitrary reshaping or cross-partition leakage.
- Compare flat and hierarchical CNN-BiLSTM variants.
- Measure the effect of optional temporal attention.
- Evaluate classification, robustness, and end-to-end real-time behavior.

Research questions RQ1–RQ5 follow the authoritative blueprint: binary detection effectiveness; hierarchy versus flat classification; attention versus baseline; behavior under imbalance/capture variation/changing traffic; and practical real-time latency/overhead.

## Proposed contributions — planned

1. A traceable inventory and consolidation method for all discovered source files, retaining provenance.
2. A leakage-aware evaluation of temporal flow classification.
3. An empirical comparison of flat and learned three-stage hierarchical classification.
4. An attention ablation and robustness/deployment evaluation.

These are intended contributions only; their novelty and support must be checked against literature and measured results.

## Dataset, inventory, and limitations

The target dataset is CIC-DDoS2019. The first HPC profiler run covers the 18 CSVs in `CSV-01-12/01-12/` and `CSV-03-11/03-11/`: 70,427,637 rows and 31,055,543,940 source bytes. Every file read successfully with 88 ordered columns; timestamps parsed with zero failures. There are 113,828 `BENIGN` rows (0.1616%) mixed into the files, 249,152 rows with at least one blank cell, and infinite values in flow-rate fields. Some filenames contain multiple attack labels; 439 rows are labeled `WebDDoS`, and `UDP-lag` and `UDPLag` both occur. These are profiler findings, not proof that the broader CIC-DDoS2019 dataset contains no other files. The profiler's duplicate counts are within-chunk lower bounds. See `reports/dataset/phase1/run_20261125_001/`.

A follow-up read-only scan used deterministic 20,000-item bottom-k sketches to estimate pairwise Flow ID overlap. All 18 files scanned and timestamp parse failures remained zero. Shared hashes appeared in 43 of 55 within-`CSV-01-12` pairs, 13 of 21 within-`CSV-03-11` pairs, and 7 of 77 cross-date pairs. The largest estimate is about 588,634 shared unique IDs (Jaccard 0.0742) for `DrDoS_DNS.csv` and `DrDoS_SNMP.csv`. These are approximate sketch-based signals; the small cross-date hits are particularly uncertain. A Flow ID match is not yet shown to mean the same flow event, and timestamp ranges do not prove capture/session provenance. Exact match semantics and split groups remain unresolved. See `reports/dataset/phase1/flow_overlap_20261126_001/`.

A targeted audit of that pair confirmed 2,723 exact shared Flow ID strings within the two deterministic 20,000-ID samples. The sampled DNS rows all carry `DrDoS_DNS` and the sampled SNMP rows all carry `DrDoS_SNMP`; their per-ID timestamp intervals do not overlap, with a median gap of 66.49 minutes (range 44.27–83.72). This supports treating Flow ID recurrence as a potential repeated identifier across time, not automatic evidence of the same event. The full files were not exhaustively indexed, so full overlap and ID semantics remain unresolved. See `reports/dataset/phase1/exact_flow_sample_dns_snmp_20261126_001/`.

The November 3 time-bucket report covers 20,364,525 rows: 56,965 `BENIGN` and 20,307,560 `ATTACK`. Both classes occur in all 101 five-minute buckets, but attack rows cluster in bursts: 50% occur by 10:40 UTC and 99% by 11:35 UTC. A candidate cutoff at 15:55 UTC leaves 7,779 validation rows (6,607 benign, 1,172 attack), not 20% of rows. This late block may test behavior after the large attack bursts, while the later December 1 date remains the proposed held-out date. The candidate must be reviewed for its intended validation claim and timezone assumptions before materializing a split. Source timestamps lack timezone offsets; UTC is a parser convention, not independently verified provenance. See `reports/dataset/phase1/temporal_labels_nov03_20261128_001/`.

## Label taxonomy — proposed, pending validation

Canonical attack types: DrDoS_DNS, DrDoS_LDAP, DrDoS_MSSQL, DrDoS_NetBIOS, DrDoS_NTP, DrDoS_SNMP, DrDoS_SSDP, DrDoS_UDP, Syn, TFTP, UDPLag, Portmap; plus BENIGN.

Project-defined families from the specification:

- REFLECTION: DrDoS_DNS, DrDoS_NTP, DrDoS_SSDP
- FLOOD: DrDoS_UDP, UDPLag
- PROTOCOL: Syn
- SERVICE: DrDoS_LDAP, DrDoS_MSSQL, DrDoS_NetBIOS, Portmap, DrDoS_SNMP, TFTP

This operational taxonomy must be validated against observed labels and supported with networking/security literature before strong claims are made.

## Methodology status

| Topic | Current status |
|---|---|
| Phase 1 source profiler | `scripts/profile_dataset.py` implemented locally and run on HPC; downloaded reports reviewed; follow-up leakage/provenance checks pending |
| Ingestion and provenance | Planned beyond the profiler's path/file metadata; no normalized ingestion pipeline |
| Cleaning and label normalization | Planned; mappings require source-label verification |
| Feature engineering and selection | Undecided pending profiling; exclude Flow ID as an identifier feature; select other features using training data only |
| Data partitioning | Read-only audit confirms D024 assignment counts for all 18 files with zero unassigned rows; no split data materialized. Flow ID is not a group key. Validation positives are Syn only; validation scope is limited to a late-period/false-alarm check |
| Temporal split boundary | Provisional forward-date evaluation: November 3 for training/validation and December 1 as later-date test; profile 5-minute November 3 label counts before selecting the validation cutoff |
| Initial binary split plan | Train November 3 before 15:55 UTC; validate on the late November 3 block from 15:55 UTC; hold out all December 1 as test. Validation is a quiet-period check, not a representative 20% row sample; no split data generated |
| Binary target | Planned mapping from the existing raw label: `BENIGN` stays `BENIGN`; all observed non-empty non-`BENIGN` labels map to `ATTACK`; retain raw values |
| Normalization and imbalance | Fit transformations on training data only; preserve natural validation/test prevalence; training-only imbalance treatment pending |
| Sequence construction | Undecided; verify timestamps, captures, grouping keys, causality, and mixed-window policy |
| CNN-BiLSTM | Target architecture; no implementation |
| Temporal attention | Experimental option; no implementation or evidence |
| Hierarchical classifier | Target with binary, learned family, and family-specific type stages; no implementation |
| Training and metrics | Planned; no run, metrics, or checkpoints |
| Exploratory data analysis | Split assignment audit completed; training-only feature profile prepared; cleaning/preprocessing decisions await EDA results |
| Robustness and real-time evaluation | Planned; no implementation or measurements |

## Architecture diagrams — target only

### Overall system

```mermaid
flowchart LR
    A[Flow records] --> B[Validated preprocessing]
    B --> C[Meaningful causal sequences]
    C --> D[Shared CNN-BiLSTM]
    D --> E[Flat and hierarchical experiments]
    E --> F[Evaluation and robustness]
    F --> G[Real-time pipeline assessment]
```

### Dataset preprocessing and sequence construction

```mermaid
flowchart LR
    A[All discovered source CSVs] --> B[Inventory and schema/label profiling]
    B --> C[Quality and provenance checks]
    C --> D[Documented normalization and feature analysis]
    D --> E[Group-aware train/validation/test split]
    E --> F[Train-fitted transforms]
    F --> G[Within-partition, within-capture sequence builder]
    G --> H[Integrity validation]
```

### Sequence construction — target only

```mermaid
flowchart LR
    A[Records assigned to a partition] --> B[Separate by verified capture boundary]
    B --> C[Group by justified key]
    C --> D[Sort by validated timestamp]
    D --> E[Create causal configured windows]
    E --> F[Apply explicit mixed-label and padding policy]
    F --> G[Check no capture or partition crossing]
```

### CNN-BiLSTM and attention ablation

```mermaid
flowchart LR
    A[Sequence tensor] --> B[1D CNN]
    B --> C[BiLSTM]
    C --> D[Temporal pooling]
    C --> E[Optional learned attention pooling]
    D --> F[Classification heads]
    E --> F
```

### CNN-BiLSTM backbone — target only

```mermaid
flowchart LR
    A[Time by feature sequence] --> B[Configurable 1D CNN]
    B --> C[Sequence feature maps]
    C --> D[BiLSTM]
    D --> E[Per-time-step representation]
    E --> F[Pooling or attention]
    F --> G[Shared representation]
```

### Optional temporal attention — experimental target

```mermaid
flowchart LR
    A[BiLSTM states h_t] --> B[Learned attention scores e_t]
    B --> C[Softmax weights alpha_t]
    A --> D[Weighted temporal sum]
    C --> D
    D --> E[Context representation]
```

### Three-stage hierarchy

```mermaid
flowchart LR
    A[Sequence] --> B[Shared backbone]
    B --> C[Binary head]
    C -->|BENIGN| D[Benign output]
    C -->|ATTACK| E[Learned family head]
    E --> F[Predicted family type head]
    F --> G[Attack type output]
```

### Real-time and HPC execution

```mermaid
flowchart LR
    A[Packet source] --> B[Flow extraction]
    B --> C[Causal window]
    C --> D[Training-parity preprocessing]
    D --> E[Hierarchical inference]
    E --> F[Decision, alert, log]
```

The real-time design is detection and alerting. Automatic blocking is outside the initial scope.

```mermaid
flowchart LR
    A[Authorized login] --> B[Project directory]
    B --> C[Verified environment]
    C --> D[PBS submission]
    D --> E[Compute-node job]
    E --> F[Run-specific logs and checkpoints]
```

## Evaluation plan — planned

Follow the specification's E1–E5 plan: flat baseline, flat with attention, hierarchical baseline, hierarchical with attention, then robustness/generalization/deployment. Metrics include macro-F1, per-class recall, false-positive/false-negative rates, end-to-end cascade performance, inference latency, and resource use. The final test set must not guide tuning. No experiment has been run.

## Literature review and verified references

Pending. Before asserting taxonomy rationale, dataset properties, architecture effectiveness, or novelty, gather and verify primary/authoritative papers and cite complete bibliographic details. No references are listed until verified.

## Findings and limitations

No model or experiment findings exist. The initial HPC Phase 1 scan is summarized above and in `reports/dataset/phase1/run_20261125_001/`. A reviewed binary target and split plan is documented in D017 and `flow.md`; capture grouping, leakage analysis, feature policy, and partition boundaries remain unresolved. See `reports/phase0_environment_report.md` and `hpc/README.md` for environment constraints.
