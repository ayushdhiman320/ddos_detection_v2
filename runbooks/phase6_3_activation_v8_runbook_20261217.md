# Phase 6.3 V8 authorization correction runbook

Updated 2026-12-17. V8 closes the accidental direct-call authorization bypass found in final V7 review. Packaging and synthetic checks do not authorize a real audit.

## Scope and gates

- V7 HPC compatibility and read-only artifact/storage preflight remain accepted from the owner's 17-Dec transcript. V7 is superseded for future real execution; its archive remains unchanged.
- V8 requires the CLI and the source adapter to reload and validate the actual private authorization JSON against the exact run context. The adapter checks again before source-header inspection and before row traversal. Lower-level production collection also requires the same authorization file and release context.
- Synthetic collection follows a separate fixture path. It requires a generated marker in a resolved temporary-directory root. A Boolean by itself does not authorize real data, and the production entry point has no caller-supplied release-identity argument.
- This is an application-level research workflow guardrail. It is not a sandbox against arbitrary Python edits or independent filesystem access by an authorized HPC account. `owner_approved` remains an owner workflow assertion, not a digital signature.
- Scope remains Protocol A binary, the exact seven November source files, frozen Fold 1/Fold 2, 66 ordered features, approved containment, existing Fold 2 preprocessing artifact, shared source traversal, fit-only statistics, aggregate-only immutable outputs, workq/one CPU/8 GiB/eight hours/no GPU/20,000-row chunks.
- Fold 3, December, Protocol B, feature selection, preprocessing refit, training and real source access remain unauthorized. V8 HPC compatibility verification is pending.

## Transfer the immutable V8 package

Archive: `phase6_3_real_audit_activation_v8_20261217.zip`; sidecar: same name plus `.sha256`. The committed V8 preparation checkpoint contains its archive, manifest and file-index hashes. The archive includes only the project source/test/config/reference closure and approved aggregate research files; it excludes private authorization, datasets, fitted artifacts, credentials and environments.

From Windows PowerShell in `E:\ddos_detection_v2`:

```powershell
$archive = '.\hpc\transfers\phase6_3_real_audit_activation_v8_20261217.zip'
$sidecar = "$($archive).sha256"
$expected = (Get-Content $sidecar -Raw).Trim().Split(' ')[0].ToLowerInvariant()
$actual = (Get-FileHash $archive -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actual -ne $expected) { throw "SHA256 mismatch: expected $expected, found $actual" }
scp $archive richa.kumari@10.16.1.50:/home/richa.kumari/ayushminor/ddos_detection_v2/
scp $sidecar richa.kumari@10.16.1.50:/home/richa.kumari/ayushminor/ddos_detection_v2/
```

## V8 HPC verification — pending

Use the independently recorded hashes from the V8 checkpoint. Create a fresh extraction directory; do not reuse an old tree. These checks read the V8 package and generated fixtures only, not source CSV contents.

