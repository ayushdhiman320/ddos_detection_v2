# Phase 5 split-freeze readiness review — 2026-12-03

> **Status update:** This readiness report predates the owner decision in D040. The exact Protocol A binary intervals and score policy are now approved. The current freeze/fit blocker is documented in `split_freeze_gate_report_20261203.md`: causal sequence and prediction-time review remains unresolved.

## Recommendation: NO-GO to freeze now

The proposed `coverage_priority_3fold` has promising temporal gap-duration evidence and covers all seven November raw attack labels across its validation union. However, the candidate intentionally changes attack composition by fold, has large boundary-local recurrence signals, and retains unresolved timestamp provenance. The required explicit owner decisions have not yet been recorded. Keep the manifest `proposed_unfrozen`; do not fit preprocessing or train models.

## Verified evidence

- Source of interval counts: existing aggregate-only [`fold_candidates.json`](rolling_origin_candidates_20261202/fold_candidates.json). It records no source CSV access. All intervals are half-open UTC by the current parser convention; source timestamps are naive and their real timezone is unconfirmed.
- Boundary job `50192.mgmt01` completed with exit 0; 20,364,525 rows across the seven November 3 source files, four selected columns, one pass, 78.196 s. Its JSON reports no timestamp parse failures, missing/nonfinite durations, or negative durations; maximum duration 119,997,515 µs.
- All five proposed gaps had zero rows whose duration interval spanned both edges under both timestamp interpretations. The 5-, 5-, 5-, 10-, and 5-minute gaps all exceed the maximum observed duration. This is not a statistical-independence guarantee.
- The downloaded audit says `boundary_evidence_only_not_split_approval` and `provisional_not_frozen`. Detailed output and limitations are in [`boundary_audit_interpretation.md`](boundary_audit_20261203T093921Z_50192.mgmt01/boundary_audit_interpretation.md).
- Operator-provided compatibility result: operator reports Python 3.11.11, pandas 1.5.3, NumPy 1.26.4, SQLite 3.45.3; all 29 synthetic preprocessing tests passed, and the compatibility checker explicitly reported success. This is recorded as operator-reported execution evidence; Codex did not independently rerun or inspect the original checker output. It did not read source data.
- Corrected boundary plots, numeric inputs, provenance, and index entries for `20261203_boundary_002` are present. They are reproducible from the downloaded audit JSON using `scripts/plot_boundary_audit.py` in the plotting environment with a new run ID; existing versioned output is not overwritten.

## Recommended exact candidate intervals and support

Rows/classes/raw labels below come from the existing aggregate candidate report, not a new source scan. `ATTACK` is the binary target; raw attack labels remain metadata and are listed to expose distribution shift.

| Fold / role | Fit interval (rows; BENIGN / ATTACK; raw labels) | Embargo | Validation interval (rows; BENIGN / ATTACK; raw labels) |
|---|---|---|---|
| F1 — low-data/unseen-attack stress; report separately | [09:15,09:55): 5,167; 3,867 / 1,300; BENIGN 3,867, Portmap 1,300 | [09:55,10:00), 5 min; 642 rows | [10:00,10:30): 5,764,656; 6,725 / 5,757,931; BENIGN 6,725, LDAP 1,914,812, NetBIOS 3,657,497, Portmap 185,622 |
| F2 — primary model selection, score independently | [09:15,10:35): 6,473,835; 12,053 / 6,461,782; BENIGN 12,053, LDAP 1,915,122, MSSQL 702,203, NetBIOS 3,657,497, Portmap 186,960 | [10:35,10:40), 5 min; 2,989,932 rows | [10:40,11:00): 5,092,330; 3,288 / 5,089,042; BENIGN 3,288, MSSQL 2,096,818, UDP 2,992,224 |
| F3 — primary model selection, score independently | [09:15,11:00): 14,556,097; 16,841 / 14,539,256; BENIGN 16,841, LDAP 1,915,122, MSSQL 5,787,453, NetBIOS 3,657,497, Portmap 186,960, UDP 2,992,224 | [11:00,11:05), 5 min; 875,240 rows | [11:05,11:40): 4,890,238; 5,008 / 4,885,230; BENIGN 5,008, Syn 4,882,806, UDP 551, UDPLag 1,873 |

