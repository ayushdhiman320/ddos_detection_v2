# Fold 3 confirmation activation candidate v1

**Review state** · Preparing this release does not authorize real execution. Wait for explicit owner acceptance of its exact SHA256 identities and a separate approval for one exact run. No permission to use this package for fitting, training, feature retuning or December access.

The only operational scope is one source traversal for the locked D068 November Fold 3 eligible-fit descriptive assessment. The source allowlist, split, containment and support reference are fixed. Parameters are workq, one CPU, 8 GiB RAM, eight hours, zero GPU and 20,000-row chunks. No automatic reruns. The checkout and differently named releases cannot execute. The CLI and adapter each validate private approval and full extracted bytes before any CSV access. The adapter also checks target versions, storage/quota, exclusive output claim, unchanged approval, metadata inventory and source stability. A metadata digest binds paths, device/inode, size and modification timestamp; it is not a source-content digest. Metadata collection opens no CSV and must itself wait for owner permission if required.

## Transfer and verify after separate transfer approval

PowerShell from the local repository root, using an approved project-owned inbox:

```powershell
$id = 'phase66_fold3_confirmation_activation_v1'
$dir = "hpc/transfers/$id"
$zip = "$dir/$id.zip"
$receipt = 'reports/dataset/phase6/PHASE6_6_D072_FOLD3_ACTIVATION_RECEIPT_v1.json'
$r = Get-Content -Raw -LiteralPath $receipt | ConvertFrom-Json
if ((Get-FileHash -LiteralPath $zip).Hash.ToLowerInvariant() -ne $r.archive_sha256) { throw 'ZIP SHA256 mismatch' }
$endpoint = Read-Host 'Approved HPC SSH endpoint (user@host)'
$inbox = Read-Host 'Existing approved HPC inbox (absolute path)'
scp $zip "$zip.sha256" $receipt "${endpoint}:$inbox/"
if ($LASTEXITCODE -ne 0) { throw 'Transfer failed' }
```

Bash on HPC, with the approved analytics Python executable and a fresh extraction parent:

```bash
set -euo pipefail
read -rp 'Approved Python executable (absolute): ' FOLD3_PYTHON
read -rp 'Inbox (absolute): ' inbox
read -rp 'New extraction parent (absolute): ' extraction
id=phase66_fold3_confirmation_activation_v1
export FOLD3_PYTHON FOLD3_ARCHIVE="$inbox/$id.zip"
test -x "$FOLD3_PYTHON"
(cd "$inbox" && sha256sum -c "$id.zip.sha256")
mkdir -- "$extraction"
unzip -q "$FOLD3_ARCHIVE" -d "$extraction"
cd "$extraction/$id"
sha256sum -c phase6_release.sha256
mapfile -t release < <("$FOLD3_PYTHON" -B -c 'import json,sys; d=json.load(open(sys.argv[1])); print(*(d[k] for k in ("source_commit_sha","archive_sha256","manifest_sha256","file_index_sha256")),sep="\n")' "$inbox/PHASE6_6_D072_FOLD3_ACTIVATION_RECEIPT_v1.json")
test "${#release[@]}" -eq 4
export FOLD3_COMMIT="${release[0]}" FOLD3_ARCHIVE_SHA="${release[1]}"
export FOLD3_MANIFEST_SHA="${release[2]}" FOLD3_INDEX_SHA="${release[3]}"
export PYTHONPATH="$PWD/src" PYTHONDONTWRITEBYTECODE=1
identity=(--archive "$FOLD3_ARCHIVE" --commit "$FOLD3_COMMIT" --archive-sha "$FOLD3_ARCHIVE_SHA" --manifest-sha "$FOLD3_MANIFEST_SHA" --index-sha "$FOLD3_INDEX_SHA")
"$FOLD3_PYTHON" -B scripts/run_phase66_fold3_activation.py --verify-release "${identity[@]}"
```

## Review the exact scope before authorizing one run

