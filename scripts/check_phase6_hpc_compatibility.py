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
sys.path.insert(0, str(ROOT / "src"))
EXPECTED_PHASE5_TESTS = 84
EXPECTED_PHASE6_TESTS = 48


def discover_project_suites(root: Path = ROOT) -> tuple[unittest.TestSuite, unittest.TestSuite]:
    """Discover each suite with a fresh loader to avoid Python 3.11 root leakage."""
    tests_root = root / "tests"
    phase5 = unittest.TestLoader().discover(
        str(tests_root / "data_pipeline"), pattern="test*.py", top_level_dir=str(tests_root))
    phase6 = unittest.TestLoader().discover(
        str(tests_root / "phase6"), pattern="test*.py", top_level_dir=str(tests_root))
    return phase5, phase6


def probe_exit_code(tests_passed: bool, found: tuple[str, str, str],
                    expected: tuple[str, str, str]) -> int:
    """Keep test failures distinct from an otherwise passing version mismatch."""
    if not tests_passed:
        return 1
    if found != expected:
        return 2
    return 0


def failed_discovery_entries(suite: unittest.TestSuite):
    """Yield unittest discovery failures rather than counting them as real tests."""
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from failed_discovery_entries(test)
        elif isinstance(test, unittest.loader._FailedTest):
            yield test


def main() -> int:
    print(f"Python {platform.python_version()} | pandas {pd.__version__} | NumPy {np.__version__}")
    expected = ("3.11.11", "1.5.3", "1.26.4")
    found = (platform.python_version(), pd.__version__, np.__version__)
    phase5, phase6 = discover_project_suites()
    phase5_count, phase6_count = phase5.countTestCases(), phase6.countTestCases()
    discovery_failures = [*failed_discovery_entries(phase5), *failed_discovery_entries(phase6)]
    print(f"Discovered Phase 5 data-pipeline tests: {phase5_count}")
    print(f"Discovered Phase 6 synthetic tests: {phase6_count}")
    expected_counts = (EXPECTED_PHASE5_TESTS, EXPECTED_PHASE6_TESTS)
    found_counts = (phase5_count, phase6_count)
    if discovery_failures:
        print("Discovery failures (_FailedTest):")
        for failure in discovery_failures:
            print(f"  {failure.id()}: {failure._exception.__class__.__name__}: {failure._exception}")
    if found_counts != expected_counts:
        print(f"TEST DISCOVERY COUNT MISMATCH: expected Phase 5/6={expected_counts}; found={found_counts}")
    print("Running Phase 5 data-pipeline regression suite and Phase 6 synthetic suite.")
    suites = unittest.TestSuite((phase5, phase6))
    result = unittest.TextTestRunner(verbosity=2).run(suites)
    successful = result.wasSuccessful() and not discovery_failures and found_counts == expected_counts
    status = probe_exit_code(successful, found, expected)
    if status == 1:
        print("Synthetic/regression compatibility probe FAILED.")
        return status
    if status == 2:
        print(f"Synthetic suites passed, but HPC compatibility is NOT verified: expected {expected}; found {found}")
        return status
    print("Target-version synthetic Phase 6 compatibility: PASS")
    print(f"Test counts: Phase 5={phase5_count}; Phase 6={phase6_count}; total={phase5_count + phase6_count}.")
    print("No dataset root accepted; no real CSV access; no HPC job or environment change.")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
