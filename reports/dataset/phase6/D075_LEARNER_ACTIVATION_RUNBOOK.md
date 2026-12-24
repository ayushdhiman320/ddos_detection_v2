# D075 learner activation candidate runbook

The candidate is for an explicitly approved bounded binary pilot. There is no approved real learner job yet. Target verification uses only generated fixtures. The separate Phase 6.6 Fold 1 submission is outside this procedure. The [execution review](D075_EXECUTION_READINESS.md) lists the required approvals and resource bounds.

## 1. Windows PowerShell transfer

```powershell
Set-Location 'E:\ddos_detection_v2'
$name = 'd075_learner_activation_candidate_v1'
$folder = "hpc\transfers\$name"
$zip = "$folder\$name.zip"
$receipt = Get-Content "$folder\release_receipt.json" -Raw | ConvertFrom-Json
if ((Get-FileHash -Algorithm SHA256 $zip).Hash -ne $receipt.archive_sha256) { throw 'Archive digest differs' }
$target = Read-Host 'Authorized HPC SSH alias'
ssh $target 'umask 077 && mkdir -m 700 d075_learner_candidate_v1'
if ($LASTEXITCODE) { throw 'Stop and inspect the existing stage' }
scp $zip "$zip.sha256" "$folder\release_receipt.json" "${target}:d075_learner_candidate_v1/"
if ($LASTEXITCODE) { throw 'Transfer failed' }
$receipt | Select-Object commit,archive_sha256,manifest_sha256,file_index_sha256
```

Compare the values with the [candidate identity recorded in Git](d075_learner_activation_candidate_v1_receipt.json) before proceeding.

## 2. HPC Bash target verification on permitted CPU resources

```bash
set -euo pipefail
umask 077
stage="$(realpath -e "$HOME")/d075_learner_candidate_v1"
name=d075_learner_activation_candidate_v1
cd "$stage"
export D075_ARCHIVE="$stage/$name.zip"
read -r -p 'Candidate source commit: ' D075_COMMIT
read -r -p 'Candidate ZIP SHA256: ' D075_ARCHIVE_SHA
read -r -p 'Candidate manifest SHA256: ' D075_MANIFEST_SHA
read -r -p 'Candidate file index SHA256: ' D075_INDEX_SHA
read -r -p 'Verified ddos_env Python executable: ' D075_PYTHON
D075_PYTHON=$(realpath -e "$D075_PYTHON")
export D075_COMMIT D075_ARCHIVE_SHA D075_MANIFEST_SHA D075_INDEX_SHA D075_PYTHON
printf '%s  %s\n' "$D075_ARCHIVE_SHA" "$D075_ARCHIVE" | sha256sum -c -
sha256sum -c "$name.zip.sha256"
test ! -e "$stage/$name"
unzip -q "$D075_ARCHIVE" -d "$stage"
cd "$stage/$name"
printf '%s  %s\n' "$D075_MANIFEST_SHA" phase6_release_manifest.json "$D075_INDEX_SHA" phase6_release.sha256 | sha256sum -c -
sha256sum -c phase6_release.sha256
export PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES=''
export PYTHONPATH="$PWD/src:$PWD/scripts:$PWD/tests/d075"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
cli() {
  "$D075_PYTHON" -B scripts/run_d075_learner_activation.py --archive "$D075_ARCHIVE" \
    --commit "$D075_COMMIT" --archive-sha "$D075_ARCHIVE_SHA" --manifest-sha "$D075_MANIFEST_SHA" \
    --index-sha "$D075_INDEX_SHA" "$@"
}
test ! -e "$stage/target_tests.log"
bash -n hpc/jobs/d075_learner_activation.pbs
cli --verify-release | grep -F '"target_versions_match": true'
"$D075_PYTHON" -B -m unittest test_learner_activation -v 2>&1 | tee "$stage/target_tests.log"
cli --verify-release | grep -F '"target_versions_match": true'
(cd "$stage"; sha256sum target_tests.log > target_tests.log.sha256)
```

Acceptance requires the exact release on both checks, target version match and all three generated tests passing. This target verification procedure itself must run only in an operator-authorized CPU context under cluster policy. No real requests, private records or CSVs are used.

## 3. Prepare all nine requests once all inputs have been independently reviewed

Use the same shell after target acceptance. Prepare an owner-only file `$stage/inventory.json` with the following fields. Use canonical absolute paths and values taken from accepted evidence. The fold evidence is a projection of the completed D074 bundle and verified acquisition records. Obtain the stat digest from the exact acquisition record that was accepted. Do not calculate new values from source CSV contents.

| JSON location | Value |
| --- | --- |
| `learner_release` | Object with `release_id`, `commit`, `archive_sha256`, `manifest_sha256`, `file_index_sha256` from the reviewed release receipt |
| `source_root`, `result_root`, `lustre_mount` | Canonical separate November dataset parent, project-owned learner result root and its Lustre mount |
| `folds` | Object with keys `"1"`, `"2"`, `"3"` |
| Each fold | `bundle_sha256`, `source_inventory_sha256`, `acquisition_approval_sha256`, `source_metadata_sha256`, and `models` |
| Each `models` object | Keys `ML1`, `ML2`, `ML3`. Each value contains `artifact_path` and `artifact_sha256` |

