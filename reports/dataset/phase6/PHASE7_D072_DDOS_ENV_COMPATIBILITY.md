# D072 follow-up — binary environment compatibility

## Runtime boundary

Propose `ddos_env` as the common model runtime for ML1 (Logistic Regression), ML2 (Random Forest), ML3 (XGBoost), DL1 and DL2. The owner reported that its Python 3.10.20, NumPy 2.2.6, pandas 2.3.3, scikit-learn 1.7.2, XGBoost 3.2.0, joblib 1.5.3 and PyTorch 2.5.1+cu121 were importable. The Torch build targets CUDA 12.1. CUDA was unavailable on the unallocated management node. CPU and GPU compatibility on the target remain separate acceptance steps.

Keep `pandas1.5.3` as the data-processing runtime with Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4. The generated bridge checks the existing Representation B JSON format across these runtimes. Each model-specific artifact retains its loader-validated feature order, split binding, scale, imputation and scaling profile. The suite checks all three model identities, refuses modified bytes, and compares 16 finite 59-column float64 vectors per identity at `rtol=atol=1e-12`. It includes zero duration, undefined rate, the preserved `-1` initial-window sentinel, and standard versus unscaled profiles. Numerical equivalence on these fixtures cannot establish equivalence for source ingestion, a production artifact, or saved estimators across versions.

The synthetic suite keeps D068's 59-feature order, D040's fixed ATTACK threshold of 0.5, the frozen containment and split rules, and the 14 core plus two optional portfolio. Neither real binary training nor Phase 9 sequence execution is enabled. No dependency changes, HPC execution, real input reads, or operational artifact fitting are part of this checkpoint. The owner-reported Fold 3 job runs independently from this release.

## D071 API and numerical review

