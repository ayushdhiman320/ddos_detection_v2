"""Target-friendly generated checks for new D075 release components."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ddos_detection_v2.data.binary_sequences import verify_sequence_coverage
from ddos_detection_v2.data.hierarchy_routing import HierarchyCounts, HierarchyRouter
from ddos_detection_v2.data.learner_approval import ACQUISITION_ARCHIVE_SHA, learner_binding, refuse_unactivated_learner, verify_learner_grant
from ddos_detection_v2.data.phase66_representation import _json_bytes, sha256
from ddos_detection_v2.data.protocol_b_review import write_provisional_mapping

ROOT = Path(__file__).resolve().parents[2]


class LearnerApprovalTests(unittest.TestCase):
    def test_reviewed_context_requires_exact_release_model_fold_and_pilot(self):
        context = {"model": "ML2", "fold": 2, "run_id": "generated_unit", "source_root": "/test/source",
                   "output_dir": "/test/output/ML2/fold_2/20261202/generated_unit",
                   "learner_release": {"release_id": "generated_context", "commit": "0" * 40, "archive_sha256": "1" * 64,
                                       "manifest_sha256": "2" * 64, "file_index_sha256": "3" * 64},
                   "preprocessing": {"model": "ML2", "fold": 2, "acquisition_release_archive_sha256": ACQUISITION_ARCHIVE_SHA,
                                     "artifact_sha256": "4" * 64, "bundle_sha256": "5" * 64,
                                     "source_inventory_sha256": "6" * 64, "acquisition_approval_sha256": "7" * 64}}
        expected = learner_binding(ROOT, **context)
        self.assertEqual(expected["fit_cap"], 50_000)
        self.assertEqual(sum(expected["fit_quotas"].values()), 50_000)
        self.assertEqual(expected["expected_validation"]["eligible_rows"], 5_091_667)
        self.assertEqual(expected["attack_threshold"], .5)
        record = {**expected, "owner_approved": True, "reviewed_by": "generated test", "reviewed_at_utc": "2000-01-01T00:00:00Z",
                  "decision_reference": "in-memory fixture"}
        raw = _json_bytes(record)
        self.assertEqual(verify_learner_grant(raw, sha256(raw), expected), sha256(raw))
        with self.assertRaises(PermissionError):
            verify_learner_grant(raw, "a" * 64, expected)
        for field, changed in (("fit_cap", 50_001), ("fold_id", "wrong"), ("owner_approved", False)):
            invalid = _json_bytes({**record, field: changed})
            with self.assertRaises(PermissionError):
                verify_learner_grant(invalid, sha256(invalid), expected)
        with self.assertRaisesRegex(ValueError, "model/fold-bound"):
            learner_binding(ROOT, **{**context, "preprocessing": {**context["preprocessing"], "model": "ML3"}})
        with self.assertRaisesRegex(ValueError, "source scope"):
            learner_binding(ROOT, **{**context, "source_root": "/test/source/CSV-01-12"})
        with self.assertRaises(PermissionError):
            refuse_unactivated_learner(record)


class HierarchyTests(unittest.TestCase):
    def test_generic_tree_preserves_conditional_vs_end_to_end_support(self):
        router = HierarchyRouter("root", {"root": {"left": "branch", "right": "leaf-c"},
                                          "branch": {"one": "leaf-a", "two": "leaf-b"}},
                                 leaf_ids=("leaf-a", "leaf-b", "leaf-c"))
        counts = HierarchyCounts(router)
        for actual, decisions in (("leaf-a", {"root": "left", "branch": "one"}),
                                   ("leaf-a", {"root": "right"}),
                                   ("leaf-c", {"root": "left", "branch": "two"})):
            counts.update(actual, *router.route(decisions.__getitem__))
        branch = counts.report()["stages"]["branch"]
        self.assertEqual(branch, {"expected_support": 2, "routed_support": 2, "correct_parent_support": 1, "conditional_correct": 1})
        self.assertEqual(sum(row["rows"] for row in counts.report()["end_to_end"]), 3)
        with self.assertRaises(ValueError):
            router.route(lambda stage: "unknown")
        with self.assertRaises(ValueError):
            counts.update("leaf-a", "leaf-b", (("root", "right"),))

    def test_shared_leaf_and_cycle_are_refused(self):
        for edges in ({"root": {"a": "leaf", "b": "leaf"}}, {"root": {"a": "root"}}):
            with self.assertRaises(ValueError):
                HierarchyRouter("root", edges, leaf_ids=["leaf"])


class CoverageAndTaxonomyTests(unittest.TestCase):
    def test_temporal_coverage_reconciliation_and_absent_label(self):
        report = {"raw_input_support": {"BENIGN": 8, "Syn": 12}, "raw_anchor_support": {"Syn": 6},
                  "rows": 20, "emitted": 6}
        coverage = verify_sequence_coverage(report, expected_raw_input={"BENIGN": 8, "Syn": 12})
        self.assertEqual(coverage["labels_without_windows"], ["BENIGN"])
        self.assertEqual(coverage["raw_window_fraction"], {"BENIGN": 0.0, "Syn": .5})
        with self.assertRaises(ValueError):
            verify_sequence_coverage(report, expected_raw_input={"BENIGN": 8, "Syn": 11})

    def test_exact_provisional_table_inventory(self):
        with TemporaryDirectory() as temp:
            output = Path(temp) / "mapping.csv"
            write_provisional_mapping(output)
            with output.open(encoding="utf-8", newline="") as stream:
                rows = {line["raw_label"]: line for line in csv.DictReader(stream)}
        self.assertEqual(len(rows), 19)
        self.assertEqual(sum(line["recorded_december_group_presence"] == "True" and line["november_group_rows"] == "0"
                             for line in rows.values()), 11)
        self.assertTrue(all(line["approval_status"] == "provisional" for line in rows.values()))
        self.assertNotEqual(rows["DrDoS_UDP"]["candidate_label"], rows["UDP"]["candidate_label"])
