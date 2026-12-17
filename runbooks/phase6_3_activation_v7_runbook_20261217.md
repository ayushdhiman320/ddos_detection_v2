# Phase 6.3 v7 activation release runbook

Updated 2026-12-17. This runbook prepares one Protocol A binary Fold 1/Fold 2 aggregate audit. It does not authorize or submit a real-data job.

## Status and scope

- V6 target-HPC verification is accepted from the owner-provided terminal transcript. V6 remains unchanged: archive SHA256 `f66f80c8f1b1bcee68c4266b17d9dac4273673202dae894485205fa3dfcfe352`; Python 3.11.11, pandas 1.5.3, NumPy 1.26.4; Phase 5=84, Phase 6=48, total 132; compile, three PBS syntax checks, and closed-gate path-free assertion passed. This is owner-reported, not a Codex HPC run.
- V7 turns on the implementation gate, but every real-data run requires a separate, approved, unexpired run record bound to the exact v7 archive, source commit, paths and artifact. The owner-reported v7 target-HPC verification and read-only preflight are accepted and recorded below.
- Owner approval and real audit execution remain pending. No source CSV was read and no HPC job was submitted by Codex.
- The owner has now supplied successful v7 target-HPC verification and read-only preflight results (recorded in `reports/dataset/phase6/PHASE6_3_V7_HPC_VERIFICATION_CHECKPOINT_20261217.md`). Static review then found a direct adapter-call authorization bypass. Do not create an approved authorization record or submit v7 until that blocker is corrected in a separately reviewed release.
- Scope is fixed: seven November CSVs under `CSV-03-11/03-11`, frozen Protocol A binary Fold 1 and Fold 2 only, 66 ordered features, approved containment and existing Fold 2 fitted medians. Fold 1 is descriptive without MI; Fold 2 is primary and uses both accepted seeds. Validation/outer observations are routing/support only. Fold 3, December, Protocol B, feature selection, and model training remain blocked.
- Accepted engineering resources: workq, one CPU, 8 GiB, eight hours, no GPU, 20,000-row chunks, Python 3.11.11/pandas 1.5.3/NumPy 1.26.4.

## V7 transfer and checksum

Release ZIP: `phase6_3_real_audit_activation_v7_20261217.zip`; the matching `.sha256` sidecar is created by the immutable release builder. Read the expected digest from the committed v7 preparation checkpoint and compare it with the locally computed hash before transfer. The archive contains a deterministic `phase6_release_manifest.json`; it does not contain the private run authorization, real dataset, fitted artifacts, raw HPC evidence, credentials, caches or environments.

The manifest records the reviewed source commit and per-file hashes. The separate `phase6_release.sha256` index is derived from those file hashes; the manifest records that index's hash. Both are packaged in the ZIP. The ZIP SHA256 is computed after packaging and placed in the sidecar and later owner record. The manifest does not hash itself, and the ZIP digest is not embedded in the ZIP, avoiding circular hashes. The source commit is the clean commit containing the release sources/docs; the subsequent packaging commit adds only the generated ZIP, sidecar and checkpoint.

From Windows PowerShell in `E:\ddos_detection_v2`:

```powershell
$archive = '.\hpc\transfers\phase6_3_real_audit_activation_v7_20261217.zip'
$sidecar = "$($archive).sha256"
$expected = (Get-Content $sidecar -Raw).Trim().Split(' ')[0].ToLowerInvariant()
$actual = (Get-FileHash $archive -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actual -ne $expected) { throw "SHA256 mismatch: expected $expected, found $actual" }
Get-Content $sidecar
scp $archive richa.kumari@10.16.1.50:/home/richa.kumari/ayushminor/ddos_detection_v2/
scp $sidecar richa.kumari@10.16.1.50:/home/richa.kumari/ayushminor/ddos_detection_v2/
```

Use the authorized university network/VPN. Do not upload the local authorization draft.

## V7 HPC verification — allowed; no dataset CSV access

Set `EXPECTED_ARCHIVE_SHA256` from the checkpoint/verified Windows hash, not solely from the sidecar that was transferred with the ZIP.
Also set `EXPECTED_MANIFEST_SHA256` and `EXPECTED_FILE_INDEX_SHA256` from the committed checkpoint/release verifier.

