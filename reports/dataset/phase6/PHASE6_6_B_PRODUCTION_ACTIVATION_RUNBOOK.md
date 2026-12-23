# Representation B production activation candidate v1

**Current owner checkpoint.** The owner approved the operational freeze and a single Fold 1 execution after live preflight. Use the [approved Fold 1 operator runbook](PHASE6_6_B_FOLD1_APPROVED_RUNBOOK.md) for current instructions and the [freeze review](PHASE6_6_B_OPERATIONAL_FREEZE_REVIEW.md) for evidence and other fold proposals. The original ZIP and its embedded runbook remain immutable.

**State.** The prior closed candidate has accepted target synthetic evidence. This distinct ZIP prepares the guarded production path. It requires a later owner decision on operational freeze and a distinct, exact run approval per fold. No operational approval record, real source traversal, production artifact or job submission belongs to this checkpoint.

## Accepted evidence and scope

The accepted [target synthetic receipt](PHASE6_6_B_ACQUISITION_TARGET_ACCEPTANCE_v1.json) binds the downloaded archive and sidecar, exact directory inventory, producer and consumer identities, test and gate logs, nine independently validated artifact hashes and three completion markers. The consumer was independently reproduced from the target's generated bundles using the exact local consumer stack. All 72 vectors matched exactly. The target passed 22 Phase 6.6 and six candidate tests. Exact release integrity before and after is recorded by the supplied terminal logs and checked against the reviewed local ZIP, manifest and file index. This acceptance applies to the earlier synthetic release, while the activation bytes have their own target verification procedure.

The new release uses the frozen seven November files and both completed-flow containment scenarios. It fits on eligible inner-fit rows. First pass estimates the positive-only Type-7 median duration scale with reference seed 20261205 and diagnostic seed 20261206. Second pass applies the stable log transform, fits the approved medians and computes ML1 standardization once. ML2 and ML3 retain the same fold-specific scale and imputation with identity scaling and have separate bound artifacts. All partitions are counted for reference reconciliation and replay stability. Source header and metadata rechecks accompany the two full traversals. Validation feature values, the outer diagnostic, December, Protocol B, sequences and training are outside this run. D068's 59 B inputs, 66 A inputs and 16 exclusions, D040 and the 14 core plus two optional budget remain intact.

## Activation safeguards

- The CLI, adapter and production loader independently verify the activation ZIP and its strict extracted inventory, then require both private records from the owner. The freeze record binds the exact version, source commit, archive/manifest/index hashes, reviewed target synthetic evidence, D068, profile list, containment and two-pass policy. Each run record additionally binds the exact fold, frozen support and expected fit totals, source metadata digest and allowlist, resource envelope, private record/output paths and run ID. Both record SHA256 values must come from the separately reviewed context. Records are regular owner-only `.json` files on Linux, strictly decoded, and checked by byte hash. No script in the package writes a grant. The `bindings` function defines the exact expected field inventory for review of any later owner-supplied records. Review fields are `reviewed_by`, `reviewed_at_utc` (ISO 8601 with `Z`) and `decision_reference`.
- Before opening a source header, the adapter checks the matching Python 3.11.11/pandas 1.5.3/NumPy 1.26.4 stack, one CPU PBS request and one slot, thread limits, 8 GiB requested memory, 8-hour walltime, `workq`, zero requested GPUs, current RSS, and at least 1 GiB headroom in both filesystem and effective Lustre user quota. It then claims a new output directory exclusively and rechecks both authorization files. The metadata-only inventory command is a stat probe with no CSV header reads. The producer preserves a separate metadata-plus-normalized-header inventory in the final bundle.
- Approval bytes and the approved stat inventory are rechecked before and after each pass and immediately before publication. The passes independently enforce frozen fit/validation counts, raw labels and class conservation, source stability and identical replay support. Metadata freshness and stable header fingerprints are used for replay checks. They do not substitute for a trusted, read-only data location.
- The adapter writes a private pending directory and independently validates all three members and their checksums before an atomic rename to `bundle/`. The independently authorized loader requires the complete tree and marker, output provenance, approved bundle and replay inventory digests, exact scope/schema and all model identities. It rejects synthetic artifacts, an incomplete publication and cross-fold or cross-model substitutions. Failed preparations leave no usable bundle. Retry approval is separate. Any shared-pass parity failure returns to owner review without changing the traversal policy.
- The later producer allocation is one CPU, 8 GiB, 8 hours, no GPU, chunks of 20,000 and one fold job at a time for initial observation. GPU device binding remains independent of the CPU ML track. The existing `ddos_env` acceptance applies to generated CPU model compatibility and the artifact bridge. This producer has fresh target tests before any freeze review.

