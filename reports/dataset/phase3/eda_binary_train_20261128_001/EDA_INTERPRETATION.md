# Phase 3 EDA Interpretation and Feature Quality Review

Generated from `reports/dataset/phase3/eda_binary_train_20261128_001/training_eda.json` and `training_feature_summary.csv`.

## Verification

- 7/7 November-group files scanned; 20,356,746 training rows, comprising 50,358 BENIGN and 20,306,388 ATTACK.
- Counts match the split audit: {'rows': True, 'benign_rows': True, 'attack_rows': True}.
- Missing/invalid timestamps: 0; date mismatches: 0; unresolved training labels: 0.
- Validation rows excluded from feature statistics: True; December test rows read: False; source modified: False; transformed dataset written: False.
- Quantiles are deterministic stratified sample estimates. Other listed counts, extrema, moments, and class-conditional negative counts are streamed exact aggregates in the report.

## Initial EDA interpretation (pre-focused-audit; details superseded below)

- Binary training prevalence is highly skewed: benign is 0.2474% of rows. Use class-sensitive metrics and train-only imbalance handling later; do not resample validation/test.
- Initial EDA snapshot: 128 missing `Flow Bytes/s` values and 1,614,782 infinite field values; sign and row overlap were not recorded until the focused audit below.
- The initial EDA summary reported class totals only. The final focused audit below resolves infinity signs, unique affected rows, and duration relationships.
- The initial EDA found extreme negative header-length/minimum-segment-size values; see the final audit below for exact class counts and the remaining script-context limitation.
- Initial EDA detected -1 in the window fields but did not report exact counts; the focused audit below provides exact frequencies. Do not convert -1 to zero automatically.
- Initial summary statistics for `Fwd Header Length` and `.1` matched; see the focused audit below for the exact rowwise comparison.
- `SimillarHTTP` has 1,530 nonnumeric tokens (1,521 BENIGN; 9 ATTACK) and numeric zero for all numeric entries; raw token meanings were not available in the initial EDA aggregates; the focused audit below adds safe categories. Provisionally exclude it and any derived missingness indicator from binary model inputs because this pattern is strongly class-associated and operational meaning is unresolved; retain the raw field for audit. This does not automatically apply to hierarchical training.
- The exact 13 features with zero standard deviation in both classes are listed below. This is a binary-train observation only; do not exclude automatically from a later hierarchical task.

### Constant candidates

`Bwd PSH Flags`, `Fwd URG Flags`, `Bwd URG Flags`, `FIN Flag Count`, `PSH Flag Count`, `ECE Flag Count`, `Fwd Avg Bytes/Bulk`, `Fwd Avg Packets/Bulk`, `Fwd Avg Bulk Rate`, `Bwd Avg Bytes/Bulk`, `Bwd Avg Packets/Bulk`, `Bwd Avg Bulk Rate`, `SimillarHTTP`

All 13 are constant at numeric zero in both classes. The focused audit confirms no missingness or infinity for any of them; `SimillarHTTP` has 1,530 nonnumeric values (1,521 BENIGN; 9 ATTACK). No feature is constant in only one class or constant at different values between classes. Recommend excluding the 12 fully numeric constant fields from binary inputs; reassess for hierarchical training.

### Detailed feature decision table

The canonical updated 82-row table is in [`feature_decision_table.csv`](feature_decision_table.csv). It includes class-conditional counts and extrema, signed infinities where audited, negative-value counts, constancy, leakage concerns, proposed treatments, justifications, and decision status. Fields outside the focused audit retain explicit unavailable markers.

## Final focused feature-quality audit results (downloaded and reviewed 2026-12-01)

### Run integrity and scope

- Seven November-group files scanned in 690.3 seconds (11 minutes 30 seconds). The job used 20,000-row chunks and only the requested columns.
- Observed training partition: 20,356,746 rows (50,358 BENIGN; 20,306,388 ATTACK); all counts match the prior split audit. Zero unresolved labels, timestamp errors, and date mismatches.
- Validation tail was used only to route rows by timestamp and was excluded from feature-quality statistics. December files were not accessed. Source files were not modified; no cleaned dataset, feature selection, or model was produced.
- Report scope flags and feature_summary CSV are consistent with the JSON. The runtime and counts are reported, but the PBS job log/exit code was not included with these two downloaded outputs.

### Rate fields: zero-duration division confirmed

