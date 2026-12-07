# Phase 6.3 production adapter integration checkpoint

**Date:** 2026-12-07
**Scope:** Production adapter implementation readiness, synthetic-only integration tests, and target-HPC preparation.
**Execution status:** The source-reading runner remains code-disabled. No source dataset, real audit, real-data performance benchmark, feature selection, model, or HPC job was run for this checkpoint.

## Owner-reported verification of prior archive v2

The owner reports that `phase6_3_hardening_v2_20261207.zip`, SHA256 `8735143bdb4c8e488318cf1c75f916af761dcfc216536710fa4a34ddd0e676df`, passed remote checksum verification, ZIP integrity and isolated extraction. The target environment reported Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4; compilation and PBS syntax checks returned 0.

The combined compatibility wrapper failed during its second unittest discovery with `AssertionError: Path must be within the project`. The owner then ran both suites separately twice: Phase 5, 84/84 passing each time; Phase 6, 27/27 passing each time. These are owner-reported checks for the prior v2 archive. The updated discovery wrapper and production adapter below have not yet been run on HPC. No real dataset audit or performance benchmark was executed there.

## Compatibility wrapper correction

`scripts/check_phase6_hpc_compatibility.py` now creates independent `unittest.TestLoader` instances for Phase 5 and Phase 6 discovery. It prints counts for each suite and their total, returns 1 for any failed test, and returns 2 when tests pass but the exact target software versions differ. A regression test verifies both suite roots are discovered without overlapping test IDs. It still accepts no dataset root and does not access CSV data.

## Source adapter design and safeguards

`src/ddos_detection_v2/data/phase6_source_adapter.py` connects the existing reader and frozen Protocol A implementation to the Phase 6 collector. It uses `iter_prepared_rows_multi_fold` in `pipeline.py`, which shares the existing schema normalization, chunk reader, vector timestamp parser, binary label mapper, `PartitionPlan.assign_ns`, completed-flow predicate and `clean_numeric_feature` implementation. These policies are not reimplemented separately.

The adapter:

- Accepts exactly the frozen Protocol A binary Fold 1/Fold 2 plans and their independent support references.
- Requires precisely the seven November CSV paths named by the frozen references under `CSV-03-11/03-11`; extra files and December candidates fail before row reads.
- Reads source records once in bounded chunks and parses each timestamp and label once. Source-relative POSIX paths and per-file source data-record ordinals continue across chunk boundaries.
- Routes each record independently for both folds. It cleans the 66 approved features once only if the row is eligible for inner-fit statistics in at least one fold; the values and cleaning counters are passed only to the fold(s) where the row is an eligible inner-fit observation. A Fold 1 validation row can therefore be a Fold 2 fit observation without entering Fold 1 feature statistics.
- Keeps collectors, exact moments, deterministic samplers, reports and MI state independent by fold. It preserves all 16 exclusions and the existing missing-token, nonfinite, negative Bwd Header Length, zero-duration and initial-window sentinel behavior.
- Snapshots source size and nanosecond mtime before schema inspection/row traversal and after the stream; any difference fails closed. It records one unique source traversal count separately from the overlapping per-fold populations.
- Preflights Fold 2 artifact identity (fold, manifest, config, feature order, source-schema identity shape, interval and containment policy) before opening source CSV headers, then loads medians only through `load_verified_phase5_medians` and the existing integrity loader. It never fits or writes a preprocessing artifact. Fold 1 does not receive MI.
- Reconciles assigned, eligible and excluded rows; eligible and excluded binary classes; and assigned, eligible and excluded raw labels. The frozen JSON references are cross-checked against `support_before_after.csv`, whose checksum is carried into the support result. Any mismatch blocks report acceptance.
- Allows production aggregate writing only after both folds pass reference checks and source stability. Output directories are immutable and serialize only the allowlisted aggregate tables/provenance, not row samples, Flow IDs, IPs or timestamps.

Frozen support expectations are unchanged and are checks, not new measurements:

| Fold | Inner-fit assigned | Excluded | Eligible | BENIGN eligible | ATTACK eligible |
|---|---:|---:|---:|---:|---:|
| Fold 1 | 5,167 | 23 | 5,144 | 3,846 | 1,298 |
| Fold 2 | 6,473,835 | 25 | 6,473,810 | 12,047 | 6,461,763 |

The full raw-label, validation and exclusion-class support is checked against the frozen independent references as well. Fold populations overlap, so do not add their counts to estimate unique input rows.

## Execution authorization and remaining gates

`scripts/run_phase6_real_audit.py` keeps `REAL_DATA_EXECUTION_ENABLED = False`. The real-data switch returns before path access and cannot be enabled with an environment variable. `--assert-disabled` is a path-free check. No owner token was made or simulated. The PBS wrapper retains one CPU, 8 GiB RAM, no GPU and eight hours, but now performs only the compatibility probe and closed-gate check, then exits. **Do not submit it.**

The adapter's implementation readiness does not authorize a source scan. Before any November audit, transfer this current archive, verify its checksum, run target-HPC compatibility, compilation and `bash -n`, review the results, and obtain separate explicit owner authorization. Fold 3 remains behind the existing sequential review/token gate. December, Protocol B, feature selection, model training and Phase 9/deployment work remain closed.

## Local synthetic verification

- Phase 5 data-pipeline suite: **84 passed**.
- Phase 6 synthetic suite: **43 passed**.
- Combined corrected compatibility probe: **127 tests passed**. It returned code 2 as expected because local Windows reports Python 3.14.6/pandas 3.1.2/NumPy 2.5.5 instead of target Python 3.11.11/pandas 1.5.3/NumPy 1.26.4.
- `compileall` passed; `scripts/run_phase6_real_audit.py --assert-disabled` returned 0 without path access; `bash -n hpc/jobs/phase6_3_fold12_audit_gated.pbs` passed locally.
- Synthetic source fixtures verified simultaneous Fold 1/Fold 2 collection, single-fold parity, overlapping populations, validation-feature mutation invariance, exact boundary and embargo handling, source ordinals, chunk independence, cleaning reuse, missing/infinity counters, support mismatch failure, extra/December file rejection, source snapshot mismatch, disabled-runner rejection, Fold 3 rejection, and aggregate-only immutable reports.
- No figure was rendered because no real measured audit result exists. No manifests, frozen configs, artifacts, or approved statistical settings were changed.

## Current transfer archive

Archive: `hpc/transfers/phase6_3_adapter_v3_20261207.zip`
Files: 60
Size: 167,915 bytes
SHA256: `94549c830230efca5ebd5a6e9bbca5dcaf8054332788ca018edfdaf0394a2460`
Sidecar: `hpc/transfers/phase6_3_adapter_v3_20261207.zip.sha256`

The archive passed ZIP integrity, unique-member, required adapter/test presence and excluded-file checks. It excludes datasets, fitted artifacts, caches, environments, model files and logs. PowerShell transfer and HPC verification commands are in `runbooks/phase6_3_hpc_preparation_runbook_20261207.md`.
