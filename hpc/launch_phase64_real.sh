#!/bin/bash
# Guarded Phase 6.4 Fold 2 launcher. Only for a separately authorized real run.
set -Eeuo pipefail
umask 077

: "$PHASE64_PYTHON" "$PHASE64_PROJECT_ROOT" "$PHASE64_RUN_DIR" "$PHASE64_DATASET_ROOT"
: "$PHASE64_AUTHORIZATION_FILE" "$PHASE64_LUSTRE_MOUNT" "$PHASE64_ARCHIVE"
: "$PHASE64_COMMIT" "$PHASE64_ARCHIVE_SHA" "$PHASE64_MANIFEST_SHA" "$PHASE64_INDEX_SHA"
code_root="$(pwd -P)"
project="$(realpath -e -- "$PHASE64_PROJECT_ROOT")"
source_root="$(realpath -e -- "$PHASE64_DATASET_ROOT")"
run="$(realpath -m -- "$PHASE64_RUN_DIR")"
case "$run/" in
  "$project/"*) ;;
  *) printf '%s\n' 'Run directory must be inside the project.' >&2; exit 2 ;;
esac
case "$run/" in
  "$project/"|"$code_root/"*|"$source_root/"*|*/CSV-01-12/*|*/CSV-03-11/*)
    printf '%s\n' 'Run directory must be new and outside the release and source trees.' >&2
    exit 2 ;;
esac
mkdir -- "$run"
exec > "$run/application.log" 2>&1
start="$("$PHASE64_PYTHON" -B -c 'import time; print(time.monotonic_ns())')"
finish() {
  status=$?
  printf '%s\n' "$status" > "$run/exit_status"
  elapsed="$("$PHASE64_PYTHON" -B -c 'import sys,time; print((time.monotonic_ns()-int(sys.argv[1]))/1e9)' "$start")"
  printf 'FINISHED_UTC=%s ELAPSED_SECONDS=%s EXIT=%s\n' "$(date -u +%FT%TZ)" "$elapsed" "$status"
}
trap finish EXIT
printf 'STARTED_UTC=%s PBS_JOB_ID=%s\n' "$(date -u +%FT%TZ)" "$PBS_JOBID"
unset PYTHONPYCACHEPREFIX
export PYTHONPATH="$code_root/src" PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1

"$PHASE64_PYTHON" -B scripts/verify_phase64_release.py --archive "$PHASE64_ARCHIVE" \
  --source-commit "$PHASE64_COMMIT" --archive-sha "$PHASE64_ARCHIVE_SHA" \
  --manifest-sha "$PHASE64_MANIFEST_SHA" --index-sha "$PHASE64_INDEX_SHA"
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
"$PHASE64_PYTHON" -B scripts/run_phase64_assessment.py --real-data --chunk-size 20000 \
  --dataset-root "$source_root" --output-dir "$run/assessment" \
  --authorization-file "$PHASE64_AUTHORIZATION_FILE" --release-archive "$PHASE64_ARCHIVE" \
  --reviewed-commit "$PHASE64_COMMIT"
"$PHASE64_PYTHON" -B - "$run/assessment/assessment_provenance.json" <<'PY'
import json
import sys
with open(sys.argv[1], encoding="utf-8") as stream:
    evidence = json.load(stream)
if (evidence["scope"], evidence["status"]) != ("real_fold2_fit_only", "complete"):
    raise SystemExit("Real assessment did not publish a complete result")
PY
printf '%s\n' 'PHASE64_REAL_FOLD2_ASSESSMENT_COMPLETE'