- All rate infinities were positive infinity; there were no negative infinities, NaN tokens, or nonnumeric rate values.
- `Flow Bytes/s`: 807,327 infinite field values (558 BENIGN; 806,769 ATTACK) and 128 missing values (42 BENIGN; 86 ATTACK). `Flow Packets/s`: 807,455 positive-infinite field values (600 BENIGN; 806,855 ATTACK), with no missing/nonnumeric values.
- Unique rows with any infinite rate: 807,455 (600 BENIGN; 806,855 ATTACK). Both rate fields were infinite on 807,327 rows. The other 128 rows had only `Flow Packets/s` infinite and `Flow Bytes/s` missing. No row had only `Flow Bytes/s` infinite.
- These 807,455 unique affected rows are exactly the rows with zero flow duration in each class. No infinite or missing rate values occurred with nonzero duration. The 128 missing byte-rate values also occurred at zero duration; the audit did not cross-tabulate byte totals on those rows, so a 0/0 numerator explanation remains plausible but unverified.
- The count discrepancy is resolved: 1,613,624 was the attack-class sum of infinite rate field values; adding 1,158 benign field values gives 1,614,782 total field values. The corresponding unique affected rows number 807,455, not 1,614,782.
- Reconstructed both rate formulas for every finite positive-duration row (19,549,291 rows total). All comparisons matched within `rtol=1e-6`, `atol=1e-9`. Maximum absolute differences were about 1.19e-7 for bytes/s and 2.33e-10 for packets/s. This supports reliable reconstruction for positive durations under the documented CICFlowMeter microsecond formula. Rates at zero duration are undefined; no replacement or imputation was performed.
- Proposed binary treatment: preserve rows and finite rates; mark rates undefined at zero duration for later train-fitted preprocessing. No separate rate-missingness indicator is selected. A zero-duration condition is observable from `Flow Duration` if deployment uses a compatible extractor, but deployment parity is not established.

### Negative-value findings

- `Fwd Header Length`: 44 BENIGN and 1,436,104 ATTACK negative values; none equals -1; 824,804 values are <= -1e6. Minimums: -12,752,624,928 BENIGN and -246,550,801,504 ATTACK. All negative cases were Protocol 17 (UDP) and had positive forward packet counts. These values cannot represent ordinary nonnegative byte totals; an extraction/export defect is strongly indicated, but the cause (including overflow) is unverified.
- `Bwd Header Length`: 46 negatives, all BENIGN, all Protocol 17; 42 are <= -1e6. The backward packet count was positive for all 46, so zero backward packets do not explain them. Minimum: -17,003,494,240. Treat these observations as invalid/unresolved, not as zeros.
- `Fwd Header Length.1`: same negative counts/extrema as its paired field; the exact comparison below confirms it is a duplicate.
- `Init_Win_bytes_forward`: all negative values are exactly -1 (14,547 BENIGN; 15,419,807 ATTACK). They occurred only under protocol values 0 and 17, and forward packet counts were positive in every such row.
- `Init_Win_bytes_backward`: all negatives are exactly -1 (27,321 BENIGN; 18,285,616 ATTACK). They occurred under protocol values 0, 6 and 17; most had zero backward packets (14,198 BENIGN; 18,285,291 ATTACK), but 325 attack and 13,123 benign rows had positive backward counts.
- Upstream CICFlowMeter history records -1 as an earlier initial-window default later changed to 0, while current source defaults to 0. This supports a sentinel/unavailable interpretation, but the CSV-producing release is unknown. Treat -1 as a plausible sentinel; do not map it to zero automatically.
- `min_seg_size_forward`: 46 BENIGN and 1,456,288 ATTACK negatives; 14 BENIGN and 631,516 ATTACK are exactly -1; 32 BENIGN and 824,772 ATTACK are below -1 and <= -1e6. Minimum -1,408,237,563 (1 BENIGN row; 209 ATTACK rows); all negatives are Protocol 17. The report incorrectly associates this forward feature's negative rows with backward packet-count buckets due a direction-key bug in the audit script. Its forward-packet relationship is unavailable and must not be inferred from the reported packet context. Counts/minima/protocol association remain valid.
- Proposed binary treatment: exclude `Fwd Header Length` and `min_seg_size_forward` from the initial numeric inputs pending source clarification; quarantine negative `Bwd Header Length` values as missing if that field is retained. Preserve `-1` in both initial-window fields as a distinct sentinel candidate until extractor-version semantics are confirmed. No values were changed.

### Duplicate and constant-feature findings

