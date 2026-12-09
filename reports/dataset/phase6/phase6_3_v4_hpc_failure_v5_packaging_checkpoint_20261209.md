
## 2026-12-09 v5 transfer-closure checkpoint

This checkpoint documents the owner-reported v4 Phase 6.3 target-HPC archive failure and the locally prepared v5 correction. V4 verification reported passing remote SHA/ZIP/extraction, target Python 3.11.11/pandas 1.5.3/NumPy 1.26.4, compilation, all three Phase 6 PBS syntax checks, disabled-runner assertion, and bounded 120-row synthetic smoke. The compatibility suite failed: Phase 5 discovery was 64 instead of 84, Phase 6=48, combined discovery yielded 112 tests/four errors/exit 1. The missing archive members included `scripts/audit_completed_flow_support.py`, `hpc/jobs/phase5_preprocessing_fit_fold1.pbs`, and `configs/data/protocol_b_hierarchical.template.json`.

Owner-reported v4 synthetic smoke details:

- Collector: 120 unique rows; Fold 2 assigned/eligible/fit = 120/105/95; 0.269537754 s; peak RSS 85,983,232 bytes; exit 0.
- Adapter: 120 unique rows; Fold 1 = 120/90/80; Fold 2 = 120/105/95; 0.434687784 s; peak RSS 90,701,824 bytes; exit 0.
- Remote output location: `reports/dataset/phase6/synthetic_benchmarks/phase6_3_hpc_smoke_20261209_173458/`. The remote files were not supplied locally, so numeric details above are operator-reported and not independently recalculated here.

The v5 builder closure and compatibility checks are corrected. Local isolated verification, archive identity and member comparison are to be recorded below after execution. These results cannot establish HPC compatibility. No real dataset or artifact access, source fit/transform, feature selection, training, manifest change, real audit, or HPC submission is authorized or performed. No figure was rendered because this is packaging/synthetic engineering evidence.

## Local isolated v5 verification (2026-12-09)

The v5 ZIP was extracted to a fresh OS temporary directory. The compatibility process ran with its working directory set to the extracted release root and `PYTHONPATH` set only to that root's `src`; it could not import the working checkout. ZIP CRC/integrity passed. The archive contains 110 members (463,295 bytes), compared with 72 members in v4. The v5 member set adds 38 entries, including all missing files and the updated complete docs/config/scripts/PBS/test closure; no v4 member was dropped except its versioned staging-root prefix and superseded 2026-12-08 runbook in favor of the new v5 runbook.

- Compatibility: Phase 5=84; Phase 6=48; 132 tests ran in 8.072 s; all passed; no `_FailedTest` or discovery count mismatch. Exit 2 is expected locally because this machine has Python 3.14.6/pandas 3.1.2/NumPy 2.5.5 instead of the target Python 3.11.11/pandas 1.5.3/NumPy 1.26.4. This is a local synthetic verification only, not target-HPC compatibility evidence.
- `compileall`: passed.
- `bash -n`: passed for `phase6_3_synthetic_benchmark.pbs`, `phase6_3_fold12_real_audit.pbs`, and `phase6_3_fold12_audit_gated.pbs`.
- `run_phase6_real_audit.py --assert-disabled`: passed; closed gate reported without inspecting paths.
- Synthetic smoke: passed, collector and adapter, 120 unique rows each. Collector Fold 2 assigned/eligible/fit 120/105/95, 0.455170200 s, peak RSS 87,552,000 bytes. Adapter Fold 1 120/90/80 and Fold 2 120/105/95, 0.769436300 s, peak RSS 91,795,456 bytes. JSON/CSV outputs were created only under the temporary extraction and then cleaned with that temporary directory.

Archive: `hpc/transfers/phase6_3_final_v5_20261209.zip`; SHA256: `4011a22b53ebfe5aaf3c556d1278574335ecac2ddb4324b3100b35cb1ad3247d`. Sidecar: `hpc/transfers/phase6_3_final_v5_20261209.zip.sha256`. V4 remains unchanged. V5 has not been transferred or verified on HPC and no PBS job was submitted.
