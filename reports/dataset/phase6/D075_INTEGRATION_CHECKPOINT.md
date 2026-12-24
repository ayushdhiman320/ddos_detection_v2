# D075 binary, Phase 9 and taxonomy integration checkpoint

The approved D074 Fold 1 operator workflow can continue independently. This implementation uses built-in generated fixtures and a pinned published aggregate. It introduces no model, feature method or experiment slot. The immutable Fold 1 release, run authorization and operator instructions were outside the changes.

## Track A · ML1–ML3

The batch adapter consumes model-specific B artifacts and reuses D068 transformation, the existing Logistic Regression, Random Forest and XGBoost constructors and the D040 accumulator. Generated execution verifies all three artifact identities, fit support and eligibility before fitting any of the generated models. One fit replay selects a shared bounded cohort with per-label heaps using the existing stable hash order, protected strata and largest-remainder quotas. The helper defaults to the proposed 50,000-row cap and protected strata for future review. The runnable fixture applies its explicitly smaller 100-row cap and existing reduced smoke settings.

One distinct validation replay cleans validation features only, streams all eligible rows in batches, and accumulates natural-prevalence class and raw-label metrics without retaining per-row scores. Fit and validation replays reconcile to the independent reference and each other. Checkpoint reload, member digests and a final atomic marker gate generated batch consolidation. The existing fold summarizer keeps Fold 1 separate and computes the unweighted Fold 2/3 macro-F1 mean. Generated metrics stay in local fixture outputs. Changing the cap or the weighting of real model fits remains a separate decision.

The verified production artifact loader from acquisition remains a prerequisite for the real learner adapter. The new real-batch entry point refuses before inspecting source or artifact inputs. An acquisition approval does not grant learner execution. The next CPU review must bind the real model/fold artifacts, accepted support, separate source and pilot/training scope, vetted learner release and live resource limits. No claim is made about production throughput from the synthetic trials.

## Track B · Phase 9 and DL1/DL2

The new bounded replay consumes one ordered capture, fold, partition and interval at a time. It retains a capped completion heap and a fixed history per monitored group. It admits a history flow only when its latest plausible completion precedes the anchor timestamp, and rejects histories with ambiguous order between historical timestamp interpretations. It uses the same duration conversion as containment, including fractional microseconds, and retains original duration and context separately from the transformed 59-value feature vector. Coverage reconciles excluded boundary rows, cold starts, ambiguous histories and emitted windows, with raw anchor-label counts. Ordering violations, segment changes and memory bounds fail closed.

The generated bridge transforms eligible prepared rows using the existing fitted B adapter and hands `[batch, sequence_length, 59]` tensors to the existing DL1 and DL2 evaluation path. Both remain the same model configurations. The CUDA helper requires exactly one scheduler-visible device. Live GPU binding remains unconfirmed. Before real sequence activation, review the upstream canonical ordering and event identity checks, the capture and monitored grouping policy, real coverage and approved storage limits, and verify the target CUDA path independently. Real sequence construction and DL training remain closed.

## Track C · Phase 4 and Protocol B

The review reader checks the exact published Phase 4 aggregate inventory hash. Its support reporting uses the November aggregate column only. It preserves 19 raw labels, includes the unresolved alias and WebDDoS decisions and leaves every hierarchy mapping provisional. The generated block checker rejects overlapping blocks within a capture and reports empty partitions, missing supervised labels and unmapped labels while preserving raw support. It exercises a held-out block contract while authorizing no source inventory or partition assignment. Protocol B remains inactive and December remains locked.

## Reproduction and owner review

Run from the repository with the existing local `ddos_env`-compatible CPU test stack. Choose unused output paths. The batch command writes tiny generated checkpoints and metric reports in the selected directory. Keep generated artifacts and metrics out of scientific performance reporting.

```text
python -B scripts/run_d075_integration.py --synthetic-batch --fold 1 --output <new-local-generated-directory>
python -B scripts/run_d075_integration.py --taxonomy-review --output <new-aggregate-review-json>
```

