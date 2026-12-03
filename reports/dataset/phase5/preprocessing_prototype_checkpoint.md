# Protocol A preprocessing prototype checkpoint

Date: 2026-12-02  
Status: prototype implemented and 29 synthetic tests pass; preferred three-fold design is provisional pending boundary audit; no source-data fit/transform run.

## What is implemented

- Standard-library, chunked CSV reading with whitespace-only header normalization and strict 88-column schema validation. Duplicate normalized headers, missing/extra columns and malformed row widths fail closed.
- Configuration contract fixes Protocol A to the November group, lists the 66 ordered candidates and 16 exclusions, preserves raw labels, rejects unknown labels, constructs BENIGN=0/ATTACK=1 from the label column, and keeps metadata separate.
- Cleaning converts nonnumeric/nonfinite numeric values to missing with counts, maps undefined rate values to missing when duration is zero/missing, preserves zero-duration rows and initial-window -1, and masks negative Bwd Header Length. It does not clip outliers or drop rows.
- Partition assignment supports frozen chronological or grouped time-interval manifests, explicit fit and validation intervals, exact half-open interval semantics and explicit embargo intervals. Fit is blocked unless a manifest says `approved_frozen`, matches Protocol A's existing 15:55 outer cutoff, has a manifest ID, and records review of binary coverage, raw attack coverage, boundary Flow ID audit, causal-sequence safety and owner approval.
- Median fitting is inner-fit-only. A per-feature exact sorted-value median is used when there are at most 25,000 valid fit values. Above that, a deterministic uniform row reservoir estimates each median; the artifact records whether each statistic is exact, sample count and seed. No median-of-chunk-medians approximation is used.
- Standard scaling uses an incremental float64 Welford calculation over the cleaned, median-imputed inner-fit representation. Robust scaling uses deterministic reservoir estimates of Q25/median/Q75 over that same representation. Zero variance/IQR uses scale 1.0. `none`, `standard` and `robust` are configurable; Protocol A model profiles are in config, and verification defaults to none.
- Versioned immutable JSON artifacts store the full config and split definition, run/protocol/config IDs, feature order, cleaning policy, imputation/scaler parameters, fit counts, raw-label/target counts, schema/config/state fingerprints, software versions, seeds and quality checks. Existing artifact paths cannot be overwritten. Transform-preview loads but never refits an artifact.
- CLI commands: `plan-inner-split`, `fit`, `transform-preview` (hard limit 5,000 rows and November-only), and `verify`. No full transformed-dataset writer is exposed.
- Protocol B is an inactive template and is rejected by the config loader.

## Internal split evidence and status

The split planner used only the existing `temporal_label_blocks.csv`; it did not open any source CSV. Report: `internal_split_candidate_20261202.json`.

- Target fit fraction: 85% by row count.
- Closest boundary on a 5-minute block edge: **2018-11-03 11:35** (parser-convention UTC).
- Fit: **18,602,481 rows (91.38%)**; raw labels BENIGN 21,747; LDAP 1,915,122; MSSQL 5,787,453; NetBIOS 3,657,497; Portmap 186,960; Syn 3,164,674; UDP 3,867,155; UDPLag 1,873.
- Inner validation: **1,754,265 rows (8.62%)**; BENIGN 28,611 and Syn 1,725,654 only. LDAP, MSSQL, NetBIOS, Portmap, UDP and UDPLag are absent from validation.
- Therefore the single chronological cut is **not frozen** and no dataset preprocessing artifact was fitted. The candidate is not suitable as an all-attack-type model-selection split.
- Flow ID overlap around this candidate boundary was not audited because the candidate is not being frozen. No raw-data read was needed to reach the rejection.

### Grouped temporal-block alternative proposed for review

Use rolling-origin validation over contiguous groups of existing 5-minute blocks, with an embargo of at least one 5-minute block at each fit/validation boundary. Each fold fits on earlier eligible blocks and validates on a later block group; advance the origin so the union of validation folds covers multiple raw attack types. Keep complete blocks together; do not randomly split rows or divide an attack block merely to meet 85/15. Report row/class/raw-label support per fold and in the union. For raw labels represented by only one temporally contiguous event, it may be impossible to have that label in both fit and validation without splitting the event; report that limitation rather than manufacturing coverage. This is binary validation, so BENIGN and ATTACK support is required in each fold; raw-label coverage guides breadth diagnostics but does not change the binary target.