```bash
set -Eeuo pipefail
PROJECT=/home/richa.kumari/ayushminor/ddos_detection_v2
ARCHIVE_NAME=phase6_3_real_audit_activation_v8_20261217.zip
EXPECTED_ARCHIVE_SHA256='<V8 checkpoint archive SHA256>'
EXPECTED_MANIFEST_SHA256='<V8 checkpoint manifest SHA256>'
EXPECTED_FILE_INDEX_SHA256='<V8 checkpoint file-index SHA256>'
EXPECTED_SOURCE_COMMIT_SHA='<V8 checkpoint source commit SHA>'
cd "$PROJECT"
sha256sum -c "$ARCHIVE_NAME.sha256"
printf '%s  %s\n' "$EXPECTED_ARCHIVE_SHA256" "$ARCHIVE_NAME" | sha256sum -c -
unzip -t "$ARCHIVE_NAME"
RELEASE_PARENT="$PROJECT/hpc/transfers/phase6_3_real_audit_activation_v8_20261217"
test ! -e "$RELEASE_PARENT"
mkdir -p "$RELEASE_PARENT"
unzip -n "$ARCHIVE_NAME" -d "$RELEASE_PARENT"
CODE_ROOT="$RELEASE_PARENT/phase6_3_real_audit_activation_v8_20261217"
PYTHON=/home/soft/anaconda3/envs/pandas1.5.3/bin/python
export PYTHONPATH="$CODE_ROOT/src"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
"$PYTHON" --version
"$PYTHON" -c 'import pandas,numpy; print("pandas",pandas.__version__); print("NumPy",numpy.__version__)'
"$PYTHON" "$CODE_ROOT/scripts/verify_phase6_release.py" --code-root "$CODE_ROOT" \
  --archive "$PROJECT/$ARCHIVE_NAME" --expected-archive-sha256 "$EXPECTED_ARCHIVE_SHA256" \
  --expected-manifest-sha256 "$EXPECTED_MANIFEST_SHA256" \
  --expected-file-index-sha256 "$EXPECTED_FILE_INDEX_SHA256" \
  --release-id phase6_3_real_audit_activation_v8_20261217 \
  --source-commit-sha "$EXPECTED_SOURCE_COMMIT_SHA"
"$PYTHON" "$CODE_ROOT/scripts/check_phase6_hpc_compatibility.py"
"$PYTHON" -m compileall -q "$CODE_ROOT/src" "$CODE_ROOT/scripts" "$CODE_ROOT/tests"
"$PYTHON" "$CODE_ROOT/scripts/verify_phase6_release.py" --code-root "$CODE_ROOT" \
  --archive "$PROJECT/$ARCHIVE_NAME" --expected-archive-sha256 "$EXPECTED_ARCHIVE_SHA256" \
  --expected-manifest-sha256 "$EXPECTED_MANIFEST_SHA256" \
  --expected-file-index-sha256 "$EXPECTED_FILE_INDEX_SHA256" \
  --release-id phase6_3_real_audit_activation_v8_20261217 \
  --source-commit-sha "$EXPECTED_SOURCE_COMMIT_SHA"
bash -n "$CODE_ROOT/hpc/jobs/phase6_3_synthetic_benchmark.pbs"
bash -n "$CODE_ROOT/hpc/jobs/phase6_3_fold12_real_audit.pbs"
bash -n "$CODE_ROOT/hpc/jobs/phase6_3_fold12_audit_gated.pbs"
"$PYTHON" "$CODE_ROOT/scripts/run_phase6_real_audit.py" --assert-enabled
"$PYTHON" "$CODE_ROOT/scripts/run_phase6_real_audit.py" --gate-status
if "$PYTHON" "$CODE_ROOT/scripts/run_phase6_real_audit.py" --assert-disabled; then
  echo 'ERROR: enabled V8 unexpectedly passed the disabled assertion' >&2; exit 1
else
  status=$?; test "$status" -eq 1
fi
```

Require Python 3.11.11, pandas 1.5.3, NumPy 1.26.4, Phase 5=84 and Phase 6=77 (161 total), no discovery errors, both release-verifier passes, compilation, all PBS syntax checks, enabled/status success and expected disabled-assertion exit 1. Save the sanitized transcript. No `qsub` during verification.

## Read-only artifact and storage preflight

Only after V8 package verification. The commands check directory/file identities and free space/quota; they do not inspect CSV contents or create output.

```bash
PROJECT=/home/richa.kumari/ayushminor/ddos_detection_v2
CODE_ROOT="$PROJECT/hpc/transfers/phase6_3_real_audit_activation_v8_20261217/phase6_3_real_audit_activation_v8_20261217"
PYTHON=/home/soft/anaconda3/envs/pandas1.5.3/bin/python
export PYTHONPATH="$CODE_ROOT/src"
DATASET_ROOT=/home/richa.kumari/ayushminor/dataset
FOLD2_ARTIFACT="$PROJECT/artifacts/preprocessing/protocol_a/fold-2/fold2_preprocessing_50426.mgmt01/preprocessing_artifact.json"
OUTPUT_DIR="$PROJECT/reports/dataset/phase6/phase6_audit_fold12_20261217_v8_001"
test -d "$DATASET_ROOT"
test -f "$FOLD2_ARTIFACT"
sha256sum "$FOLD2_ARTIFACT"
"$PYTHON" "$CODE_ROOT/scripts/verify_phase6_fold2_artifact.py" "$FOLD2_ARTIFACT" \
  --expected-sha256 ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1
test ! -e "$OUTPUT_DIR"
DF_AVAILABLE_OUTPUT="$(df -k --output=avail /home)"
LFS_QUOTA_OUTPUT="$(lfs quota -u "$USER" /home)"
export DF_AVAILABLE_OUTPUT LFS_QUOTA_OUTPUT
"$PYTHON" "$CODE_ROOT/scripts/check_storage_headroom.py" --filesystem /home --minimum-gib 1
```

