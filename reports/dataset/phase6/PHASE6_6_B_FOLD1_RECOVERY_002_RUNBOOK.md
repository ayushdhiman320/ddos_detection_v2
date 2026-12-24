# Phase 6.6 Fold 1 recovery run `phase66_b_fold1_acquisition_002`

The owner explicitly approved one controlled PBS retry under existing authorized college HPC access, provided current cluster policies permit resubmission, no administrative prohibition is known, and live preflight passes. The prior individual clearance requirement was a project precaution. The operator confirms the applicable policy and honors any scheduler restrictions and administrative instructions. If policy is unclear, stop until it can be confirmed. Job `54060.mgmt01` ended after an administrator deletion request. The reason remains unknown. Preserve the entire `_001` stage, approval, submission claim, output directory and logs. The retry starts from pass 1. If an administrator terminates `_002`, pause all further submissions for this workflow until the situation is clarified.

The original D074 ZIP and freeze grant are reused by digest. The retry uses the same seven November files, 20,000-row chunks, two passes of 20,364,525 routed rows per pass and 5,144 eligible fit rows. PBS requests one CPU, 8 GiB, eight hours, no GPU, in `workq`. Effective filesystem and user-quota headroom must each support at least 1 GiB. The retry launcher lives outside the extracted release. The unchanged archived wrapper independently verifies the actual allocation, storage and approvals before loading any CSV.

## 1. Windows PowerShell — stage the exact files

```powershell
Set-Location 'E:\ddos_detection_v2'
$release = 'phase66_b_production_activation_v1'
$stage = 'phase66_b_fold1_operator_v2'
$zip = "hpc\transfers\$release\$release.zip"
$freeze = 'hpc\authorization\phase66_b_operational_freeze_v1.json'
$baseHelper = 'scripts\prepare_phase66_b_fold1_approval.py'
$helper = 'scripts\prepare_phase66_b_fold1_recovery.py'
$launcher = 'hpc\jobs\phase66_b_fold1_recovery_002.pbs'
$freezeSha = ((Get-Content "$freeze.sha256" -Raw).Trim() -split '\s+')[0]
$expected = @{
    $zip = '9c21f38e3a937d763a073fc4e355e187a471d52f5f87da1c144efd12f1278b85'
    $baseHelper = 'c27821cd1254c097cd7e697b51eb66d7a40852e0bc6b238ef46e1975eceea541'
    $helper = '2848977ece5c4844abd10726593be73983840d51dd03386224c59abbdf06f650'
    $launcher = '13319d8ed85ec645b06bfdd99652a0382af8225eccd1889bb6341e6f90e09288'
    $freeze = $freezeSha
}
foreach ($file in $expected.Keys) {
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $file -ErrorAction Stop).Hash -ne $expected[$file]) {
        throw "Digest differs for $file"
    }
}
$target = Read-Host 'Authorized HPC SSH alias or user@host'
ssh $target "umask 077 && mkdir -m 700 -- $stage"
if ($LASTEXITCODE -ne 0) { throw 'Private retry stage was not created. Preserve any existing stage.' }
scp $zip "$zip.sha256" $freeze $baseHelper $helper $launcher "${target}:$stage/"
if ($LASTEXITCODE -ne 0) { throw 'Transfer failed. Inspect the retry stage before continuing.' }
Write-Output "Trusted private freeze SHA256 for the HPC prompt: $freezeSha"
```

## 2. HPC Bash — check current policy, verify bytes and prepare the private approval

Use a Bash shell. Confirm that current cluster policy permits ordinary PBS resubmission and that you know of no administrative prohibition. Use the actual identity of the person recording the owner decision and its verified transcription time in UTC. Keep these values private and use a trustworthy time source given the previously observed HPC clock discrepancy. The dataset check is limited to the seven November files' metadata. An existing approval, claim, job receipt or output requires manual review.