Before freezing any grouped manifest, perform a bounded November-only Flow ID overlap audit around each selected boundary and confirm class/label counts and causal-window/embargo rules. Preserve the original outer November validation tail as a separate Syn-focused diagnostic. December remains locked.

## Synthetic verification

Run locally with Python 3.14.6 and only the standard library:

```powershell
python scripts/prepare_dataset.py verify
```

Result: **29 tests passed**. Coverage includes normalized and invalid schemas, unknown labels, exact temporal edges/embargoes, grouped intervals, disjoint rolling-fold validation manifests, per-fold artifact IDs and cross-fold reuse rejection, guarded full-November final-refit role, zero-duration rates, ±infinity, missing/nonnumeric values, negative backward headers, -1 preservation, config exclusions, row retention, fit-only imputation, validation/test parameter invariance, all scaling modes, zero-variance handling, artifact round-trip/no-overwrite, and chunk-size independence on synthetic CSVs. `py_compile` passed.

Not executed: a source-CSV smoke sample, dataset-level `fit`, artifact generation from real rows, transform-preview on source data, HPC job, Protocol B processing, and all model training. Three-fold coverage-priority and larger-fit alternatives are derived in `rolling_origin_candidates_20261202/fold_candidates.json` using the existing aggregate block report only. Preferred candidate covers all seven labels, but Fold 1 fits on 5,167 rows; boundary/flow-duration/ID review is needed before freezing. Historical as of 2026-12-02, the one-pass boundary audit and PBS wrapper were prepared but not submitted; the audit subsequently completed as job 50192.mgmt01. Operator-reported HPC compatibility verification was subsequently completed on Python 3.11.11, pandas 1.5.3, NumPy 1.26.4 and SQLite 3.45.3; 29 synthetic tests and the checker passed. Codex did not independently rerun it. See `hpc_compatibility_20261203_operator_verified.md`. Begin the approved-in-principle November-only PBS smoke run only after split and audit review.

## Permanent figures and result logging

The user has adopted `VISUALIZATION_PLAN.md` as a permanent requirement; `AGENTS.md` carries the workflow guardrails. `scripts/generate_research_figures.py --data-only --run-id 20261202_001` exported 13 reusable numerical CSVs plus provenance from existing aggregate reports, without reading source CSVs. The local Python environment has no Matplotlib or Seaborn, so no PNG/PDF/SVG plots were generated. The plotting script is ready to render them later with Matplotlib Agg and preserve all numeric outputs if that dependency is missing. December report aggregates appear only in descriptive retrospective data; they were not used for Protocol A fold planning.

## Provisional rolling-origin candidates

Preferred coverage-priority candidate (all intervals half-open, parser-convention UTC):

| Fold | Fit | Embargo | Validation | Fit rows (BENIGN / ATTACK) | Embargo rows | Validation rows (BENIGN / ATTACK) | Validation-only attack types |
|---|---|---|---|---:|---:|---:|---|
| 1 | 09:15–09:55 | 09:55–10:00 | 10:00–10:30 | 5,167 (3,867 / 1,300) | 642 | 5,764,656 (6,725 / 5,757,931) | LDAP, NetBIOS |
| 2 | 09:15–10:35 | 10:35–10:40 | 10:40–11:00 | 6,473,835 (12,053 / 6,461,782) | 2,989,932 | 5,092,330 (3,288 / 5,089,042) | UDP |
| 3 | 09:15–11:00 | 11:00–11:05 | 11:05–11:40 | 14,556,097 (16,841 / 14,539,256) | 875,240 | 4,890,238 (5,008 / 4,885,230) | Syn, UDPLag |

Union validation covers 15,747,224 unique rows (77.356% of the 20,356,746-row original November training partition) and all seven raw attack labels. The larger-fit alternative starts at 1,734,559 fit rows but its validation union omits Portmap and contains only 96 NetBIOS rows. Three folds meet the user's initial fold-count target; four do not improve union coverage. The preferred candidate is a recommendation for audit, not a frozen manifest. Full per-fold raw-label counts, absent-label lists and percentages are in the JSON/CSV report.

