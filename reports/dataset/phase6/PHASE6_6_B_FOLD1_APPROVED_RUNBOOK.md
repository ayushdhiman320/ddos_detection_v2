# Phase 6.6 operational freeze and approved Fold 1 acquisition

**Original run ended unsuccessfully.** The scheduler trace confirms a delete request followed by `TermJob`. The administrator's reason remains unknown. Preserve the original submission claim, private approvals, empty output directory and diagnostic evidence. The execution commands below belong to the original one-run authorization. See the [recovery proposal](D075_INTEGRATION_CHECKPOINT.md#fold-1-termination-and-review-only-recovery) for the proposed successor run and approval conditions.

The owner explicitly accepted the verified production activation target evidence, the operational freeze specification at `fb15c2c7e4f1ce7b74822db0803062d3da7d3b94`, and the immutable `phase66_b_production_activation_v1` ZIP. The owner approved one Fold 1 job after the exact identity, live stat inventory, resource and quota checks. The public [freeze specification](phase66_b_operational_freeze_review_v1/operational_freeze_spec_v1.json) SHA256 is `519e783cf2bf1fcad756d6546f20867aef80104f9dabe7f4b72cd2419d5377ce`. The [Fold 1 proposal](phase66_b_operational_freeze_review_v1/fold_1_run_proposal_v1.json) SHA256 is `13afdbcd4f76b95621fa2c3b3b0316310058b860383975f8af54fc2772d654dc`.

The exact private freeze record and sidecar were prepared locally under ignored `hpc/authorization/`. The reviewer field identifies the explicit owner approval in the conversation. The UTC timestamp records when that approval was transcribed. The private Fold 1 record is prepared on HPC by the command below using the real canonical paths and the stat-only source digest. Those values are target-dependent. The helper is external to the immutable release tree. It exclusively writes the one approved Fold 1 record, checks it with the packaged CLI preflight and exits. It imports the exact reviewed release, does not read CSV contents and has no submission command.

## 1. Windows PowerShell — transfer the approved inputs

Run this block on your Windows machine from the repository. Use the authorized SSH target you already use for the cluster. The remote directory is private and versioned. If it exists from a prior attempt, verify its contents before sending anything there again.

```powershell
Set-Location 'E:\ddos_detection_v2'
$release = 'phase66_b_production_activation_v1'
$stage = 'phase66_b_fold1_operator_v1'
$zip = "hpc\transfers\$release\$release.zip"
$grant = 'hpc\authorization\phase66_b_operational_freeze_v1.json'
$helper = 'scripts\prepare_phase66_b_fold1_approval.py'
$zipExpected = '9c21f38e3a937d763a073fc4e355e187a471d52f5f87da1c144efd12f1278b85'
$helperExpected = 'c27821cd1254c097cd7e697b51eb66d7a40852e0bc6b238ef46e1975eceea541'
$freezeExpected = ((Get-Content "$grant.sha256" -Raw).Trim() -split '\s+')[0]
if ((Get-FileHash -Algorithm SHA256 $zip).Hash.ToLowerInvariant() -ne $zipExpected) { throw 'Activation ZIP digest differs' }
if ((Get-FileHash -Algorithm SHA256 $helper).Hash.ToLowerInvariant() -ne $helperExpected) { throw 'Operator helper digest differs' }
if ((Get-FileHash -Algorithm SHA256 $grant).Hash.ToLowerInvariant() -ne $freezeExpected) { throw 'Private freeze grant digest differs' }
$target = Read-Host 'Authorized HPC SSH alias or user@host'
ssh $target "umask 077 && mkdir -m 700 -- $stage"
if ($LASTEXITCODE -ne 0) { throw 'Private HPC stage was not created' }
scp $zip "$zip.sha256" $grant "$grant.sha256" $helper "${target}:$stage/"
if ($LASTEXITCODE -ne 0) { throw 'Transfer failed' }
Write-Output "Trusted private freeze SHA256 for the HPC prompt: $freezeExpected"
```

## 2. HPC Bash — verify bytes, stat inventory and quota, then bind Fold 1

Run from a Linux shell on HPC. Enter the existing producer executable for Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4, plus the existing canonical dataset root, project root and Lustre mount. The dataset root is the parent of the capture group folders. The stat probe enumerates only the seven November files and does not open their contents. The helper requires current numeric filesystem and per-user quota headroom before writing the owner-only run record. The submitted job will repeat the independent resource, quota, authorization and source checks before any CSV header is opened.

