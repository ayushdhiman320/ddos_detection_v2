"""Generated contracts for the independent D075 preparation paths."""
from pathlib import Path
import unittest

from ddos_detection_v2.data.binary_dl import BinaryTemporal, DLConfig, evaluate_generated_validation_segments
from ddos_detection_v2.data.binary_sequences import Flow, GeneratedSequenceReplay
from ddos_detection_v2.data.hierarchy_routing import HierarchyRouter, evaluate_generated_hierarchy
from ddos_detection_v2.data.learner_approval import ACQUISITION_ARCHIVE_SHA, learner_binding
from ddos_detection_v2.data.learner_batch_review import review_learner_wave
from ddos_detection_v2.data.phase66_representation import _json_bytes, sha256
from ddos_detection_v2.data.protocol_b_review import GeneratedCaptureBlock, review_generated_leaf_coverage

ROOT = Path(__file__).resolve().parents[2]


def unit(model, *, bundle="4" * 64):
    request = {"model": model, "fold": 1, "run_id": "fixture", "source_root": "/fixture/data",
               "output_dir": f"/fixture/results/{model}/fold_1/20261202/fixture",
               "learner_release": {"release_id": "fixture", "commit": "0" * 40, "archive_sha256": "1" * 64,
                                   "manifest_sha256": "2" * 64, "file_index_sha256": "3" * 64},
               "preprocessing": {"model": model, "fold": 1, "bundle_sha256": bundle,
                                 "artifact_sha256": "5" * 64, "source_inventory_sha256": "6" * 64,
                                 "acquisition_release_archive_sha256": ACQUISITION_ARCHIVE_SHA,
                                 "acquisition_approval_sha256": "7" * 64}}
    context = learner_binding(ROOT, **request)
    raw = _json_bytes({"schema": "d075-production-preprocessing-acceptance-v1", "scope": "real_november_fold_inner_fit",
                       "accepted": True, "fit_support": context["expected_fit"], "source_traversals": 2,
                       "pbs_exit_status": 0, "application_exit_status": 0, "complete_bundle_verified": True,
                       **{k: context[k] for k in ("fold_id", "preprocessing", "decision_sha256", "schema_sha256",
                                                 "split_intervals_sha256", "containment_sha256", "support_reference_sha256_lf")}})
    grant = _json_bytes({**context, "owner_approved": True, "reviewed_by": "fixture",
                         "decision_reference": "fixture", "reviewed_at_utc": "2000-01-01T00:00:00Z"})
    return {"request": request, "production_acceptance": (raw, sha256(raw)), "learner_grant": (grant, sha256(grant))}


class ParallelInterfaceTests(unittest.TestCase):
    def test_cpu_wave_checks_exact_records_and_live_capacity_without_dispatch(self):
        first, second = unit("ML1"), unit("ML2")
        report = review_learner_wave(ROOT, [first, second], available_cpus=5, available_ram_gib=24)
        self.assertEqual(report["requested"], {"cpus": 5, "ram_gib": 24, "gpus": 0})
        self.assertFalse(report["dispatch_enabled"])
        with self.assertRaisesRegex(ValueError, "capacity"):
            review_learner_wave(ROOT, [first, second], available_cpus=4, available_ram_gib=24)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            review_learner_wave(ROOT, [first, first], available_cpus=5, available_ram_gib=24)
        with self.assertRaisesRegex(ValueError, "same accepted acquisition"):
            review_learner_wave(ROOT, [first, unit("ML2", bundle="8" * 64)], available_cpus=5, available_ram_gib=24)
        with self.assertRaises(PermissionError):
            review_learner_wave(ROOT, [first, {**second, "learner_grant": first["learner_grant"]}],
                                available_cpus=5, available_ram_gib=24)

    def test_temporal_evaluation_requires_full_held_out_segment_coverage(self):
        import torch

        torch.set_num_threads(1)
        model = BinaryTemporal(DLConfig("DL1", length=8, batch_size=2))

        def segment(partition="inner_validation", expected=10):
            key = ("fixture-fold", partition, "fixture-capture", (0, 100_000))
            rows = [Flow(*key[:3], "group", i, (i + 1) * 2_000, 0, key[3], (0.,) * 59, 0, "BENIGN") for i in range(10)]
            return GeneratedSequenceReplay(key, length=8, max_groups=1, max_pending=4), rows, {"BENIGN": expected}

        result = evaluate_generated_validation_segments(model, [segment()], fold="fixture-fold")
        self.assertEqual(result["verified_window_rows"], 3)
        self.assertEqual(result["metrics"]["threshold"], .5)
        with self.assertRaisesRegex(ValueError, "declared input cohort"):
            evaluate_generated_validation_segments(model, [segment(expected=9)], fold="fixture-fold")
        with self.assertRaisesRegex(ValueError, "held-out temporal segment"):
            evaluate_generated_validation_segments(model, [segment(partition="inner_fit")], fold="fixture-fold")

    def test_candidate_leaf_review_keeps_raw_support_and_missing_leaves(self):
        blocks = [GeneratedCaptureBlock("f", "dev", 0, 2, "fit", {"alias-a": 2, "alias-b": 4}),
                  GeneratedCaptureBlock("v", "dev", 2, 4, "validation", {"unresolved": 1, "excluded": 2}),
                  GeneratedCaptureBlock("t", "held", 0, 4, "test", {"alias-b": 3})]
        report = review_generated_leaf_coverage(blocks, raw_to_leaf={"alias-a": "leaf", "alias-b": "leaf", "excluded": None},
                                               expected_leaves={"leaf", "other"}, holdout_captures={"held"})
        self.assertEqual(report["raw_support"]["fit"], {"alias-a": 2, "alias-b": 4})
        self.assertEqual(report["partitions"]["fit"]["leaf_support"], {"leaf": 6})
        self.assertEqual(report["partitions"]["fit"]["missing_leaves"], ["other"])
        self.assertEqual(report["partitions"]["validation"]["unresolved_raw_labels"], ["unresolved"])
        self.assertEqual(report["partitions"]["validation"]["explicitly_out_of_scope_rows"], 2)

    def test_hierarchy_keeps_raw_labels_distinct_with_shared_terminal(self):
        router = HierarchyRouter("root", {"root": {"a": "terminal-a", "b": "terminal-b"}},
                                 leaf_ids={"terminal-a", "terminal-b"})
        mapping = {"one": "terminal-a", "two": "terminal-a"}
        report = evaluate_generated_hierarchy(router, [("one", lambda stage: "a"), ("two", lambda stage: "b")], raw_to_leaf=mapping)
        self.assertEqual(report["raw_end_to_end"], {"one": {"support": 1, "correct": 1}, "two": {"support": 1, "correct": 0}})
        self.assertEqual(report["stages"]["root"]["correct_parent_support"], 2)
        with self.assertRaisesRegex(ValueError, "unmapped"):
            evaluate_generated_hierarchy(router, [("unknown", lambda stage: "a")], raw_to_leaf=mapping)
