# Phase 5 freeze gate report — 2026-12-03

## Gate result

The owner-approved Protocol A binary split and scoring decisions are recorded. **The fold intervals are not yet `approved_frozen` for preprocessing.** One current required check remains genuinely blocked: `causal_sequence_boundary_reviewed`. All three standalone manifests record that check as `false`; each status is `owner_approved_pending_causal_sequence_review`. The current `PartitionPlan` fit gate therefore remains closed.

No real-data fit, transform, feature selection, model training, or HPC job was run for this review. No source CSV or December file was accessed.

## Review of `PartitionPlan` compatibility

The three standalone candidates use the exact one-fold fields consumed by `PartitionPlan.from_dict`: `protocol_id`, `manifest_id`, `fold_id`, `status`, `role`, `outer_cutoff_utc`, `minimum_embargo_minutes`, `inner_fit_intervals`, `inner_validation_intervals`, `embargo_intervals`, and `approval_checks`.

Static interval validation against the current `PartitionPlan` rules confirms each fold has ordered, non-overlapping half-open fit/embargo/validation ranges; each fit ends before validation begins; each explicit 5-minute embargo covers the entire fit-to-validation gap; and all intervals end before the unchanged outer cutoff `2018-11-03T15:55:00+00:00`. The three validation ranges are disjoint and fold IDs/manifest IDs are unique. The outer-tail routing and per-fold artifact IDs align with the current APIs.

They are intentionally **not accepted for fitting** as currently written. `PartitionPlan.from_dict` rejects any status other than `approved_frozen`, and separately requires `causal_sequence_boundary_reviewed=True`. I did not set either status or flag to bypass that guard. After the causal review is completed, the existing per-fold objects can be promoted by the owner-approved workflow without changing `PartitionPlan`; no schema/code change is currently indicated.

## Preprocessing and sequence-causality review

The existing row pipeline parses the configured timestamp, checks the November source date, assigns each row to `inner_fit`, `inner_validation`, `embargo`, `outer_validation`, or `excluded` according to the manifest, and preserves the raw label in metadata. `fit_preprocessor` only accumulates statistics for rows assigned `inner_fit`. The artifact writer checks the manifest ID and persists a separate immutable artifact definition; fold IDs and manifest IDs are distinct. This respects the proposed row partition boundaries under the existing parser convention and fit-only requirement.

There is no sequence/window builder or sequence router in `src/` to inspect. The project has not specified whether a real-time binary prediction occurs at flow completion or before flow completion. Features such as `Flow Duration`, flow rates, packet totals and IAT aggregates may depend on the full flow; they can be causal for a decision made after that flow is complete, but could expose future observations for an earlier decision. The naive source timestamp's timezone and whether it denotes flow start or completion are also unverified. Therefore the system cannot yet demonstrate prediction-time causality or verify that future windows will be partition-local. This is the blocker; do not set `causal_sequence_boundary_reviewed` true.

Required resolution before fit: define the prediction event/time and which feature values are available then; document whether completed-flow rows are the prediction unit; specify chronological sequence construction with windows wholly contained in one fold and one partition, no future-derived input, and no overlapping window crossing a partition boundary; then review that implementation and evidence. If the study remains flow-level and predicts only after flow completion, document that latency/decision point explicitly.

## Decisions adopted for Protocol A binary only