Embargo intervals contain up to 2,989,932 rows, showing that a five-minute gap can exclude substantial capture volume; the embargo is not evidence of event independence. The prepared audit reads only Timestamp, Flow Duration, Flow ID and Label, in one pass over the seven November sources; uses a 120-second window from the Phase 3 max duration; tests both possible timestamp conventions; stores hashed ID recurrence only as a screening signal. It must be reviewed before any manifest freeze or source fit.

## Example commands

Candidate planning from the existing aggregate report (already run):

```powershell
python scripts/prepare_dataset.py plan-inner-split `
  --temporal-report reports/dataset/phase1/temporal_labels_nov03_20261128_001/temporal_label_blocks.csv `
  --fit-fraction 0.85 `
  --output reports/dataset/phase5/internal_split_candidate_20261202.json
```

Fitting requires an approved frozen manifest and was intentionally not run:

```powershell
python scripts/prepare_dataset.py fit `
  --config configs/data/protocol_a_binary.json `
  --split-manifest <approved_frozen_manifest.json> `
  --dataset-root <November-only-dataset-root> `
  --artifact-dir artifacts/preprocessing/protocol_a/1.0.0/<unique-run-id> `
  --chunk-size 20000 --scaler none
```

Do not run fit or preview against December. The current CLI source allowlist and dataset path guard restrict the prototype to the November group.

## Remaining decisions

1. Approve or revise rolling-origin grouped temporal folds, embargo width, number/size of folds and raw-label coverage criteria.
2. After those criteria are settled, freeze exact block intervals and audit Flow ID overlap near each boundary using November-only data.
3. Decide whether to run a small PBS smoke fit after the manifest is frozen. It is not authorized by the present no-job instruction unless separately approved.
4. Select model-specific scaler profiles before model training; the proposed profiles are defaults, not additional experiments.
5. Confirm the future project-owned full-transform output location before any large output is written.
## Fold roles and scoring gate (approved direction; exact score pending)

The owner approved `coverage_priority_3fold` for continued boundary review, with Fold 1 treated as a deliberately low-data/unseen-attack stress fold and Folds 2–3 used for primary model selection. Report every fold’s metrics individually. Fold 1 must not be given equal weight in the primary model-selection score. No fourth fold is planned because the three-fold candidate already covers all seven raw attack labels in its validation union. The exact boundaries remain provisional until the one-pass audit is reviewed and the fold manifest is approved.

Before any training, freeze the primary metric, prediction threshold/decision rule, and aggregation rule. Proposed aggregation is the arithmetic mean of the same preselected primary metric calculated separately on Fold 2 and Fold 3, with the two fold scores reported alongside it. Fold 1 is reported separately as a stress result; it is excluded from this primary aggregate. Metric choice and threshold policy remain open; no score has been computed.

## Bounded deterministic training sample proposal (not executed)

For a first model pilot after split approval, fit imputation/scaling artifacts from the full inner-fit partition only. Select model-fit rows afterward using a reproducible cap of at most 50,000 rows per fold; Fold 1 uses all 5,167 rows. The proposal reserves up to 10,000 BENIGN rows and at least 500 rows from each present raw ATTACK label when available, then allocates remaining capacity by a pre-registered rule across the BENIGN and raw-label strata. Store seed, source row keys, per-stratum selected/available counts, and resulting binary/raw-label ratios. This gives benign support and preserves attack diversity rather than sampling blindly from the naturally imbalanced stream. The exact quotas and allocation rule must be frozen before the pilot; none has been sampled yet.

Use the full, naturally distributed Fold 2 and Fold 3 validation intervals for the primary metric, scoring in chunks to control memory. A smaller deterministic validation subset may be used only for runtime smoke checks, clearly labeled as pilot-only and never for primary model selection. Report class and raw-label counts and ratios for every sampled training set and any diagnostic subset. Do not resample or rebalance validation.

## Boundary audit and HPC gate

The boundary audit was strengthened after synthetic checks found that (1) complete-gap crossings were incremented once per boundary per chunk, and (2) Pandas 3 may represent parsed datetimes in microseconds rather than nanoseconds. Gap checks now run once per source chunk, time arrays are normalized explicitly to nanoseconds, UTC cutoff conversion avoids float epoch rounding, and ID-membership flags use constant-time sets. The PBS wrapper now passes the supported `--id-neighborhood-us` option and records its exit code. A synthetic seven-file fixture with 4 rows confirmed one start-time and one completion-time long event crossing the Fold 1 gap, one repeated Flow ID across the 09:55 boundary, and a maximum duration of 720,000,000 microseconds. No actual dataset was read by this check.

