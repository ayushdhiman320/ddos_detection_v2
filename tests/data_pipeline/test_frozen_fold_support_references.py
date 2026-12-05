from __future__ import annotations

import csv
import json
import sys
import unittest
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from ddos_detection_v2.data.partitions import PartitionPlan
from ddos_detection_v2.data.support_reference import SupportReferenceError, verify_support_reference
from ddos_detection_v2.data.containment import fingerprint_intervals


class FrozenFoldSupportReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        audit = ROOT / "reports/dataset/phase5/completed_flow_support_50289.mgmt01"
        with (audit / "support_before_after.csv").open(encoding="utf-8-sig", newline="") as stream:
            cls.support_rows = list(csv.DictReader(stream))
        with (audit / "exclusion_by_boundary.csv").open(encoding="utf-8-sig", newline="") as stream:
            cls.boundary_rows = list(csv.DictReader(stream))

    def _inputs(self, number: int):
        reference_path = ROOT / f"configs/splits/protocol_a_binary_fold{number}_audit_reference_v1.json"
        manifest_path = ROOT / (
            "configs/splits/approved_frozen/"
            f"protocol_a_binary_coverage_priority_3fold_fold_{number}_v1_20261204.approved_frozen.json"
        )
        return json.loads(reference_path.read_text(encoding="utf-8")), json.loads(manifest_path.read_text(encoding="utf-8"))

    def test_fold1_and_fold3_references_match_saved_audit_and_frozen_manifests(self):
        for number in (1, 3):
            with self.subTest(fold=number):
                fold_id = f"coverage_priority_3fold-fold-{number}"
                reference, manifest = self._inputs(number)
                plan = PartitionPlan.from_dict(manifest)
                self.assertEqual(reference["fold_id"], fold_id)
                self.assertEqual(plan.fold_id, fold_id)
                self.assertEqual(reference["manifest_id"], plan.manifest_id)
                self.assertEqual(reference["split_intervals_sha256"], manifest["split_intervals_sha256"])
                self.assertEqual(reference["split_intervals_sha256"], fingerprint_intervals(plan))
                self.assertEqual(reference["source_files"], [
                    "LDAP.csv", "MSSQL.csv", "NetBIOS.csv", "Portmap.csv", "Syn.csv", "UDP.csv", "UDPLag.csv"
                ])
                for partition, expected in reference["partitions"].items():
                    rows = [r for r in self.support_rows if r["fold_id"] == fold_id and r["partition"] == partition]
                    binary = {r["label"]: r for r in rows if r["support_type"] == "binary"}
                    assigned = sum(int(r["before_rows"]) for r in binary.values())
                    eligible = sum(int(r["after_rows"]) for r in binary.values())
                    actual = {
                        "assigned_rows": assigned,
                        "eligible_rows": eligible,
                        "excluded_rows": assigned - eligible,
                        "eligible_binary_class_rows": {k: int(v["after_rows"]) for k, v in binary.items()},
                        "eligible_raw_attack_label_rows": {
                            r["label"]: int(r["after_rows"]) for r in rows
                            if r["support_type"] == "raw_attack" and int(r["after_rows"]) > 0
                        },
                    }
                    self.assertEqual(actual, expected)
                    supplied_counts = {
                        1: {
                            "inner_fit": (5167, 23, 5144, 3846, 1298),
                            "inner_validation": (5764656, 10, 5764646, 6717, 5757929),
                        },
                        3: {
                            "inner_fit": (14556097, 633, 14555464, 16830, 14538634),
                            "inner_validation": (4890238, 93, 4890145, 4922, 4885223),
                        },
                    }[number][partition]
                    self.assertEqual((
                        actual["assigned_rows"], actual["excluded_rows"], actual["eligible_rows"],
                        actual["eligible_binary_class_rows"].get("BENIGN"),
                        actual["eligible_binary_class_rows"].get("ATTACK"),
                    ), supplied_counts)

                    excluded_class = {
                        k: int(v["before_rows"]) - int(v["after_rows"])
                        for k, v in binary.items() if int(v["before_rows"]) != int(v["after_rows"])
                    }
                    excluded_raw = {
                        r["label"]: int(r["before_rows"]) - int(r["after_rows"])
                        for r in rows if r["support_type"] == "raw_attack"
                        and int(r["before_rows"]) != int(r["after_rows"])
                    }
                    reasons = defaultdict(int)
                    for row in self.boundary_rows:
                        if row["fold_id"] == fold_id and row["partition"] == partition:
                            reasons[row["primary_reason"]] += int(row["unique_crossing"])
                    evidence = reference["audit_reconciliation"][partition]
                    self.assertEqual(excluded_class, evidence["excluded_binary_class_rows"])
                    self.assertEqual(excluded_raw, evidence["excluded_raw_attack_label_rows"])
                    self.assertEqual(dict(sorted(reasons.items())), evidence["primary_unique_exclusions_by_reason"])

    def test_fold_reference_cannot_be_used_with_another_fold_id(self):
        reference, _ = self._inputs(1)
        with self.assertRaisesRegex(SupportReferenceError, "fold ID"):
            verify_support_reference({"aggregate_rows": []}, reference, fold_id="coverage_priority_3fold-fold-3")

    def test_prepared_pbs_jobs_are_fold_specific_and_keep_approved_resources(self):
        names = set()
        for number in (1, 3):
            path = ROOT / f"hpc/jobs/phase5_preprocessing_fit_fold{number}.pbs"
            text = path.read_text(encoding="utf-8")
            name = next(line.split(maxsplit=2)[2] for line in text.splitlines() if line.startswith("#PBS -N "))
            names.add(name)
            self.assertEqual(name, f"ddos_v2_prep_f{number}")
            self.assertIn(f"fold_{number}_v1_20261204.approved_frozen.json", text)
            self.assertIn(f"protocol_a_binary_fold{number}_audit_reference_v1.json", text)
            self.assertIn(f"/fold-{number}/$RUN_ID", text)
            self.assertIn(f"preprocessing_fold{number}_${{PBS_JOBID:-unknown}}.log", text)
            self.assertIn("#PBS -l select=1:ncpus=1:mem=8gb", text)
            self.assertIn("#PBS -l walltime=08:00:00", text)
            self.assertIn('df -k --output=avail "$PROJECT"', text)
            self.assertIn('lfs quota -u "$QUOTA_USER" /home', text)
            self.assertIn("--minimum-gib 1", text)
            self.assertIn("--chunk-size 20000", text)
            self.assertIn("--scaler standard", text)
            self.assertIn("--limit-rows 5000", text)
            self.assertNotIn("#PBS -d", text)
            self.assertNotRegex(text, r"(?m)^#PBS .*ngpus")
        self.assertEqual(names, {"ddos_v2_prep_f1", "ddos_v2_prep_f3"})


if __name__ == "__main__":
    unittest.main()