```bash
set -euo pipefail
umask 077
stage="$(realpath -e -- "$HOME")/phase66_b_fold1_operator_v2"
[[ -d "$stage" && ! -L "$stage" && -O "$stage" && "$(stat -c %a -- "$stage")" == 700 ]]
cd "$stage"
release=phase66_b_production_activation_v1
launcher="$stage/phase66_b_fold1_recovery_002.pbs"
helper="$stage/prepare_phase66_b_fold1_recovery.py"
export B_ACT_ARCHIVE="$stage/$release.zip"
export B_ACT_COMMIT=5175b0bb27ff4d0c230be5d8c19e300640740388
export B_ACT_ARCHIVE_SHA=9c21f38e3a937d763a073fc4e355e187a471d52f5f87da1c144efd12f1278b85
export B_ACT_MANIFEST_SHA=2608eb8f52485f77c49d5966daaa660a3a5ef532a5f217bcf5f7a466d74c191f
export B_ACT_INDEX_SHA=95a068b8a0b7b4a76caccbd4ba1a460ef96e31ab9a0583344b921d0d29d39ff1
export B_ACT_FREEZE="$stage/phase66_b_operational_freeze_v1.json"
chmod 600 "$B_ACT_FREEZE"
read -r -p 'Trusted private freeze SHA256 printed on Windows: ' B_ACT_FREEZE_SHA
[[ "$B_ACT_FREEZE_SHA" =~ ^[0-9a-f]{64}$ ]]
printf '%s  %s\n' "$B_ACT_ARCHIVE_SHA" "$B_ACT_ARCHIVE" "$B_ACT_FREEZE_SHA" "$B_ACT_FREEZE" \
  c27821cd1254c097cd7e697b51eb66d7a40852e0bc6b238ef46e1975eceea541 prepare_phase66_b_fold1_approval.py \
  2848977ece5c4844abd10726593be73983840d51dd03386224c59abbdf06f650 "$helper" \
  13319d8ed85ec645b06bfdd99652a0382af8225eccd1889bb6341e6f90e09288 "$launcher" | sha256sum -c -
sha256sum -c "$release.zip.sha256"
[[ ! -e "$stage/$release" && ! -L "$stage/$release" ]]
unzip -q "$B_ACT_ARCHIVE" -d "$stage"
cd "$stage/$release"
printf '%s  %s\n' "$B_ACT_MANIFEST_SHA" phase6_release_manifest.json "$B_ACT_INDEX_SHA" phase6_release.sha256 | sha256sum -c -
sha256sum -c phase6_release.sha256
bash -n "$launcher"
bash -n hpc/jobs/phase66_b_activation_v1.pbs

read -r -p 'Current policy permits resubmission and no administrative prohibition is known. Type yes to confirm: ' policy_confirmed
[[ "$policy_confirmed" == yes ]]
read -r -p 'Person transcribing the owner decision: ' reviewer
read -r -p 'Verified UTC transcription time (YYYY-MM-DDTHH:MM:SSZ): ' reviewed_at
[[ -n "$reviewer" ]]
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
export B_ACT_FOLD=1 B_ACT_RUN_ID=phase66_b_fold1_acquisition_002
export B_ACT_OUT="$B_ACT_PROJECT_ROOT/artifacts/phase66_b/$B_ACT_RUN_ID"
export B_ACT_APPROVAL="$stage/$B_ACT_RUN_ID.json"
test -d "$B_ACT_PROJECT_ROOT/artifacts/phase66_b"
[[ ! -e "$B_ACT_OUT" && ! -L "$B_ACT_OUT" ]]
unset PYTHONPYCACHEPREFIX
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
cli=scripts/run_phase66_b_activation.py
release_args=(--archive "$B_ACT_ARCHIVE" --commit "$B_ACT_COMMIT" --archive-sha "$B_ACT_ARCHIVE_SHA" --manifest-sha "$B_ACT_MANIFEST_SHA" --index-sha "$B_ACT_INDEX_SHA")
"$B_ACT_PYTHON" -B "$cli" --verify-release "${release_args[@]}"
qstat -Qf workq
B_ACT_INVENTORY_SHA=$("$B_ACT_PYTHON" -B "$cli" --inventory-metadata "${release_args[@]}" --dataset-root "$B_ACT_DATASET_ROOT")
[[ "$B_ACT_INVENTORY_SHA" =~ ^[0-9a-f]{64}$ ]]
B_ACT_APPROVAL_SHA=$("$B_ACT_PYTHON" -B "$helper" \
  --project-root "$B_ACT_PROJECT_ROOT" --dataset-root "$B_ACT_DATASET_ROOT" --lustre-mount "$B_ACT_MOUNT" \
  --freeze-sha "$B_ACT_FREEZE_SHA" --source-metadata-sha "$B_ACT_INVENTORY_SHA" \
  --confirm-resubmission-permitted --reviewed-by "$reviewer" --reviewed-at-utc "$reviewed_at")
[[ "$B_ACT_APPROVAL_SHA" =~ ^[0-9a-f]{64}$ ]]
export B_ACT_PYTHON B_ACT_PROJECT_ROOT B_ACT_DATASET_ROOT B_ACT_MOUNT B_ACT_FREEZE_SHA B_ACT_INVENTORY_SHA B_ACT_APPROVAL_SHA
printf '%s  %s\n' "$B_ACT_APPROVAL_SHA" "$B_ACT_APPROVAL" | sha256sum -c -
```

