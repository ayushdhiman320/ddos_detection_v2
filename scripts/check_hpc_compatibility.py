"""Verify imports and the synthetic project suite in the current Python env.

Run inside the HPC pandas1.5.3 environment after uploading the project. This
does not read source datasets, submit jobs, fit preprocessing, or train models.
"""
from __future__ import annotations

import importlib
import importlib.metadata
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main() -> int:
    print("Python:", sys.version.replace("\n", " "))
    failures = []
    if sys.version_info < (3, 9):
        failures.append("Python >= 3.9 is required by current type syntax and pathlib usage")
    packages = ("pandas", "numpy", "matplotlib", "seaborn", "scikit-learn", "xgboost", "torch")
    for package in packages:
        try:
            module_name = {"scikit-learn": "sklearn"}.get(package, package)
            module = importlib.import_module(module_name)
            version = getattr(module, "__version__", None) or importlib.metadata.version(package)
            print(f"{package}: {version}")
        except Exception as exc:
            label = "optional for current preprocessing; needed only by later figures/models" if package in {"matplotlib", "seaborn", "scikit-learn", "xgboost", "torch"} else "required by the current preprocessing environment"
            print(f"{package}: unavailable ({label}; {type(exc).__name__}: {exc})")
            if package in {"pandas", "numpy"}:
                failures.append(f"{package} import failed")
    try:
        import ddos_detection_v2.data.artifacts
        import ddos_detection_v2.data.pipeline
        import ddos_detection_v2.data.preprocessing
        print("Project imports: passed")
    except Exception as exc:
        failures.append(f"project import failed: {type(exc).__name__}: {exc}")
    print("Running synthetic-only verification suite...")
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "prepare_dataset.py"), "verify"], cwd=str(ROOT), check=False)
    if result.returncode:
        failures.append(f"synthetic suite failed with exit code {result.returncode}")
    else:
        print("Synthetic suite: passed")
    if failures:
        print("COMPATIBILITY: FAIL")
        for failure in failures:
            print("-", failure)
        return 1
    print("COMPATIBILITY: preprocessing prototype passed synthetic verification in this environment")
    print("Optional Matplotlib/Seaborn, scikit-learn, XGBoost and torch versions are informational; verify the package required by each later phase before use.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
