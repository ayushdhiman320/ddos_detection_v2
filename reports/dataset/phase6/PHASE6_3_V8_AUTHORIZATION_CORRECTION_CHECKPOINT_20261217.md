# Phase 6.3 V8 authorization correction checkpoint

**Date:** 2026-12-17
**Status:** V8 implementation and local isolated verification complete; target-HPC compatibility pending; real audit not authorized.

## Release identity

- Execution source commit: `74eae7fe515755999269a6bf23cd725cde038976`
- Release: `phase6_3_real_audit_activation_v8_20261217`
- Archive: `hpc/transfers/phase6_3_real_audit_activation_v8_20261217.zip`
- Archive SHA256: `f7c760546c26804a08ebe023d2271bf7fcb6b1c83539df07ae1bde3b264fbf2b`
- Release manifest SHA256: `11bbf6f7eab06ba3296a91cba96be4ecddc832e3b15e9be1f723a7370f08e130`
- File-index SHA256: `e469177be4ab730223c58f39dadf02cc61a9ac0845b3296ce997e3e2de0e9a9c`
- ZIP members: 138 (136 project files plus manifest and file index)
- Archive size: 1,138,065 bytes
- Sidecar: `hpc/transfers/phase6_3_real_audit_activation_v8_20261217.zip.sha256`

The accepted V7 archive remains unchanged. Its local SHA256 is still `65229d1a5c6a1fe19a104d38648d417b0531841e16b5bd30ae7ba7357ee0e9ee`. V7 compatibility and read-only preflight remain accepted owner-reported evidence, but V7 real execution is blocked and superseded by this correction.

## Defect and correction

V7's public adapter accepted a non-`None` `execution_release_identity` value. A direct caller could supply a fabricated object and bypass the CLI's run-specific owner-record checks before reaching source traversal.

V8 centralizes file-backed authorization and release verification in `phase6_authorization.py`. The CLI and source adapter require and reload the private authorization JSON. The adapter rechecks it after configuration/artifact checks and before source-header inspection; the lower-level Fold 1/Fold 2 collection boundary rechecks it before row traversal. The file-backed checks bind explicit owner approval, timezone-aware review/expiry, release ID/archive/manifest/index, reviewed commit, Protocol A binary, ordered Fold 1/Fold 2 IDs, exact seven-file November allowlist, dataset and output paths, Fold 2 artifact identity, chunk size, support totals and resource request. Missing, expired, malformed, disabled-gate, unapproved, or mismatched records fail closed.

Synthetic mode is separate and accepts only generated fixture trees under the OS temporary directory with the expected fixture marker. The production-equivalent valid-authorization test uses temporary generated CSV fixtures and mocked release/artifact verification; it does not touch the actual dataset. Release provenance is written into run-level provenance, keeping the existing fold aggregate allowlist and statistical outputs unchanged.

Authorization is an application-level research workflow guardrail. It is not protection against arbitrary Python modification or independent filesystem access by a user authorized on the HPC account. `owner_approved` is a workflow assertion, not a digital signature.

## Verification

The complete suite passed from a fresh extraction outside the repository: **Phase 5 84/84; Phase 6 77/77; total 161/161**. There were no unittest discovery failures. The new boundary tests instrument header inspection, row iteration and aggregate publication for missing, malformed, unapproved, expired, timezone-naive and context-mismatched records. They also cover expiry between checks, fabricated caller identity, disabled gate, invalid synthetic routing, and a valid authorized fixture traversal/publication path.

Fresh isolated extraction was performed at `C:\Users\ayush\AppData\Local\Temp\ddos_v8_verify_20261217_003\phase6_3_real_audit_activation_v8_20261217`. ZIP integrity passed. `verify_phase6_release.py` reported `verified_extraction_matches_archive` both before and after `compileall`; compilation passed and did not change the ZIP, its manifest or file index. Enabled and gate-status assertions passed; the disabled assertion returned exit 1 as expected.