```bash
PROJECT=/home/richa.kumari/ayushminor/ddos_detection_v2
ARCHIVE_NAME=phase6_3_real_audit_activation_v7_20261217.zip
EXPECTED_ARCHIVE_SHA256='<copy the independently recorded local digest>'
EXPECTED_MANIFEST_SHA256='<copy the v7 manifest digest>'
EXPECTED_FILE_INDEX_SHA256='<copy the v7 checksum-index digest>'
cd "$PROJECT"
sha256sum -c "$ARCHIVE_NAME.sha256"
printf '%s  %s\n' "$EXPECTED_ARCHIVE_SHA256" "$ARCHIVE_NAME" | sha256sum -c -
unzip -t "$ARCHIVE_NAME"
RELEASE_PARENT="$PROJECT/hpc/transfers/phase6_3_real_audit_activation_v7_20261217"
mkdir -p "$RELEASE_PARENT"
unzip -n "$ARCHIVE_NAME" -d "$RELEASE_PARENT"
CODE_ROOT="$RELEASE_PARENT/phase6_3_real_audit_activation_v7_20261217"
PYTHON=/home/soft/anaconda3/envs/pandas1.5.3/bin/python
export PYTHONPATH="$CODE_ROOT/src"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
"$PYTHON" --version
"$PYTHON" -c 'import pandas,numpy; print("pandas",pandas.__version__); print("NumPy",numpy.__version__)'
SOURCE_COMMIT_SHA=$("$PYTHON" -c 'import json,sys; print(json.load(open(sys.argv[1],encoding="utf-8"))["source_commit_sha"])' "$CODE_ROOT/phase6_release_manifest.json")
"$PYTHON" "$CODE_ROOT/scripts/verify_phase6_release.py" --code-root "$CODE_ROOT" \
  --archive "$PROJECT/$ARCHIVE_NAME" --expected-archive-sha256 "$EXPECTED_ARCHIVE_SHA256" \
  --expected-manifest-sha256 "$EXPECTED_MANIFEST_SHA256" \
  --expected-file-index-sha256 "$EXPECTED_FILE_INDEX_SHA256" \
  --release-id phase6_3_real_audit_activation_v7_20261217 --source-commit-sha "$SOURCE_COMMIT_SHA"
"$PYTHON" -c 'import json,sys; m=json.load(open(sys.argv[1],encoding="utf-8")); wanted={"configs/data/protocol_a_binary.json","configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_1_v1_20261204.approved_frozen.json","configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_2_v1_20261204.approved_frozen.json","configs/splits/protocol_a_binary_fold1_audit_reference_v1.json","configs/splits/protocol_a_binary_fold2_audit_reference_v1.json","reports/dataset/phase5/completed_flow_support_50289.mgmt01/support_before_after.csv"}; print("\n".join("{} {}".format(x["path"],x["sha256"]) for x in m["files"] if x["path"] in wanted))' "$CODE_ROOT/phase6_release_manifest.json"
"$PYTHON" "$CODE_ROOT/scripts/check_phase6_hpc_compatibility.py"; PROBE_STATUS=$?
printf 'compatibility_exit=%s\n' "$PROBE_STATUS"
test "$PROBE_STATUS" -eq 0
"$PYTHON" -m compileall -q "$CODE_ROOT/src" "$CODE_ROOT/scripts" "$CODE_ROOT/tests"
bash -n "$CODE_ROOT/hpc/jobs/phase6_3_synthetic_benchmark.pbs"
bash -n "$CODE_ROOT/hpc/jobs/phase6_3_fold12_real_audit.pbs"
bash -n "$CODE_ROOT/hpc/jobs/phase6_3_fold12_audit_gated.pbs"
"$PYTHON" "$CODE_ROOT/scripts/run_phase6_real_audit.py" --assert-enabled
"$PYTHON" "$CODE_ROOT/scripts/run_phase6_real_audit.py" --gate-status
if "$PYTHON" "$CODE_ROOT/scripts/run_phase6_real_audit.py" --assert-disabled; then
  echo 'ERROR: enabled v7 unexpectedly passed the disabled assertion' >&2
  exit 1
else
  ASSERT_STATUS=$?
  test "$ASSERT_STATUS" -eq 1
  printf 'assert_disabled_expected_failure_exit=%s\n' "$ASSERT_STATUS"
fi
```

Require Python 3.11.11, pandas 1.5.3, NumPy 1.26.4; Phase 5=84, Phase 6=59, total 143 passing tests; zero `_FailedTest`; compatibility exit 0; verifier, compileall, all three `bash -n`, enabled assertion and gate-status exit 0; disabled assertion must fail with exit 1. Save the sanitized transcript. These checks inspect only the release package and synthetic tests. Do not invoke `qsub` during release verification.

## Read-only artifact and storage preflight — no CSV contents

Run after the v7 verification above. The commands only check the dataset directory's existence and the existing Fold 2 artifact; they do not open CSV contents or create an output directory.

