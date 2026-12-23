# Phase 6.6 operational freeze and per-fold run review

**Decision pending.** Target synthetic verification supports acceptance of `phase66_b_production_activation_v1` for its generated-only scope. The operational freeze and three real acquisitions still require explicit owner review. This checkpoint issues public review proposals and creates no private grant.

## Independent evidence and limits

The supplied archive matches its SHA256 sidecar and all nine files match the verified extraction byte for byte. The reviewed local activation ZIP, manifest and file index match the previous release receipt. The exact ZIP passed strict extraction and import-origin checks before and after independent local tests. Both target logs contain the release verification pass marker. The target archive contains markers and test/scheduler snapshots. It does not contain a second copy of the target ZIP or signed target hashes.

| Check | Verified evidence |
| --- | --- |
| Download SHA256 | `ff0df91b0444d4ddb1c5dd8fef9c3ee1c8372097d8d7d2a639d43b643238ccdf` |
| Activation ZIP SHA256 | `9c21f38e3a937d763a073fc4e355e187a471d52f5f87da1c144efd12f1278b85` |
| Tests | Target 22 + 6 + 5, no failures or skips. The same 33 tests passed independently from a fresh extraction. |
| Shared-pass parity | The target activation test passed its three-fold loop, asserting canonical artifact equality against independent fits for ML1–ML3 in each fold. The candidate test separately exercises the reservoir branch with lower generated-only capacities. Local rerun reproduced all nine comparisons. The target archive has test logs, with no per-case artifact checksums for this activation test. |
| No-approval refusal | The target CLI reported that explicit operational freeze and exact run authorization were required. The exact local ZIP reproduced exit code 2. |
| PBS snapshot | `workq`, one CPU, one 8 GiB allocation, no GPU requested and a 30-minute synthetic walltime. The snapshot is from the running state. It supplies no final PBS exit status or stageout result. |
| Storage snapshot | Filesystem display showed `110T` available. Lustre displayed `76.55G` used, `100G` soft quota and `200G` hard limit, with no grace active. Approximate effective per-user headroom was `23.45G` under the soft limit. The human-readable logs cannot substitute for live numeric KiB checks. |

The real acquisition PBS walltime is eight hours. The downloaded 30-minute request is synthetic evidence and would not satisfy the production resource check. A real request must pass the exact allocation, thread, memory and numeric quota guards before any source header is opened. The infrastructure scheduler/compute timestamp discrepancy remains unresolved. Prior comparisons showed offsets of roughly 11–12 minutes under the stated timezone assumption. This archive supplies no matching application start/end timestamps to remeasure it. Use monotonic application durations and scheduler elapsed values independently. No clock-dependent approval expiry is inferred. [Historical timing record](PHASE6_4_AUTHORIZATION_V2_CHECKPOINT.md) · [Sanitized verification receipt](phase66_b_operational_freeze_review_v1/target_acceptance.json)

The underlying production-style parity tests use generated rows and in-memory approval stubs. PBS and quota failure paths were exercised with fixtures. Neither the target result nor the local rerun measured real fitter runtime, real future quota headroom, three-job scheduler admission, or statistical model performance.

## Immutable specification and owner checklist

The public [freeze specification](phase66_b_operational_freeze_review_v1/operational_freeze_spec_v1.json) contains both ordered representations, all 16 exclusions, D068 and the baseline config and cleaning hashes, the exact activation ZIP/manifest/index identities, all three frozen split/support bindings and the containment digest. It records `log1p(x/s)`, the fit-only positive Type-7 median scale under seed 20261205, diagnostic seed 20261206, fit-only median imputation and ML1 population standardization versus ML2/ML3 identity scaling. D040 remains fixed at 0.5 with separate Fold 1 stress reporting and the unweighted Fold 2/Fold 3 macro-F1 mean. The 14 core plus two optional budget, December lock, CPU/GPU separation, and Phase 9, Protocol B and deployment gates remain in force.