Save the artifact verifier's full identity output and current filesystem/Lustre quota results. Require the recorded artifact SHA and all internal identities to pass, output absent, and at least 1 GiB applicable headroom. No V8 remote result is claimed until supplied evidence is reviewed.

## Private owner approval record — after independent V8 review

V8 is not authorized for real data. After the source commit, exact V8 archive, target-HPC checks and read-only preflight are independently reviewed, an owner may create the private record only with actual review identity, approval reference, current review time and a future expiry. Do not use the old V7 record. Never commit or upload this file.

```bash
umask 077
AUTHORIZATION_FILE=/home/richa.kumari/ayushminor/ddos_detection_v2/hpc/authorization/phase6_3_real_audit_fold12_v8_owner_approved.json
mkdir -p "$(dirname "$AUTHORIZATION_FILE")"
nano "$AUTHORIZATION_FILE"
chmod 600 "$AUTHORIZATION_FILE"
/home/soft/anaconda3/envs/pandas1.5.3/bin/python -m json.tool "$AUTHORIZATION_FILE" >/dev/null
stat -c '%a %n' "$AUTHORIZATION_FILE"
```

Record values must bind the V8 `release_id`, reviewed V8 source commit, exact archive path/SHA, manifest/index hashes, Protocol A binary, ordered Fold 1/Fold 2 IDs, seven approved CSV basenames, fixed dataset and artifact paths/SHA, V8 feature/frozen-manifest/support-reference hashes, 20,000 chunk size, supports 5,144 / 6,473,810 / 20,364,525, `workq`/1 CPU/8 GiB/8 hours/no GPU, and the new V8 output directory. Use the template in the verified source or derive each identity from the V8 manifest and verifier. Do not guess review metadata.

## PBS command template — NOT AUTHORIZED

The following is a later-owner command template only. It must not be run until the direct adapter authorization boundary has passed V8 review and verification, all checks are current, and a separate explicit run approval exists.

```bash
PROJECT=/home/richa.kumari/ayushminor/ddos_detection_v2
CODE_ROOT="$PROJECT/hpc/transfers/phase6_3_real_audit_activation_v8_20261217/phase6_3_real_audit_activation_v8_20261217"
PYTHON=/home/soft/anaconda3/envs/pandas1.5.3/bin/python
SOURCE_COMMIT_SHA='<owner-reviewed V8 source commit SHA>'
RELEASE_ARCHIVE_SHA256='<owner-reviewed V8 archive SHA256>'
RELEASE_MANIFEST_SHA256='<owner-reviewed V8 manifest SHA256>'
RELEASE_FILE_INDEX_SHA256='<owner-reviewed V8 file-index SHA256>'
qsub -v "DATASET_ROOT=/home/richa.kumari/ayushminor/dataset,FOLD2_ARTIFACT=$PROJECT/artifacts/preprocessing/protocol_a/fold-2/fold2_preprocessing_50426.mgmt01/preprocessing_artifact.json,OUTPUT_DIR=$PROJECT/reports/dataset/phase6/phase6_audit_fold12_20261217_v8_001,AUTHORIZATION_FILE=$PROJECT/hpc/authorization/phase6_3_real_audit_fold12_v8_owner_approved.json,TRANSFER_ARCHIVE=$PROJECT/phase6_3_real_audit_activation_v8_20261217.zip,RELEASE_ID=phase6_3_real_audit_activation_v8_20261217,REVIEWED_COMMIT_SHA=$SOURCE_COMMIT_SHA,RELEASE_ARCHIVE_SHA256=$RELEASE_ARCHIVE_SHA256,RELEASE_MANIFEST_SHA256=$RELEASE_MANIFEST_SHA256,RELEASE_FILE_INDEX_SHA256=$RELEASE_FILE_INDEX_SHA256" \
  "$CODE_ROOT/hpc/jobs/phase6_3_fold12_real_audit.pbs"
```

No V8 authorization has been approved, no job submitted, and no real audit executed.
