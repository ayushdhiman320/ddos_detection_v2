# Phase 6.4 Fold 2 activation V2

D065 supersedes V1 operational instructions. Use the [V2 receipt](../reports/dataset/phase6/PHASE6_4_ACTIVATION_RECEIPT_v2.json). Obtain separate owner approval before executing a real run. There is no expiry, waiting period, or clock diagnostic prerequisite.

## 1. Transfer from Windows

~~~powershell
Set-Location (git rev-parse --show-toplevel)
$id = 'phase6_4_fold2_activation_v2'
$receipt = 'reports/dataset/phase6/PHASE6_4_ACTIVATION_RECEIPT_v2.json'
$r = Get-Content -Raw -LiteralPath $receipt | ConvertFrom-Json
$zip = "hpc/transfers/$id/$id.zip"
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant() -ne $r.archive_sha256) { throw 'Archive checksum mismatch' }
$endpoint = Read-Host 'Approved SSH endpoint (user@host)'
$inbox = Read-Host 'Existing project-owned HPC inbox'
scp $zip "$zip.sha256" $receipt "${endpoint}:${inbox}/"
if ($LASTEXITCODE -ne 0) { throw 'SCP failed' }
~~~

## 2. Verify the activation extraction on HPC

Use Bash. Enter the existing pandas1.5.3 interpreter and the approved private project paths. Compare the uploaded receipt with its independently published GitHub copy.

~~~bash
read -rp 'Approved pandas1.5.3 Python executable: ' PHASE64_PYTHON
read -rp 'Project root: ' PHASE64_PROJECT_ROOT
read -rp 'Existing HPC inbox: ' PHASE64_INBOX
export PHASE64_PYTHON PHASE64_PROJECT_ROOT PHASE64_INBOX
id=phase6_4_fold2_activation_v2
export PHASE64_ARCHIVE="$PHASE64_INBOX/$id.zip"
export PHASE64_RECEIPT="$PHASE64_INBOX/PHASE6_4_ACTIVATION_RECEIPT_v2.json"
read -r PHASE64_COMMIT PHASE64_ARCHIVE_SHA PHASE64_MANIFEST_SHA PHASE64_INDEX_SHA < <(
  "$PHASE64_PYTHON" -B -c 'import json,sys; r=json.load(open(sys.argv[1])); print(r["source_commit_sha"],r["archive_sha256"],r["manifest_sha256"],r["checksum_file_sha256"])' "$PHASE64_RECEIPT"
)
export PHASE64_COMMIT PHASE64_ARCHIVE_SHA PHASE64_MANIFEST_SHA PHASE64_INDEX_SHA
printf '%s  %s\n' "$PHASE64_ARCHIVE_SHA" "$PHASE64_ARCHIVE" | sha256sum -c - || exit 1
extract_parent="$PHASE64_PROJECT_ROOT/hpc/verified_$id"
mkdir -- "$extract_parent" || exit 1
"$PHASE64_PYTHON" -B -m zipfile -e "$PHASE64_ARCHIVE" "$extract_parent" || exit 1
cd "$extract_parent/$id" || exit 1
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src"
printf '%s  %s\n' "$PHASE64_MANIFEST_SHA" phase6_release_manifest.json "$PHASE64_INDEX_SHA" phase6_release.sha256 | sha256sum -c - || exit 1
sha256sum -c phase6_release.sha256 || exit 1
"$PHASE64_PYTHON" -B scripts/verify_phase64_release.py --archive "$PHASE64_ARCHIVE" \
  --source-commit "$PHASE64_COMMIT" --archive-sha "$PHASE64_ARCHIVE_SHA" \
  --manifest-sha "$PHASE64_MANIFEST_SHA" --index-sha "$PHASE64_INDEX_SHA" || exit 1
"$PHASE64_PYTHON" -B -c 'import platform,numpy,pandas; v=(platform.python_version(),pandas.__version__,numpy.__version__); print(v); raise SystemExit(v!=("3.11.11","1.5.3","1.26.4"))' || exit 1
bash -n hpc/jobs/phase64_fold2_assessment.pbs || exit 1
bash -n hpc/launch_phase64_real.sh || exit 1
"$PHASE64_PYTHON" -B -m unittest discover -s tests/phase64 -p test_phase64_activation.py -v || exit 1
~~~

V2 target verification is pending. The old synthetic preflight remains valid for its own release. The full saturation benchmark is unnecessary here. Keep logs, outputs and caches outside the release tree.

## 3. Publish and validate private approval for one run

After separate owner approval of the exact release and real run, choose a new run ID. Use the same session in the verified extraction. The dataset root is the parent of the capture groups.

~~~bash
umask 077
read -rp 'Approved dataset root: ' PHASE64_DATASET_ROOT
read -rp 'Lustre mount for quota: ' PHASE64_LUSTRE_MOUNT
read -rp 'New approved run ID: ' run_id
[[ "$run_id" =~ ^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$ ]] || exit 1
export PHASE64_DATASET_ROOT PHASE64_LUSTRE_MOUNT
export PHASE64_RUN_DIR="$PHASE64_PROJECT_ROOT/reports/dataset/phase6/$run_id"
approval_dir="$PHASE64_PROJECT_ROOT/hpc/authorization"
install -d -m 700 -- "$approval_dir" || exit 1
export PHASE64_AUTHORIZATION_FILE="$approval_dir/$run_id.json"
draft="$PHASE64_AUTHORIZATION_FILE.draft"
[[ ! -e "$PHASE64_RUN_DIR" && ! -e "$PHASE64_AUTHORIZATION_FILE" ]] || exit 1
phase64_context=(--dataset-root "$PHASE64_DATASET_ROOT" --chunk-size 20000
  --output-dir "$PHASE64_RUN_DIR/assessment" --authorization-file "$PHASE64_AUTHORIZATION_FILE"
  --release-archive "$PHASE64_ARCHIVE" --reviewed-commit "$PHASE64_COMMIT")
