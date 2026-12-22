# Phase 6.6 target synthetic compatibility package

This release exercises the generated Representation B fixture and test suite. It has no real-data runner, source-root option, training step, PBS wrapper or approval file. Do not submit it to PBS. Target compatibility remains pending until results from the approved target Python environment are reviewed. Use an approved project-owned transfer and execution directory and a fresh, private results destination.

## Verify and run after transfer

Use Bash in the target environment. Configure the site's existing approved Python executable as `PHASE66_PYTHON`, and supply the absolute archive path and a new extraction parent. The checksum sidecar must accompany the archive. Check its printed fingerprint against the committed receipt before proceeding.

```bash
set -euo pipefail
: "${PHASE66_PYTHON:?Set the approved Python executable}"
: "${PHASE66_ARCHIVE:?Set the absolute ZIP path}"
: "${PHASE66_EXTRACT_PARENT:?Set a new extraction directory}"
test -x "$PHASE66_PYTHON"
(cd "$(dirname "$PHASE66_ARCHIVE")" && sha256sum -c "$(basename "$PHASE66_ARCHIVE").sha256")
mkdir -- "$PHASE66_EXTRACT_PARENT"
unzip -q "$PHASE66_ARCHIVE" -d "$PHASE66_EXTRACT_PARENT"
cd "$PHASE66_EXTRACT_PARENT/phase66_representation_b_synthetic_v1"
sha256sum -c phase6_release.sha256
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/src:$PWD/scripts"
"$PHASE66_PYTHON" -B -c 'import platform,pandas,numpy; v=(platform.python_version(),pandas.__version__,numpy.__version__); print(v); assert v==("3.11.11","1.5.3","1.26.4")'
"$PHASE66_PYTHON" -B scripts/run_phase66_synthetic.py --assert-real-disabled
if "$PHASE66_PYTHON" -B scripts/run_phase66_synthetic.py --real-data; then exit 1; fi
"$PHASE66_PYTHON" -B -m unittest discover -s tests/phase66 -v
"$PHASE66_PYTHON" -B scripts/run_phase66_synthetic.py --synthetic --require-target-versions \
  --rows 3000 --chunk-size 137 --output-dir "$PHASE66_EXTRACT_PARENT/phase66_synthetic_verification_001"
sha256sum -c phase6_release.sha256
```

Return the version/exit evidence, 13 targeted-test results, output `verification.json`, and its artifact checksum sidecar for review. Keep any private console or paths out of Git. This procedure has no clock-based waiting or expiry and does not create any real run authorization.