```bash
set -euo pipefail
umask 077
stage=$(realpath -e -- "$HOME/phase66_b_fold1_operator_v1")
cd "$stage"
release=phase66_b_production_activation_v1
export B_ACT_ARCHIVE="$stage/$release.zip"
export B_ACT_COMMIT=5175b0bb27ff4d0c230be5d8c19e300640740388
export B_ACT_ARCHIVE_SHA=9c21f38e3a937d763a073fc4e355e187a471d52f5f87da1c144efd12f1278b85
export B_ACT_MANIFEST_SHA=2608eb8f52485f77c49d5966daaa660a3a5ef532a5f217bcf5f7a466d74c191f
export B_ACT_INDEX_SHA=95a068b8a0b7b4a76caccbd4ba1a460ef96e31ab9a0583344b921d0d29d39ff1
helper="$stage/prepare_phase66_b_fold1_approval.py"
helper_sha=c27821cd1254c097cd7e697b51eb66d7a40852e0bc6b238ef46e1975eceea541
export B_ACT_FREEZE="$stage/phase66_b_operational_freeze_v1.json"
chmod 600 "$B_ACT_FREEZE"
read -r -p 'Trusted private freeze SHA256 printed on Windows: ' B_ACT_FREEZE_SHA
[[ "$B_ACT_FREEZE_SHA" =~ ^[0-9a-f]{64}$ ]]
printf '%s  %s\n' "$B_ACT_ARCHIVE_SHA" "$B_ACT_ARCHIVE" "$helper_sha" "$helper" "$B_ACT_FREEZE_SHA" "$B_ACT_FREEZE" | sha256sum -c -
sha256sum -c "$release.zip.sha256" phase66_b_operational_freeze_v1.json.sha256
test ! -e "$stage/$release"
unzip -q "$B_ACT_ARCHIVE" -d "$stage"
cd "$stage/$release"
printf '%s  %s\n' "$B_ACT_MANIFEST_SHA" phase6_release_manifest.json "$B_ACT_INDEX_SHA" phase6_release.sha256 | sha256sum -c -
sha256sum -c phase6_release.sha256
read -r -p 'Existing pandas1.5.3 Python executable: ' B_ACT_PYTHON
read -r -p 'Existing dataset root: ' B_ACT_DATASET_ROOT
read -r -p 'Existing project root: ' B_ACT_PROJECT_ROOT
read -r -p 'Lustre mount for project output: ' B_ACT_MOUNT
B_ACT_PYTHON=$(realpath -e -- "$B_ACT_PYTHON")
B_ACT_DATASET_ROOT=$(realpath -e -- "$B_ACT_DATASET_ROOT")
B_ACT_PROJECT_ROOT=$(realpath -e -- "$B_ACT_PROJECT_ROOT")
B_ACT_MOUNT=$(realpath -e -- "$B_ACT_MOUNT")
test -x "$B_ACT_PYTHON"
[[ "$B_ACT_DATASET_ROOT/" != "$B_ACT_PROJECT_ROOT/"* && "$B_ACT_PROJECT_ROOT/" != "$B_ACT_DATASET_ROOT/"* ]]
export B_ACT_FOLD=1 B_ACT_RUN_ID=phase66_b_fold1_acquisition_001
export B_ACT_OUT="$B_ACT_PROJECT_ROOT/artifacts/phase66_b/$B_ACT_RUN_ID"
export B_ACT_APPROVAL="$stage/$B_ACT_RUN_ID.json"
mkdir -p -- "$B_ACT_PROJECT_ROOT/artifacts/phase66_b"
test ! -e "$B_ACT_OUT"
test ! -e "$B_ACT_APPROVAL"
unset PYTHONPYCACHEPREFIX
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
cli=scripts/run_phase66_b_activation.py
release_args=(--archive "$B_ACT_ARCHIVE" --commit "$B_ACT_COMMIT" --archive-sha "$B_ACT_ARCHIVE_SHA" --manifest-sha "$B_ACT_MANIFEST_SHA" --index-sha "$B_ACT_INDEX_SHA")
"$B_ACT_PYTHON" -B "$cli" --verify-release "${release_args[@]}"
bash -n hpc/jobs/phase66_b_activation_v1.pbs
qstat -Qf workq
B_ACT_INVENTORY_SHA=$("$B_ACT_PYTHON" -B "$cli" --inventory-metadata "${release_args[@]}" --dataset-root "$B_ACT_DATASET_ROOT")
[[ "$B_ACT_INVENTORY_SHA" =~ ^[0-9a-f]{64}$ ]]
B_ACT_APPROVAL_SHA=$("$B_ACT_PYTHON" -B "$helper" --release-root "$PWD" --archive "$B_ACT_ARCHIVE" \
  --project-root "$B_ACT_PROJECT_ROOT" --dataset-root "$B_ACT_DATASET_ROOT" --lustre-mount "$B_ACT_MOUNT" \
  --freeze-path "$B_ACT_FREEZE" --freeze-sha "$B_ACT_FREEZE_SHA" --approval-path "$B_ACT_APPROVAL" \
  --source-metadata-sha "$B_ACT_INVENTORY_SHA")
[[ "$B_ACT_APPROVAL_SHA" =~ ^[0-9a-f]{64}$ ]]
export B_ACT_PYTHON B_ACT_PROJECT_ROOT B_ACT_DATASET_ROOT B_ACT_MOUNT B_ACT_FREEZE_SHA B_ACT_INVENTORY_SHA B_ACT_APPROVAL_SHA
printf '%s  %s\n' "$B_ACT_APPROVAL_SHA" "$B_ACT_APPROVAL" | sha256sum -c -
```