Local environment was Python 3.14.6, pandas 3.1.2 and NumPy 2.5.5. The compatibility probe ran all 161 tests successfully and returned exit 2 solely for this pinned-version mismatch; this is **not** HPC compatibility evidence. Local PBS syntax verification was unavailable: Git Bash exited during startup with `NtCreateDirectoryObject(\\BaseNamedObjects\\msys-...): 0xC0000022`. Run the three `bash -n` checks in the V8 runbook on the HPC environment. Target environment verification must confirm Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4.

The 20k/100k synthetic benchmark was not rerun because this correction only changes authorization enforcement, fixture boundaries and run-level release provenance; it does not change statistical collection, sampling or feature calculations.

## Scope and gates

No approved private authorization was created. No real CSV or December source was read; no preprocessing refit, Fold 3 release, feature engineering/selection, model training, or HPC job submission occurred. Frozen manifests, feature order, artifacts, sampling, MI calculations, support references, containment and resources are unchanged. The retained request is one CPU, 8 GiB RAM, eight hours, no GPU. V8 target-HPC verification, storage/artifact re-preflight, independent review and subsequent run-specific owner approval remain pending. The real audit is unauthorized.

## PowerShell transfer commands

Run in Windows PowerShell from the repository root. These transfer only the archive and checksum sidecar.

```powershell
$archive = '.\hpc\transfers\phase6_3_real_audit_activation_v8_20261217.zip'
$sidecar = "$archive.sha256"
$expected = (Get-Content $sidecar -Raw).Trim().Split(' ')[0].ToLowerInvariant()
$actual = (Get-FileHash $archive -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actual -ne $expected) { throw "SHA256 mismatch: expected $expected, found $actual" }
$hpc = 'richa.kumari@10.16.1.50'
$remote = '/home/richa.kumari/ayushminor/ddos_detection_v2'
scp $archive "${hpc}:$remote/"
scp $sidecar "${hpc}:$remote/"
```

## HPC verification commands

These verify the release and synthetic-only behavior. Do not run `qsub` during this procedure.

```bash
set -Eeuo pipefail
PROJECT=/home/richa.kumari/ayushminor/ddos_detection_v2
ARCHIVE_NAME=phase6_3_real_audit_activation_v8_20261217.zip
EXPECTED_ARCHIVE_SHA256=f7c760546c26804a08ebe023d2271bf7fcb6b1c83539df07ae1bde3b264fbf2b
EXPECTED_MANIFEST_SHA256=11bbf6f7eab06ba3296a91cba96be4ecddc832e3b15e9be1f723a7370f08e130
EXPECTED_FILE_INDEX_SHA256=e469177be4ab730223c58f39dadf02cc61a9ac0845b3296ce997e3e2de0e9a9c
EXPECTED_SOURCE_COMMIT_SHA=74eae7fe515755999269a6bf23cd725cde038976
cd "$PROJECT"
sha256sum -c "$ARCHIVE_NAME.sha256"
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
VERIFY=("$CODE_ROOT/scripts/verify_phase6_release.py" --code-root "$CODE_ROOT"
  --archive "$PROJECT/$ARCHIVE_NAME" --expected-archive-sha256 "$EXPECTED_ARCHIVE_SHA256"
  --expected-manifest-sha256 "$EXPECTED_MANIFEST_SHA256"
  --expected-file-index-sha256 "$EXPECTED_FILE_INDEX_SHA256"
  --release-id phase6_3_real_audit_activation_v8_20261217
  --source-commit-sha "$EXPECTED_SOURCE_COMMIT_SHA")
"$PYTHON" "${VERIFY[@]}"
"$PYTHON" "$CODE_ROOT/scripts/check_phase6_hpc_compatibility.py"
"$PYTHON" -m compileall -q "$CODE_ROOT/src" "$CODE_ROOT/scripts" "$CODE_ROOT/tests"
"$PYTHON" "${VERIFY[@]}"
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

After these checks, save and review the sanitized transcript and rerun the read-only Fold 2 artifact and storage preflight in `runbooks/phase6_3_activation_v8_runbook_20261217.md`. No authorization record or job submission is authorized by this checkpoint.