| Area | Compatibility assessment and verification |
| --- | --- |
| ML1 and scikit-learn 1.7.2 | `lbfgs`, `C`, `predict_proba` and `classes_` are supported by this version. D071 does not use the deprecated `multi_class` argument. Retain `C` for 1.7.2. Treat solver convergence and library/BLAS differences as numerical risks and verify finite scores and the `[0, 1]` class order. [1.7 API](https://scikit-learn.org/1.7/modules/generated/sklearn.linear_model.LogisticRegression.html) |
| ML2 and joblib 1.5.3 | Forest predictions are checked with the same installed library stack after write/reload. Joblib uses pickle semantics. Loading is restricted to locally generated trusted smoke checkpoints; do not exchange or load untrusted estimator binaries. Record dependency versions for any future separately authorized estimator archive. [Model persistence](https://scikit-learn.org/1.7/model_persistence.html) |
| ML3 and XGBoost 3.2.0 | The supported wrapper uses `binary:logistic`, `hist`, and constructor-level `eval_metric`. Native `.json` model I/O now replaces joblib for the generated XGBoost checkpoint. Reload into the wrapper and check class order and score equivalence. Native model files and future experiment configuration are separate records. Histogram, thread and library differences can affect probabilities even when interfaces are stable. [3.2 Python API](https://xgboost.readthedocs.io/en/release_3.2.0/python/python_api.html) |
| Representation B | NumPy 2 changes type promotion and has a binary ABI break. The portable bridge takes finite float64 at the estimator boundary, uses explicit float32 tensors for DL, and requires versions plus numerical agreement before acceptance. Keep producer ingestion in the verified pandas 1.5.3 stack; a passing generated fixture bridge does not establish production parser parity with pandas 2.3.3. [NumPy migration guide](https://numpy.org/doc/2.2/numpy_2_0_migration_guide.html) [pandas 2.3.3 release notes](https://pandas.pydata.org/docs/whatsnew/v2.3.3.html) |
| DL1 and DL2 | Use state dictionaries with explicit `weights_only=True`, CPU map and strict state/schema/config checks. Determinism can depend on the CUDA driver, cuDNN, kernels and GPU model. The probe turns benchmarking and TF32 off, requires deterministic algorithms, and sets `CUBLAS_WORKSPACE_CONFIG` before importing PyTorch. Failure for either network blocks GPU acceptance until reviewed. [PyTorch serialization](https://docs.pytorch.org/docs/stable/notes/serialization.html) [RNN determinism](https://docs.pytorch.org/docs/stable/cudnn_rnn_determinism.html) |

## Release and local evidence

The source-only `binary_ddos_env_synthetic_v1.zip` has one versioned root and includes the independent GPU entry point. No source CSV, private HPC records, archive of weights, environment or authorization is packaged. The [sanitized release receipt](PHASE7_D072_DDOS_ENV_COMPATIBILITY_RECEIPT_v1.json) binds the source commit, ZIP, manifest, file index, GPU probe digest and local extracted test evidence. The generated model reports are software checks. Timing and memory observations apply to the local CPU smoke only, and generated metrics are excluded from research performance tables.

After owner review, use a separately allocated compute shell for each applicable check. Suggested ceilings are four CPU cores, 4 GiB RAM and 20 minutes for CPU, and one CPU core, 4 GiB host RAM, one GPU and 10 minutes for the minimal GPU verification. These are planning estimates, not scheduler measurements. The GPU test uses four generated windows, 16 steps and 59 channels. Actual driver sufficiency, kernel determinism and peak allocated VRAM are pending the allocated GPU result.

## Transfer and HPC command reference

After approval, from Windows PowerShell in the project root. Enter the existing approved SSH alias or `user@host` when prompted. Use an existing authorized connection. The release remains outside the public Git tree.

```powershell
$release = 'binary_ddos_env_synthetic_v1'
$bundle = Join-Path (Get-Location) "hpc\transfers\$release"
$receipt = Get-Content "reports\dataset\phase6\PHASE7_D072_DDOS_ENV_COMPATIBILITY_RECEIPT_v1.json" -Raw | ConvertFrom-Json
if ((Get-FileHash -Algorithm SHA256 (Join-Path $bundle "$release.zip")).Hash.ToLowerInvariant() -ne $receipt.archive_sha256) { throw 'Archive checksum mismatch' }
$target = Read-Host 'Existing HPC SSH alias or user@host'
scp (Join-Path $bundle "$release.zip") (Join-Path $bundle "$release.zip.sha256") "${target}:."
if ($LASTEXITCODE -ne 0) { throw 'SCP failed' }
```

CPU check in an authorized Linux shell with allocated CPUs. Paste the reviewed ZIP digest from the Git-tracked receipt, independently of the uploaded sidecar. Set `PRODUCER_PY` to the full executable path of the existing `pandas1.5.3` environment. Keep generated outputs private. The script uses fresh directories, so leave an incomplete run intact and choose a new private parent for any retry.

```bash
set -euo pipefail
umask 077
release=binary_ddos_env_synthetic_v1
cd "$HOME"
archive="$HOME/$release.zip"
read -r -p 'Reviewed archive SHA256 from Git receipt: ' expected
[[ "$expected" =~ ^[0-9a-f]{64}$ ]]
printf '%s  %s\n' "$expected" "$archive" | sha256sum -c -
sha256sum -c "$release.zip.sha256"
private=$(mktemp -d "$HOME/$release.XXXXXX")
unzip -q "$archive" -d "$private"
cd "$private/$release"
sha256sum -c phase6_release.sha256
DDOS_PY="$HOME/.conda/envs/ddos_env/bin/python"
read -r -p 'Absolute pandas1.5.3 Python executable: ' PRODUCER_PY
test -x "$DDOS_PY" && test -x "$PRODUCER_PY"
export PYTHONPATH="$PWD/src:$PWD/scripts" PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
CUDA_VISIBLE_DEVICES='' "$PRODUCER_PY" -B scripts/verify_binary_target_compat.py --produce "$private/bridge"
CUDA_VISIBLE_DEVICES='' "$DDOS_PY" -B scripts/verify_binary_target_compat.py --cpu "$private/bridge" --output "$private/cpu"
CUDA_VISIBLE_DEVICES='' "$DDOS_PY" -B -m unittest discover -s tests/binary -v 2>&1 | tee "$private/cpu-tests.log"
grep -Eq '^Ran 11 tests ' "$private/cpu-tests.log"
if grep -Eq '^OK \(skipped=' "$private/cpu-tests.log"; then exit 1; fi
"$DDOS_PY" -B scripts/run_binary_synthetic.py --assert-real-disabled
sha256sum -c phase6_release.sha256
cat "$private/cpu/verification.json"
printf 'Verified extraction and receipts: %s\n' "$private"
```

For the minimal GPU check, use the same checksum-verified extraction from a shell with one allocated visible GPU. Enter the directory printed by the CPU check. Do not alter scheduler-supplied device visibility. Save the result without copying checkpoints into Git.

```bash
set -euo pipefail
umask 077
read -r -p 'Verified private release parent from the CPU check: ' private
cd "$private/binary_ddos_env_synthetic_v1"
sha256sum -c phase6_release.sha256
DDOS_PY="$HOME/.conda/envs/ddos_env/bin/python"
test -x "$DDOS_PY"
export PYTHONPATH="$PWD/src:$PWD/scripts" PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
CUBLAS_WORKSPACE_CONFIG=:4096:8 "$DDOS_PY" -B scripts/verify_binary_gpu_synthetic.py --output "$private/gpu.json"
sha256sum -c phase6_release.sha256
cat "$private/gpu.json"
```

CPU acceptance requires trusted archive and extracted checksums, exact producer and target version checks, `local_cpu_build: false`, three passing bridge comparisons, five completed checkpoint round trips, all 11 tests without skips, and both real-execution gates closed. GPU acceptance requires exactly one visible CUDA device, the exact stack, CUDA build 12.1, finite nonzero gradients, matching repeated outputs and gradients with zero tolerance, exact restored outputs for both architectures, and a successful receipt including peak allocated device memory. Keep both receipts in the verification record. Neither receipt switches on a real execution gate.
