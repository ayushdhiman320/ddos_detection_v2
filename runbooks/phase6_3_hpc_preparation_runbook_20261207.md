# Phase 6.3 HPC preparation runbook (2026-12-07)

**Status:** Upload and synthetic-verification instructions only. No archive was uploaded, no HPC command was run, and the PBS wrapper was not submitted. The source-data execution gate is closed.

## Local archive

Archive: `hpc/transfers/phase6_3_hardening_v2_20261207.zip`
Checksum: `hpc/transfers/phase6_3_hardening_v2_20261207.zip.sha256`

Verify locally in PowerShell from the project root:

```powershell
Get-FileHash .\hpc\transfers\phase6_3_hardening_v2_20261207.zip -Algorithm SHA256
Get-Content .\hpc\transfers\phase6_3_hardening_v2_20261207.zip.sha256
```

The archive contains a staging-root directory, Python source modules, the frozen Protocol A config/manifests, Fold 1/Fold 2 aggregate support references, Phase 5 and Phase 6 synthetic tests, benchmark/compatibility scripts, storage preflight helper, runbook and gated PBS wrapper. It excludes source CSVs, fitted artifacts, validation previews, raw logs, credentials, caches, virtual environments and model files.

## Windows-to-HPC transfer (operator action; not performed here)

From Windows PowerShell, use the approved host/account and transfer the archive and sidecar to the existing project root:

```powershell
scp "E:\ddos_detection_v2\hpc\transfers\phase6_3_hardening_v2_20261207.zip" "richa.kumari@10.16.1.50:/home/richa.kumari/ayushminor/ddos_detection_v2/"
scp "E:\ddos_detection_v2\hpc\transfers\phase6_3_hardening_v2_20261207.zip.sha256" "richa.kumari@10.16.1.50:/home/richa.kumari/ayushminor/ddos_detection_v2/"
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

The compatibility script requires Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4; it runs the full 84-test Phase 5 data-pipeline regression suite and Phase 6 synthetic suite. Any version mismatch or failed test returns nonzero. Then run the 100,000-row bounded synthetic scenario if the 20,000-row check finishes within the accepted resource budget:

```bash
/home/soft/anaconda3/envs/pandas1.5.3/bin/python scripts/benchmark_phase6_synthetic.py --rows 100000 --chunksize 20000
```

The benchmark creates and removes synthetic CSV/report fixtures in a temporary directory. It does not use `--dataset-root` and must not be pointed at the CIC-DDoS2019 directory.

## PBS and real-data gate

`hpc/jobs/phase6_3_fold12_audit_gated.pbs` is preparation-only. It requests one CPU, 8 GiB RAM, no GPU, and an eight-hour walltime. It has no unsupported `#PBS -d` directive and begins with an explicit `cd`. It runs compatibility checks and verifies that the real-data gate is closed. It will stop before dataset paths and site storage preflight unless `PHASE63_REAL_DATA_APPROVED=OWNER_APPROVED` is set; even with that variable the included runner's code-level gate remains false and refuses before path access. **Do not submit this wrapper.**

The production source-row adapter is not yet implemented. Enabling real execution requires a separate reviewed code change, owner approval, exact seven-file November allowlist, source size/mtime before/after checks, frozen manifest and independent support-reference validation, verified fold-specific Phase 5 artifact loaded through `load_artifact`, artifact/config/schema/interval/containment/file checksums, mandatory MI/support checks for Folds 2, and a separate Fold 3 post-freeze token/approval. Existing site quota preflight (`df -k --output=avail` plus `lfs quota -u USER /home` and `scripts/check_storage_headroom.py`) is included after the execution guard in the PBS wrapper. No December path is allowed.
