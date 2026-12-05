#!/usr/bin/env python3
"""Target-HPC probe; synthetic tests only, never reads dataset files."""
from __future__ import annotations

import platform
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    print(f"Python {platform.python_version()} | pandas {pd.__version__} | NumPy {np.__version__}")
    expected = ("3.11.11", "1.5.3", "1.26.4")
    found = (platform.python_version(), pd.__version__, np.__version__)
    if found != expected:
        print(f"COMPATIBILITY NOT VERIFIED: expected Python/pandas/NumPy {expected}; found {found}")
        return 2
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests" / "phase6"))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        print("Synthetic compatibility probe FAILED.")
        return 1
    print("Target-version synthetic Phase 6 compatibility: PASS")
    print("No dataset root accepted; no real CSV access; no HPC job or environment change.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
