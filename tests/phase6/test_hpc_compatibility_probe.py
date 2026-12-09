from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from check_phase6_hpc_compatibility import (
    EXPECTED_PHASE5_TESTS, EXPECTED_PHASE6_TESTS, discover_project_suites,
    failed_discovery_entries, probe_exit_code,
)


def case_ids(suite: unittest.TestSuite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from case_ids(test)
        else:
            yield test.id()


class CompatibilityProbeDiscoveryTests(unittest.TestCase):
    def test_independent_discovery_finds_both_project_suites(self):
        phase5, phase6 = discover_project_suites(ROOT)
        phase5_ids = list(case_ids(phase5))
        phase6_ids = list(case_ids(phase6))
        self.assertEqual(len(phase5_ids), EXPECTED_PHASE5_TESTS)
        self.assertEqual(len(phase6_ids), EXPECTED_PHASE6_TESTS)
        self.assertEqual(list(failed_discovery_entries(phase5)), [])
        self.assertEqual(list(failed_discovery_entries(phase6)), [])
        self.assertTrue(all("data_pipeline" in test_id for test_id in phase5_ids))
        self.assertTrue(all("phase6" in test_id for test_id in phase6_ids))
        self.assertFalse(set(phase5_ids) & set(phase6_ids))

    def test_test_failures_and_version_mismatches_have_nonzero_exit_status(self):
        expected = ("3.11.11", "1.5.3", "1.26.4")
        self.assertEqual(probe_exit_code(False, expected, expected), 1)
        self.assertEqual(probe_exit_code(True, ("3.14.6", "3.1.2", "2.5.5"), expected), 2)
        self.assertEqual(probe_exit_code(True, expected, expected), 0)


if __name__ == "__main__":
    unittest.main()
