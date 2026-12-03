# Phase 4 taxonomy and split-design checkpoint

**Status: research proposal only.** Prepared 2026-12-01 using official CIC documentation and already downloaded Phase 1/2/3 reports. No December source CSV was opened. Counts below were taken from `reports/dataset/phase2/split_audit_binary_v1_20261128_001/binary_split_counts.csv`; November train counts were cross-checked against the Phase 3 EDA. No preprocessing, feature selection, split creation or training was done.

## Phase 3 closure

The focused quality investigation is complete. The downloaded audit ran in 690.260 seconds over seven November CSV files and reconciled exactly to 20,356,746 binary training rows (50,358 BENIGN; 20,306,388 ATTACK). The downloaded reports did not include PBS stdout or scheduler exit code. The audit report has one invalid diagnostic: it joins backward-packet buckets to `min_seg_size_forward`. Do not use that relationship. Negative counts, minima and protocol association remain valid; the corrected local script is preserved, and no rerun is warranted for the current exclusion recommendation. Keep the downloaded report unchanged.

### Protocol A binary feature policy proposed for approval

- Starting inventory: **82** binary candidates. Proposed exclusions: **16**, leaving **66** before future engineering/selection.
- Exclude 12 verified constants: Bwd PSH Flags; Fwd URG Flags; Bwd URG Flags; FIN Flag Count; PSH Flag Count; ECE Flag Count; Fwd Avg Bytes/Bulk; Fwd Avg Packets/Bulk; Fwd Avg Bulk Rate; Bwd Avg Bytes/Bulk; Bwd Avg Packets/Bulk; Bwd Avg Bulk Rate.
- Also exclude `SimillarHTTP`, `Fwd Header Length`, exact duplicate `Fwd Header Length.1`, and `min_seg_size_forward`. Do not create a SimillarHTTP missingness indicator.
- Retain finite `Flow Bytes/s` and `Flow Packets/s` at positive duration. Convert undefined nonfinite/missing zero-duration values to NaN; retain rows and zero duration. Proposed initial baseline is median imputation fit after splitting, on the training fit partition only. No rate missingness indicators or arbitrary zero/max replacement.
- Provisionally retain `Bwd Header Length`; mask negatives to NaN and fit median only on training fit rows; reassess during feature selection.
- Provisionally retain both initial-window fields with `-1` preserved as a distinct value. Do not map to zero or auto-impute. Historical sentinel is plausible, extractor version/semantics are unverified. Check deployment compatibility and shortcut risk.
- Exclude Flow ID, raw IPs, absolute timestamp, index-like columns, labels/targets from model inputs; retain as separate metadata for traceability, partitioning and sequence building. Source Port, Destination Port and Protocol remain provisional pending utility and shortcut/capture-proxy checks.
- All preprocessing/feature choices are proposals awaiting owner approval. Independently review feature choices for hierarchical classification.

## Observed label inventory and evidence

See [`taxonomy_label_inventory.csv`](taxonomy_label_inventory.csv) for each raw label, exact per-group count, candidate canonical label/family, confidence, evidence and unresolved issues. Counts are prior Phase 2 group aggregates; they do not mean December was reopened for this checkpoint. The existing November binary training partition contains raw labels: BENIGN 50,358; LDAP 1,915,122; MSSQL 5,787,453; NetBIOS 3,657,497; Portmap 186,960; Syn 4,890,328; UDP 3,867,155; UDPLag 1,873. Its 7,779-row validation tail has only Syn attacks.

### Proposed mappings (not final)

- Preserve every raw label. Candidate normalization: DrDoS_DNS→DNS; DrDoS_LDAP→LDAP; DrDoS_MSSQL→MSSQL; DrDoS_NetBIOS→NetBIOS; DrDoS_NTP→NTP; DrDoS_SNMP→SNMP; DrDoS_SSDP→SSDP. These are medium-high name/mechanism candidates, not proof that separate-day captures are exchangeable.
- DrDoS_UDP and UDP remain distinct leaves. The official CIC page describes UDP flood as exploitation-based in its taxonomy but lists UDP among modern reflective attacks elsewhere. Resolve from attack-generation/capture evidence; do not merge by prefix/name.
- UDP-lag and UDPLag are candidate spelling/case aliases under one UDPLag canonical label, medium-high confidence; keep raw value and verify event identity before final mapping.
- Syn→SYN flood is a high-confidence mechanism mapping. TFTP→reflection is high confidence. Portmap→reflection is medium confidence: CIC calls PortMap reflective in the dataset narrative, while its prose taxonomy does not explicitly place it.
- WebDDoS remains its own raw leaf/candidate web/application-layer family node; CIC reports very low traffic volume and the group count is 439. Confirm support and intended hierarchy before supervised leaf classification. Do not invent PortScan: it is not in the verified local raw-label inventory.

