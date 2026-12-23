# D072 binary model target environment diagnostic

The diagnostic is read-only. It records the exact Python version, installed metadata and importability for NumPy, pandas, scikit-learn, XGBoost, joblib and PyTorch. It records PyTorch's CUDA build version and visible availability, plus read-only NVIDIA driver/device names and memory where the query is available. It creates no fixture, accesses no project data, installs nothing, and launches no model kernels or PBS jobs. Capture the output privately in an already approved environment.

After separate permission to transfer the diagnostic, or from an approved existing checkout:

```bash
read -rp 'Approved Python executable (absolute): ' D071_PYTHON
"$D071_PYTHON" -B scripts/diagnose_binary_target_environment.py
```

Run this in the intended execution environment. A login node may have no visible GPU even if the GPU queue is usable. An import and device query establish inventory, with CPU and GPU model execution compatibility still separate. Compare the output against the exact proposed D071 dependency matrix before any separately approved CPU synthetic check. Never install or replace HPC packages from this diagnostic. The dedicated Fold 3 activation candidate does not require these model dependencies.

ML1, ML2 and ML3 retain independent model/fold execution units after common readiness and explicit batch approval. ML1 completion is not a prerequisite. DL1/DL2 remain gated on genuine Phase 9 sequence acceptance plus separately tested GPU/runtime compatibility. [D071 model and resource proposal](PHASE7_D071_BINARY_PREPARATION.md)
