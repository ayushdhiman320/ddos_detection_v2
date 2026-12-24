"""Test the preparation-only evidence checks without opening real inputs."""
from pathlib import Path
import unittest

from ddos_detection_v2.data.binary_sequences import Flow, GeneratedSequenceReplay, reconcile_generated_fold_coverage
from ddos_detection_v2.data.learner_approval import ACQUISITION_ARCHIVE_SHA, learner_binding, verify_production_acceptance
from ddos_detection_v2.data.phase66_representation import _json_bytes, sha256
from ddos_detection_v2.data.protocol_b_review import GeneratedCaptureBlock, review_generated_holdout

ROOT = Path(__file__).resolve().parents[2]


class ReadinessTests(unittest.TestCase):
    def test_acquisition_receipt_is_independent_and_refuses_incomplete_or_failed_runs(self):
        model, fold = "ML1", 1
        context = learner_binding(ROOT, model=model, fold=fold, run_id="fixture", source_root="/test/data",
                                  output_dir="/test/results/ML1/fold_1/20261202/fixture",
                                  learner_release={"release_id": "fixture", "commit": "0" * 40, "archive_sha256": "1" * 64,
                                                   "manifest_sha256": "2" * 64, "file_index_sha256": "3" * 64},
                                  preprocessing={"model": model, "fold": fold, "bundle_sha256": "4" * 64,
                                                 "artifact_sha256": "5" * 64, "source_inventory_sha256": "6" * 64,
                                                 "acquisition_release_archive_sha256": ACQUISITION_ARCHIVE_SHA,
                                                 "acquisition_approval_sha256": "7" * 64})
        fixture = {"schema": "d075-production-preprocessing-acceptance-v1", "scope": "real_november_fold_inner_fit",
                   "accepted": True, "fit_support": context["expected_fit"], "source_traversals": 2,
                   "pbs_exit_status": 0, "application_exit_status": 0, "complete_bundle_verified": True,
                   **{k: context[k] for k in ("fold_id", "preprocessing", "decision_sha256", "schema_sha256",
                                             "split_intervals_sha256", "containment_sha256", "support_reference_sha256_lf")}}
        raw = _json_bytes(fixture)
        self.assertEqual(verify_production_acceptance(raw, sha256(raw), context), sha256(raw))
        for field, value in (("pbs_exit_status", 271), ("complete_bundle_verified", False),
                             ("scope", "generated_synthetic_only"), ("source_traversals", 1)):
            tampered = _json_bytes({**fixture, field: value})
            with self.subTest(field=field), self.assertRaises(PermissionError):
                verify_production_acceptance(tampered, sha256(tampered), context)
        with self.assertRaises(PermissionError):
            verify_production_acceptance(raw, "a" * 64, context)

    def test_partition_coverage_preserves_zero_window_labels_and_separate_denominators(self):
        replays = []
        for partition, count in (("inner_fit", 8), ("inner_validation", 7)):
            key = ("fixture-fold", partition, "fixture-capture", (0, 100_000))
            replay = GeneratedSequenceReplay(key, length=8, max_groups=1, max_pending=8)
            list(replay.windows(Flow(*key[:3], "fixture-group", i, (i + 1) * 2_000, 0, key[3], (0.,) * 59, 0, "BENIGN")
                                for i in range(count)))
            replays.append(replay)
        expected = {"inner_fit": {"BENIGN": 8}, "inner_validation": {"BENIGN": 7}}
        actual = reconcile_generated_fold_coverage(replays, fold="fixture-fold", expected=expected)
        self.assertEqual(actual["inner_fit"]["emitted_windows"], 1)
        self.assertEqual(actual["inner_validation"]["labels_without_windows"], ["BENIGN"])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            reconcile_generated_fold_coverage([*replays, replays[0]], fold="fixture-fold", expected=expected)
        with self.assertRaisesRegex(ValueError, "missing temporal"):
            reconcile_generated_fold_coverage(replays[:1], fold="fixture-fold", expected=expected)

    def test_holdout_capture_stays_outside_all_development_blocks(self):
        fit = GeneratedCaptureBlock("fit", "generated-train", 0, 10, "fit", {"BENIGN": 10, "Syn": 5})
        val = GeneratedCaptureBlock("val", "generated-train", 10, 20, "validation", {"BENIGN": 8})
        holdout = GeneratedCaptureBlock("test", "generated-holdout", 0, 10, "test", {"Syn": 3})
        args = {"expected_labels": {"BENIGN", "Syn"}, "holdout_captures": {"generated-holdout"}}
        report = review_generated_holdout([fit, val, holdout], **args)
        self.assertTrue(report["capture_holdout_disjoint"])
        self.assertFalse(report["protocol_b_active"])
        self.assertEqual(report["missing_supervised_labels"]["test"], ["BENIGN"])
        leaked = GeneratedCaptureBlock("extra", "generated-holdout", 20, 30, "fit", {"Syn": 1})
        with self.assertRaisesRegex(ValueError, "held-out capture"):
            review_generated_holdout([fit, val, holdout, leaked], **args)