Use the same Bash session, outside of any PBS submission. Prepare an existing project results parent, with a new leaf. The approval file must be outside the dataset, output and extracted release, owned by the submitting Unix user, with mode 600. Paths passed via PBS must not contain commas or newlines.

```bash
read -rp 'Approved November dataset parent (absolute): ' FOLD3_DATASET_ROOT
read -rp 'Approved project root (absolute): ' FOLD3_PROJECT_ROOT
read -rp 'User quota filesystem mount (absolute): ' FOLD3_LUSTRE_MOUNT
read -rp 'Unused output directory (absolute, parent exists): ' FOLD3_RUN_DIR
read -rp 'Private approval file location (absolute, outside data/release/output): ' FOLD3_APPROVAL_FILE
FOLD3_RUN_DIR="$(realpath -m -- "$FOLD3_RUN_DIR")"
test ! -L "$FOLD3_APPROVAL_FILE"
FOLD3_APPROVAL_FILE="$(realpath -m -- "$FOLD3_APPROVAL_FILE")"
FOLD3_RUN_ID="$(basename -- "$FOLD3_RUN_DIR")"
FOLD3_INVENTORY_SHA="$("$FOLD3_PYTHON" -B scripts/run_phase66_fold3_activation.py --inventory-metadata "${identity[@]}" --dataset-root "$FOLD3_DATASET_ROOT")"
export FOLD3_DATASET_ROOT FOLD3_PROJECT_ROOT FOLD3_LUSTRE_MOUNT FOLD3_RUN_DIR FOLD3_RUN_ID FOLD3_APPROVAL_FILE FOLD3_INVENTORY_SHA
"$FOLD3_PYTHON" -B scripts/run_phase66_fold3_activation.py --describe-binding "${identity[@]}" \
  --dataset-root "$FOLD3_DATASET_ROOT" --project-root "$FOLD3_PROJECT_ROOT" --output-dir "$FOLD3_RUN_DIR" \
  --lustre-mount "$FOLD3_LUSTRE_MOUNT" --run-id "$FOLD3_RUN_ID" --approval-path "$FOLD3_APPROVAL_FILE" \
  --source-inventory-sha256 "$FOLD3_INVENTORY_SHA"
```

The description is not an approval file. It prints the exact required key/value bindings under `review_only_required_binding` and has no approval effect. The separate owner-approved flat JSON must contain exactly those binding fields plus `owner_approved: true`, `authorization_id`, `reviewed_by`, `decision_reference` and `reviewed_at_utc`. The owner must verify the release, metadata inventory, scope, resources and unused output and explicitly approve activation for the exact run before creating this file. Keep both approval flags bound to that decision. Review timestamps are provenance, with no expiry or clock diagnostic. Do not share the file in Git or chat.

## Submit and monitor only after exact owner authorization

```bash
test -r "$FOLD3_APPROVAL_FILE"
test ! -e "$FOLD3_RUN_DIR"
job_id="$(qsub -v FOLD3_PYTHON,FOLD3_ARCHIVE,FOLD3_COMMIT,FOLD3_ARCHIVE_SHA,FOLD3_MANIFEST_SHA,FOLD3_INDEX_SHA,FOLD3_DATASET_ROOT,FOLD3_PROJECT_ROOT,FOLD3_LUSTRE_MOUNT,FOLD3_RUN_DIR,FOLD3_RUN_ID,FOLD3_APPROVAL_FILE,FOLD3_INVENTORY_SHA hpc/jobs/phase66_fold3_confirmation_v1.pbs)"
printf '%s\n' "$job_id"
qstat -f "$job_id"
```

Once the adapter claims the output, monitor `tail -f "$FOLD3_RUN_DIR/application.log"`. Preclaim failures appear in PBS job output. Accept completion only when the direct log has `PHASE66_FOLD3_CONFIRMATION_COMPLETE`, `exit_status` contains 0, and `verification.json` identifies the exact run, release, scope and matching confirmation SHA256. Check the scheduler exit status independently. No automatic resubmission. Keep logs, approval, actual paths and private evidence local.