```bash
PROJECT=/home/richa.kumari/ayushminor/ddos_detection_v2
CODE_ROOT="$PROJECT/hpc/transfers/phase6_3_real_audit_activation_v7_20261217/phase6_3_real_audit_activation_v7_20261217"
PYTHON=/home/soft/anaconda3/envs/pandas1.5.3/bin/python
export PYTHONPATH="$CODE_ROOT/src"
DATASET_ROOT=/home/richa.kumari/ayushminor/dataset
FOLD2_ARTIFACT="$PROJECT/artifacts/preprocessing/protocol_a/fold-2/fold2_preprocessing_50426.mgmt01/preprocessing_artifact.json"
OUTPUT_DIR="$PROJECT/reports/dataset/phase6/phase6_audit_fold12_20261217_v7_001"
test -d "$DATASET_ROOT"
test -f "$FOLD2_ARTIFACT"
sha256sum "$FOLD2_ARTIFACT"
"$PYTHON" "$CODE_ROOT/scripts/verify_phase6_fold2_artifact.py" "$FOLD2_ARTIFACT" \
  --expected-sha256 ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1
if test -e "$OUTPUT_DIR"; then
  echo "ERROR: immutable output already exists: $OUTPUT_DIR" >&2
  exit 1
fi
DF_AVAILABLE_OUTPUT="$(df -k --output=avail /home)"
LFS_QUOTA_OUTPUT="$(lfs quota -u "$USER" /home)"
export DF_AVAILABLE_OUTPUT LFS_QUOTA_OUTPUT
"$PYTHON" "$CODE_ROOT/scripts/check_storage_headroom.py" --filesystem /home --minimum-gib 1
```

Capture the artifact tool's full identity report and the read-only filesystem/quota results. Require artifact SHA256 `ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1`, Fold 2 manifest/config/feature/schema/interval/containment identity pass, output path absent, and at least 1 GiB under applicable filesystem and Lustre quota limits. These are future checks; no remote result is claimed here.

## Owner approval procedure — later, after v7 review and HPC verification

The owner must explicitly review the exact v7 source commit and archive digest, verified v7 HPC transcript, remote Fold 2 artifact identity, current storage check, exact seven-file scope, expected support, output path and resources. The owner then creates a run-specific private JSON file at `$PROJECT/hpc/authorization/phase6_3_real_audit_fold12_v7_owner_approved.json` and sets mode `600`. The file is ignored by Git and excluded from every archive. **Current blocker:** static review found that `run_protocol_a_fold12_source_audit()` only checks whether `execution_release_identity` is non-`None`; a direct caller can supply a fabricated value and bypass the CLI's authorization validation. Do not create an approved record or submit the verified v7 package. The final submission template below is preserved for reference only and cannot be used until a corrected release is separately reviewed and verified.

After the owner has actually approved, create the record on HPC with a restrictive umask, edit it with the real approval details, and lock permissions:

```bash
umask 077
AUTHORIZATION_FILE=/home/richa.kumari/ayushminor/ddos_detection_v2/hpc/authorization/phase6_3_real_audit_fold12_v7_owner_approved.json
mkdir -p "$(dirname "$AUTHORIZATION_FILE")"
nano "$AUTHORIZATION_FILE"
chmod 600 "$AUTHORIZATION_FILE"
/home/soft/anaconda3/envs/pandas1.5.3/bin/python -m json.tool "$AUTHORIZATION_FILE" >/dev/null
stat -c '%a %n' "$AUTHORIZATION_FILE"
```

Required values (all SHA values are lowercase hex):