## 3. HPC Bash — optional manual submission after successful preflight

Run this block only once, in the same shell, after the policy check and successful live preflight above. Reconfirm policy before submitting if circumstances have changed. The claim is created immediately before `qsub` and stays in place on any error or interruption. Check PBS if the submission outcome is ambiguous. Keep the claim and stop if the job is rejected or administratively terminated. An administrator termination requires clarification before any further submissions.

```bash
[[ "$PWD" == "$stage/$release" && "$B_ACT_RUN_ID" == phase66_b_fold1_acquisition_002 ]]
for path in "$B_ACT_OUT" "$stage/fold1_job_id.txt" "$stage/fold1_pbs_stageout.log" \
    "$stage/fold1_application_direct.log" "$stage/fold1_submit.stderr"; do
  [[ ! -e "$path" && ! -L "$path" ]]
done
printf '%s  %s\n' "$B_ACT_APPROVAL_SHA" "$B_ACT_APPROVAL" \
  13319d8ed85ec645b06bfdd99652a0382af8225eccd1889bb6341e6f90e09288 "$launcher" | sha256sum -c -
mkdir -m 700 -- "$stage/fold1_submission_claim"
job=$(qsub -o "$stage/fold1_pbs_stageout.log" \
  -v B_ACT_PYTHON,B_ACT_ARCHIVE,B_ACT_COMMIT,B_ACT_ARCHIVE_SHA,B_ACT_MANIFEST_SHA,B_ACT_INDEX_SHA,B_ACT_FOLD,B_ACT_RUN_ID,B_ACT_DATASET_ROOT,B_ACT_PROJECT_ROOT,B_ACT_OUT,B_ACT_MOUNT,B_ACT_FREEZE,B_ACT_FREEZE_SHA,B_ACT_APPROVAL,B_ACT_APPROVAL_SHA,B_ACT_INVENTORY_SHA \
  "$launcher" 2>"$stage/fold1_submit.stderr")
[[ "$job" =~ ^[0-9]+(\.[A-Za-z0-9._-]+)?$ ]]
(set -o noclobber; printf '%s\n' "$job" > "$stage/fold1_job_id.txt")
qstat -f "$job"
```

The direct log is owner-only and exclusively opened on shared storage at job start. Use `tail -f "$stage/fold1_application_direct.log"` after the job starts. It records the job/run, host and start time before executing the archived wrapper. Progress already written to shared storage does not depend on PBS stageout. An external kill can prevent final markers. Preserve the separate scheduler, stageout, submission and direct logs in that case.

## 4. HPC Bash — verify and return evidence

After the job ends, capture final scheduler history before interpreting application output. Use the same shell and keep the full logs even if any check fails.

