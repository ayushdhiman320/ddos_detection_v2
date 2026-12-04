from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from ddos_detection_v2.data.support_reference import SupportReferenceError, verify_support_reference  # noqa: E402


class SupportReferenceTests(unittest.TestCase):
    def setUp(self):
        self.report = {"aggregate_rows": [
            {"fold_id":"F2","partition":"inner_fit","binary_class":"BENIGN","raw_attack_label":"","disposition":"eligible","rows":3},
            {"fold_id":"F2","partition":"inner_fit","binary_class":"ATTACK","raw_attack_label":"Syn","disposition":"eligible","rows":7},
            {"fold_id":"F2","partition":"inner_fit","binary_class":"BENIGN","raw_attack_label":"","disposition":"excluded","rows":1},
            {"fold_id":"F2","partition":"inner_validation","binary_class":"BENIGN","raw_attack_label":"","disposition":"eligible","rows":2},
        ]}
        self.reference = {"reference_id":"test-v1","source_report":"aggregate.csv","fold_id":"F2","partitions":{
            "inner_fit":{"assigned_rows":11,"eligible_rows":10,"excluded_rows":1,
                "eligible_binary_class_rows":{"ATTACK":7,"BENIGN":3},"eligible_raw_attack_label_rows":{"Syn":7}},
            "inner_validation":{"assigned_rows":2,"eligible_rows":2,"excluded_rows":0,
                "eligible_binary_class_rows":{"BENIGN":2},"eligible_raw_attack_label_rows":{}},
        }}

    def test_reference_match_returns_calculated_support(self):
        result = verify_support_reference(self.report, self.reference, fold_id="F2")
        self.assertTrue(result["matched"])
        self.assertEqual(result["observed_partitions"]["inner_fit"]["eligible_raw_attack_label_rows"], {"Syn":7})

    def test_reference_mismatch_fails_closed(self):
        self.reference["partitions"]["inner_fit"]["eligible_rows"] = 99
        with self.assertRaisesRegex(SupportReferenceError, "eligible_rows"):
            verify_support_reference(self.report, self.reference, fold_id="F2")

    def test_wrong_fold_reference_rejected(self):
        with self.assertRaisesRegex(SupportReferenceError, "fold ID"):
            verify_support_reference(self.report, self.reference, fold_id="F3")


if __name__ == "__main__":
    unittest.main()