1. Verify the public SHA256 sidecar and accept the exact specification, activation release and target evidence. The public spec uses a review-only schema and cannot serve as an approval record.
2. Review the three separate run proposals and confirm the unchanged November filenames, approved stat inventory, canonical path identities, partition/support expectations and per-run resource request. The source adapter opens no source header before verifying authority, allocation and quota.
3. Confirm logs can capture the exact eight-hour request, final PBS and application exits, and Lustre numeric KiB format. Keep credentials, raw scheduler logs and private record paths outside Git. Capture approval and run elapsed time without relying on cross-node wall-clock subtraction.
4. If approved later, record the operational freeze in a separate owner-only record for these exact activation bytes. Include the public spec SHA256 in its reviewed decision reference. The existing release validates `decision_reference` as a nonempty review field and verifies both complete record hashes through the context. The operator must explicitly check that the decision reference cites this public spec.
5. Decide each run separately and provide its exact owner-only run record. Confirm the output leaf is unused and the observable stat inventory matches the approved digest. Keep the one-fit authorization separate from the CPU ML pilot decision. Any shared-pass parity or support discrepancy goes back to owner review.

[Freeze specification SHA256 sidecar](phase66_b_operational_freeze_review_v1/operational_freeze_spec_v1.json.sha256)

Review identity for the exact specification bytes is SHA256 `519e783cf2bf1fcad756d6546f20867aef80104f9dabe7f4b72cd2419d5377ce`.

## Real acquisition proposals

Each proposal binds one named fold run to the same reviewed producer release and two full, stable November passes. Pass 1 estimates both fit-only log-scale samples. Pass 2 fits eligible inner-fit medians and ML1 scale parameters. ML2 and ML3 use shared fold-specific imputation and log scale, with independently model-bound identity-scaled artifacts. Each run checks exact support in both passes and claims a fresh directory before any source headers are opened. Publish only the complete atomic bundle, three JSON states with sidecars, and provenance. Validation rows are routed for support counts during acquisition.

| Fold | Run proposal | Fit eligible | Validation eligible | Planning duration, excluding queue |
| --- | --- | ---: | ---: | ---: |
| 1 | [phase66_b_fold1_acquisition_001](phase66_b_operational_freeze_review_v1/fold_1_run_proposal_v1.json) | 5,144 | 5,764,646 | 20–45 min |
| 2 | [phase66_b_fold2_acquisition_001](phase66_b_operational_freeze_review_v1/fold_2_run_proposal_v1.json) | 6,473,810 | 5,091,667 | 30–75 min |
| 3 | [phase66_b_fold3_acquisition_001](phase66_b_operational_freeze_review_v1/fold_3_run_proposal_v1.json) | 14,555,464 | 4,890,145 | 45–120 min |

These are conservative planning ranges for an initial uncontended run. Historical single-fit applications took about 7.5, 13.3 and 20.1 minutes respectively, and the separate one-pass Fold 3 descriptive collector took 21.26 minutes. The new path opens two full traversals and has different sampling and fitting work. Measure per-pass elapsed time and peak RSS on authorized jobs before relying on these estimates. [Fold 1 prior fit](../phase5/FOLD1_PREPROCESSING_RESULTS_20261205.md) · [Fold 2 prior fit](../phase5/FOLD2_PREPROCESSING_RESULTS_20261205.md) · [Fold 3 prior fit](../phase5/FOLD3_PREPROCESSING_RESULTS_20261205.md)

Request **one CPU, 8 GiB, zero GPU, `workq`, `08:00:00` and 20,000 rows per chunk** for each fold. Three concurrent jobs would request 3 CPUs and 24 GiB total and independently read the same files, around 52.5 GB of logical input over six passes based on the prior file-size report. They have disjoint output and no fitted-state dependency. The quota snapshot suggests storage can accommodate all three, with a planning reserve of **50 MiB per fold** for compact JSON, hashes and logs, no durable row cache, and the required 1 GiB of effective user and filesystem headroom kept available. The reserve is an estimate. Local generated bundle members total about 0.35 MiB across the three folds.

