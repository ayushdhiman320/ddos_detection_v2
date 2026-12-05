# Phase 6.2 — Feature Semantics and Availability Audit

**Status:** Phase 6.2 documentation and inventory complete; data-free. Phase 6.3 real-data work is not authorized by this report.
**Scope:** Protocol A binary, exact frozen 66-feature baseline only.
**Prepared:** 2026-12-05
**Baseline:** `configs/data/protocol_a_binary.json` v1.1.0; 16 exclusions remain unchanged.

## 1. Review scope and evidence

This audit reads project documentation, the approved feature configuration, saved aggregate reports, the existing preprocessing/causality code, and public CICFlowMeter documentation/source. It did not read any November or December source CSV, calculate feature statistics, fit preprocessing, run feature engineering/selection, train a model, or submit an HPC job. It creates no data rows or fitted artifact.

The machine-readable inventory, [feature_semantics_availability_inventory_v1.csv](feature_semantics_availability_inventory_v1.csv), contains exactly one row for each retained feature, in the exact approved order, and 24 populated fields per row. The companion builder reads only the config: `scripts/build_feature_semantics_inventory.py`.

The CIC-DDoS2019 dataset page says its flow CSVs were generated with CICFlowMeter-V3. The currently public CICFlowMeter repository identifies itself as V4.0 and its `master` source is mutable. The public pages consulted did not provide a captured commit SHA for the historical exporter. Therefore, current source is comparative evidence, not proof of the exact definitions, defaults, or export behavior used to create these dataset files. The inventory labels that uncertainty per feature rather than silently treating current source as historical fact.

Evidence references:

