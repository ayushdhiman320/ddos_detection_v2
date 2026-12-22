# Phase 6.4 run-specific authorization V2 • 2026-12-22

D065 authorizes the replacement of time-dependent execution approval with an explicit approval for one bound run. It authorizes implementation and release preparation. A real Fold 2 assessment has yet to execute, and no model training has started.

## Operator evidence

The prior approval expired on December 22. The previously verified management/compute clock discrepancy was about 691 seconds under the stated IST assumption. The owner reports clock diagnostic job 53089 entered PBS system hold after 21 failed launches with Exit_status -10 and was cancelled. The cause of the launch failure remains unconfirmed. The clock observation alone does not establish causation.

The owner reports smoke job 53390 completed on December 22 in workq with one CPU, 1 GB, no GPU, state F, exit 0, one run, one second walltime and direct marker PBS_SMOKE_TEST=PASS. Stageout_status 1 remains unresolved, despite retrieval of the direct log. The successful smoke does not establish a permanent node requirement or target verification of the new package.

## Authorization and single-use execution

| V1 | V2 |
|---|---|
| Reviewed UTC time, maximum 24-hour expiry, current-clock checks at entry and execution deadlines | Explicit run-specific approval with approval time recorded as provenance. No clock comparison, expiry or waiting period. |
| Exact release identities, input policy and output binding | Same bindings, plus the approved authorization pathname and record SHA256 recorded in real provenance. V1 and expiry fields are refused. |
| Unique output paths and direct application logging | Source adapter claims the bound output atomically before inventory, checks the approval bytes again, and leaves the claimed directory on failure. PBS requests no automatic reruns. |

The local checkout stays closed. The exact activation extraction still requires the private approval at the CLI and source adapter. Missing, malformed, changed or withdrawn approvals fail. Pathname withdrawal applies before execution. An already-running application is stopped through PBS, and its output is preserved. This is an operator approval workflow for a trusted project account. It does not provide a separate operating-system privilege boundary.

Execution start and finish UTC are descriptive. The Python collector continues to measure elapsed time with the performance counter. The wrapper uses monotonic elapsed time and keeps its direct exit record and completion marker. Clock discrepancy and stageout remain observations.

## Scientific invariance

Compared with the V1 receipt commit f1a33be2abad58b79e817cb4c04c4215fb2cf279, 25 guarded files match their committed bytes after line-ending normalization. The checked set covers the frozen data/split configurations, candidate registry, candidate formulas, sampling and statistical implementations, schema and routing, cleaning, eligibility, containment and support comparison. Parsed Python definitions in phase64_assessment.py are identical outside collect_source. Its changes are confined to the authorization boundary, directory claim, unchanged memory checks and execution/approval provenance. Statistical definitions and the aggregate assessment schema are unchanged.

Preserved expectations are 20,364,525 November source rows and 6,473,810 eligible fit rows, including 12,047 BENIGN and 6,461,763 ATTACK. Only eligible Fold 2 fit rows contribute feature statistics. The six active candidates, both directional IAT support-only screens, 66-feature baseline, 16 exclusions and 14 core plus two optional experiment portfolio remain unchanged. Fold 3 and December stay locked, Protocol B stays inactive, and no selection or feature freeze is authorized.

## Verification and release

The local suites passed 84 data-pipeline, 77 Phase 6, 8 analysis and 30 Phase 6.4 tests. Targeted regressions cover exact identity and policy mismatches, V1 refusal, false approval, malformed/withdrawn approval, future/past informational timestamps and simulated skew, and a simultaneous single-claim race with retained failure evidence. No source CSV was read. The expensive saturation benchmark was not rerun. V2 target compatibility still needs the lightweight no-source checks in the [operator runbook](../../../runbooks/phase64_fold2_activation_v2_runbook.md). The accepted preflight and V1 packages remain historical and unchanged.

An independent V2 extraction passed all 30 Phase 6.4 tests and exact-byte verification before and after testing. The draft CLI returned an unapproved record without creating a file. Both validation and real execution refused a missing approval before claiming output. See the [V2 release receipt](PHASE6_4_ACTIVATION_RECEIPT_v2.json) for the exact immutable ZIP, manifest and file-index checksums.