The regression suite exercises all three folds and the five existing binary model interfaces. With `src` and `scripts` on `PYTHONPATH`, run `python -B -m unittest discover -s tests/d075 -v` and `python -B -m unittest discover -s tests/binary -q`. The shared acquisition refactor is checked with `tests/phase66/test_phase66_paths.py` and the dedicated activation suite using the existing local producer stack.

| Local verification | Result |
| --- | --- |
| D075 integration | 8 passed. Nine ML model/fold runs shared three 100-row fit cohorts and scored all 120 generated eligible validation rows per fold. The sequence replay matched the existing builder and emitted 26 windows in the reference segment. Both DL models scored that same window view. |
| Existing binary tests | 11 passed, including generated round trips and source refusal. |
| Affected acquisition path tests | 9 passed using the local producer environment. |
| Activation regression suite | 5 passed using the local producer environment. |

All changed Python modules compiled locally. The three real CLI routes refused before creating output, and the taxonomy CLI produced the 19-label review from the pinned inventory. The activation ZIP retained its D074 digest. Target-HPC verification of the changed ML and Phase 9 code is pending.

Batch the next owner review around independently verified Fold 1 evidence when it arrives, the still-pending ML pilot and learner activation proposal, Phase 9 real sequencing and GPU checks, and taxonomy/Protocol B data scope. Keep their gates independent. The 14 core configurations and two deferred options remain fixed.

## Consolidated D075 target CPU release

The owner accepted the integration checkpoint at `e18be3b1cad8b965b03daf8ccfddc9fc0192b474` for further preparation. `d075_cpu_integration_v1` combines the changed D075 paths in one CPU session on the accepted `ddos_env` stack. It runs 13 focused tests, including nine generated model/fold cases, equal deterministic cohort membership, per-model artifact hashes, full validation, reload and D040 aggregation, plus Phase 9 causal coverage and both existing DL interfaces on CPU. It also checks the new authorization, taxonomy and hierarchy components and independently exercises all three real CLI refusals. The checks preserve the previous target evidence and do not rerun its unchanged suites. The [release receipt](D075_CPU_INTEGRATION_RELEASE_RECEIPT_v1.json) binds the ZIP, source revision, manifest, file index and local generated verification. The ZIP is source plus approved aggregate and review inputs. Generated model files, private grants and original source data are excluded.

Use an approved CPU allocation after separate authorization for this verification session. The resource proposal is one CPU, 8 GiB, 20 minutes and no GPU. From Windows PowerShell in the project root, verify and transfer only the source ZIP.

```powershell
$tag = 'd075_cpu_integration_v1'
$receipt = Get-Content 'reports\dataset\phase6\D075_CPU_INTEGRATION_RELEASE_RECEIPT_v1.json' -Raw | ConvertFrom-Json
$zip = "hpc\transfers\$tag\$tag.zip"
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant() -ne $receipt.archive_sha256) { throw 'Archive digest differs' }
$target = Read-Host 'Authorized HPC SSH alias or user@host'
scp $zip "${target}:."
if ($LASTEXITCODE -ne 0) { throw 'Transfer failed' }
```

In the authorized Linux shell, enter the four reviewed identities from the public receipt. The verification command opens no real data and runs no PBS submission. Use the existing allocation or review the packaged synthetic PBS wrapper separately. Keep logs and results outside the exact extracted tree.

