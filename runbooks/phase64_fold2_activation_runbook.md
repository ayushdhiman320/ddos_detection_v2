# Phase 6.4 guarded Fold 2 activation preparation

Historical V1 procedure. D065 replaces it with the [V2 runbook](phase64_fold2_activation_v2_runbook.md). The original activation V1 archive and receipt remain immutable.

The owner accepted synthetic HPC equivalence for **phase6_4_fold2_preflight_v1**. This is a separate activation release, **phase6_4_fold2_activation_v1**. Its exact identifiers are in the [activation receipt](../reports/dataset/phase6/PHASE6_4_ACTIVATION_RECEIPT_v1.json). The new package has a guarded real pathway in its exact versioned extraction. The local checkout remains closed. Do not create an operational authorization or submit a job under release preparation approval.

## Windows PowerShell transfer after owner review

Run from the repository. Supply your approved SSH endpoint and an existing project-owned inbox. The public receipt is the independently published reference.

~~~powershell
Set-Location (git rev-parse --show-toplevel)
$id = 'phase6_4_fold2_activation_v1'
$receiptPath = 'reports/dataset/phase6/PHASE6_4_ACTIVATION_RECEIPT_v1.json'
$r = Get-Content -Raw -LiteralPath $receiptPath | ConvertFrom-Json
$zip = "hpc/transfers/$id/$id.zip"
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant() -ne $r.archive_sha256) { throw 'Archive checksum mismatch' }
$endpoint = Read-Host 'Approved HPC SSH endpoint (user@host)'
$inbox = Read-Host 'Existing project-owned HPC inbox'
scp $zip "$zip.sha256" $receiptPath "${endpoint}:${inbox}/"
if ($LASTEXITCODE -ne 0) { throw 'SCP failed' }
~~~

## HPC extraction, verification and no-source smoke after owner review

Privately set the HPC paths. Compare the receipt to the independently published GitHub receipt before trusting it. The release root must have its exact versioned basename. These commands require only the archive and existing interpreter. They do not touch source files.

~~~bash
export PHASE64_PYTHON=/path/to/approved/python
export PHASE64_PROJECT_ROOT=/path/to/project
export PHASE64_INBOX=/path/to/project-owned/inbox
id=phase6_4_fold2_activation_v1
export PHASE64_ARCHIVE="$PHASE64_INBOX/$id.zip"
receipt="$PHASE64_INBOX/PHASE6_4_ACTIVATION_RECEIPT_v1.json"
read -r PHASE64_COMMIT PHASE64_ARCHIVE_SHA PHASE64_MANIFEST_SHA PHASE64_INDEX_SHA < <(
  "$PHASE64_PYTHON" -B -c 'import json,sys; r=json.load(open(sys.argv[1])); print(r["source_commit_sha"],r["archive_sha256"],r["manifest_sha256"],r["checksum_file_sha256"])' "$receipt"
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
bash -n hpc/jobs/phase64_fold2_assessment.pbs || exit 1
bash -n hpc/launch_phase64_real.sh || exit 1
"$PHASE64_PYTHON" -B -m unittest discover -s tests/phase64 -v || exit 1
~~~

Target dependency versions are Python 3.11.11, pandas 1.5.3, NumPy 1.26.4. The updated Phase 6.4 suite exercises a verified extraction, missing and invalid authorization, changed release members, expiry and other guard failures. Its optional plot test can skip. Numerical and sampling code is unchanged from the target-verified preflight, so the 260,000-row benchmark need not be rerun just for packaging. This targeted check still needs actual activation-package HPC evidence.

## Separate owner decision and clock verification

Compare login, scheduler and actual allocated compute-node UTC against an institution-approved time reference. Record the check and the scheduler timezone independently. If fields remain ambiguous or clocks disagree materially, resolve the issue with HPC support before authorizing a real job. Capture a fresh trusted timezone-aware UTC review time at approval. Choose a reviewed expiry that covers the expected queue, run and finish within the code's 24-hour maximum. If it will expire, obtain a new review rather than extending it automatically. Never backdate a review or loosen clock validation. The adapter reloads the record independently and checks expiry during the run and before publication.

Only after explicit approval of a specific real Fold 2 run may the operator create the private record described by the schema in phase64_release.py. Bind the activation receipt's archive, manifest and checksum-index digests, exact feature config, manifest, registry and support bytes, interval and containment fingerprints, dataset and output paths, allowlist, chunk size and resource limits. Keep the record outside the release/output tree and the public repository. Normalized text hashes only validate portable configuration content. Exact ZIP and extracted byte hashes remain mandatory.

## Prepared real wrapper after explicit run approval

The future PBS job uses workq, one CPU, 8 GiB, no GPU and 08:00:00. Its Bash launcher verifies the release and target versions, checks Lustre and filesystem headroom using the established storage parsers, then invokes the guarded CLI. PBS requests use no unsupported working-directory directive. The launcher creates a unique project-owned run directory and writes an application log and exit-status file directly there. The owner record must bind the exact assessment directory **$PHASE64_RUN_DIR/assessment**, which must not exist before execution.

The following commands are for a later approved run. Set all paths privately and use the same receipt variables from integrity verification.

~~~bash
export PHASE64_DATASET_ROOT=/path/to/approved/november-dataset-root
export PHASE64_LUSTRE_MOUNT=/path/to/lustre/mount
export PHASE64_RUN_DIR="$PHASE64_PROJECT_ROOT/reports/dataset/phase6/phase64_real_fold2_001"
export PHASE64_AUTHORIZATION_FILE=/path/to/owner-reviewed-private-record
qsub -v PHASE64_PYTHON,PHASE64_PROJECT_ROOT,PHASE64_ARCHIVE,PHASE64_COMMIT,PHASE64_ARCHIVE_SHA,PHASE64_MANIFEST_SHA,PHASE64_INDEX_SHA,PHASE64_LUSTRE_MOUNT,PHASE64_DATASET_ROOT,PHASE64_RUN_DIR,PHASE64_AUTHORIZATION_FILE \
  hpc/jobs/phase64_fold2_assessment.pbs
~~~

Verify scheduler and application exit 0, the direct marker PHASE64_REAL_FOLD2_ASSESSMENT_COMPLETE, and complete verified provenance before interpreting a run. An unresolved stdout stageout flag does not replace these checks. No job was submitted in this checkpoint.