- `Fwd Header Length` and `Fwd Header Length.1` were compared across all 20,356,746 training rows: 20,356,746 exact raw-token and numeric matches, zero mismatches, zero missingness mismatches, and maximum absolute difference 0. This verifies the duplicate for this partition. Recommend excluding `.1` from binary model inputs while retaining the source column for audit.
- All 13 previous constant candidates are verified numeric zero in both classes, with no missingness or infinity. Twelve have no nonnumeric values; `SimillarHTTP` is the exception below. Recommend excluding the 12 truly constant fields from binary inputs. Reassess them for the hierarchical task rather than carrying the binary exclusion forward automatically.
- `SimillarHTTP` has no numeric variation: every numeric value is zero. It has 1,521 BENIGN and 9 ATTACK nonnumeric tokens; exact distinct-token counts are 212 and 3 respectively. Six BENIGN tokens were categorized as URL-like; the rest were other text. No raw values or hashes were written. The nonnumeric rate is about 3.02% for BENIGN and 0.000044% for ATTACK, a strong class-associated artifact pattern. Recommend excluding `SimillarHTTP` and any derived missingness indicator from binary inputs; keep raw data only for audit and reassess separately for hierarchy.

### Approved Protocol A binary cleaning method (implementation pending)

The owner accepted this methodology on 2026-12-02. No preprocessing or feature selection has yet been implemented. The verified inventory has 82 candidates; excluding the 16 features below leaves **66 eligible binary candidates** before feature engineering or selection. The full row-level decision table is `feature_decision_table.csv`. These exclusions apply to Protocol A binary inputs only; independently reassess features for hierarchical classification. Preserve all original source fields for audit.

**Exclude these 16 binary candidates:** 12 verified constant-zero features (`Bwd PSH Flags`, `Fwd URG Flags`, `Bwd URG Flags`, `FIN Flag Count`, `PSH Flag Count`, `ECE Flag Count`, `Fwd Avg Bytes/Bulk`, `Fwd Avg Packets/Bulk`, `Fwd Avg Bulk Rate`, `Bwd Avg Bytes/Bulk`, `Bwd Avg Packets/Bulk`, `Bwd Avg Bulk Rate`); `SimillarHTTP`; `Fwd Header Length`; its exact duplicate `Fwd Header Length.1`; and `min_seg_size_forward`. Do not create a `SimillarHTTP` missingness indicator. The executed report's backward-packet context for `min_seg_size_forward` is invalid due to a direction-key bug; do not use that relationship. The corrected local script version is preserved; no rerun is needed for the exclusion decision. The downloaded report is unchanged. PBS stdout and exit code were not included and are not inferred.

| Feature group | Approved Protocol A treatment |
|---|---|
| `Flow Bytes/s`, `Flow Packets/s` | Retain finite positive-duration rates. Convert undefined nonfinite/missing zero-duration rates to NaN; keep affected rows and valid zero durations. Initial baseline: median imputation fit only on the appropriate training fit partition after an internal split. No separate rate-missingness indicators. |
| `Bwd Header Length` | Provisionally retain; convert negative values to NaN and median-impute using training-fit rows only. Reassess during feature selection. |
| `Init_Win_bytes_forward`, `Init_Win_bytes_backward` | Provisionally retain `-1` as a distinct value. Do not map to zero or automatically impute. `-1` is a plausible historical extractor sentinel, but the dataset extractor version and exact semantics are unverified. Check deployment compatibility and shortcut-learning risk. |
| Metadata | Exclude Flow ID, raw IPs, absolute timestamp, index-like export columns, and labels/targets from model inputs. Keep separately for auditing, partitioning and sequence construction. |
| `Source Port`, `Destination Port`, `Protocol` | Keep provisional pending operational-usefulness and shortcut/capture-proxy assessment. |

Every imputer must be fit after the relevant internal partition is established, using only that fitting partition. Do not replace undefined rates with zeros or arbitrary maxima. A reusable implementation prototype is now present; no dataset-level fit or transform has been run because the inner validation split is not frozen.

## Audit closure and limitations

The approved focused audit was run by the owner and the downloaded reports were reviewed. No additional full-dataset pass is currently warranted. Two small evidence gaps remain: the 128 missing byte-rate rows were not cross-tabulated against byte totals, and the audit script mistakenly reported backward-packet buckets for `min_seg_size_forward`. The latter does not affect that feature's negative counts, extrema, protocol association, or proposed binary exclusion. Keep its forward-packet relationship unavailable rather than inferring it from the report. No source files, cleaned data or models were produced.

## Prior audit design and upstream source notes

