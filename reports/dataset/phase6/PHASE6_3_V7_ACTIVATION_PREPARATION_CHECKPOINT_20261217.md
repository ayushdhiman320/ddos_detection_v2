# Phase 6.3 v7 Activation Preparation Checkpoint

Date: 2026-12-17 (Asia/Calcutta)

## Release identity

- Release: `phase6_3_real_audit_activation_v7_20261217`
- Source commit: `7d478b97a734f953bfac0603c67b9f09cdac4b9f`
- Archive: `hpc/transfers/phase6_3_real_audit_activation_v7_20261217.zip`
- Archive SHA256: `65229d1a5c6a1fe19a104d38648d417b0531841e16b5bd30ae7ba7357ee0e9ee`
- SHA256 sidecar: `hpc/transfers/phase6_3_real_audit_activation_v7_20261217.zip.sha256`
- Manifest SHA256: `d074f46a8efb5612a1a12b509497d5f52a525ba85df08e503c4570b52127e9f6`
- Checksum-index SHA256: `c12e80a2c7d968efb386d1bb6c6e88a6cba9f05e988506a9b5195c9c6097c0e4`
- Archive members: 136 (134 source/test/document files plus the manifest and checksum index); compressed size: 1,128,857 bytes.

The release manifest binds each included file to the source commit. The checksum index is derived from those entries, and the manifest includes its hash. The ZIP digest is computed last and stored in the external sidecar. Neither manifest nor ZIP attempts to hash itself. Packaging commit adds the ZIP, sidecar, and this checkpoint only.

## Verification results

- The owner-provided v6 HPC transcript is accepted as owner-reported evidence: Python 3.11.11, pandas 1.5.3, NumPy 1.26.4; Phase 5=84 and Phase 6=48 synthetic tests (132 total); compile, all three PBS syntax checks, and the closed-gate path-free assertion passed for v6. V6 files were not modified.
- V7 synthetic suites: Phase 5=84 and Phase 6=59, 143 total; all passed locally and in the isolated archive extraction. Test discovery found no `_FailedTest`.
- Isolated archive ZIP CRC, complete inventory, archive/manifest/index digests, and extracted-file parity passed.
- Isolated archive `compileall` passed.
- Isolated v7 `--assert-enabled` and `--gate-status` passed with no paths inspected. `--assert-disabled` returned the expected failure exit 1 because the implementation gate is enabled.
- Local compatibility probe ran all 143 tests successfully but exited 2 as designed because the local interpreter is Python 3.14.6, pandas 3.1.2, NumPy 2.5.5. V7 HPC compatibility is therefore pending.
- The Windows sandbox could not start Git Bash (`NtCreateDirectoryObject` access denied); local `bash -n` could not run. Check all three PBS scripts using `bash -n` on the target HPC before approval.

## Implementation and scope

V7 corrects gate assertions to inspect the actual implementation gate, binds authorization to the exact release archive, source commit, manifest, checksum index, critical inputs and extracted files, rejects inventory/hash/import-origin mismatches, and forwards run variables explicitly with PBS `qsub -v`. A private ignored authorization draft remains `owner_approved: false`. The mechanism protects against accidental substitution and stale files; it is not a cryptographic signature and does not defend against a malicious account owner replacing code and authorization together.

All frozen split, containment, feature, support, and evaluation logic is unchanged. The project remains Protocol A binary Fold 1/Fold 2 only, with no training or feature selection. The December holdout remains locked.

## Checks still required on HPC; no results claimed

1. Transfer the ZIP and sidecar using the PowerShell commands in `runbooks/phase6_3_activation_v7_runbook_20261217.md`; independently check both digests.
2. Extract into the versioned v7 directory and run `scripts/verify_phase6_release.py` with the archive, manifest, index, release, and source-commit values above.
3. Using `/home/soft/anaconda3/envs/pandas1.5.3/bin/python`, verify Python 3.11.11 / pandas 1.5.3 / NumPy 1.26.4, run the compatibility probe (expected 143 tests and exit 0), compile, run `bash -n` on all three PBS jobs, and run the enabled/status/disabled gate checks as documented.
4. Separately perform read-only Fold 2 artifact identity and current filesystem/Lustre quota headroom checks. Require the expected artifact digest and at least 1 GiB headroom under all applicable limits; record complete results. Dataset directory existence may be checked; do not inspect CSV contents during this verification.
5. Stop for review. No owner approval record has been created with `owner_approved: true`, no HPC job has been submitted, and no real audit has been run. A later real-data job requires separate explicit owner approval after v7 checks and artifact/storage verification.

No source CSV, December data, fitted artifact, or remote quota state was read by this preparation. No HPC job was submitted.