- [CIC-DDoS2019 dataset page](https://www.unb.ca/cic/datasets/ddos-2019.html) — dataset description and CICFlowMeter-V3 provenance.
- [CICFlowMeter README](https://github.com/ahlashkari/CICFlowMeter/blob/master/ReadMe.txt) — current public feature descriptions and units.
- [CICFlowMeter BasicFlow source](https://github.com/ahlashkari/CICFlowMeter/blob/master/src/main/java/cic/cs/unb/ca/jnetpcap/BasicFlow.java) and [FlowFeature source](https://github.com/ahlashkari/CICFlowMeter/blob/master/src/main/java/cic/cs/unb/ca/jnetpcap/FlowFeature.java) — current implementation comparison only.
- [CICFlowMeter issue 21](https://github.com/ahlashkari/CICFlowMeter/issues/21) — historical discussion of initial TCP window default behavior; it does not establish the exact CIC-DDoS2019 build or sentinel semantics.
- Repository evidence: Phase 3 feature decision table and interpretation; Phase 5 causal availability inventory, causal prediction contract, final preprocessing report and sanitized fold feature parameter table. These establish project-specific decisions and previous aggregate observations, not exact historical exporter internals.

## 2. Inventory classification

The ordered inventory classifies all 66 features as follows:

| Feature family | Count | Scope of interpretation |
|---|---:|---|
| Flow key: ports and protocol | 3 | Nominal identities; integer magnitude/order must not be interpreted. |
| Flow duration and traffic volume | 5 | Duration and directional packet/byte totals. |
| Packet-length statistics | 13 | Directional and whole-flow packet-size summaries. |
| Flow and directional packet rates | 4 | Rate fields with distinct denominator/zero-duration evidence. |
| Inter-arrival-time statistics | 14 | Whole-flow, forward, and backward timing summaries. |
| TCP flag observations | 6 | Directional PSH field and whole-flow flag count fields; historical count/indicator handling remains uncertain. |
| Header-length statistic | 1 | Backward header-byte total; negative values already have an approved missing-value treatment. |
| Directional ratios and aggregate sizes | 4 | Down/up ratio and average-size summaries. |
| Subflow summaries | 4 | Directional subflow packet/byte summaries; segmentation details unverified. |
| Initial TCP window fields | 2 | Directional initial-window observations with the existing `-1` value preserved. |
| Forward payload activity count | 1 | `act_data_pkt_fwd`; current public source describes a forward nonzero-payload packet count. |
| Active and idle periods | 8 | Flow activity/idle duration summaries; thresholds depend on exporter configuration. |
| Capture direction indicator | 1 | `Inbound`; exact source and direction convention unresolved. |
| **Total** | **66** | No feature is renamed, removed, or reordered. |

### Evidence confidence

- **Project-confirmed decisions:** 66-feature order, metadata exclusions, approved cleaning, fit-only imputation/scaling, split roles, completed-flow prediction contract and locked holdout. These are confirmed project rules, not confirmations of how the historical exporter computed each field.
- **Current-source interpretations:** many CICFlowMeter formula descriptions, direction handling, packet-rate fallback, subflow normalization, activity-period logic and window initialization are supported by the public current source. Confidence is medium for that implementation and low for historical V3 parity.
- **Unverified historical semantics:** every row retains explicit questions about the historical build/configuration, exact byte layer, direction orientation, defaults and export time where applicable. Unknown values remain unknown.

## 3. Availability and prediction-time contract

The existing causal inventory classifies 3 fields (Source Port, Destination Port, Protocol) as flow-key observable in principle, 62 as completed-flow statistics, and Inbound as requiring additional exporter/capture-direction verification. This is an earliest-plausible-observation classification; it is not evidence of historical CSV export time or operational availability.

Under the current project prediction contract, the model receives a record only after its completed-flow export. Thus even the 3 early-observable fields are not currently authorized as packet-arrival or partial-flow inputs. The exact historical exporter publication time and parity with a deployed extractor remain unverified. Phase 9 sequence and deployment gates remain separate and false.

## 4. Important feature semantics and unresolved questions

### Flow key, ports, and protocol

Source and destination ports and Protocol are nominal identities. Numeric differences, order, or arithmetic on port values have no behavioral interpretation and must not be used. Their high-cardinality/service identity can encode service, attack recipe, lab host, capture, or scenario shortcuts. Such a relationship is a risk hypothesis, not a measured finding or proof of leakage. Protocol is lower-cardinality but remains categorical. Historical flow orientation and unsupported-protocol behavior require confirmation.

### Rates and denominator behavior

The feature units in the inventory are bytes/s for Flow Bytes/s and packets/s for the other three fields, subject to historical confirmation. Flow Bytes/s and Flow Packets/s have an approved special rule: undefined/nonfinite zero-duration values become NaN, rows and valid zero durations are retained, and fit-only median imputation applies. The rule does **not** extend to Fwd Packets/s or Bwd Packets/s. Public current source appears to emit zero for directional packet rates at nonpositive duration; historical behavior and the two flow-rate formulas still need exact exporter verification. No rate-only row deletion or clipping is approved.

### Initial TCP window and `-1`

`Init_Win_bytes_forward` and `Init_Win_bytes_backward` retain `-1` under the approved baseline. The issue history documents a default change in a prior context, but does not establish that `-1` means unavailable in this dataset or that the same code produced these files. Do not construct sentinel indicators. Verify historical meaning and protocol applicability before any separate proposal.

### `Inbound`

The inspected public README and current feature enum did not establish this column. It may be dataset-added or exporter/version-specific. Its producer, encoding, reference direction, capture-interface requirements, shortcut potential, and deployment availability remain unresolved. Do not infer binary values or include it in MI until its type and meaning are verified. It remains in the frozen baseline meanwhile.

### Directional/aggregate fields and flags

Potential dependencies include packet and byte totals versus rates; packet length means, extrema, standard deviations and variance; directional average segment sizes; directional count/byte ratios; subflow totals; and IAT totals/means/dispersion/extrema. Current public source appears to define directional average segment size consistently with the directional packet-length mean, but exact historical equality is unverified. These are redundancy hypotheses only; no correlation was computed.

The selected flag fields mix a direction-named Fwd PSH field and whole-flow SYN/RST/ACK/URG/CWE fields. Current source suggests flag observations may be accumulated as counts, but protocol applicability, packet-level counting, historical indicator/count encoding and non-TCP handling are not established. `CWE Flag Count` versus current-source CWR spelling is an unresolved schema detail.

Active/Idle thresholds depend on exporter configuration; packet timing resolution and incomplete-support fallbacks also matter. Subflow definition/count and byte-layer semantics require exact historical source/configuration. Flow duration is described in microseconds in public documentation, but historical timestamp units and event semantics remain subject to the project’s existing limitations.

## 5. Shortcut and redundancy hypotheses

Potential shortcut channels to investigate on approved fit-only evidence are: ports/protocol as service or scenario IDs; Inbound as capture-interface direction; flags/windows as OS/TCP-stack or attack-generator signatures; packet sizes and volume/rates as generator intensity; and Active/Idle or IAT fields as capture clock, timeout, or exporter configuration. These hypotheses do not justify automatic deletion. Preserve the baseline until a separately reviewed decision.

Potential algebraic or near-redundancy families include:

- packet/byte totals, duration, and rate fields;
- packet count and packet-size summaries, including means and variances;
- directional size summaries and average segment sizes;
- forward/backward totals, Down/Up Ratio, and directional shares;
- subflow packet/byte measures and whole-flow directional totals;
- IAT total, mean, extrema, and standard deviation within each scope;
- Active/Idle summaries against duration and timing summaries;
- flag counts that share packet support.

All are unmeasured hypotheses. The approved `abs(Spearman rho) >= 0.95` value is an investigation cue only, never an automatic feature-removal rule.

## 6. Candidate engineering eligibility

The table records candidates without computing or implementing them:

| Priority | Candidate | Proposed definition/edge handling | Current status |
|---|---|---|---|
| High | Scale-normalized log transform | For a selected nonnegative feature, `log1p(x / s_fold)` with positive `s_fold` learned from that fold’s fit-only positive values. Missing stays missing; negative/invalid handling follows the existing approved feature rule; no clipping. | Eligible for later assessment only; not approved or implemented. |
| High | Directional packet/byte shares | `forward / (forward + backward)` for the packet pair and byte pair. Zero/missing total yields NaN; no epsilon or row deletion. | Eligible for later assessment only; not approved or implemented. |
| Medium | Normalized directional packet-size asymmetry | `(Fwd Packet Length Mean - Bwd Packet Length Mean) / (Fwd Packet Length Mean + Bwd Packet Length Mean)`. Zero/missing denominator yields NaN. | Eligible for later assessment only; not approved or implemented. |
| Medium | IAT coefficient of variation | `Std / Mean` for Flow, Fwd, or Bwd IAT summaries of the same scope. Mean must be positive; otherwise NaN. | Eligible for later assessment only; not approved or implemented. |
| Deferred | Initial-window sentinel indicator | No formula authorized; do not make an indicator while `-1` meaning is unresolved. | Deferred pending semantic evidence and separate approval. |

All engineered features require independent fit-only parameters per fold, exact lineage, synthetic boundary/edge tests, and an availability statement at the declared completed-flow prediction event. Candidate eligibility does not approve a new column or configuration.

## 7. MI feature type implications

- Source Port, Destination Port, and Protocol are nominal categorical values; never use numeric ordering. Ports require fit-only pooling/capping to limit sparse high-cardinality states.
- `Inbound` is excluded from MI analysis until its semantics and encoding are established.
- Small-cardinality flags, windows and other integer-valued fields should retain discrete treatment when their observed support is small. The proposed statistical contract sets a threshold and reproducible binning rule; this report does not inspect values to classify observed cardinality.
- Continuous summaries, rates, durations, IATs, sizes, and high-cardinality numeric counts use fit-only quantile discretization for the proposed binned plug-in MI estimator.
- Missingness is imputed with the already-fitted fold median for MI input; missingness indicators are not added. MI sample balancing changes the class prior and attack-label mixture, so its scores are relevance-ranking diagnostics, not natural-prevalence estimates or model performance.

## 8. Exposure and cross-fold evidence release

Phase 5 bounded validation preview diagnostics (source-order prefixes) were previously exposed in reports and reviewed. They were nonrepresentative previews; their label compositions/extremes do not become training evidence. The project must not claim complete blindness to all validation information. No further validation-guided feature selection, transformation tuning, or schema changes are authorized.

Any shared reduced schema must be declared from Fold 2 inner-fit evidence only, then frozen and fingerprinted before Fold 2 validation outcomes or any Fold 3 ranking/statistical summaries are opened. Fold 3 results can describe ranking stability only after that freeze and cannot revise the Fold 2 decision. Fold 1 remains descriptive stress evidence. Fit-only preprocessing stays independently fitted in each fold. Section 3 of the Phase 6.3 specification gives the proposed technical release gate.

## 9. Completion and next gate

The Phase 6.2 inventory passes structural acceptance: 66/66 unique ordered rows, 24 populated fields each, and no changes to config order, baseline features, cleaning, split manifests, or preprocessing artifacts. The audit deliberately leaves historical exporter, exact availability, Inbound, sentinel, flag, zero-duration, byte-layer and direction questions unresolved where evidence is insufficient.

Next deliverable is the proposed [Phase 6.3 statistical audit specification](PHASE6_STATISTICAL_AUDIT_SPECIFICATION.md). It is a plan only. Owner approval of that exact specification is required before collector implementation, source CSV reads, fit-only statistical calculations, feature engineering, selection, or an HPC job.