```bash
set -euo pipefail
umask 077
tag=d075_cpu_integration_v1
archive="$HOME/$tag.zip"
read -r -p 'Reviewed source commit: ' commit
read -r -p 'Reviewed archive SHA256: ' archive_sha
read -r -p 'Reviewed manifest SHA256: ' manifest_sha
read -r -p 'Reviewed file-index SHA256: ' index_sha
[[ "$commit" =~ ^[0-9a-f]{40}$ ]]
for digest in "$archive_sha" "$manifest_sha" "$index_sha"; do [[ "$digest" =~ ^[0-9a-f]{64}$ ]]; done
printf '%s  %s\n' "$archive_sha" "$archive" | sha256sum -c -
private=$(mktemp -d "$HOME/$tag.XXXXXX")
unzip -q "$archive" -d "$private"
cd "$private/$tag"
printf '%s  %s\n' "$manifest_sha" phase6_release_manifest.json "$index_sha" phase6_release.sha256 | sha256sum -c -
sha256sum -c phase6_release.sha256
unset PYTHONPYCACHEPREFIX
export PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES=''
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
py="$HOME/.conda/envs/ddos_env/bin/python"
test -x "$py"
bash -n hpc/jobs/d075_cpu_integration_v1.pbs
"$py" -B scripts/verify_d075_target_integration.py --archive "$archive" --commit "$commit" \
  --archive-sha "$archive_sha" --manifest-sha "$manifest_sha" --index-sha "$index_sha" --output "$private/verification"
printf 'Evidence directory: %s\n' "$private/verification"
```

Target acceptance requires the exact `ddos_env` versions, PyTorch `2.5.1+cu121` using CPU, 13 passes without skips, all nine generated ML units and both CPU DL interfaces, verified closed gates and matching release bytes before and after. The local Windows verification uses PyTorch `2.5.1+cpu` and records that build explicitly. This release omits real learner and GPU authority. The existing single-device GPU probe remains a separately approved step after scheduler binding is fixed.

## Independent learner authorization and scheduling

`learner_approval.py` builds the expected context from the pinned public pilot proposal and frozen fold support. Each unit binds the learner release, source inventory and acquisition-approval hash, exact model/fold B artifact and complete bundle digests, split and containment identities, preset and 50,000-row policy, full validation support, seed, configuration and resource limits, threshold 0.5, and a unique output. The grant validator checks separate owner-record bytes and digest against this independently built context. No command creates a grant. A D074 acquisition record cannot grant model fitting. The final production adapter must still independently verify the learner release, complete real preprocessing bundle and canonical paths on the target before it may open any inputs. Its real entry point remains an unconditional refusal in this release.

The independent command shape below demonstrates that refusal for any one model/fold unit and is retained for later wiring to a separately approved production release. Use one unique run ID and output leaf per unit. The proposed resources stay at 1 CPU/8 GiB/2 hours for ML1 and 4 CPUs/16 GiB/4 hours for each of ML2 and ML3, all CPU-only. Keep at most two later approved CPU units in flight subject to current PBS and Lustre capacity. The 50,000-row fit cap, with the existing protected class/raw-label allocation, full eligible validation and fixed D040 threshold, remains a separate pilot decision.

```bash
model=ML1
fold=1
run_id=prepared_unit_001
"$py" -B scripts/run_d075_integration.py --real-ml --model "$model" --fold "$fold" --run-id "$run_id"
```

## Phase 9 and Protocol B owner review

Phase 9 coverage now checks the declared input raw-label denominator against actual segment replay support, counts emitted windows by label and reports zero-window labels explicitly. Preserve canonical chronology, verified event identity, partition-local history and fold-specific fitted state at any real interface. The packaged session exercises actual generated tensors and checkpoints without approving a real sequence run or operating a GPU. Production DL still needs approved sequence access, a reviewed tensor/checkpoint binding and explicit training authorization.

The [exact provisional mapping table](../phase4/d075_provisional_taxonomy_v1.csv) carries all 19 raw labels, November group counts, recorded December group presence, candidate label/family and unresolved evidence. Its LF SHA256 is `29a81b4d77a3b75e3d2661886937fbea524e781bb79397a87db6135b3b7713ae`. It uses the pinned historical [Phase 4 inventory](../phase4/taxonomy_label_inventory.csv). December presence flags are historical aggregate evidence. They are excluded from fitting, tuning and split selection, and no December source was opened.

