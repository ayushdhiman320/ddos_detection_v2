# Phase 6.4 Fold 2 preflight release

Release `phase6_4_fold2_preflight_v1` packages the generated-fixture verification path. The package excludes the older private/site-bound authorization module, downloaded reports, source datasets, private logs, and the local handoff. Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4 are required on target. Matplotlib is optional. Release preparation grants no HPC execution approval.

## Windows PowerShell transfer after owner review

Run from the local checkout. Supply the SSH endpoint from your existing HPC access and the already prepared project-owned inbox. Use the current public release receipt as the checksum reference. The archive does not contain the receipt.

```powershell
Set-Location (git rev-parse --show-toplevel)
$release = 'phase6_4_fold2_preflight_v1'
$folder = "hpc/transfers/$release"
$receiptPath = 'reports/dataset/phase6/PHASE6_4_RELEASE_RECEIPT_v1.json'
$receipt = Get-Content -LiteralPath $receiptPath -Raw | ConvertFrom-Json
$zip = "$folder/$release.zip"
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant() -ne $receipt.archive_sha256) {
    throw 'Archive checksum mismatch'
}
$endpoint = Read-Host 'Approved HPC SSH endpoint (user@host)'
$inbox = Read-Host 'Existing project-owned HPC inbox path'
scp $zip "$zip.sha256" $receiptPath "${endpoint}:${inbox}/"
if ($LASTEXITCODE -ne 0) { throw 'Transfer failed' }
```

## HPC extraction and exact integrity verification after owner review

Configure the project directory and target Python path privately in your HPC shell. Set the inbox to the same directory chosen during upload. Obtain the expected digest from the public receipt or the owner through a trusted channel, not from an unchecked copy of the archive. Use a fresh extraction directory.

```bash
export PHASE64_PYTHON=/path/to/approved/python
export PHASE64_PROJECT_ROOT=/path/to/project
export PHASE64_INBOX=/path/to/project-owned/inbox
export PHASE64_LUSTRE_MOUNT=/path/to/lustre/mount

release=phase6_4_fold2_preflight_v1
export PHASE64_ARCHIVE="$PHASE64_INBOX/$release.zip"
receipt="$PHASE64_INBOX/PHASE6_4_RELEASE_RECEIPT_v1.json"
read -r PHASE64_COMMIT PHASE64_ARCHIVE_SHA PHASE64_MANIFEST_SHA PHASE64_INDEX_SHA < <(
  "$PHASE64_PYTHON" -B -c 'import json,sys; r=json.load(open(sys.argv[1])); print(r["source_commit_sha"],r["archive_sha256"],r["manifest_sha256"],r["checksum_file_sha256"])' "$receipt"
)
export PHASE64_COMMIT PHASE64_ARCHIVE_SHA PHASE64_MANIFEST_SHA PHASE64_INDEX_SHA
printf '%s  %s\n' "$PHASE64_ARCHIVE_SHA" "$PHASE64_ARCHIVE" | sha256sum -c - || exit 1
extract_parent="$PHASE64_PROJECT_ROOT/hpc/verified_$release"
mkdir -- "$extract_parent" || exit 1
"$PHASE64_PYTHON" -B -m zipfile -e "$PHASE64_ARCHIVE" "$extract_parent" || exit 1
cd "$extract_parent/$release" || exit 1
printf '%s  %s\n' "$PHASE64_MANIFEST_SHA" phase6_release_manifest.json "$PHASE64_INDEX_SHA" phase6_release.sha256 | sha256sum -c - || exit 1
sha256sum -c phase6_release.sha256 || exit 1
"$PHASE64_PYTHON" -B scripts/verify_phase64_release.py --archive "$PHASE64_ARCHIVE" \
  --source-commit "$PHASE64_COMMIT" --archive-sha "$PHASE64_ARCHIVE_SHA" \
  --manifest-sha "$PHASE64_MANIFEST_SHA" --index-sha "$PHASE64_INDEX_SHA" || exit 1
```

The manifest, file index and ZIP digests bind exact bytes. Separately, the assessment checks LF-normalized text digests of its approved config, manifest, support reference and candidate registry. That permits Git line-ending differences in a development checkout. Normalization is never used to excuse a changed release member. Keep logs, outputs and Python caches outside the extracted release.

## Synthetic PBS verification after explicit owner approval

From the verified extracted directory, use a new project-owned log/run path with an existing parent. The wrapper launches Bash explicitly. It verifies the three digests, target versions, existing storage headroom parsers with the Lustre user quota and filesystem free space, Phase 6.4 tests, and the real gate. One 260,000-row generated fixture traverses multiple chunks and exercises both natural sample caps, both ATTACK sample caps, four saturated raw-label heaps per seed, candidate finalization, matched MI and memory/timing collection. There is no dataset argument in this launcher. The optional figure test skips if Matplotlib is unavailable.

```bash
export PHASE64_RUN_DIR="$PHASE64_PROJECT_ROOT/reports/dataset/phase6/phase64_target_preflight_001"
qsub -v PHASE64_PYTHON,PHASE64_ARCHIVE,PHASE64_COMMIT,PHASE64_ARCHIVE_SHA,PHASE64_MANIFEST_SHA,PHASE64_INDEX_SHA,PHASE64_RUN_DIR,PHASE64_LUSTRE_MOUNT \
  hpc/jobs/phase64_synthetic_verification.pbs
```

Read `$PHASE64_RUN_DIR/application.log`, `exit_status` and `assessment/assessment_provenance.json`. A successful run reports exit 0 and `PHASE64_SYNTHETIC_VERIFICATION_COMPLETE` in the direct application log. Compare scheduler accounting with those files, including if stdout stageout is incomplete. A failed or partial run gets a new output ID before retry. Do not infer HPC success from local verification.

## Closed real pathway

The future resource ceiling is workq, one CPU, 8 GiB RAM, eight hours, no GPU and 20,000-row chunks. The real PBS wrapper stays inert in this release. The real CLI and actual source adapter independently require Phase 6.4 authorization bound to the reviewed release, exact file identities, Fold 2 manifest and containment, support and allowlist, output, resources and UTC window. The source adapter reads the pinned accepted reference and rejects synthetic input modes. There is no owner record in the release. Documented support does not establish actual current HPC source stability or runtime.

The Phase 6.3 node and scheduler clocks differed by approximately 11 minutes. Use the actual compute-node UTC clock and a reliable trusted time source to investigate discrepancies before any future authorization. Preserve the fail-closed checks for future-dated reviews and expired authorizations. Do not offset the clock or add a tolerance to make a record pass. The application also checks expiry during the run and publishes failed status if execution cannot complete. Wait for separate approval and a reviewed real activation release.
