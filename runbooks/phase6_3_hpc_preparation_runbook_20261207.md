# Phase 6.3 HPC preparation runbook (2026-12-07)

**Status:** The previous hardening archive v2 was transferred and checked on HPC according to the owner's report. This updated adapter archive has not been transferred or tested there. No source-data audit ran, no real-data execution is authorized, and the PBS wrapper must not be submitted.

## Local archive

Archive: `hpc/transfers/phase6_3_adapter_v3_20261207.zip`
Checksum: `hpc/transfers/phase6_3_adapter_v3_20261207.zip.sha256`

Verify locally in PowerShell from the project root:

```powershell
Get-FileHash .\hpc\transfers\phase6_3_adapter_v3_20261207.zip -Algorithm SHA256
Get-Content .\hpc\transfers\phase6_3_adapter_v3_20261207.zip.sha256
```

The archive contains a staging-root directory, Python source modules, the frozen Protocol A config/manifests, Fold 1/Fold 2 aggregate support references, Phase 5 and Phase 6 synthetic tests, benchmark/compatibility scripts, storage preflight helper, runbook and gated PBS wrapper. It excludes source CSVs, fitted artifacts, validation previews, raw logs, credentials, caches, virtual environments and model files.

## Windows-to-HPC transfer (operator action; not performed here)

From Windows PowerShell, use the approved host/account and transfer the archive and sidecar to the existing project root:

```powershell
scp "E:\ddos_detection_v2\hpc\transfers\phase6_3_adapter_v3_20261207.zip" "richa.kumari@10.16.1.50:/home/richa.kumari/ayushminor/ddos_detection_v2/"
scp "E:\ddos_detection_v2\hpc\transfers\phase6_3_adapter_v3_20261207.zip.sha256" "richa.kumari@10.16.1.50:/home/richa.kumari/ayushminor/ddos_detection_v2/"
```

The host is a private address and requires the authorized university network/VPN. Do not copy dataset or artifact directories into the archive.

## HPC checksum, extraction and synthetic compatibility (operator action; not performed here)

```bash
cd /home/richa.kumari/ayushminor/ddos_detection_v2
sha256sum -c phase6_3_hardening_v2_20261207.zip.sha256
mkdir -p hpc/transfers/phase6_3_hardening_v2_20261207
unzip -n phase6_3_hardening_v2_20261207.zip -d hpc/transfers/phase6_3_hardening_v2_20261207
cd hpc/transfers/phase6_3_hardening_v2_20261207/phase6_3_hardening_v2_20261207
export PYTHONPATH="$PWD/src"
/home/soft/anaconda3/envs/pandas1.5.3/bin/python scripts/check_phase6_hpc_compatibility.py
/home/soft/anaconda3/envs/pandas1.5.3/bin/python scripts/benchmark_phase6_synthetic.py --rows 20000 --chunksize 20000
```

The owner reported that v2's remote checksum, ZIP integrity, isolated extraction, Python 3.11.11/pandas 1.5.3/NumPy 1.26.4, compilation and PBS syntax checks passed. Both suites passed when run separately (84 Phase 5 and 27 Phase 6 tests, twice). The combined wrapper failed during second discovery with `AssertionError: Path must be within the project`; the wrapper in this archive now uses independent `TestLoader` instances and includes a discovery regression test. The updated adapter and wrapper have not been HPC-tested; these are owner-reported historical results, not verification of this archive.

On the extracted updated archive, run:

```bash
/home/soft/anaconda3/envs/pandas1.5.3/bin/python scripts/check_phase6_hpc_compatibility.py
/home/soft/anaconda3/envs/pandas1.5.3/bin/python -m compileall -q src scripts tests
bash -n hpc/jobs/phase6_3_fold12_audit_gated.pbs
/home/soft/anaconda3/envs/pandas1.5.3/bin/python scripts/run_phase6_real_audit.py --assert-disabled
```

The updated compatibility probe requires Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4; it should run the Phase 5 regression suite (84 tests) and complete Phase 6 synthetic suite (43 tests). Test failures return 1; software-version mismatch returns 2. Then run the bounded synthetic benchmark only if desired and within the accepted resource budget:

```bash
/home/soft/anaconda3/envs/pandas1.5.3/bin/python scripts/benchmark_phase6_synthetic.py --rows 100000 --chunksize 20000
```

The benchmark creates and removes synthetic CSV/report fixtures in a temporary directory. It does not use `--dataset-root` and must not be pointed at the CIC-DDoS2019 directory.

## PBS and real-data gate

The source adapter in `src/ddos_detection_v2/data/phase6_source_adapter.py` scans exactly the seven November allowlisted CSVs once, routes each row into independent Fold 1/Fold 2 collectors, and checks source size/mtime before and after. It uses the shared Phase 5 reader/router/cleaner, verified Fold 2 artifact medians, and independently reconciled assigned/eligible/excluded binary/raw-label references. Validation feature values are not sent to that fold's feature statistics; rows fit-eligible in another fold may be cleaned once and are routed only to that fold's collector. Fold populations overlap and must not be summed as unique source rows.

`scripts/run_phase6_real_audit.py` remains code-disabled with `REAL_DATA_EXECUTION_ENABLED = False`; it cannot be enabled by an environment variable or token. `--assert-disabled` performs no path access. `--real-data` returns before touching supplied paths. `hpc/jobs/phase6_3_fold12_audit_gated.pbs` remains preparation-only, requests one CPU, 8 GiB RAM, no GPU, eight hours, uses explicit `cd`, and has no unsupported `#PBS -d`. It runs the compatibility check and closed-gate assertion, then stops with exit 3. **Do not submit this wrapper.**

Implementation readiness does not grant execution authorization. Before any November scan, the current archive must pass target-HPC synthetic compatibility, compilation and PBS syntax checks, then receive separate explicit owner authorization for that real-data audit. No owner token is fabricated. Fold 3 remains unavailable until its sequential evidence-release gate is satisfied. No December path is allowed. Do not run real-data source scans, feature selection, model training or `qsub` as part of this verification step.