The 11 raw labels recorded only in December are DrDoS_DNS, DrDoS_LDAP, DrDoS_MSSQL, DrDoS_NetBIOS, DrDoS_NTP, DrDoS_SNMP, DrDoS_SSDP, DrDoS_UDP, TFTP, UDP-lag and WebDDoS. LDAP, MSSQL, NetBIOS and UDP-lag candidates require capture/event evidence before aliases are approved. DrDoS_UDP and UDP stay separate. Reflection mechanism assignments, Portmap placement and WebDDoS closed-set versus unknown evaluation remain provisional. A November-only supervised fit cannot cover December-only raw leaves. Even if some aliases are confirmed, remaining leaves still require an approved support strategy. Group-level totals cannot establish feasible independent temporal blocks, minimum support or train/validation/test class coverage.

The requested Protocol B owner decision should therefore cover the exact taxonomy and unknown-class treatment, a separate authorized data scope, capture/half-open block boundaries, class support and an independent holdout that preserves the current December lock. Use the existing block checker to reject overlaps and report missing fit/validation/test classes. Do not allocate a split from aggregate totals alone. Keep A as the task-specific reference pending revalidation, fit only within the approved training partition, and freeze any P1 behavioral grouping only after approved fit-side evidence. The new hierarchy router validates an explicitly supplied tree with opaque leaf IDs and records correct-parent conditional support alongside end-to-end decisions. It assumes no canonical taxonomy, learned group or confidence routing.

Review the CPU release evidence, Fold 1 return when available, the future model/fold learner grant and unchanged pilot, Phase 9/GPU readiness, and Protocol B taxonomy/data scope together as separate decisions. No real job, fit or model evaluation was started by this checkpoint. P2/P3 remain deferred.

## Target CPU acceptance and independent Fold 1 hold

Accepted `d075_cpu_integration_v1` for generated target CPU integration. The independent verifier matched the archive SHA256 `614245bfe7c67a8a031354edfdaead8e47f390586c4f71332bd22fb8b9d8eaed` to its sidecar, verified both extracted files byte for byte, and matched the target log digest to the receipt. It verified the reviewed local ZIP, every packaged member, manifest, file index and exact named test inventory. Target evidence confirms 13 tests without skips in 15.563 seconds, 40 compiled modules, all nine generated ML units, both CPU DL interfaces and the exact `ddos_env` stack including PyTorch `2.5.1+cu121`. The target receipt records matching release bytes before and after. The two-file archive contains no independent PBS accounting record. This accepts the released synthetic scope. It establishes no real learner, sequence or GPU readiness. [Target acceptance receipt](D075_CPU_TARGET_ACCEPTANCE_v1.json)

The owner separately reported that the one real Fold 1 acquisition stopped after 174 seconds, with PBS `Exit_status=271` and `Stageout_status=1`. This run is **not accepted**. Its failure cause and bundle state are undetermined. Preserve the D074 release, private approvals, submission and output claims, and all partial files. Wait for the final scheduler record, PBS/application stdout and stderr if available, and a read-only listing of the claimed output directory before designing any recovery. No retry authorization, new grant, or Fold 2/3 permission follows from the CPU acceptance.

Independent preparation continues in the working tree. The learner review now requires a separate checksummed production acceptance receipt matching the exact model/fold acquisition evidence, two passes, support and successful exits. That receipt check does not replace direct verification of the returned bundle and a distinct learner grant. Phase 9 reconciles fit and validation raw-label denominators independently across ordered segments and rejects duplicate or missing scope. The Protocol B generated checker tests disjoint holdout captures and retains explicit missing class coverage. These changes are locally tested under generated fixtures after the immutable target release. Protocol B, real training, real sequence creation, December, GPU binding and deployment remain separately gated.

Reproduce the downloaded target review without rerunning accepted HPC tests with `python -B scripts/verify_d075_target_download.py --output <new-local-receipt.json>`. Use the named target archive, sidecar, extracted receipt and log, and the reviewed release transfer files at their existing local paths.

## Fold 1 termination and review-only recovery