(
  set -o noclobber
  "$PHASE64_PYTHON" -B scripts/run_phase64_assessment.py --draft-authorization \
    --release-receipt "$PHASE64_RECEIPT" "${phase64_context[@]}" > "$draft"
) || exit 1
"${EDITOR:-vi}" "$draft"
~~~

The draft is unapproved. Only after explicit owner review, set the JSON boolean **owner_approved** to **true**, fill **authorization_id** with the new ID, **reviewed_by** with the actual approver, **decision_reference** with the approval reference, and **reviewed_at_utc** with the actual review time in UTC. Keep the exact bound fields and omit expiry. Publish the approved file once.

~~~bash
chmod 400 -- "$draft" || exit 1
ln -- "$draft" "$PHASE64_AUTHORIZATION_FILE" || exit 1
rm -- "$draft"
"$PHASE64_PYTHON" -B scripts/run_phase64_assessment.py --validate-authorization "${phase64_context[@]}" || exit 1
~~~

Validation prints **PHASE64_AUTHORIZATION_VALID** with the authorization ID and leaves the output unused. Before execution, withdraw by moving the record out of its bound pathname. Running jobs require PBS cancellation. Keep the approval private.

## 4. Submit once after separate real-run approval

Keep the same environment and verified extraction. The run parent must exist. The wrapper uses explicit Bash, direct application logging and a non-rerunnable PBS request. The resource request remains workq, one CPU, 8 GB, eight hours, no GPU, and 20,000-row chunks.

~~~bash
job=$(qsub -v PHASE64_PYTHON,PHASE64_PROJECT_ROOT,PHASE64_ARCHIVE,PHASE64_COMMIT,PHASE64_ARCHIVE_SHA,PHASE64_MANIFEST_SHA,PHASE64_INDEX_SHA,PHASE64_LUSTRE_MOUNT,PHASE64_DATASET_ROOT,PHASE64_RUN_DIR,PHASE64_AUTHORIZATION_FILE \
  hpc/jobs/phase64_fold2_assessment.pbs) || exit 1
printf 'Job submitted: %s\n' "$job"
qstat -f "$job"
tail --follow=name --retry "$PHASE64_RUN_DIR/application.log"
~~~

Both the launcher and adapter protect their own output directory. The adapter makes its atomic claim and checks the approval bytes again before source inventory. A failed or partial run keeps its directory. Investigate failures and obtain approval for a new ID and directory before a retry. Do not automatically resubmit or require the node used by the prior smoke test.

## 5. Check completion and package privately

Check scheduler state F and exit 0 as well as the direct marker and exit file. Stageout_status 1 has previously coexisted with complete direct output. Its cause remains unconfirmed.

~~~bash
test "$(cat "$PHASE64_RUN_DIR/exit_status")" = 0 || exit 1
grep -Fx 'PHASE64_REAL_FOLD2_ASSESSMENT_COMPLETE' "$PHASE64_RUN_DIR/application.log" || exit 1
"$PHASE64_PYTHON" -B - "$PHASE64_RUN_DIR/assessment" <<'PY'
import hashlib, json, sys
from pathlib import Path
root = Path(sys.argv[1])
p = json.loads((root / "assessment_provenance.json").read_bytes())
if (p["status"], p["scope"], p["authorization"]["schema"]) != ("complete", "real_fold2_fit_only", "phase64-owner-authorization-v2"):
    raise SystemExit("unexpected assessment provenance")
if set(p["output_sha256"]) | {"assessment_provenance.json"} != {x.name for x in root.iterdir()}:
    raise SystemExit("unexpected output inventory")
for name, sha in p["output_sha256"].items():
    if Path(name).name != name or hashlib.sha256((root / name).read_bytes()).hexdigest() != sha:
        raise SystemExit(f"output digest mismatch: {name}")
print("Assessment outputs verified")
PY
if [[ $? -ne 0 ]]; then exit 1; fi
private_results="$PHASE64_PROJECT_ROOT/hpc/results"
mkdir -p -- "$private_results"
name=$(basename -- "$PHASE64_RUN_DIR")
scheduler="$private_results/$name.scheduler.txt"
bundle="$private_results/$name.tar.gz"
(set -o noclobber; qstat -xf "$job" > "$scheduler") || exit 1
grep -Eq '^[[:space:]]*job_state = F[[:space:]]*$' "$scheduler" || exit 1
grep -Eq '^[[:space:]]*Exit_status = 0[[:space:]]*$' "$scheduler" || exit 1
(
  set -o noclobber
  tar -czf - -C "$(dirname -- "$PHASE64_RUN_DIR")" "./$name" \
    -C "$private_results" "$(basename -- "$scheduler")" > "$bundle"
) || exit 1
(cd "$private_results" && set -o noclobber && sha256sum "$(basename -- "$bundle")" > "$(basename -- "$bundle").sha256") || exit 1
~~~

Verify the checksum after download. Keep the result archive and raw logs private. Phase 6.5 selection and Phase 6.6 freeze remain separate scientific decisions.