CIC's page itself has a day-list mismatch: prose says training-day 12 attacks/testing-day 7, while the day table lists the seven-item PortMap group as First Day and the twelve-item NTP/DNS/TFTP group as Second Day. Use observed raw labels and counts as evidence; do not assume folder/day text resolves mappings. The page says CSV labels are based on timestamps, addresses, ports, protocols and attack labels. The original article is Sharafaldin et al., “Developing Realistic Distributed Denial of Service (DDoS) Attack Dataset and Taxonomy,” IEEE ICCST 2019, DOI 10.1109/CCST.2019.8888419. The IEEE landing page was not accessible beyond its citation metadata in this review, so paper-only claims are not asserted.

## Hierarchical evaluation split alternatives

### Protocol A — existing binary protocol

Keep the existing assignment fixed: November 3 rows before the 15:55 parser-convention cutoff for training, its late tail for validation, and December 1 as the locked temporal test. Scope is binary BENIGN/ATTACK detection. The validation tail has 6,607 benign and 1,172 attack rows, and every validation attack is Syn. It can evaluate late-window binary detection but not per-family or full hierarchy performance.

The current November training partition has only seven raw attack leaves plus BENIGN. It lacks the December-group attack labels DrDoS_DNS, DrDoS_NTP, DrDoS_SNMP, DrDoS_SSDP, TFTP, DrDoS_UDP, UDP-lag and WebDDoS. A model trained only on this partition cannot learn those leaves; a conventional hierarchical classifier would not have complete supervised class coverage.

If needed, create grouped internal validation entirely inside November training, based on temporal blocks/capture evidence. Do not randomly sample rows. Freeze and report Protocol A metrics, feature policy, model configuration and outputs before any December development access.

### Protocol B — candidate full-label development protocol

A 70/15/15 capture-aware or temporal-block split across both dataset groups is only a candidate. It requires explicit owner approval and would consume December data for development, invalidating December 1 as an untouched final test. If approved, first design independent blocks and class-support rules, assign whole capture/time blocks, then report actual proportions; do not force exact row percentages if that breaks event isolation or class coverage. Establish a new untouched test source or explicitly approve a nested later temporal holdout before model fitting.

Never default to random row-level splitting. Existing Flow ID overlap reports indicate repeated IDs across files/times, although Flow ID alone is not a proven event key. Prefer capture provenance plus chronological blocks; build temporal windows/sequences only after partition assignment, and prohibit any window or sequence from crossing a partition boundary. Measure repeated identifiers/events across partitions as a leakage diagnostic.

Class support is a design constraint: WebDDoS has 439 total rows in the existing group aggregate and may be too sparse after independent blocking; other labels may be tied to only one capture/day. Require every supervised train leaf to appear in training, and report validation/test class absence instead of merging labels merely to inflate coverage. Some labels may remain evaluation-only or be excluded from the supervised hierarchy by explicit methodology decision.

### Compute implications

Protocol A remains the existing 14 core configurations (plus at most two optional enhancements if separately approved). Protocol B would be a separate data/split/model matrix. At minimum, expect another comparable 14 core configuration fits for apples-to-apples comparison; hierarchical design may require multiple stages/classifiers per configuration, and seed repeats multiply fits. Runtime cannot be estimated until approved split sizes, sequence length, batching and architecture code are fixed and benchmarked. Keep BAH-CNN-BiLSTM and the 14-core/two-optional scope unchanged.

## Recommended next implementation step

After owner approval of the binary cleaning table and split policy, implement a **training-only, partition-aware preprocessing/data-loader prototype for Protocol A**, using a small non-training smoke sample from November training only. It should maintain a raw metadata sidecar, fit imputers only on the fitting partition, apply the fixed 66-candidate allowlist, and assert no metadata/target leakage. Record expected transforms and verification checks before implementation; do not train the 14 models yet. In parallel, resolve canonical taxonomy and whether December may be reassigned to Protocol B development before Protocol B implementation.

## Owner decisions required

1. Approve/revise the proposed 16 binary exclusions and rate/header/window handling.
2. Approve Protocol A as the first binary experiment and require it to be frozen before considering December access.
3. Preserve the December test lock (recommended), or explicitly convert it to development data for Protocol B and provide/define a new final holdout.
4. Approve canonicalization of same-named cross-group labels; keep DrDoS_UDP separate from UDP pending evidence.
5. Decide whether low-support WebDDoS belongs in the supervised hierarchy, and whether unsupported leaves are excluded or represented as a parent family.
6. Approve the Protocol B block split, target class hierarchy and additional fit budget before implementation.

## Sources

- Official CIC-DDoS2019 documentation and attack taxonomy: https://www.unb.ca/cic/datasets/ddos-2019.html
- Original paper DOI / IEEE landing page: https://doi.org/10.1109/CCST.2019.8888419
- Official CICFlowMeter rate-generation code (used in Phase 3): https://github.com/ahlashkari/CICFlowMeter/blob/master/src/main/java/cic/cs/unb/ca/jnetpcap/BasicFlow.java
- Local count evidence: Phase 2 `binary_split_counts.csv`; November training labels: Phase 3 `training_eda.json`.