## Target verification of these activation bytes

Use an authorized target shell and the reviewed source-only ZIP. The receipt `PHASE6_6_B_PRODUCTION_ACTIVATION_RECEIPT_v1.json` contains independently reviewed hash values. These commands do not open source data or create owner approvals.

```bash
set -euo pipefail
umask 077
tag=phase66_b_production_activation_v1
archive="$HOME/$tag.zip"
read -r -p 'Reviewed source commit: ' commit
read -r -p 'Reviewed ZIP SHA256: ' zip_sha
read -r -p 'Reviewed manifest SHA256: ' manifest_sha
read -r -p 'Reviewed file-index SHA256: ' index_sha
[[ "$commit" =~ ^[0-9a-f]{40}$ ]]
for hash in "$zip_sha" "$manifest_sha" "$index_sha"; do [[ "$hash" =~ ^[0-9a-f]{64}$ ]]; done
printf '%s  %s\n' "$zip_sha" "$archive" | sha256sum -c -
private=$(mktemp -d "$HOME/$tag.XXXXXX")
unzip -q "$archive" -d "$private"
cd "$private/$tag"
printf '%s  %s\n' "$manifest_sha" phase6_release_manifest.json "$index_sha" phase6_release.sha256 | sha256sum -c -
sha256sum -c phase6_release.sha256
read -r -p 'Existing pandas1.5.3 Python executable: ' producer
test -x "$producer"
unset PYTHONPYCACHEPREFIX
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src:$PWD/scripts"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
cli=scripts/run_phase66_b_activation.py
release_args=(--archive "$archive" --commit "$commit" --archive-sha "$zip_sha" --manifest-sha "$manifest_sha" --index-sha "$index_sha")
bash -n hpc/jobs/phase66_b_activation_v1.pbs
"$producer" -B "$cli" --verify-release "${release_args[@]}"
if "$producer" -B "$cli" --acquire "${release_args[@]}"; then exit 1; fi
for suite in phase66 phase66_candidate phase66_b_activation; do
  "$producer" -B -m unittest discover -s "tests/$suite" -v 2>&1 | tee "$private/$suite.log"
done
grep -q '^Ran 22 tests ' "$private/phase66.log"
grep -q '^Ran 6 tests ' "$private/phase66_candidate.log"
grep -q '^Ran 5 tests ' "$private/phase66_b_activation.log"
if grep -qi skipped "$private"/*.log; then exit 1; fi
"$producer" -B "$cli" --verify-release "${release_args[@]}"
printf 'Activation synthetic verification logs: %s\n' "$private"
```

Accept the activation candidate on target when the exact release passes before and after, missing approval refuses entry, all 33 local-equivalent tests pass without skips, and both profiles match independent fits for all nine fixture model/fold bindings. The fixture suite uses in-memory synthetic approval stubs and simulated PBS/quota evidence for failure paths. Those stubs are test-only. Target job resource display and live quota acceptance still require a separately approved operator preflight or the first authorized acquisition context. No captured scheduler results for this new release are asserted here.

## Proposed per-fold operator commands for later decisions

After separate approval of the operational revision and the exact fold run, work from the verified activation root. Supply the actual producer and release values from the preceding verified session. Use the individually approved `B_ACT_FOLD` (1, 2 or 3), named run, unused output under `artifacts/phase66_b` and two externally reviewed owner-only records. Repeat only with new approvals and distinct run IDs. The following is a reference for that later stage, with the submission line commented out.

