# Causal Prediction Contract — Protocol A binary

Current status: D045 froze the Protocol A binary completed-flow row boundary and D049 closed Phase 5 preprocessing readiness. Sequence implementation and exporter availability remain separately gated. D060 records the V8 aggregate analysis. Earlier gate recommendations below are historical.

## Operational unit and time points

The prediction unit is one exported, **completed-flow record**. The model may use a feature vector only after the flow has closed, its full-flow statistics have been finalized, and the feature record is available to the inference process. This scope makes no claim of early-flow, packet-level instantaneous, or pre-completion detection.

Keep these events distinct:

1. **Flow start**: first contributing packet in the flow.
2. **Flow completion**: final contributing packet or the extractor's flow-finalization event. Timeout policy can make this later than the last observed packet.
3. **Feature export availability**: when the completed feature record has actually been written/published and can be read by the detector. The dataset does not record this time.
4. **Inference time**: when the detector receives the record and emits a score/decision.

Inference latency is measured from feature-record availability to model output. Detection delay is measured from attack/flow start to alert and includes flow accumulation/completion, export/queue delay, and inference latency. These are different measurements. A completed-flow detector may have low inference latency and still have substantial detection delay.

## Timestamp semantics evidence and unresolved state

The official CIC-DDoS2019 page says the CSV flows were generated using CICFlowMeter-V3, but it does not define the `Timestamp` event meaning or export-availability time ([CIC dataset page](https://www.unb.ca/cic/datasets/ddos-2019.html)). The current public `ahlashkari/CICFlowMeter` source sets `flowStartTime` from the first packet in `BasicFlow.firstPacket`, writes that value as the flow timestamp, and computes duration as `flowLastSeen - flowStartTime` ([BasicFlow.java](https://github.com/ahlashkari/CICFlowMeter/blob/master/src/main/java/cic/cs/unb/ca/jnetpcap/BasicFlow.java)). Its `FlowFeature` schema places `Timestamp` before `Flow Duration` ([FlowFeature.java](https://github.com/ahlashkari/CICFlowMeter/blob/master/src/main/java/cic/cs/unb/ca/jnetpcap/FlowFeature.java)); its flow generator emits a record on termination conditions including timeout/close paths ([FlowGenerator.java](https://github.com/ahlashkari/CICFlowMeter/blob/master/src/main/java/cic/cs/unb/ca/jnetpcap/FlowGenerator.java)).

This is evidence for the inspected public source revision only. No repository evidence identifies the exact historical CICFlowMeter-V3 build/configuration that generated the project's CSVs. Therefore the dataset's timestamp semantics and timezone remain **unconfirmed**. Retain two offline analysis scenarios:

- `flow_start`: candidate interval is `[Timestamp, Timestamp + Flow Duration]`; candidate completion is `Timestamp + Flow Duration`.
- `flow_completion`: candidate interval is `[Timestamp - Flow Duration, Timestamp]`; candidate completion is `Timestamp`.

Neither scenario proves the actual feature export availability time. Do not silently change any approved timestamp-based fold interval or the November outer assignment.

## Partition containment and support

For causal evaluation, every packet interval contributing to a completed-flow feature record should be contained in one fold and one partition. A conservative offline rule, while timestamp semantics remain unresolved, would require the candidate flow interval to be contained in the assigned half-open partition under **both** timestamp scenarios; do not count a flow whose candidate completion reaches a partition end or whose interval intersects an embargo. The assigned fold intervals themselves remain unchanged. This containment rule changes effective row support and needs separate owner approval before applying it.

The existing boundary audit gives evidence that the support would change: it found nonzero duration-crossing rows at individual boundaries under both interpretations (for example, at 11:00, 633 under the start-time scenario and 674 under the completion-time scenario). It found zero events spanning both edges of each full five-minute fit/validation gap. These are different checks. Boundary counts overlap and are not unique-row exclusions; exact retained support, class support, and the union across boundaries are unknown without row-level source analysis. No source CSV was accessed in this review. If separately authorized, calculate support in both scenarios without writing or modifying the original data, then recheck binary/raw-label coverage before any fit. Do not change the approved interval endpoints based on the result without separate approval.

## Temporal-window contract for Phase 9

The following are mandatory design constraints, not a production implementation:

- Only feature records that are complete, exported, and available by inference time may enter a window.
- A window prediction includes the current completed flow and may include only flows whose candidate completion is strictly before the current flow's start. It may never include a future or overlapping flow.
- All records in a window must share one fold, one partition, and one reviewed, label-independent capture/context group. Windows cannot cross fit, embargo, validation, outer diagnostic, or holdout boundaries.
- Build windows chronologically. Do not use true labels, attack names, or attack-specific CSV filenames to select, order, or group windows. Preserve labels only as targets/diagnostics.
- Feature columns are measurements in one record; adjacent feature columns are not temporal observations.
- Do not concatenate same-class/specialist samples to manufacture sequences.
- Sort by candidate flow completion time. For equal completion times, treat records as a simultaneous tie group; a stable record key may make serialization deterministic, but it must not claim causal precedence within the tie. A production implementation must choose and document a deterministic tie policy and test sensitivity to it.
- Out-of-order/export-late records may enter only windows formed after they are actually available; never retroactively change an already emitted prediction. Use an explicit bounded reorder/watermark policy, or discard records that miss the decision deadline.
- At cold start, use the available shorter history with an explicit mask/length, or a separately approved fallback; do not synthesize fake feature rows.
- Window length and label-independent context grouping remain configurable and are deferred to Phase 9 review. A BiLSTM may be bidirectional only over the already available historical window plus current completed flow; it may not see a later flow.

The reusable Phase 5 helper in `src/ddos_detection_v2/data/causality.py` validates candidate time intervals, availability, current-versus-history order, fold/partition/context isolation, embargo overlap, and stable tie ordering. It is a small guard, not a production sequence builder. Its synthetic tests do not establish real-data or deployment causality.

## Feature availability inventory

The machine-readable inventory is `reports/dataset/phase5/causal_review_20261203/feature_availability_inventory.csv` and `.json`. It uses the approved 66-feature allowlist without changing it. Three flow-key fields (Source Port, Destination Port, Protocol) are observable from the first packet in principle; their values are still consumed only after completed-flow export under this contract. Sixty-two statistics require a finalized completed-flow feature record. `Inbound` needs additional extractor/capture-direction verification. All 66 require deployment parity checks against the exact exporter; actual production availability has not been measured. Six configured metadata fields remain outside model inputs: Flow ID, Source IP, Destination IP, Timestamp, Unnamed: 0, and Label (target/diagnostics only).

## Gate recommendation

The completed-flow design is adopted for project planning, and the minimal validator passes synthetic checks. This does **not** satisfy the current Phase 5 row-level preprocessing gate. The approved pipeline routes by `Timestamp` alone; historical exporter semantics and feature availability time are unconfirmed; measured rows cross individual boundaries; and no support-preserving containment implementation/audit exists. Do not set `causal_sequence_boundary_reviewed` true or activate frozen manifests.

The existing `causal_sequence_boundary_reviewed` check is broader than necessary for scalar, row-wise preprocessing because it also implies that a future sequence/window implementation was inspected. Propose, for owner review, separate checks without weakening the current gate:

1. `completed_flow_row_boundary_reviewed`: prediction unit and availability contract fixed; timestamp scenario handled conservatively or provenance established; row assignment/containment logic validated against fold and embargo bounds; effective binary/raw-label support audited; fit-only imputation/scaling unchanged.
2. `temporal_sequence_implementation_reviewed` (mandatory Phase 9): production context grouping, window length, tie/out-of-order/cold-start behavior and no-cross-boundary windows reviewed with synthetic and real-data evidence.
3. `deployment_feature_availability_verified`: exact deployed extractor's feature parity, record publication time, timeout/finalization behavior, and measured inference latency/detection delay verified under separately approved deployment evaluation.

Until an owner approves this gate separation and the completed-flow boundary check has real-data evidence, the current `PartitionPlan` remains closed. The Phase 9 implementation and real-data sequence validation stay mandatory even if row-wise preprocessing is later approved.

### 2026-12-04 gate separation update

The owner approved independent gates for Phase 5 scalar row-boundary preprocessing, Phase 9 sequence implementation/validation, and deployment feature availability/timing. The old overloaded `causal_sequence_boundary_reviewed` flag is not used as the Protocol A row-wise preprocessing gate. Protocol A candidates instead require `completed_flow_row_boundary_reviewed`, which remains false until the prepared November-only conservative support audit is run, reviewed, and explicitly activated by the owner. `temporal_sequence_implementation_reviewed` and `deployment_feature_availability_verified` remain separate false checks. This does not loosen the prohibition on sequence work or deployment claims.

The prepared Phase 5 audit requires both possible timestamp-anchored flow intervals to fit within the timestamp-assigned half-open fit/validation partition. It does not establish actual timestamp semantics or deployment availability. See D042 and `reports/dataset/phase5/completed_flow_support_runbook.md`.
