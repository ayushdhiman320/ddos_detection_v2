# D071 generated-only binary verification

The model and Phase 9 source gates are closed. The package contains only implementation source, frozen config identities, generated-fixture tests and this runbook. No source rows, fitted model weights or Python wheels are included. Use the archive digest and manifest from the separate receipt. Extract into a fresh directory and verify `phase6_release.sha256` before and after.

Local software verification used Python 3.14.6, NumPy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0, XGBoost 3.5.0, joblib 1.6.0 and Torch 2.16.0+cpu. See the [preparation report](PHASE7_D071_BINARY_PREPARATION.md) for an unverified target dependency proposal. Do not install or replace HPC packages from this procedure. Use an independently approved environment and stop if any dependency fails to import.

```bash
set -euo pipefail
: "${D071_PYTHON:?Set approved Python executable}"
: "${D071_OUTPUT_PARENT:?Set a new generated-only output directory}"
sha256sum -c phase6_release.sha256
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src:$PWD/scripts"
"$D071_PYTHON" -B -c 'from importlib.metadata import version; print({x:version(x) for x in ("numpy","pandas","scikit-learn","xgboost","joblib","torch")})'
"$D071_PYTHON" -B scripts/run_binary_synthetic.py --assert-real-disabled
if "$D071_PYTHON" -B scripts/run_binary_synthetic.py --real-data; then exit 1; fi
"$D071_PYTHON" -B -m unittest discover -s tests/binary -v
mkdir -- "$D071_OUTPUT_PARENT"
for model in ML1 ML2 ML3 DL1 DL2; do
  "$D071_PYTHON" -B scripts/run_binary_synthetic.py --synthetic --model "$model" --output-dir "$D071_OUTPUT_PARENT/$model"
done
"$D071_PYTHON" -B scripts/run_binary_synthetic.py --summarize "$D071_OUTPUT_PARENT"/*/result.json
sha256sum -c phase6_release.sha256
```

A test skip does not establish compatibility. Verify both dependency smoke tests ran. Model artifact loading remains restricted to freshly produced local synthetic bytes. A null primary Fold 2/Fold 3 aggregate is expected in the generated Fold 2-only runner. No training submission command is provided.
