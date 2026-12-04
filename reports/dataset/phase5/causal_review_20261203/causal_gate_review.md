# Phase 5 causal gate review — 2026-12-03

## Recommendation

**Do not activate or freeze the three approved fold manifests.** The completed-flow prediction design is now documented, and the minimal guard passes synthetic verification. The existing Phase 5 row-level preprocessing gate is **not genuinely satisfied**: the current pipeline assigns rows from `Timestamp` alone, historical exporter semantics and feature availability are unknown, and the existing boundary report shows nonzero flows crossing individual partition edges. Conservative containment is not implemented and its effective row/class support has not been measured. Keep `causal_sequence_boundary_reviewed=false` and the `PartitionPlan` fit gate closed.

This review does not change the approved fold interval values, feature list, or outer assignment; it does not activate the frozen manifests. The proposed gate split below is for owner review only.

## Prediction-time and source review

The project contract adopts completed-flow inference: one exported completed flow is one prediction unit, and full-flow features become model inputs only after flow closure, feature finalization/export, and record availability. Early-flow, packet-instantaneous, and pre-completion detection are out of scope. Flow start, flow completion, feature export availability, and inference are separate events. Inference latency begins when the feature record is available; total detection delay begins at attack/flow start and includes flow accumulation, export/queue time, and inference latency.

