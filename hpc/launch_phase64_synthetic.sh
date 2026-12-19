#!/bin/bash
# Synthetic-only launcher. Run with bash from the verified extracted release.
set -Eeuo pipefail
umask 077

: "$PHASE64_PYTHON"
: "$PHASE64_RUN_DIR"
: "$PHASE64_ARCHIVE"
: "$PHASE64_COMMIT"
: "$PHASE64_ARCHIVE_SHA"
: "$PHASE64_MANIFEST_SHA"
: "$PHASE64_INDEX_SHA"
: "$PHASE64_LUSTRE_MOUNT"

code_root="$(pwd -P)"
run="$(realpath -m -- "$PHASE64_RUN_DIR")"
case "$run/" in
  "$code_root/"*|*/CSV-01-12/*|*/CSV-03-11/*)
    printf '%s\n' 'Use a fresh project-owned run directory outside the extracted release and source trees.' >&2
    exit 2
    ;;
esac
mkdir -- "$run"
exec > "$run/application.log" 2>&1
start="$SECONDS"
finish() {
  status=$?
  printf '%s\n' "$status" > "$run/exit_status"
  printf 'FINISHED_UTC=%s ELAPSED_SECONDS=%s EXIT=%s\n' "$(date -u +%FT%TZ)" "$((SECONDS-start))" "$status"
}
trap finish EXIT
printf 'STARTED_UTC=%s PBS_JOB_ID=%s\n' "$(date -u +%FT%TZ)" "${PBS_JOBID:-interactive}"
unset DATASET_ROOT PHASE64_DATASET_ROOT PHASE64_AUTHORIZATION_FILE PYTHONPYCACHEPREFIX
export PYTHONPATH="$code_root/src" PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1

"$PHASE64_PYTHON" -B scripts/verify_phase64_release.py --archive "$PHASE64_ARCHIVE" \
  --source-commit "$PHASE64_COMMIT" --archive-sha "$PHASE64_ARCHIVE_SHA" \
  --manifest-sha "$PHASE64_MANIFEST_SHA" --index-sha "$PHASE64_INDEX_SHA"
bash -n hpc/launch_phase64_synthetic.sh
bash -n hpc/jobs/phase64_synthetic_verification.pbs
bash -n hpc/jobs/phase64_fold2_assessment.pbs
"$PHASE64_PYTHON" -B - <<'PY'
import platform
import numpy
import pandas
found = (platform.python_version(), pandas.__version__, numpy.__version__)
print("Target versions:", found, flush=True)
if found != ("3.11.11", "1.5.3", "1.26.4"):
    raise SystemExit("unexpected target environment")
PY
PHASE64_DF="$(df -k --output=avail "$run")"
PHASE64_QUOTA="$(lfs quota -u "$(id -un)" "$PHASE64_LUSTRE_MOUNT")"
export PHASE64_DF PHASE64_QUOTA PHASE64_LUSTRE_MOUNT
"$PHASE64_PYTHON" -B - <<'PY'
import os
from ddos_detection_v2.data.storage import enforce_minimum_headroom, parse_df_available_kib, parse_lustre_quota
enforce_minimum_headroom(parse_df_available_kib(os.environ["PHASE64_DF"]),
    parse_lustre_quota(os.environ["PHASE64_QUOTA"], os.environ["PHASE64_LUSTRE_MOUNT"]))
print("Storage preflight passed")
PY
"$PHASE64_PYTHON" -B -m unittest discover -s tests/phase64 -v
"$PHASE64_PYTHON" -B scripts/run_phase64_assessment.py --assert-real-disabled
"$PHASE64_PYTHON" -B scripts/run_phase64_assessment.py --synthetic --rows 260000 \
  --chunk-size 20000 --output-dir "$run/assessment"
"$PHASE64_PYTHON" -B - "$run/assessment/assessment_provenance.json" <<'PY'
import json
import sys
with open(sys.argv[1], encoding="utf-8") as stream:
    evidence = json.load(stream)
assert evidence["status"] == "complete" and evidence["scope"] == "synthetic_only"
assert [s["seed"] for s in evidence["samples"]] == [20261205, 20261206]
for sample in evidence["samples"]:
    assert sample["natural"] == 100000 and sample["attack_selected"] == 25000
    assert all(n == 12047 for n in sample["per_attack_label_retained"].values())
    assert len(sample["per_attack_label_retained"]) == 4
print("Synthetic saturation and numerical finalization verified")
PY
printf '%s\n' 'PHASE64_SYNTHETIC_VERIFICATION_COMPLETE'