```bash
job=$(cat "$stage/fold1_job_id.txt")
qstat -fx "$job" | (set -o noclobber; cat > "$stage/fold1_pbs_final.log")
grep -Eq '^[[:space:]]*Exit_status = 0[[:space:]]*$' "$stage/fold1_pbs_final.log"
grep -Fq "B_RECOVERY_JOB=$job run=$B_ACT_RUN_ID " "$stage/fold1_application_direct.log"
grep -q '^B_ACQUISITION_EXIT=0 ' "$stage/fold1_application_direct.log"
grep -q '^B_PRODUCTION_ACQUISITION_COMPLETE ' "$stage/fold1_application_direct.log"
test -f "$B_ACT_OUT/bundle/COMPLETE"
read -r bundle_sha inventory_sha < <("$B_ACT_PYTHON" -B -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["source_passes"] == 2; print(d["bundle_sha256"],d["inventory_sha256"])' "$B_ACT_OUT/execution.json")
[[ "$bundle_sha" =~ ^[0-9a-f]{64}$ && "$inventory_sha" =~ ^[0-9a-f]{64}$ ]]
run_args=(--fold 1 --run-id "$B_ACT_RUN_ID" --dataset-root "$B_ACT_DATASET_ROOT" --project-root "$B_ACT_PROJECT_ROOT"
  --output-dir "$B_ACT_OUT" --lustre-mount "$B_ACT_MOUNT" --freeze-path "$B_ACT_FREEZE" --freeze-sha256 "$B_ACT_FREEZE_SHA"
  --approval-path "$B_ACT_APPROVAL" --approval-sha256 "$B_ACT_APPROVAL_SHA" --source-metadata-sha256 "$B_ACT_INVENTORY_SHA")
(
  set -e
  for model in ML1 ML2 ML3; do
    "$B_ACT_PYTHON" -B "$cli" --verify-artifact "${release_args[@]}" "${run_args[@]}" \
      --model "$model" --bundle-sha256 "$bundle_sha" --inventory-sha256 "$inventory_sha"
  done
) | (set -o noclobber; cat > "$stage/fold1_artifact_checks.log")
test "$(grep -c '^B_PRODUCTION_ARTIFACT=PASS$' "$stage/fold1_artifact_checks.log")" -eq 3
name="$B_ACT_RUN_ID.tar.gz"
stage_logs=(fold1_job_id.txt fold1_pbs_final.log fold1_application_direct.log fold1_artifact_checks.log fold1_submit.stderr)
if [[ -f "$stage/fold1_pbs_stageout.log" ]]; then stage_logs+=(fold1_pbs_stageout.log); fi
(set -o noclobber; tar -czf - -C "$B_ACT_OUT" execution.json bundle -C "$stage" "${stage_logs[@]}" > "$stage/$name")
(cd "$stage"; set -o noclobber; sha256sum "$name" > "$name.sha256")
```

Download the evidence in Windows PowerShell. It contains private run metadata and stays outside Git.

```powershell
Set-Location 'E:\ddos_detection_v2'
$target = Read-Host 'Authorized HPC SSH alias or user@host'
$name = 'phase66_b_fold1_acquisition_002.tar.gz'
$dest = 'hpc\results\phase6'
New-Item -ItemType Directory -Force -Path $dest | Out-Null
if ((Test-Path "$dest\$name") -or (Test-Path "$dest\$name.sha256")) { throw 'Evidence already exists locally' }
scp "${target}:phase66_b_fold1_operator_v2/$name" "${target}:phase66_b_fold1_operator_v2/$name.sha256" $dest
if ($LASTEXITCODE -ne 0) { throw 'Evidence download failed' }
$expected = ((Get-Content "$dest\$name.sha256" -Raw).Trim() -split '\s+')[0]
if ((Get-FileHash -Algorithm SHA256 "$dest\$name").Hash -ne $expected) { throw 'Returned evidence digest differs' }
```

Independent acceptance requires both-pass support conservation, exact run identity, all three model checksums, the bundle completion marker and scheduler/application evidence. Fold 2 and Fold 3 remain separately gated.

## Targeted preparation verification

The launcher and D074 release retain their previous verification. The generated launcher check rejected the old run ID and a missing claim, captured stdout and stderr directly, propagated a nonzero application exit, and protected existing log bytes. The previous in-memory binding check accepted the retry-shaped fixture for `_002` and rejected it for `_001`. The revised helper requires the operator's policy confirmation and records the owner's single-retry approval. Live policy confirmation, allocation, Lustre quota, private approval creation and submission remain operator-side steps.

The revised helper compiled locally. Its CLI rejected an absent confirmation and the retired clearance argument. A supplied confirmation reached the expected Linux guard on Windows. The helper digest matched both transfer checks and all five PowerShell and Bash blocks parsed. The previously accepted tests were not rerun.