```bash
export B_ACT_PYTHON="$producer" B_ACT_ARCHIVE="$archive" B_ACT_COMMIT="$commit"
export B_ACT_ARCHIVE_SHA="$zip_sha" B_ACT_MANIFEST_SHA="$manifest_sha" B_ACT_INDEX_SHA="$index_sha"
read -r -p 'Approved canonical dataset root: ' B_ACT_DATASET_ROOT
read -r -p 'Approved canonical project root: ' B_ACT_PROJECT_ROOT
read -r -p 'Approved Lustre quota mount: ' B_ACT_MOUNT
read -r -p 'Approved fold (1, 2, or 3): ' B_ACT_FOLD
read -r -p 'Approved unique run ID: ' B_ACT_RUN_ID
read -r -p 'Approved owner-only freeze record: ' B_ACT_FREEZE
read -r -p 'Reviewed freeze record SHA256: ' B_ACT_FREEZE_SHA
read -r -p 'Approved owner-only per-fold run record: ' B_ACT_APPROVAL
read -r -p 'Reviewed run record SHA256: ' B_ACT_APPROVAL_SHA
read -r -p 'Approved November stat inventory SHA256: ' B_ACT_INVENTORY_SHA
[[ "$B_ACT_FOLD" =~ ^[123]$ ]]
export B_ACT_OUT="$B_ACT_PROJECT_ROOT/artifacts/phase66_b/$B_ACT_RUN_ID"
test -d "$B_ACT_PROJECT_ROOT/artifacts/phase66_b"
test ! -e "$B_ACT_OUT"
printf '%s  %s\n' "$B_ACT_FREEZE_SHA" "$B_ACT_FREEZE" "$B_ACT_APPROVAL_SHA" "$B_ACT_APPROVAL" | sha256sum -c -
observed=$("$producer" -B "$cli" --inventory-metadata "${release_args[@]}" --dataset-root "$B_ACT_DATASET_ROOT")
test "$observed" = "$B_ACT_INVENTORY_SHA"
export B_ACT_FOLD B_ACT_RUN_ID B_ACT_DATASET_ROOT B_ACT_PROJECT_ROOT B_ACT_MOUNT
export B_ACT_FREEZE B_ACT_FREEZE_SHA B_ACT_APPROVAL B_ACT_APPROVAL_SHA B_ACT_INVENTORY_SHA
# qsub -v B_ACT_PYTHON,B_ACT_ARCHIVE,B_ACT_COMMIT,B_ACT_ARCHIVE_SHA,B_ACT_MANIFEST_SHA,B_ACT_INDEX_SHA,B_ACT_FOLD,B_ACT_RUN_ID,B_ACT_DATASET_ROOT,B_ACT_PROJECT_ROOT,B_ACT_OUT,B_ACT_MOUNT,B_ACT_FREEZE,B_ACT_FREEZE_SHA,B_ACT_APPROVAL,B_ACT_APPROVAL_SHA,B_ACT_INVENTORY_SHA hpc/jobs/phase66_b_activation_v1.pbs
```

Before consuming a later artifact, independently review `execution.json`, the recorded bundle digest and replay inventory digest, and PBS exit 0. Use `--verify-artifact` with the same release/context arguments used by the wrapper, plus `--model ML1`, `--bundle-sha256` and `--inventory-sha256`. Repeat for ML2 and ML3. This command verifies the approved artifact without source access. It does not launch training.

## Operational freeze decision checklist

1. Accept the earlier target receipt and the new exact activation diff, source commit and ZIP/manifest/index digests.
2. Verify this activation ZIP on the producer stack with the commands above, including 33 generated tests and three-fold shared parity. Confirm resource and quota conventions before approving a live run.
3. Confirm immutable D068 inputs/order and exclusions, fit-only transformations, all profiles, frozen support/containment and D040. Confirm the November-only allowlist, December lock, separate GPU/Phase 9 gates, and existing experiment budget.
4. Confirm that all three authorization boundaries fail closed, no approval writers ship, and artifact loading requires separate reviewed digests and completion. Review the distinct private record bindings before providing any grant.
5. Record explicit owner operational-freeze acceptance for the exact activation bytes. Approve acquisition and submit each fold separately only after the exact private run approval and operational preflight. Real artifact review and model-training authorization follow independently.