The official [CIC-DDoS2019 page](https://www.unb.ca/cic/datasets/ddos-2019.html) identifies CICFlowMeter-V3 and describes CSV flow records, but it does not define the CSV `Timestamp` event semantics or export time. In the current public [CICFlowMeter BasicFlow source](https://github.com/ahlashkari/CICFlowMeter/blob/master/src/main/java/cic/cs/unb/ca/jnetpcap/BasicFlow.java), `firstPacket` assigns the first packet timestamp to `flowStartTime`; the current dump logic writes `flowStartTime` as Timestamp and computes duration as last-seen minus start. The public [FlowFeature schema](https://github.com/ahlashkari/CICFlowMeter/blob/master/src/main/java/cic/cs/unb/ca/jnetpcap/FlowFeature.java) labels the Timestamp field, and [FlowGenerator](https://github.com/ahlashkari/CICFlowMeter/blob/master/src/main/java/cic/cs/unb/ca/jnetpcap/FlowGenerator.java) shows flow-finalization paths. These are current-source observations, not proof of the exact historical V3 build/configuration used for this dataset.

Because that exact extractor cannot be established from local repository evidence, retain both offline scenarios and do not alter the owner-approved timestamp partition boundaries:

| Scenario | Candidate flow interval | Candidate completion |
|---|---|---|
| Timestamp is flow start | `[Timestamp, Timestamp + Flow Duration]` | `Timestamp + Flow Duration` |
| Timestamp is flow completion | `[Timestamp - Flow Duration, Timestamp]` | `Timestamp` |

Neither candidate completion equals proven feature-export availability. Exact timezone and exporter delay are also unknown.

## Boundary containment and support

For completed-flow features, the packets contributing to a record must not extend across the fold/partition boundary used to separate fit from validation. Until the timestamp convention is confirmed, the conservative proposal is to retain a row only if its candidate flow interval is contained in its assigned half-open partition under **both** timestamp interpretations and does not intersect an embargo. Keep the approved interval endpoints unchanged. This row rule requires separate owner approval because it changes effective support.

The already-approved aggregate boundary audit reports these nonzero individual-boundary duration crossings (counts are reported separately by timestamp scenario):

| Boundary | Start-time scenario | Completion-time scenario |
|---|---:|---:|
| 09:55 | 23 | 29 |
| 10:00 | 18 | 1 |
| 10:30 | 9 | 54 |
| 10:35 | 25 | 89 |
| 10:40 | 69 | 30 |
| 11:00 | 633 | 674 |
| 11:05 | 16 | 35 |
| 11:40 | 58 | 30 |

The report also found zero events spanning both edges of each full 5-minute fit/validation embargo. That does not mean no flow crosses an individual boundary. These per-boundary counts may overlap and do not give the unique union of rows that conservative containment would remove. Therefore exact post-containment fold sizes, class support, and raw-label support are **unknown**. Determining them requires a separately authorized, read-only source-data audit; this review did not read source CSVs.

## Temporal-window contract and helper review

`CAUSAL_PREDICTION_CONTRACT.md` defines the proposed Phase 9 contract: completed/available records only; current flow plus strictly earlier, non-overlapping flows; one fold/partition/context per window; no label- or attack-filename-driven routing; no feature-axis sequences or class-specialist concatenation; deterministic tie handling; no retroactive insertion of late records; explicit cold start; configurable context and window length; and BiLSTM directionality limited to already available context.

`src/ddos_detection_v2/data/causality.py` is deliberately a small validator, not the production builder. It validates explicit feature availability, candidate intervals under either Timestamp interpretation, strict historical-before-current order, partition/fold/context isolation, embargo overlap and deterministic output order. The helper does not access labels or source filenames. It cannot establish real CSV timestamp semantics, actual availability times, online reordering behavior, full sequence routing, or deployment behavior.

The row-wise preprocessing code remains separate from any sequence construction. Current `PartitionPlan` intentionally remains unchanged: its causal check still blocks fit. The fit gate is broader than necessary for *scalar row-wise preprocessing* because `causal_sequence_boundary_reviewed` also stands in for an unimplemented Phase 9 window system. A scientifically defensible separation for owner review is:

1. **Completed-flow row boundary gate (Phase 5):** settle or conservatively bracket timestamp semantics; implement partition containment without changing approved interval values; audit retained row/class/raw-label support; confirm fit-only imputation/scaling and per-fold artifacts.
2. **Temporal sequence implementation gate (Phase 9):** review production grouping, ties, out-of-order/cold-start policy and partition-local windows; verify no labels/attack filenames enter routing; perform synthetic and real-data sequence checks.
3. **Deployment feature-availability gate:** verify exact exporter parity and record-publication time, plus measured inference latency and detection delay in a separately authorized deployment evaluation.

Do not weaken or bypass `PartitionPlan`. Keep its existing causal flag false until the owner reviews and approves an explicit gate redesign and the corresponding evidence/code changes. Even if Phase 5 row preprocessing is later approved, Phase 9 implementation and real-data sequence validation remain mandatory.

## Feature availability review

The approved Protocol A binary configuration still contains 66 candidate features. The generated inventory is `feature_availability_inventory.csv` and `.json`; it records all candidates and the six metadata-only columns, with source configuration hash and no source-data inputs.

| Inventory category | Count | Interpretation |
|---|---:|---|
| Flow key observable by first packet | 3 | Source Port, Destination Port, Protocol; only consumed by this model after the completed-flow record is available. |
| Completed-flow record only | 62 | Finalized flow aggregates; partial online values would be different features and are not approved here. |
| Additional deployment verification | 1 | Inbound; direction/capture semantics need exact-exporter validation. |
| Metadata only | 6 | Flow ID, Source IP, Destination IP, Timestamp, Unnamed: 0, Label. Label is target/diagnostic only. |

All 66 candidates still require deployment exporter parity verification. This inventory does not select or exclude features and does not prove any production field is available at a particular time.

## Synthetic verification

The test log is `synthetic_test.log`. Targeted command: `PYTHONPATH=src python -m unittest -v tests.data_pipeline.test_causality`.

- **12 tests passed.**
- Covers both timestamp interpretations; successful within-partition windows; a future record unavailable by inference; event flow later than current even if exported before inference; flow crossing a partition boundary under both interpretations; embargo overlap; event-time tie at current start; deterministic equal-time ordering; missing feature-availability time; fold/context isolation; duplicate record key and invalid duration.
- Inputs are hand-authored synthetic timestamps and identifiers. No dataset row, source CSV, December data, fitted artifact, model, or HPC resource was used.
- This is not the full repository suite or HPC compatibility probe. It does not satisfy real-data boundary-support or Phase 9 sequence-validation gates.

## Figures and provenance

Two conceptual diagrams were rendered under `reports/figures/phase5_preprocessing/20261203_causal_002/` as PNG (300 DPI), PDF, and SVG. Source inputs, captions, and plot provenance are under `reports/figures/data/20261203_causal_002/`; both are indexed in `reports/figures/FIGURE_INDEX.csv`. The first rendering, run `20261203_causal_001`, was superseded after a layout correction and is retained with index status `superseded`. The diagrams contain no measured timing, support, or performance.

## Gate status by evidence type

| Evidence class | Status |
|---|---|
| Completed-flow causal design | **Adopted as the planning contract** by the user's instruction; not a claim of validated deployment behavior. |
| Synthetic boundary/availability helper | **Satisfied for the helper's narrow scope:** 12/12 targeted synthetic tests passed. |
| Phase 5 row-level preprocessing causality | **Blocked:** timestamp meaning/export availability unresolved; conservative containment not implemented/audited; it changes support. |
| Phase 9 sequence implementation and real-data temporal validation | **Not done; mandatory future gate.** |
| Actual deployment feature availability and latency/detection delay | **Not verified.** |

**Next owner decision needed:** approve or revise the proposed Phase 5 / Phase 9 / deployment gate separation and decide whether to authorize a read-only, November-only support audit for conservative two-scenario containment. Until those are resolved, do not activate the approved candidates or run preprocessing fit.

## Phase 5 row-boundary gate update — 2026-12-04

Owner approved separation of the Phase 5 scalar row-boundary gate, Phase 9 sequence gate, and deployment availability/timing gate. The audit implementation is prepared and restricted to the seven November 3 CSVs and Timestamp, Flow Duration, Label. It routes timestamp first and conservatively requires both timestamp interpretations to be contained in the assigned half-open fit/validation interval. Crossings have a unique primary reason; scenario-specific failures are nonexclusive. The approved interval endpoints and embargoes are unchanged.

The new `completed_flow_row_boundary_reviewed` flag remains false pending actual HPC audit completion, review of support/conservation/source integrity results, and explicit owner activation. `temporal_sequence_implementation_reviewed` and `deployment_feature_availability_verified` remain separate false flags. No candidate is frozen. This preparation did not read source CSVs, fit/transform data, train models, render measured plots, or submit an HPC job. Operator steps are in `reports/dataset/phase5/completed_flow_support_runbook.md`.
