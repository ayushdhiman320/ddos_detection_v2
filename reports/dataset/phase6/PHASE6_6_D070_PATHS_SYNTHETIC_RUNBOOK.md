# D070 consolidated compatibility runbook

This package exercises generated fixtures for the one-pass Fold 3 collector and two-pass Representation B acquisition adapter. It contains no real activation or PBS script. Both real CLI requests must fail. Use the approved site Python 3.11.11 with pandas 1.5.3 and NumPy 1.26.4, a verified ZIP and sidecar, and a new project-owned extraction directory. No transfer or execution is authorized by this file.

```bash
set -euo pipefail
: "${PHASE66_PYTHON:?Set approved absolute Python executable}"
: "${PHASE66_ARCHIVE:?Set absolute ZIP path}"
: "${PHASE66_EXTRACT_PARENT:?Set new extraction parent}"
(cd "$(dirname "$PHASE66_ARCHIVE")" && sha256sum -c "$(basename "$PHASE66_ARCHIVE").sha256")
mkdir -- "$PHASE66_EXTRACT_PARENT"
unzip -q "$PHASE66_ARCHIVE" -d "$PHASE66_EXTRACT_PARENT"
cd "$PHASE66_EXTRACT_PARENT/phase66_d070_paths_synthetic_v1"
sha256sum -c phase6_release.sha256
export PYTHONPATH="$PWD/src:$PWD/scripts" PYTHONDONTWRITEBYTECODE=1
"$PHASE66_PYTHON" -B -c 'import platform,pandas,numpy; assert (platform.python_version(),pandas.__version__,numpy.__version__)==("3.11.11","1.5.3","1.26.4")'
"$PHASE66_PYTHON" -B -m unittest discover -s tests/phase66 -v
for operation in fold3_descriptive_confirmation representation_b_fit; do
  "$PHASE66_PYTHON" -B scripts/run_phase66_paths.py --operation "$operation" --assert-real-disabled
  if "$PHASE66_PYTHON" -B scripts/run_phase66_paths.py --operation "$operation" --real-data; then exit 1; fi
  "$PHASE66_PYTHON" -B scripts/run_phase66_paths.py --operation "$operation" --synthetic --require-target-versions \
    --output-dir "$PHASE66_EXTRACT_PARENT/generated_$operation"
done
sha256sum -c phase6_release.sha256
```

Compare the ZIP, manifest and index against the published receipt before proceeding. Return the test count, gate assertions and per-operation `verification.json` files after any separately approved target verification. Keep the physical extraction, local paths and console logs private.