```json
{
  "authorization_id": "<owner-created unique run ID>",
  "decision_reference": "<actual explicit owner approval reference>",
  "reviewed_by": "<actual owner/reviewer identity>",
  "reviewed_at_utc": "<actual ISO-8601 timestamp with UTC offset>",
  "expires_at_utc": "<actual future ISO-8601 expiry with UTC offset>",
  "owner_approved": true,
  "release_id": "phase6_3_real_audit_activation_v7_20261217",
  "reviewed_commit_sha": "<source_commit_sha from the release manifest, reviewed on GitHub>",
  "release_archive_path": "/home/richa.kumari/ayushminor/ddos_detection_v2/phase6_3_real_audit_activation_v7_20261217.zip",
  "release_archive_sha256": "<independently verified v7 ZIP SHA256>",
  "release_manifest_sha256": "<v7 phase6_release_manifest.json SHA256 from release verifier>",
  "release_file_index_sha256": "<v7 phase6_release.sha256 SHA256 from release verifier>",
  "protocol_id": "protocol_a_binary",
  "fold_ids": ["coverage_priority_3fold-fold-1", "coverage_priority_3fold-fold-2"],
  "source_files": ["LDAP.csv", "MSSQL.csv", "NetBIOS.csv", "Portmap.csv", "Syn.csv", "UDP.csv", "UDPLag.csv"],
  "dataset_root": "/home/richa.kumari/ayushminor/dataset",
  "fold2_artifact_path": "/home/richa.kumari/ayushminor/ddos_detection_v2/artifacts/preprocessing/protocol_a/fold-2/fold2_preprocessing_50426.mgmt01/preprocessing_artifact.json",
  "fold2_artifact_sha256": "ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1",
  "feature_config_sha256": "<v7 manifest entry for configs/data/protocol_a_binary.json>",
  "fold1_manifest_sha256": "<v7 manifest entry for the frozen Fold 1 manifest>",
  "fold2_manifest_sha256": "<v7 manifest entry for the frozen Fold 2 manifest>",
  "fold1_support_reference_sha256": "<v7 manifest entry for the Fold 1 support reference>",
  "fold2_support_reference_sha256": "<v7 manifest entry for the Fold 2 support reference>",
  "support_report_sha256": "<v7 manifest entry for the reviewed Phase 5 support CSV>",
  "chunk_size": 20000,
  "expected_support": {
    "fold1_fit_eligible_rows": 5144,
    "fold2_fit_eligible_rows": 6473810,
    "november_source_rows": 20364525
  },
  "resource_request": {"queue":"workq", "cpus":1, "memory":"8gb", "walltime":"08:00:00", "gpu":false},
  "output_dir": "/home/richa.kumari/ayushminor/ddos_detection_v2/reports/dataset/phase6/phase6_audit_fold12_20261217_v7_001"
}
```

Do not fill placeholders with guessed review metadata. The owner approval record is a workflow assertion, not a cryptographic signature. Hash checks bind the reviewed archive and extracted bytes to that record. A malicious HPC account owner able to replace code and the owner record together is outside this mechanism's threat model.

## Submission template — NOT AUTHORIZED NOW

Only after a separate explicit owner approval, successful v7 target-HPC checks, artifact verification, current storage preflight, and review of the completed private authorization record may the owner consider the command below. It forwards every run-specific variable explicitly using PBS `qsub -v`; implicit login-shell inheritance is not relied on. **Do not run it now.**

```bash
PROJECT=/home/richa.kumari/ayushminor/ddos_detection_v2
CODE_ROOT="$PROJECT/hpc/transfers/phase6_3_real_audit_activation_v7_20261217/phase6_3_real_audit_activation_v7_20261217"
PYTHON=/home/soft/anaconda3/envs/pandas1.5.3/bin/python
SOURCE_COMMIT_SHA=$("$PYTHON" -c 'import json,sys; print(json.load(open(sys.argv[1],encoding="utf-8"))["source_commit_sha"])' "$CODE_ROOT/phase6_release_manifest.json")
RELEASE_ARCHIVE_SHA256='<owner-approved v7 ZIP SHA256>'
RELEASE_MANIFEST_SHA256='<owner-approved v7 manifest SHA256>'
RELEASE_FILE_INDEX_SHA256='<owner-approved v7 checksum-index SHA256>'
qsub -v "DATASET_ROOT=/home/richa.kumari/ayushminor/dataset,FOLD2_ARTIFACT=$PROJECT/artifacts/preprocessing/protocol_a/fold-2/fold2_preprocessing_50426.mgmt01/preprocessing_artifact.json,OUTPUT_DIR=$PROJECT/reports/dataset/phase6/phase6_audit_fold12_20261217_v7_001,AUTHORIZATION_FILE=$PROJECT/hpc/authorization/phase6_3_real_audit_fold12_v7_owner_approved.json,TRANSFER_ARCHIVE=$PROJECT/phase6_3_real_audit_activation_v7_20261217.zip,RELEASE_ID=phase6_3_real_audit_activation_v7_20261217,REVIEWED_COMMIT_SHA=$SOURCE_COMMIT_SHA,RELEASE_ARCHIVE_SHA256=$RELEASE_ARCHIVE_SHA256,RELEASE_MANIFEST_SHA256=$RELEASE_MANIFEST_SHA256,RELEASE_FILE_INDEX_SHA256=$RELEASE_FILE_INDEX_SHA256" \
  "$CODE_ROOT/hpc/jobs/phase6_3_fold12_real_audit.pbs"
```

The PBS job requests one CPU, 8 GiB, eight hours on workq, no GPU, with one BLAS thread and 20,000-row chunks. It validates release and authorization before any CSV access, checks target software and storage headroom, rejects existing output, then runs the immutable aggregate-only adapter. It emits progress, explicit exit status and completion/failure markers. If authorized later, retain the returned job ID and inspect `qstat -ans`, `qstat -fx`, then `qstat -xf`/`tracejob` after completion. Only verify/package/download a completed result after checking exit 0, completion marker, support, source stability, provenance and aggregate-only files. No submission or monitoring command was run for v7.