## 3. HPC Bash — submit exactly one approved job

Use the same shell after the preceding block passes and `workq` is enabled and started. The wrapper requests **one CPU, 8 GiB RAM, eight hours, zero GPUs**, using 20,000-row chunks. It will check at least **1 GiB** of effective filesystem and per-user quota headroom. A current quota or resource mismatch stops it before source access. Keep the PBS application log outside the extracted release. Stageout into the extraction would change the strict release inventory.

```bash
test ! -e "$stage/fold1_job_id.txt"
test ! -e "$stage/fold1_pbs_application.log"
test ! -e "$B_ACT_OUT"
mkdir -- "$stage/fold1_submission_claim"
job=$(qsub -o "$stage/fold1_pbs_application.log" \
  -v B_ACT_PYTHON,B_ACT_ARCHIVE,B_ACT_COMMIT,B_ACT_ARCHIVE_SHA,B_ACT_MANIFEST_SHA,B_ACT_INDEX_SHA,B_ACT_FOLD,B_ACT_RUN_ID,B_ACT_DATASET_ROOT,B_ACT_PROJECT_ROOT,B_ACT_OUT,B_ACT_MOUNT,B_ACT_FREEZE,B_ACT_FREEZE_SHA,B_ACT_APPROVAL,B_ACT_APPROVAL_SHA,B_ACT_INVENTORY_SHA \
  hpc/jobs/phase66_b_activation_v1.pbs)
printf '%s\n' "$job" > "$stage/fold1_job_id.txt"
qstat -f "$job"
```

If submission returns an ambiguous error or the connection drops, keep the exclusive submission claim and check your PBS jobs. A failed run or an existing output claim returns to owner review. The real acquisition target is **5,144 eligible fit rows** and **20,364,525 routed rows per pass**, two full passes. A healthy run publishes ML1 standard-scaled state and independently bound ML2/ML3 identity-scaled states. The 20–45 minute planning estimate excludes queue time and is subject to measurement on this run.

## 4. HPC Bash — verify completion and package the returned evidence

Use the same shell after completion. Retain final PBS status, the application log and the exact bundle. The production loader verifies the frozen support, checksums and exclusive completion for all three members without reopening the dataset. If final PBS status or a required log is missing, preserve what exists and flag the missing evidence for review.