```bash
chmod 600 "$stage/inventory.json"
unit_root="$stage/units"
"$D075_PYTHON" -B scripts/plan_d075_learner_units.py --archive "$D075_ARCHIVE" \
  --inventory "$stage/inventory.json" --output "$unit_root"
for unit in "$unit_root"/d075_pilot_*_001; do
  (set -o noclobber; cli --binding --unit "$unit" > "$unit/review.json")
done
```

Each `review.json` contains the exact binding and an **unaccepted** receipt template. Its successful-status fields describe the required evidence. Have the independent reviewer verify actual D074 evidence before recording `acquisition_acceptance.json` with the two acceptance flags set true. Create `learner_approval.json` only after explicit pilot run approval, with the exact `binding` fields plus `owner_approved: true`, the real `decision_reference`, `reviewed_by`, and actual UTC `reviewed_at_utc`. Record those fields privately. Keep each approval and receipt mode 0600. Their sidecars contain the bare SHA256 digest. Do not stage private files in Git.

## 4. Manual wave review and submission after explicit approval only

Use at most two units across active waves. Check live PBS capacity, actual storage/quota and existing learner jobs before opening a wave. Wait for the current wave to finish before opening another one. Start with the primary-fold units you can support. Set the exact approved names from the planner. The commands below use a two-unit example. Substitute only separately approved units.

```bash
qstat -u "$(id -un)"
qstat -Qf workq
wave=(d075_pilot_ml1_fold2_001 d075_pilot_ml2_fold2_001)
read -r -p 'Confirmed live CPU slots available to this wave: ' cpus
read -r -p 'Confirmed live GiB RAM available to this wave: ' ram
wave_args=()
for run in "${wave[@]}"; do
  unit="$unit_root/$run"
  chmod 600 "$unit/learner_approval.json" "$unit/acquisition_acceptance.json"
  for stem in learner_approval acquisition_acceptance; do
    if [[ ! -e "$unit/$stem.sha256" && ! -L "$unit/$stem.sha256" ]]; then
      (set -o noclobber; sha256sum "$unit/$stem.json" | cut -d ' ' -f 1 > "$unit/$stem.sha256")
    fi
  done
  cli --preflight --unit "$unit"
  wave_args+=(--unit "$unit")
done
cli --wave-plan --cpus "$cpus" --ram-gib "$ram" "${wave_args[@]}"
```

Proceed only if the review returns one wave and it matches your current approved capacity. Create each project-owned result parent from its exact request and leave the run leaf absent. The bind-only preflight above verifies approvals and artifacts without reading source data. The worker repeats the resource, quota and independent metadata checks before reading CSV headers.

```bash
for run in "${wave[@]}"; do
  export D075_UNIT="$unit_root/$run"
  model=$("$D075_PYTHON" -B -c 'import json,sys; print(json.load(open(sys.argv[1]))["model"])' "$D075_UNIT/request.json")
  parent=$("$D075_PYTHON" -B -c 'import json,sys; from pathlib import Path; print(Path(json.load(open(sys.argv[1]))["output_dir"]).parent)' "$D075_UNIT/request.json")
  mkdir -p -- "$parent"
  case "$model" in
    ML1) spec=1:ncpus=1:mem=8gb; wall=02:00:00 ;;
    ML2|ML3) spec=1:ncpus=4:mem=16gb; wall=04:00:00 ;;
    *) exit 1 ;;
  esac
  test ! -e "$D075_UNIT/job_id.txt"
  test ! -e "$D075_UNIT/application.log"
  mkdir -m 700 "$D075_UNIT/submission_claim"
  job=$(qsub -l "select=$spec" -l "walltime=$wall" -o "$D075_UNIT/pbs_stageout.log" \
    -v D075_UNIT,D075_PYTHON,D075_ARCHIVE,D075_COMMIT,D075_ARCHIVE_SHA,D075_MANIFEST_SHA,D075_INDEX_SHA \
    hpc/jobs/d075_learner_activation.pbs)
  [[ "$job" =~ ^[0-9]+(\.[A-Za-z0-9._-]+)?$ ]]
  (set -o noclobber; printf '%s\n' "$job" > "$D075_UNIT/job_id.txt")
done
```

The claim stays in place if submission is ambiguous, fails, or the job fails. Check PBS and direct logs before taking any further action. A unit never depends on another unit's output.

## 5. Evidence checks after completion

```bash
for run in "${wave[@]}"; do
  unit="$unit_root/$run"
  job=$(cat "$unit/job_id.txt")
  (set -o noclobber; qstat -fx "$job" > "$unit/pbs_final.log")
  grep -Eq '^[[:space:]]*Exit_status = 0[[:space:]]*$' "$unit/pbs_final.log"
  grep -F "D075_LEARNER_JOB=$job " "$unit/application.log"
  grep -q '^D075_LEARNER_EXIT=0 ' "$unit/application.log"
  (set -o noclobber; cli --verify-result --unit "$unit" > "$unit/verified_result.json")
done
```

Return the result JSON, `COMPLETE`, checksummed checkpoint, scheduler status and direct log through private storage for independent review. Retain them under their exact model/fold/run IDs. Compare the three same-fold sample and validation cohort digests before comparing model performance. Use the existing D040 fold aggregation only after the corresponding independently verified results exist. Keep Fold 1 separate and use the unweighted Fold 2/3 mean. Evidence contains private provenance and stays outside the public repository.