This section records the historical proposal. The owner later approved a single conditional retry under existing HPC authorization. The [active runbook](PHASE6_6_B_FOLD1_RECOVERY_002_RUNBOOK.md) governs preparation and submission.

The owner supplied scheduler and application diagnostics for the failed D074 Fold 1 acquisition. The first pass had routed 9,800,000 rows. PBS reported 174 seconds, 368,076 KiB memory, `Exit_status=271` and `Stageout_status=1`. The application log has no completion marker, and the exclusively claimed output directory is empty. The supplied scheduler trace records an administrator delete request and `TermJob` at 12:21:39 on 24 December 2026. This confirms external scheduler termination. The reason for deletion is unresolved. The observations do not establish quota failure, memory exhaustion, defective code or the cause of the stageout status. The diagnostics were supplied by the owner, and the private trace remains outside Git.

| Proposed context | Review value |
| --- | --- |
| Run ID | `phase66_b_fold1_acquisition_002` |
| New private operator stage | `$HOME/phase66_b_fold1_operator_v2` |
| Separate submission claim | `$HOME/phase66_b_fold1_operator_v2/fold1_submission_claim` |
| Fresh output claim | `<project>/artifacts/phase66_b/phase66_b_fold1_acquisition_002` |
| Approval | Separate owner-only run JSON and digest bound to `_002`, the latest stat inventory and its exact canonical context. No record exists for this proposal. |
| Release and science | Exact immutable D074 ZIP and existing freeze, 5,144 eligible fit rows and two complete passes. Preserve three model-bound artifacts and all support and quota checks. |
| Resource request | One CPU, 8 GiB RAM, eight hours, zero GPUs, `workq`; retain the 1 GiB effective headroom requirement. |

1. Obtain HPC administrator clarification for the delete request and confirm the planned run is permitted. Then obtain separate explicit owner approval of this exact proposed run. Keep `_001`, its private approval, both claims and all logs intact. The existing standard approval helper is bound to `_001` and cannot prepare `_002`.
2. After those decisions, use reviewed `_002` run-binding preparation against the unchanged activation ZIP. Recheck the exact release and freeze, current seven-file November stat digest, quota, allocation fields and independent paths. Create the new approval and submission claim only for `_002`; let the original adapter exclusively claim the new output path. Start from pass 1. The empty directory supplies no resumable state.
3. In the later reviewed launcher, put PBS `-o` and application capture in the private operator stage outside the immutable extraction. Use a separate direct-to-shared-storage log created exclusively at launcher start. From within the assigned job, redirect stdout and stderr to that log before invoking the unchanged archived wrapper, keeping its flush-on-progress messages. Log job/run identity and receipt time, and record exit status when observable. Preserve scheduler and PBS output even if a kill prevents a final shell line. Verify final scheduler/application status, both full passes, support conservation, the completion marker and all three checksummed artifacts before independent acceptance. Avoid automatic retry on any ambiguous submission or failure.

No recovery code, input operations, grant or submission is enabled by this proposal. Fold 2/3 remain gated on a verified and separately accepted Fold 1.

## Independent implementation while the retry is held

- **Binary learner review.** `review_learner_wave` rebuilds each independently bound model/fold context, verifies separate production acceptance and learner-grant bytes, rejects duplicate units and output collisions, checks same-fold acquisition identity, and checks the proposed two-unit CPU/RAM envelope. It has no scheduler calls and accepts only review metadata. Runtime acquisition, grant enforcement at real entry points and training activation remain separately gated.
- **Phase 9 and DL.** The generated validation adapter streams bounded sequence batches through the existing D040 DL scorer. It reconciles each segment's declared raw-label denominator and publishes a report only after full window consumption and count checks. Foreign folds, fit partition input, duplicate segments and missing coverage fail closed. The GPU and real sequence gates remain closed.
- **Protocol B and hierarchy.** The generated holdout reviewer now reports candidate leaf coverage while retaining verbatim raw support, unresolved aliases and explicit exclusions. The reusable hard-routing evaluator requires an explicit supplied mapping and reports raw-label end-to-end counts alongside stage-conditional support. No provisional mapping, holdout or behavior grouping is approved by these checks.