See `PHASE5_HPC_RUNBOOK.md` for exact Windows PowerShell upload/download commands and HPC verification/submit/monitor commands. The operator must run compatibility verification before submitting. The PBS job has not been submitted; no actual boundary results exist.

## Local report-derived figures

`reports/figures/phase*/20261202_005/` contains 15 report-derived figures, each PNG (300 DPI), PDF and SVG, plus a versioned numerical-data bundle and provenance. Figure inputs came from existing reports only; no source CSVs were opened. Rendering used isolated `.venv-plot` (Python 3.14.6, Matplotlib 3.11.2, Seaborn 0.13.2). `requirements-plotting.txt` pins the desktop plotting environment; do not install these pins into the HPC pandas 1.5.3 environment. Fold-role labels appear in the timeline and class-support figures. The plots are exploratory/candidate evidence, not final research results. Earlier rendered bundles (`20261202_002`, `20261202_003`, and `20261202_004`) are marked superseded in the figure index after role-label and layout refinements.

## Newest checkpoint — 2026-12-03 boundary evidence

The actual HPC boundary audit was downloaded and reviewed. PBS job `50192.mgmt01` succeeded with exit status 0 and scanned 20,364,525 rows from seven November files in one pass. It reported zero complete-gap duration crossings under both timestamp conventions for all five candidate gaps and a maximum observed duration of 119,997,515 µs. It also found boundary-local duration crossings and bounded Flow ID recurrence, which are not proof of leakage or same-event identity. The source timezone and timestamp semantics remain unconfirmed. `coverage_priority_3fold` is still provisional; exact intervals are not frozen. See `boundary_audit_interpretation.md` in the downloaded output directory for full counts and limitations. No source-data fit/transform or training occurred. The successful real-data audit is not the separate synthetic compatibility probe.

## HPC compatibility and freeze-readiness addendum — 2026-12-03

The operator reports successful synthetic compatibility verification on HPC: Python 3.11.11, pandas 1.5.3, NumPy 1.26.4 and SQLite 3.45.3; all 29 synthetic preprocessing tests passed and the checker explicitly reported success. Codex did not rerun the tests/checker. This verifies the synthetic path only. The owner has approved the exact Protocol A binary fold intervals and metric/threshold policy. The standalone manifests remain non-frozen because prediction-time causality and sequence/window routing have not been implemented or reviewed; no source-data fit is permitted by the current `PartitionPlan` gate. See `split_freeze_gate_report_20261203.md`.

## Owner decision and freeze gate — 2026-12-03

Protocol A binary fold intervals and evaluation rules have been accepted by the owner. Standalone candidates are under `configs/splits/approved_candidates/`; they are not frozen. Causal sequence/prediction-time review is blocked because no sequence implementation or prediction-time policy exists. Keep `causal_sequence_boundary_reviewed=false` and do not fit preprocessing until resolved. See `split_freeze_gate_report_20261203.md`.

## Completed-flow causal contract — 2026-12-03

The user adopted completed-flow detection as the planning scope. `CAUSAL_PREDICTION_CONTRACT.md` separates start, completion, feature export availability and inference time. Current public CICFlowMeter source writes a start-time field, but historical extractor semantics for this dataset are not established; both timestamp interpretations remain documented. Existing aggregates show nonzero individual-boundary crossings in both scenarios. Conservative containment changes effective support, and the exact retained support is unknown without a separately authorized source audit.

The small `src/ddos_detection_v2/data/causality.py` validator passed 12 synthetic-only tests. It is not the production sequence builder. Inventory for the unchanged 66-feature allowlist is in `causal_review_20261203/feature_availability_inventory.csv` and `.json`. The current fit gate remains closed. The proposed separate Phase 5 row-boundary, Phase 9 sequence, and deployment availability gates await owner review; no source-data fit, transform, feature selection, model training or HPC job occurred. See `causal_review_20261203/causal_gate_review.md`.