The earlier audit proposal is superseded by the completed run above. The audit used the official CICFlowMeter rate formula and established the exact duplicate header field. Initial-window `-1` remains version-dependent rather than a verified project-specific sentinel. ([CICFlowMeter BasicFlow.java](https://github.com/ahlashkari/CICFlowMeter/blob/master/src/main/java/cic/cs/unb/ca/jnetpcap/BasicFlow.java), [CICFlowMeter issue #21](https://github.com/ahlashkari/CICFlowMeter/issues/21))

## Phase 4 research checkpoint (planning only)

The comprehensive label inventory, evidence notes, proposed canonical mapping, and Protocol A/B split design are in `../phase4/phase4_taxonomy_split_checkpoint.md` and `../phase4/taxonomy_label_inventory.csv`. Counts come only from the existing Phase 2 report and training-only EDA; December source files were not accessed.

1. **Official attack taxonomy:** CIC describes reflection-based and exploitation-based attacks. Its dataset webpage has a prose/table mismatch in the attack-day lists (the prose assigns 12/7 attacks to training/testing while the day table lists 7/12); reconcile using raw training manifests and the cited paper before treating folder/date as taxonomy evidence.
2. **Candidate canonical labels:** preserve raw labels in the audit layer. Candidate alias normalization is `DrDoS_DNS`/`DNS`→DNS, `DrDoS_LDAP`/`LDAP`→LDAP, analogous DrDoS prefixes for MSSQL/NetBIOS/NTP/SNMP/SSDP, `Syn`/`SYN`→SYN, `UDP-Lag`/`UDPLag`→UDPLag, and `Portmap`/`PortMap`→Portmap. Keep `UDP` and `DrDoS_UDP` separate until their source/capture semantics are resolved. The official CIC testing-day narrative mentions `PortScan`, which explains its earlier appearance in this checkpoint. The verified local raw-label inventory contains `Portmap`, not `PortScan`; do not treat PortScan as an observed class. This is a proposed normalization, not an approved mapping.
3. **`DrDoS_UDP` vs `UDP`:** do not merge based on name alone. CIC’s taxonomy prose characterizes UDP flood as exploitation-based, while its dataset discussion also lists UDP among modern reflective attacks. The distinction may reflect different UDP scenarios/files; resolve from raw labels, capture context, and the paper before mapping.
4. **Reflection family:** CIC describes reflection as abuse of third-party components. It names MSSQL/SSDP (TCP), NTP/TFTP (UDP), and DNS/LDAP/NetBIOS/SNMP (TCP or UDP) in the taxonomy prose; PortMap is called reflective in the dataset description. Preserve protocol and attack-label distinctions pending a verified full family matrix.
5. **WebDDoS:** CIC says its volume was very low. Phase 3’s binary EDA does not establish leaf support. Include it only if it exists in the development labels with sufficient support; otherwise report the support limitation. Do not open December to check.
6. **Hierarchical splitting:** design capture/date/time-disjoint partitions before sequences; preserve chronology and prevent sequences crossing boundaries. The current binary validation tail has only Syn attack positives, so it cannot validate every attack leaf/family. A later training-only validation design must provide support or explicitly document unsupported leaves.
7. **December holdout conflict:** current project policy locks December from development. Resolve label/family decisions using training evidence and official sources. Any need to inspect December for label feasibility requires explicit user approval.

### Metadata, leakage and export-artifact review

- `Flow ID`: exclude as a model feature; retain only as auditing metadata. Existing exact sample matches show it can recur across separated times, so it is not a reliable event/group key by itself.
- Source/destination IP: retain for audit and sequence construction where needed; exclude raw addresses from model inputs unless a separately approved, deployment-valid transformation is justified.
- `Timestamp`: retain for temporal order/split routing; exclude absolute wall-clock value from model inputs to avoid schedule/date leakage. Timestamp strings are naive and parser convention is UTC.
- `Unnamed: 0`: index-like export field; exclude from model input while retaining source row ordinal only if needed for traceability.
- `Fwd Header Length` and `Fwd Header Length.1`: exact raw and numeric equality was verified on all 20,356,746 training rows; recommend excluding `.1` from binary inputs.
- Source/destination ports and protocol: currently in the 82 candidates; keep provisional and assess context-only predictive strength and date/capture shift before finalizing.
- `SimillarHTTP`: numeric values are all zero; 1,530 nonnumeric tokens (1,521 BENIGN; 9 ATTACK) were counted with no raw tokens emitted. Exclude it and any missingness indicator from binary inputs; retain the raw field for audit. Do not automatically carry this exclusion into hierarchical training.
- All other statistical features: can still encode generator/capture artifacts; a later date/capture generalization check is required. EDA alone cannot prove absence of leakage.

Core scope remains BAH-CNN-BiLSTM, 14 core configurations and two optional enhancements. No preprocessing, feature selection, hierarchical split, or training is authorized/performed by this review.

## References

- CIC-DDoS2019 official dataset page: https://www.unb.ca/cic/datasets/ddos-2019.html
- CICFlowMeter feature definitions: https://github.com/ahlashkari/CICFlowMeter/blob/master/ReadMe.txt
- Feature descriptions are concise paraphrases of the CICFlowMeter feature list; exact semantics may vary with extractor/version.
