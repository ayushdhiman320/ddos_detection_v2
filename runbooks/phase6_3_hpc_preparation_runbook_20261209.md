# Phase 6.3 v5 HPC preparation runbook

Updated: 2026-12-09. Project: `/home/richa.kumari/ayushminor/ddos_detection_v2`.

## v4 transfer failure and v5 status

The owner reports that v4 (`phase6_3_final_v4_20261208.zip`, SHA256 `36b9801c997f127c66d8aaac0d30732d1a2a27e769352a1ac0b0dd954bd5ee4a`) passed transfer, integrity, extraction, target Python 3.11.11/pandas 1.5.3/NumPy 1.26.4 checks, compilation, all three Phase 6 PBS syntax checks, the disabled runner, and a 120-row synthetic smoke. The target-HPC compatibility discovery then found Phase 5=64 instead of 84, including two `_FailedTest` entries from missing `scripts/audit_completed_flow_support.py`; it also lacked `hpc/jobs/phase5_preprocessing_fit_fold1.pbs` and `configs/data/protocol_b_hierarchical.template.json`. The combined suite reported 112 tests, four errors, and exit 1. These v4 observations are owner-reported.

The v5 release builder includes the complete Python scripts and PBS wrapper directories, all JSON data/split configs, test modules, and only the aggregate report fixtures explicitly referenced by tests. The Protocol B JSON is an inactive template needed by a test that verifies inactive-protocol rejection; it does not activate Protocol B. The compatibility probe now fails closed unless discovery yields Phase 5=84 and Phase 6=48 with no `_FailedTest` nodes. V5 must still be uploaded and verified on the target HPC. Do not infer target compatibility from local checks.

Owner-reported v4 120-row synthetic smoke values were collector: 120 unique rows, Fold 2 assigned/eligible/fit 120/105/95, 0.269537754 s, peak RSS 85,983,232 bytes; adapter: 120 unique rows, Fold 1 120/90/80 and Fold 2 120/105/95, 0.434687784 s, peak RSS 90,701,824 bytes. Those synthetic results are retained as provenance only; the packaging repair does not change processing logic.

No HPC job was submitted for v5 by this release preparation. No real dataset or fitted artifact was accessed. The real-data runner remains disabled; do not submit any real-audit wrapper. Frozen manifests, data processing, methodology, and approval flags are unchanged.

## PowerShell upload

From `E:\ddos_detection_v2`:

```powershell
Get-FileHash .\hpc\transfers\phase6_3_final_v5_20261209.zip -Algorithm SHA256
Get-Content .\hpc\transfers\phase6_3_final_v5_20261209.zip.sha256
scp .\hpc\transfers\phase6_3_final_v5_20261209.zip richa.kumari@10.16.1.50:/home/richa.kumari/ayushminor/ddos_detection_v2/
scp .\hpc\transfers\phase6_3_final_v5_20261209.zip.sha256 richa.kumari@10.16.1.50:/home/richa.kumari/ayushminor/ddos_detection_v2/
```

## HPC archive and release verification

Run from the HPC login shell after upload:

```bash
cd /home/richa.kumari/ayushminor/ddos_detection_v2
sha256sum -c phase6_3_final_v5_20261209.zip.sha256
mkdir -p hpc/transfers/phase6_3_final_v5_20261209
unzip -n phase6_3_final_v5_20261209.zip -d hpc/transfers/phase6_3_final_v5_20261209
CODE_ROOT="$PWD/hpc/transfers/phase6_3_final_v5_20261209/phase6_3_final_v5_20261209"
PYTHON=/home/soft/anaconda3/envs/pandas1.5.3/bin/python
export PYTHONPATH="$CODE_ROOT/src"
"$PYTHON" "$CODE_ROOT/scripts/check_phase6_hpc_compatibility.py"; probe_status=$?
printf 'compatibility_exit=%s\n' "$probe_status"
```

Expected compatibility counts are Phase 5=84 and Phase 6=48 (132 total), no `_FailedTest`, and all tests passing. Exit 0 also confirms expected versions Python 3.11.11/pandas 1.5.3/NumPy 1.26.4. Exit 2 is acceptable only if all 132 tests pass with the exact counts and no discovery errors; it means the installed versions differ. Exit 1 or any count mismatch/error is a failure. Then run:

```bash
"$PYTHON" -m compileall -q "$CODE_ROOT/src" "$CODE_ROOT/scripts" "$CODE_ROOT/tests"
bash -n "$CODE_ROOT/hpc/jobs/phase6_3_synthetic_benchmark.pbs"
bash -n "$CODE_ROOT/hpc/jobs/phase6_3_fold12_real_audit.pbs"
bash -n "$CODE_ROOT/hpc/jobs/phase6_3_fold12_audit_gated.pbs"
"$PYTHON" "$CODE_ROOT/scripts/run_phase6_real_audit.py" --assert-disabled
"$PYTHON" "$CODE_ROOT/scripts/benchmark_phase6_3_synthetic.py" --smoke --output-dir "$PWD/reports/dataset/phase6/synthetic_benchmarks/phase6_3_hpc_smoke_20261209_001"
```

The smoke output must be a new project-owned directory and contain only synthetic records. It exercises both collector and Fold 1/Fold 2 adapter paths with a bounded 120-row fixture. Preserve its JSON/CSV outputs and job/command logs for review. Do not create research figures until measured research results exist.

## Submit only the synthetic benchmark after all verification passes

This one-CPU/no-GPU/8-GiB workq job processes generated 20,000- and 100,000-row synthetic workloads in both modes with 20,000-row chunks; walltime is 30 minutes. It is not a real-data runtime estimate. From the project root:

```bash
cd /home/richa.kumari/ayushminor/ddos_detection_v2
qsub hpc/transfers/phase6_3_final_v5_20261209/phase6_3_final_v5_20261209/hpc/jobs/phase6_3_synthetic_benchmark.pbs
```

After submission, capture the job id and use `qstat -ans "$JOB_ID"`, `qstat -fx "$JOB_ID"`, and after completion `tracejob "$JOB_ID"`. Require `BENCHMARK_EXIT_STATUS=0`, the completion marker, four workload records and `synthetic_fixture_only` provenance. Report failures or partial runs as such. Package/download results using the output path printed by the job; do not overwrite existing run directories.

The eight-hour real-audit PBS file remains a closed-gate preparation wrapper and must not be submitted. A separate reviewed owner approval and code change are required before any source access. December, Protocol B, feature selection, and model training remain gated.
