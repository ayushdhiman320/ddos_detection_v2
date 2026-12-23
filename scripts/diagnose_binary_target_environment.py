#!/usr/bin/env python3
"""Read-only package and GPU probes for future binary compatibility review."""
import importlib
from importlib import metadata
import json
import platform
import shutil
import subprocess


def installed(distribution):
    try:
        return metadata.version(distribution)
    except metadata.PackageNotFoundError:
        return None


def probe():
    packages = {"numpy": "numpy", "pandas": "pandas", "scikit-learn": "sklearn", "xgboost": "xgboost",
                "joblib": "joblib", "torch": "torch"}
    found = {}
    for package, module in packages.items():
        found[package] = {"distribution_version": installed(package), "importable": False}
        try:
            importlib.import_module(module)
            found[package]["importable"] = True
        except Exception as exc:
            found[package]["import_error_type"] = type(exc).__name__
    cuda = {"torch_build_cuda_version": None, "torch_cuda_available": None, "visible_device_count": None}
    if found["torch"]["importable"]:
        torch = importlib.import_module("torch")
        cuda["torch_build_cuda_version"] = torch.version.cuda
        try:
            cuda["torch_cuda_available"] = torch.cuda.is_available()
            cuda["visible_device_count"] = torch.cuda.device_count()
        except Exception as exc:
            cuda["error_type"] = type(exc).__name__
    executable = shutil.which("nvidia-smi")
    driver = {"tool_present": executable is not None, "query_succeeded": False}
    if executable:
        try:
            result = subprocess.run([executable, "--query-gpu=name,driver_version,memory.total",
                                     "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10)
            driver["query_succeeded"] = result.returncode == 0
            driver["devices"] = result.stdout.splitlines() if result.returncode == 0 else []
        except (OSError, subprocess.TimeoutExpired) as exc:
            driver["error_type"] = type(exc).__name__
    return {"scope": "read_only_environment_diagnostic", "python": platform.python_version(),
            "packages": found, "cuda": cuda, "nvidia_smi": driver,
            "training_or_gpu_execution_accepted": False}


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2, allow_nan=False))