**Use Fold 1 alone first.** Its completed provenance and live numeric quota will support revisiting concurrency. The downloaded single-job snapshot cannot establish three-job dispatch, current queue limits or shared Lustre bandwidth. After the first authorized run, consider two overlapping folds only with current queue and user limits, resource availability, adequate combined quota buffer and no sign of I/O contention. The proposals do not assume concurrent starts or submit any jobs.

### Operator checks and commands for later review

From the directory that holds the downloaded review JSONs and sidecars on Linux, run these file-only checks. The PowerShell alternative is `Get-FileHash -Algorithm SHA256 -LiteralPath operational_freeze_spec_v1.json` and compare with its sidecar. Use the [activation runbook](PHASE6_6_B_PRODUCTION_ACTIVATION_RUNBOOK.md) to verify the ZIP, establish exact release shell variables and prepare approved operator commands. Follow its per-fold environment input and leave the submission line commented until the exact fold has its own approval.

```bash
sha256sum -c operational_freeze_spec_v1.json.sha256
for fold in 1 2 3; do sha256sum -c "fold_${fold}_run_proposal_v1.json.sha256"; done
```

Later, with the operator variables from the activation runbook supplied, use the read-only probes below before the owner confirms a run. Run the supported `qsub` line from the verified activation root only after approval. Check the resulting job and final `bundle/COMPLETE`, `execution.json`, sidecars and loader verification for all three models before artifact acceptance.

```bash
qstat -Qf workq
df -k --output=avail "$B_ACT_PROJECT_ROOT/artifacts/phase66_b"
lfs quota -u "$(id -un)" "$B_ACT_MOUNT"
# After separate approval and submission: qstat -fx "$approved_job_id"
```

## Phase 7 CPU pilot proposal

Separate from acquisition and any final training decision, use one reviewed preset per model and seed 20261202. From eligible fit rows, protect up to 10,000 BENIGN and up to 500 per nonempty attack label, then allocate remaining capacity by count-proportional largest remainder with lexical label ties. Select stable bottom-k per label using the canonical source relative path and source row ordinal, keyed with BLAKE2b-64 over `seed|relative_path:row_ordinal`. Retain no private row keys in publication. Sample once per fold for matched comparisons, up to 50,000 without replacement. Keep all eligible rows in Fold 1. Use no additional weighting, resampling or calibration. Record natural fit and selected raw-label counts and preserve all eligible validation with natural prevalence. Report the frozen threshold metrics and per-label diagnostics under D040.

| Model | Single proposed preset | Per model/fold request |
| --- | --- | --- |
| ML1 Logistic Regression | L2, `lbfgs`, `C=1.0`, max iterations 200, no class weight | 1 CPU, 8 GiB, 2 h, no GPU |
| ML2 Random Forest | 200 trees, depth 16, min leaf 4, four workers, no class weight | 4 CPUs, 16 GiB, 4 h, no GPU |
| ML3 XGBoost | CPU `hist`, `binary:logistic`, 250 trees, depth 6, learning rate .05, row .8, column .9, `logloss`, `scale_pos_weight=1`, four workers | 4 CPUs, 16 GiB, 4 h, no GPU |

Use accepted target `ddos_env` for estimators. Proposed batch limit is two independently ready CPU units at once after separate approval. Freeze fit sampling and record resolved defaults at that stage. CPU preparation has no dependency on GPU device binding or Phase 9. This review neither enables a real loader for training nor changes the experiment budget. [Exact fit quotas, presets and resources](phase66_b_operational_freeze_review_v1/ml_pilot_proposal_v1.json)

## Reproduction

In the exact local producer environment, run `python -B scripts/prepare_phase66_b_freeze_review.py --output reports/dataset/phase6/phase66_b_operational_freeze_recheck` with the nine privately supplied logs, archived source ZIP and sidecars available at the documented local paths. Use a new destination. All released results are infrastructure or generated test evidence and the planning ranges remain estimates.