All fold validations are chronologically ordered and non-overlapping. F1 fit is only 0.025% of the original 20,356,746-row November training partition, so its score is a deliberately low-data stress result, not a representative full-scale training estimate. Validation union: 15,747,224 unique rows (77.356% of the original November training partition), with all seven November attack labels represented.

### Attack-composition limitation

The model target is binary, but ATTACK is not a stable population across these temporal folds. F1 validation attacks are LDAP/NetBIOS/Portmap; F2 attacks are 41.2% MSSQL and 58.8% UDP; F3 attacks are approximately 99.95% Syn, with only 551 UDP and 1,873 UDPLag observations. F2 fit has no UDP; F3 fit has no Syn or UDPLag. Thus F2/F3 binary macro-F1 measures performance across two distinct temporal attack mixtures, not a pooled IID sample. The equal fold mean gives the two primary time blocks equal weight, but the ATTACK-class F1 within each fold still depends on that fold's attack mix. Report each fold separately, plus per-raw-label ATTACK recall/support as descriptive diagnostics where supported; do not interpret the mean as attack-type-balanced performance or fine-grained classification.

The existing outer November validation tail remains a separate SYN-focused diagnostic and must not be used for inner model selection, threshold tuning, calibration or fitting. The December test holdout stays locked.

## Boundary-local evidence and limitations

| UTC boundary | Candidate role | Rows in ±120 s neighborhood | Duration crosses instant: start / completion | Max crossing duration (µs) | Flow ID groups both sides | Groups with crossing row |
|---|---|---:|---:|---:|---:|---:|
| 09:55 | F1 fit end | 591 | 23 / 29 | 119,657,359 | 29 | 26 |
| 10:00 | F1 validation start | 275,588 | 18 / 1 | 118,796,704 | 16 | 16 |
| 10:30 | F1 validation end | 451,059 | 9 / 54 | 118,926,815 | 83 | 42 |
| 10:35 | F2 fit end | 2,188,520 | 25 / 89 | 12,373,347 | 9,741 | 42 |
| 10:40 | F2 validation start | 2,166,434 | 69 / 30 | 68,706,757 | 64,908 | 21 |
| 11:00 | F2 validation end / F3 fit end | 1,835,310 | 633 / 674 | 114,137,566 | 264 | 16 |
| 11:05 | F3 validation start | 2,127 | 16 / 35 | 119,932,246 | 18 | 16 |
| 11:40 | F3 validation end | 1,140 | 58 / 30 | 119,513,004 | 13 | 13 |

Local boundary crossings are not complete-gap crossings. Flow ID values were hashed for bounded screening; recurrence peaks at 64,908 groups on both sides around 10:40 and 9,741 around 10:35. These are not proof of duplicate events, same-flow identity, complete ID overlap, or leakage. The timestamps' source timezone, and whether Timestamp describes flow start or completion, remain unresolved. The audit cannot establish independence.

## Metric and threshold proposal — not yet approved