- Exact `coverage_priority_3fold` intervals accepted as listed below; all intervals are half-open and use the current UTC parser convention.
- Fold 1 is a separate low-data/unseen-attack stress result. Folds 2 and 3 are independently scored primary model-selection folds. Fold 1 is excluded from the primary aggregate.
- Primary score: binary validation macro-F1 per fold; primary aggregate: unweighted arithmetic mean of Fold 2 and Fold 3 macro-F1. Report both values and each fold individually.
- Also report ATTACK recall, BENIGN FPR, balanced accuracy, confusion matrices, and raw attack-label recall/support diagnostics.
- Use a fixed 0.5 ATTACK probability-like score threshold where applicable. Any calibration or alternate threshold must use fit-only temporally/grouped out-of-fold data, not the held-out fold validation labels.
- Accept the 5-minute fit-to-validation embargoes as supported by the observed maximum duration and zero complete-gap crossings under both timestamp conventions. This is not a statistical-independence or Flow ID-disjointness claim.
- Record source timestamp timezone/semantics and recurring Flow IDs as limitations.
- Preserve separate fold preprocessing artifacts, inner-fit-only imputation/scaling, the existing November outer SYN-focused diagnostic, and the locked December test group.
- These approvals do not apply to hierarchical/multiclass tasks or Protocol B.

## Accepted exact intervals

| Fold / role | Fit | Embargo | Validation |
|---|---|---|---|
| Fold 1 — low-data/unseen-attack stress | `[2018-11-03 09:15, 09:55)` | `[09:55, 10:00)` | `[10:00, 10:30)` |
| Fold 2 — primary | `[2018-11-03 09:15, 10:35)` | `[10:35, 10:40)` | `[10:40, 11:00)` |
| Fold 3 — primary | `[2018-11-03 09:15, 11:00)` | `[11:00, 11:05)` | `[11:05, 11:40)` |

The boundary audit completed as PBS job `50192.mgmt01`: all five proposed gaps had zero complete-duration crossings under both Timestamp interpretations, with observed maximum duration 119,997,515 µs. Local boundary crossings remain present and were reviewed; bounded Flow ID recurrence peaks around 10:35–10:40. Neither establishes duplicate-event leakage or disjoint IDs. Timestamp timezone and event semantics remain unknown.

## Check-by-check status

| Freeze check | Status | Evidence / reason |
|---|---|---|
| Exact interval values and `PartitionPlan` interval shape | **Satisfied structurally** | Per-fold keys and temporal/embargo constraints reviewed against current parser rules. |
| Binary support and raw-label support review | **Satisfied** | Candidate aggregate report has BENIGN and ATTACK support in every fit/validation interval; distributions reviewed. |
| Boundary audit and accepted gap decision | **Satisfied** | Audit outputs reviewed; owner explicitly accepts gap evidence with stated limitations. |
| Owner approval of binary intervals, roles and score policy | **Satisfied** | This user instruction explicitly adopts them for Protocol A binary only. |
| Outer November diagnostic and December lock | **Satisfied** | Existing outer cutoff preserved; November outer tail remains SYN-focused diagnostic; December source remains prohibited. |
| Per-fold artifact and fit-only preprocessing rules | **Satisfied by implementation review** | Current fit filters to `inner_fit`; artifact persistence binds a unique manifest ID and prevents overwrite/cross-fold reuse. |
| Causal sequence boundary / prediction-time review | **BLOCKED** | No sequence implementation, prediction-time policy, or confirmed flow timestamp meaning exists to inspect. Flag remains `false`. |
| `PartitionPlan` activation / preprocessing fit | **BLOCKED** | The current gate requires `status=approved_frozen` and all approval checks true; the unresolved causal check prevents that transition. |

## Manifest files

- Parent record: `configs/splits/protocol_a_inner_coverage_priority_3fold_v2.owner-approved-pending-causal-review.json`
- Fold 1: `configs/splits/approved_candidates/coverage_priority_3fold-fold-1.json`
- Fold 2: `configs/splits/approved_candidates/coverage_priority_3fold-fold-2.json`
- Fold 3: `configs/splits/approved_candidates/coverage_priority_3fold-fold-3.json`

Each standalone candidate records `owner_approved=true` and the evidence review flags as satisfied, while `causal_sequence_boundary_reviewed=false` and status remains non-frozen. They are not currently consumable for fit. Do not manually change the status or causal flag; update after the causal policy and implementation have been reviewed.
