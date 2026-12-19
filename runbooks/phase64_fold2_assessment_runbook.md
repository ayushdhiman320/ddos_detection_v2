# Phase 6.4 Fold 2 assessment preparation

`hpc/jobs/phase64_fold2_assessment.pbs` is a preparation-only wrapper. It verifies the closed gate and exits 3. Do not submit it for source assessment. The proposed PBS ceiling is workq, one CPU, 8 GiB RAM, eight hours, zero GPUs, and 20,000 rows per chunk.

## Target verification when separately authorized

Use a reviewed checkout and privately configure the existing Python interpreter. Run from the project root. None of the commands below requires access to source CSVs. Keep generated results under a fresh project-owned path.

```bash
export PYTHONPATH="$PWD/src"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
: "${PHASE64_PYTHON:?set the approved Python executable}"
"$PHASE64_PYTHON" -B scripts/check_phase6_hpc_compatibility.py
"$PHASE64_PYTHON" -B -m unittest discover -s tests/phase64 -v
bash -n hpc/jobs/phase64_fold2_assessment.pbs
"$PHASE64_PYTHON" -B scripts/run_phase64_assessment.py --assert-real-disabled
"$PHASE64_PYTHON" -B scripts/run_phase64_assessment.py --synthetic --rows 20000 --chunk-size 20000 \
  --output-dir reports/dataset/phase6/phase64_target_synthetic_001
```

Expected environment is Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4. The existing Phase 5/6 release discovery stays at 84/77. The Phase 6.4 suite is separate. Its optional renderer test skips when Matplotlib is absent. The analysis, collector, and PBS gate need no scikit-learn, XGBoost, PyTorch, or Matplotlib. A direct `--real-data` request should exit 3 before path access. Use an allocated compute session for a substantial synthetic workload. Target compatibility and resource measurements remain unverified.

## Read-only storage preflight for a future approved run

Apply the accepted storage parsers to filesystem availability and Lustre user quota. Use the actual mount and project path supplied privately by the operator.

```bash
: "${PHASE64_PROJECT_ROOT:?set the project path}"
: "${PHASE64_LUSTRE_MOUNT:?set the Lustre mount}"
PHASE64_DF="$(df -k --output=avail "$PHASE64_PROJECT_ROOT")" || exit 1
PHASE64_QUOTA="$(lfs quota -u "$(id -un)" "$PHASE64_LUSTRE_MOUNT")" || exit 1
export PHASE64_DF PHASE64_QUOTA PHASE64_LUSTRE_MOUNT
"$PHASE64_PYTHON" -B - <<'PY'
import os
from ddos_detection_v2.data.storage import (
    enforce_minimum_headroom, parse_df_available_kib, parse_lustre_quota,
)
available = parse_df_available_kib(os.environ["PHASE64_DF"])
quota = parse_lustre_quota(os.environ["PHASE64_QUOTA"], os.environ["PHASE64_LUSTRE_MOUNT"])
enforce_minimum_headroom(available, quota)
print("Storage preflight passed")
PY
```

If either probe fails or the format cannot be interpreted, stop. This checks at least 1 GiB of filesystem and applicable quota headroom, including the soft limit. Do not use unsupported PBS working-directory directives.

## Future authorization design

Require explicit owner approval for a single named Fold 2 run and a reviewed activation change. Reuse the V8 authorization and release-identity approach at the CLI and source-open boundary. Bind the record to Phase 6.4, a specific release and source commit, exact Fold 2 manifest, support reference, registry/config and containment fingerprints, seven-file inventory, output version, resource ceiling and UTC expiry. If a future candidate MI sensitivity uses an existing artifact, also bind its verified fold and digest. Keep the authorization private. Review the target probe and read-only storage evidence before any future submission. Do not repurpose a Phase 6.3 authorization.

The available lower-level adapter accepts generated marked fixtures only. Adding a real implementation requires a review of actual frozen support reconciliation, pre-source enforcement, source stability, resource use and fail-closed output behavior. Validate on target before authorizing an actual PBS submission. December and Fold 3 remain locked, and only Fold 2 eligible fit rows may contribute candidate statistics.