```bash
job=$(cat "$stage/fold1_job_id.txt")
qstat -fx "$job" | tee "$stage/fold1_pbs_final.log"
grep -Eq '^[[:space:]]*Exit_status = 0[[:space:]]*$' "$stage/fold1_pbs_final.log"
grep -q '^B_ACQUISITION_EXIT=0 ' "$stage/fold1_pbs_application.log"
grep -q '^B_PRODUCTION_ACQUISITION_COMPLETE ' "$stage/fold1_pbs_application.log"
test -f "$B_ACT_OUT/bundle/COMPLETE"
read -r bundle_sha inventory_sha < <("$B_ACT_PYTHON" -B -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["source_passes"] == 2; print(d["bundle_sha256"],d["inventory_sha256"])' "$B_ACT_OUT/execution.json")
[[ "$bundle_sha" =~ ^[0-9a-f]{64}$ && "$inventory_sha" =~ ^[0-9a-f]{64}$ ]]
run_args=(--fold 1 --run-id "$B_ACT_RUN_ID" --dataset-root "$B_ACT_DATASET_ROOT" --project-root "$B_ACT_PROJECT_ROOT"
  --output-dir "$B_ACT_OUT" --lustre-mount "$B_ACT_MOUNT" --freeze-path "$B_ACT_FREEZE" --freeze-sha256 "$B_ACT_FREEZE_SHA"
  --approval-path "$B_ACT_APPROVAL" --approval-sha256 "$B_ACT_APPROVAL_SHA" --source-metadata-sha256 "$B_ACT_INVENTORY_SHA")
for model in ML1 ML2 ML3; do
  "$B_ACT_PYTHON" -B "$cli" --verify-artifact "${release_args[@]}" "${run_args[@]}" \
    --model "$model" --bundle-sha256 "$bundle_sha" --inventory-sha256 "$inventory_sha"
done | tee "$stage/fold1_artifact_checks.log"
test "$(grep -c '^B_PRODUCTION_ARTIFACT=PASS$' "$stage/fold1_artifact_checks.log")" -eq 3
name="$B_ACT_RUN_ID.tar.gz"
test ! -e "$stage/$name"
test ! -e "$stage/$name.sha256"
tar -czf "$stage/$name" -C "$B_ACT_OUT" execution.json bundle -C "$stage" \
  fold1_job_id.txt fold1_pbs_final.log fold1_pbs_application.log fold1_artifact_checks.log
(cd "$stage" && sha256sum "$name" > "$name.sha256")
```

Back in **Windows PowerShell**, download only the evidence archive and checksum sidecar. This archive contains private run context. Keep it in the ignored results directory for independent review.

```powershell
Set-Location 'E:\ddos_detection_v2'
$target = Read-Host 'Authorized HPC SSH alias or user@host'
$name = 'phase66_b_fold1_acquisition_001.tar.gz'
$dest = 'hpc\results\phase6'
New-Item -ItemType Directory -Force -Path $dest | Out-Null
if ((Test-Path "$dest\$name") -or (Test-Path "$dest\$name.sha256")) { throw 'Evidence already exists locally' }
scp "${target}:phase66_b_fold1_operator_v1/$name" "${target}:phase66_b_fold1_operator_v1/$name.sha256" $dest
if ($LASTEXITCODE -ne 0) { throw 'Evidence download failed' }
$expected = ((Get-Content "$dest\$name.sha256" -Raw).Trim() -split '\s+')[0]
if ((Get-FileHash -Algorithm SHA256 "$dest\$name").Hash.ToLowerInvariant() -ne $expected) { throw 'Returned evidence digest differs' }
```

Independent review will validate the evidence archive, PBS and application exit, exact activation and run identities, both-pass support and eligibility totals, model-bound artifact digests and completion marker. Preserve the private authorization bytes separately on HPC for a secure review if required.

## Fold 2 and Fold 3 preparation only

If Fold 1 production evidence is accepted and each later run receives separate approval, Folds 2 and 3 can share the read-only activation release with independent private approvals, PBS log paths and output claims. Their proposed outputs are `artifacts/phase66_b/phase66_b_fold2_acquisition_001` and `artifacts/phase66_b/phase66_b_fold3_acquisition_001`. Concurrent admission would require two available CPU slots, 16 GiB of total requested RAM and no GPUs. Reserve an estimated 100 MiB for both result bundles while keeping 1 GiB of effective quota and filesystem headroom available. Each job reads the same seven files twice, so reassess Lustre throughput, live quota and queue limits after Fold 1 before deciding whether to overlap them. No Fold 2 or Fold 3 approval record has been prepared.

ML1–ML3 preparation remains independent of the GPU binding blocker. The [50,000-row CPU pilot](phase66_b_operational_freeze_review_v1/ml_pilot_proposal_v1.json) remains a separate decision after production artifact verification. Phase 9, December, Protocol B, deployment and all training stay gated.