The already accepted target verification at `8f9d0ea7ab23af530d71143d57e15c5d9fc6b688` was retained. All four targeted local checks for the new interfaces passed. Reproduce with `python -B -m unittest discover -s tests/d075 -p test_parallel_interfaces.py -v` with `src` and `scripts` on `PYTHONPATH`.

## Consolidated implementation and activation review

The owner accepted `bd5755bcd4d81aaaa572ff685f3dd4d411b40f1d`. Fold 1 stays on the administrator-clarification and separate retry-approval hold. This implementation does not change its proposal or the immutable D074 release.

**Learner worker and batches.** A single generated model/fold unit can now run independently through the same sampler, model-bound transforms, checkpoint reload and full validation route as the three-model batch. It produces a model-filtered manifest checked by the same reader. The production worker byte-check interface binds the separate reviewed acquisition acceptance and learner approval to the actual artifact digest, frozen fold/containment, model profile and fit support before admitting fitted state. Whole-wave review still checks release consistency, separate output claims and the CPU/RAM envelope. The real learner CLI remains closed before reading inputs. Production activation still needs complete acquisition evidence, a reviewed production release and an exact run authorization per unit. The 50,000-row pilot remains a proposal.

**Phase 9 activation proposal.** The generated assessment can now start with unordered eligible flows. A disposable SQLite spool bounded by row count and database pages orders events by capture-local time, completion and stable ordinal. Duplicate capture/ordinal identities, overlapping intervals, unexpected segments and capacity exhaustion fail closed. The existing causal builder runs on each ordered segment and reconciles raw-label coverage, including exclusions, cold starts, ambiguous ordering and emitted windows. It preserves original duration and the completed-flow contract. No fitted tensor or row cache survives the generated spool. Before authorizing a real assessment, review canonical source event and monitored-group identities, exact eligible per-segment support and sequence length, quota including private temporary storage, output schema, immutable release and separate source/run authority. Real window production and scoring stay closed. Authorize DL and validate single-device GPU binding separately.

**Taxonomy and hierarchy.** The [Protocol B owner-review package](../phase4/D075_PROTOCOL_B_OWNER_REVIEW.md) consolidates all unresolved alias and mechanism decisions, November support constraints, independent holdout requirements and the still-locked December scope. Existing H1–H3/P1 routing can now derive fit-only stage targets by walking explicitly supplied true-leaf paths. It retains raw labels and leaves group selection to approved training-side evidence.

The consolidated local suite checks independent model/fold parity, production byte-binding rejection, unordered sequence replay, provisional coverage constraints and fit-only hierarchy targets. Run it with `python -B -m unittest discover -s tests/d075 -p test_consolidated_preparation.py -v` using the established local consumer stack and `src;scripts` on Windows `PYTHONPATH` (use `src:scripts` on Linux). To exercise one generated unit independently, run `python -B scripts/run_d075_integration.py --synthetic-batch --fold 1 --model ML3 --output <unused-local-directory>`. The accepted target verification and its release remain intact. This checkpoint issues no new execution release and changes no real data, retry, fit, training, GPU, Protocol B or December gate.

Local verification passed all four targeted tests in 5.643 seconds. The 44 Python modules in the data package, CLI and targeted test set compiled in memory. The accepted target-HPC suite was not rerun.

## Dependency checkpoint while Fold 1 is queued

The owner reported that `phase66_b_fold1_acquisition_002`, PBS job `54113.mgmt01`, is queued for free nodes after release verification, private authorization and submission. This is an owner-reported snapshot. Preserve the submission, claim and approval. Fold 1 acceptance requires both verified passes, frozen fit support, PBS/application status and all three completed artifact checksums. The prior failed `_001` evidence stays separate.

### Phase 7 learner activation review

