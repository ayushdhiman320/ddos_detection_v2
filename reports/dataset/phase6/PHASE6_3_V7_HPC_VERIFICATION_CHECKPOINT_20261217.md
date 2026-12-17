# Phase 6.3 v7 HPC Verification and Preflight Checkpoint

Date: 2026-12-17. The following HPC and artifact/storage results were supplied by the owner as terminal output and reviewed in this chat. Codex did not log in to HPC or independently rerun these remote checks.

## Accepted v7 HPC verification evidence

- Release: `phase6_3_real_audit_activation_v7_20261217`
- Reviewed source commit: `7d478b97a734f953bfac0603c67b9f09cdac4b9f`
- Archive SHA256: `65229d1a5c6a1fe19a104d38648d417b0531841e16b5bd30ae7ba7357ee0e9ee`
- Archive integrity, release identity, extracted tree and packaged-file checksums: PASS.
- Environment: Python 3.11.11, pandas 1.5.3, NumPy 1.26.4.
- Regression tests: Phase 5=84; Phase 6=59; total=143. All passed in 6.199 seconds; compatibility probe exit 0.
- Compilation and all three PBS syntax checks: exit 0.
- `--assert-enabled`: exit 0. `--gate-status`: OPEN, exit 0. `--assert-disabled`: exit 1, expected for the enabled implementation gate.

## Accepted read-only preflight evidence

- Existing Fold 2 preprocessing artifact identity and checksum: PASS.
- Artifact SHA256: `ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1`.
- Dataset directory existence: PASS. No CSV contents were opened during preflight.
- Intended output `phase6_audit_fold12_20261217_v7_001`: new and unused at preflight time.
- Lustre `/home` usage: 76.53 GiB; soft quota 100 GiB; hard quota 200 GiB; effective quota headroom 23.470 GiB.
- The storage checker reported at least 1 GiB under applicable filesystem and quota limits: PASS. The supplied summary did not state a numerical filesystem-wide free-space value.

These results accept the v7 HPC compatibility and read-only preflight gates. They do not authorize source CSV traversal or a real audit.

## Static review after HPC acceptance

The reviewed v7 runner and adapter preserve the approved fixed configuration: seven November files in `CSV-03-11/03-11`; Protocol A binary; Fold 1 and Fold 2 only; expected eligible fit rows 5,144 and 6,473,810; expected shared source traversal 20,364,525; 20,000-row chunks; one CPU, 8 GiB, eight hours, no GPU. The release ID, source commit, archive, manifest, checksum index, extracted package, active feature configuration, frozen manifests, support references, and support report are bound by the runner's authorization checks. The expected Fold 2 artifact path/SHA and output path are fixed. Reused outputs are rejected before adapter traversal. Authorization times must be timezone-aware; review cannot be future-dated; expiry must follow review and must be in the future at execution time. The PBS wrapper uses `set -Eeuo pipefail` and explicitly receives all ten run-specific variables through `qsub -v`.

**Execution blocker found:** `src/ddos_detection_v2/data/phase6_source_adapter.py` only checks that `execution_release_identity` is not `None`. A direct Python caller can pass a fabricated dictionary, provide the expected artifact digest and support values, and invoke source traversal without going through `scripts/run_phase6_real_audit.py` authorization validation. The documented PBS path does call the validated CLI, but the adapter API itself does not enforce the requirement that missing authorization prevents source access. Do not create an approved run record or submit the current v7 package. This is a real release defect; no code fix or replacement release is proposed in this checkpoint.

Compilation side effects were checked locally on a fresh extracted copy after the archive had been built: 70 `.pyc` files were generated, then the immutable archive/extraction verifier passed again. The verifier checks packaged source bytes and the `.py`/PBS/config execution inventories; Python cache files do not invalidate it. The verified archive itself was not modified.

## Current state and limits

- V7 HPC verification and read-only preflight: accepted from owner-provided terminal evidence.
- Final static review: blocked on the direct adapter-call authorization bypass described above.
- Owner approval: not granted; private draft remains `owner_approved: false`.
- Real audit: not run. No HPC job was submitted by Codex. No source CSV contents, December data, Fold 3 statistics, feature selection, or model training were accessed or performed.
- The working-tree runbook paths were corrected to the dated v7 extraction directory. The v7 archive and its SHA256 remain unchanged.

The complete v7 operator runbook, including the private authorization-record template and explicit PBS variable list, is `runbooks/phase6_3_activation_v7_runbook_20261217.md`. Its later approval/submission commands are blocked until a separately reviewed execution fix and release are available.