- **Primary:** binary validation macro-F1 for each fold (unweighted average of BENIGN F1 and ATTACK F1 within that fold).
- **Aggregate:** unweighted arithmetic mean of Fold 2 and Fold 3 macro-F1. Publish both fold scores. Report Fold 1 separately; exclude it from the primary aggregate.
- **Diagnostics:** ATTACK recall, BENIGN false-positive rate, balanced accuracy, fixed-order `[BENIGN, ATTACK]` confusion matrix, per-class precision/recall/F1/support, specificity and MCC. ROC-AUC/PR-AUC only where valid continuous score outputs are available. Also report raw attack-label support and per-raw-label ATTACK recall descriptively; these do not turn the binary task into multiclass classification.
- **Initial decision rule:** fixed 0.5 threshold on the ATTACK score for estimators with usable probability-like outputs. Probability outputs are not necessarily calibrated: logistic probabilities, tree vote/frequency estimates, boosted-model scores and neural sigmoid/softmax outputs must not automatically be described as calibrated probabilities.
- **If calibration or a different threshold is justified:** produce temporally ordered, grouped out-of-fold predictions wholly inside each fold's fit interval, with embargoes between internal blocks. Fit a calibrator (for example, sigmoid/Platt calibration) and select any alternate threshold using only those training-fit OOF predictions. Lock these before scoring the fold's validation labels. Never tune and report on the same validation labels. For a model without usable probability scores, use a prespecified native decision-score rule (e.g. zero for a signed margin), or calibrate training-only OOF scores; do not invent a probability threshold for hard labels. No threshold tuning or training is authorized now.

## Proposed manifest and implementation fit

[`protocol_a_inner_coverage_priority_3fold_v1.proposed.json`](../../../configs/splits/protocol_a_inner_coverage_priority_3fold_v1.proposed.json) is a reviewable collection with exact candidate intervals, role/support summaries, 5-minute fit-to-validation embargoes, boundary-audit reference, per-fold artifact isolation, metric/threshold proposal, sequence safeguards, outer/December restrictions, and owner gates. Its collection and each fold status remain `proposed_unfrozen`; every approval check is false.

The current `PartitionPlan`/CLI does **not** accept this collection object directly: `fit` accepts one fold manifest and `PartitionPlan.from_dict` deliberately rejects any status other than `approved_frozen` and requires all owner/review flags. Each fold includes a `partition_plan_proposal` shaped for the existing per-fold API. After explicit approval, create three standalone per-fold manifest files from those objects, set the required reviewed flags only when actually satisfied, and submit them to the existing fold-collection validator. No core preprocessing code change is currently needed; do not bypass the status/check gate or add collection activation code now. Each fold must receive its own artifact ID and independently fitted imputer/scaler.

The outer November diagnostic and December holdout are kept outside inner fit/validation. The proposed window safeguards prohibit cross-partition windows, require chronological order and no overlapping windows across a boundary, and require review of whether flow-completion-derived features are available at inference time. Sequence construction is not implemented or approved for activation.

## Outstanding uncertainty and owner decisions

1. Approve or revise the exact three fold intervals and the low-data F1 interpretation.
2. Review the 10:35–10:40 boundary recurrence, while recognizing that it does not prove leakage; decide whether current screening evidence is adequate or whether a narrowly bounded follow-up is required.
3. Confirm timestamp timezone/semantics if provenance can establish it; otherwise explicitly accept that limitation.
4. Approve macro-F1, the equal Fold 2/Fold 3 mean, diagnostics, fixed 0.5 initial threshold, and the training-only OOF calibration/alternate-threshold policy.
5. Review sequence causality/window boundaries and freeze the per-fold artifact/scaler policy.
6. Explicitly approve the proposed manifest and the next smoke-test gate. Until then, keep it unfrozen and do not fit preprocessing.

## Next bounded November-only preprocessing smoke-test plan (future gate)

After owner approval and frozen standalone fold manifests: run no-GPU, one-CPU PBS on a compute node using the verified environment, 20,000-row chunks, and project-owned output outside the dataset. Start with Fold 2 as the representative smoke run. The current `fit` command streams the entire Fold 2 fit interval to calculate training-only medians/scaler statistics (without writing cleaned rows); then `transform-preview` is limited to at most 5,000 rows from an allowed November CSV and writes a small feature/metadata preview outside the dataset. Record manifest/config hashes, independent artifact ID, input row/class/raw-label counts, quality counts, environment, PBS job/log, runtime and output bytes. Review artifact/schema/invariants and source immutability before requesting further fold runs. This plan is not authorization to run it now; no source-data fit, preview, full transform or model training has occurred.