- **Worker and batch.** The existing generated worker supports standalone units or three-model runs. The batch planner validates all unit grants and acquisition receipts once, rejects colliding outputs or mixed release/fit bindings across waves, and batches at most two units within operator-provided capacity. It returns resource requests and unit IDs, with dispatch disabled. Consolidation accepts standalone and three-model results together, checks terminal files and digests without loading checkpoints, and requires all nine unique model/fold units in the consolidated CLI. Report full eligible validation at ATTACK 0.5. Compute the unweighted arithmetic mean of the two primary fold macro-F1 values and report Fold 1 separately.
- **Exact proposed pilot.** Reuse the checksummed [pilot proposal](phase66_b_operational_freeze_review_v1/ml_pilot_proposal_v1.json). Seed 20261202, up to 50,000 fit rows, no weighting beyond fit sampling, with 10,000 protected BENIGN and 500 per raw attack label before largest-remainder allocation. Fold 1 uses all 5,144 eligible fit rows. Folds 2 and 3 each target 50,000 via the frozen quotas. One float64 50,000-by-59 input matrix is about 22.5 MiB before model state, buffers and runtime overhead. Full validation stays chunked. ML1 uses the proposed standard-scaled Logistic Regression preset on 1 CPU, 8 GiB and 2 hours. ML2 and ML3 use the published Random Forest and XGBoost presets, identity scaling, 4 CPUs, 16 GiB and 4 hours each. Zero GPUs. An ML1 plus tree wave requests 5 CPUs and 24 GiB. Two tree units request 8 CPUs and 32 GiB. These are planning requests, not measured runtime or available resources.
- **Activation requirements.** Review accepted per-model D074 artifacts and support references, pilot quotas/weights/presets, a production release with the target runtime check, live PBS/Lustre capacity and per-unit authorization. Installed learner runtime is `ddos_env`; retain the separately verified data producer environment. The current real CLI refuses before inputs. Production source integration still needs independent enforcement of exact run authority and frozen source identity before each pass, exclusive claims and accepted outputs. Assemble target commands only after those bindings exist. Production pilot authorization does not authorize final training or December.

Generated entry points from the repository root:

```text
python -B scripts/run_d075_integration.py --synthetic-batch --fold 1 --model ML1 --output <new-directory>
python -B scripts/run_d075_integration.py --synthetic-summary --unit <fold1-dir> 1 all --unit <fold2-dir> 2 all --unit <fold3-dir> 3 all --output <new-summary.json>
```

A standalone result uses its model ID in place of `all`; supply additional `--unit` entries to cover all nine. The summary retains D040 metrics, confusion matrices and raw-label recall/support in its full structure. Its `fold_metric_table` carries explicit stress/primary roles and only includes present folds. Pass the table to `plot_fold_metric_table(rows, metric=..., evidence_label=...)` for an Agg figure. It omits missing values and separates the stress fold visually. Publish future measured figures with versioned numerical output and figure-index provenance. No predictive results have been added.

### Phase 9 and binary DL activation review

The generated ordering and replay path now reports capture and half-open interval, input and anchor counts by label, boundary exclusions, cold starts and ambiguous chronology. It reconciles segment counts against independently supplied fit/validation totals. DL held-out scoring can require the full independent segment declaration, including expected segments with no windows. Completed history comes only from the same monitored group, capture and partition, using a strictly earlier conservative completion time and stable chronological order. The tensor has one row per completed flow and 59 columns in the frozen feature order. Monitoring identifiers and labels stay outside model inputs.

DL1 and DL2 now use one bounded optimizer/fit-only tuning loop with weighted-by-row epoch loss, fit-side row-count stability across epochs, persisted history, identity-checked checkpoint reload and streaming D040 validation. DL1 retains BiLSTM, and DL2 retains CNN-BiLSTM. Real approval requires a disjoint fit-side tuning rule before using those batches and an exact eligible held-out population declaration.

The Phase 9 activation contract still needs the exact reviewed release, decision/schema/containment and fold hashes, a November-only source inventory, the source-backed observation identity and monitoring-group definition, independent segment and partition denominators, approved sequence length, private scratch cap, memory/pending/group ceilings and an aggregate-only destination. Verify a source-backed chronology with the historical timestamp ambiguity explicitly retained. Reject closure if independent counts or partition assignments disagree, or if a resource limit truncates replay. Review Phase 9 CPU-only coverage separately from GPU binding and DL training approval. Use fit-only standard scaling and a production tensor loader only after accepted coverage.

Storage planning uses 472 bytes per 59-feature float64 row before event metadata, SQLite page overhead and indexes. The entire 20.36-million-row routed envelope would be about 9 GiB for vectors alone. Size the private spool against eligible per-fold rows and measured bytes per row, including both indexes and output plus quota headroom. Set explicit row and byte limits and probe the actual private scratch path. A provisional CPU coverage envelope of one CPU, 8 GiB RAM and eight hours can be reviewed with a target throughput and scratch estimate. No claim is made that current quota or scheduler capacity covers the proposed envelope. Stop on unavailable or inadequate scratch. The disposable spool is deleted at close. Keep exactly-one-visible-GPU verification and subsequent DL approval separate.

### Protocol B, hierarchy and owner decisions

Use the [single taxonomy review](../phase4/D075_PROTOCOL_B_OWNER_REVIEW.md) to decide the candidate alias policy and attack-family mapping, supervised label scope and independently reserved holdout, and split evidence requirements as one review. A generated holdout report now separates supervised, unresolved and excluded support and lists leaves absent from independent test. Closed-set claims are limited to the accepted supported scope. November-only aggregate coverage still cannot establish class availability per eligible capture block. December remains locked.

For H1/H2 retain the mechanism-based path. H3 adds the approved service-specialist architecture. P1 uses the asymmetric behavioral specialist architecture with grouping dependent on authorized training-side evidence. The new bounded specialist interface sends only routed observations to each active stage and returns end-to-end counts, raw-label support and correct-parent conditional counts. Fit targets remain based on the explicit true path. H1 uses the selected traditional model under the approved comparison; H2/H3/P1 use the approved CNN-BiLSTM architecture. No mapping, specialist fit or grouping is frozen here.

### Shortest execution path under the existing gates

1. Accept `_002` evidence and separately approve ready Fold 2/3 acquisitions together if live capacity allows. Review the ML pilot in parallel. Release each authorized CPU learner only after its bound artifacts are accepted. Prioritize Folds 2/3 for the model decision and complete Fold 1 stress reporting.
2. In parallel, review the Phase 9 coverage-only scope and obtain the independent scheduler device-binding evidence. Approve real sequence access before acquiring tensors and grant DL training only after Phase 9 and GPU verification.
3. In parallel, approve taxonomy/scope and an independent Protocol B holdout and verify capture-block support before fitting any multiclass model. ML4–ML6 and H1 need the approved taxonomy, task data and comparable validation. DL3–DL4 and H2/H3/P1 also need temporal and GPU gates. Freeze P1 behavior-driven groups using training-side evidence before held-out evaluation.
4. Use checksummed model receipts and the same reporting interface to assemble core comparisons. P2/P3 stay deferred. No 15-day completion date can be inferred from current queue and unresolved evidence.

### Targeted verification

Ten generated regressions passed in 4.316 seconds. With `src`, `scripts` and `tests/d075` on `PYTHONPATH`, reproduce via `python -B -m unittest test_dependency_checkpoint test_parallel_interfaces -v`. The checks cover aggregation completeness and digests, pilot sampling quotas and wave resource limits, independent temporal denominator mismatches and missing held-out segments, DL1/DL2 generated training and checkpoint reload, specialist isolation and Protocol B support conservation. Forty-four Python modules compiled in memory. The optional Agg figure interface rendered a single supplied fold at 300 DPI in memory. The accepted release suite was not rerun.
