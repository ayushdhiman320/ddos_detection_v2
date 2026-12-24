"""Consolidated tests for the new worker, ordering and methodology interfaces."""
import unittest
from dataclasses import replace
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from run_d075_integration import run_batch
from run_phase66_b_candidate import fixture
from ddos_detection_v2.data.binary_batch import read_generated_batch
from ddos_detection_v2.data.binary_sequences import Flow, build_generated_windows
from ddos_detection_v2.data.hierarchy_routing import HierarchyRouter, generated_stage_targets
from ddos_detection_v2.data.learner_approval import check_production_learner_inputs, learner_binding
from ddos_detection_v2.data.phase66_acquisition import load_frozen_scope
from ddos_detection_v2.data.phase66_b_activation import PRODUCER
from ddos_detection_v2.data.phase66_b_candidate import CandidateReplay, _fit_shared
from ddos_detection_v2.data.phase66_representation import _json_bytes, _strict_json, load_contract, sha256
from ddos_detection_v2.data.protocol_b_review import review_november_development_feasibility
from ddos_detection_v2.data.sequence_ordering import assess_generated_ordered_fold, order_generated_segments
from test_parallel_interfaces import unit


class ConsolidatedPreparationTests(unittest.TestCase):
    def test_worker_accepts_only_matching_production_shaped_fixture_bytes(self):
        contract = load_contract(ROOT)
        plan, _ = load_frozen_scope(ROOT, 1)
        with fixture(contract, plan) as (source, support):
            replay = CandidateReplay(source, contract, plan, support, 73)
            artifacts = _fit_shared(contract, plan, replay, production=True)
            raw = _json_bytes({**artifacts["ML1"], "software": PRODUCER})
            request = unit("ML1")["request"]
            request["preprocessing"].update(artifact_sha256=sha256(raw), source_inventory_sha256=replay.inventory)
            binding = learner_binding(ROOT, **request)
            # Simulate an accepted receipt using only the generated fixture's support.
            binding["expected_fit"] = support["partitions"]["inner_fit"]
            evidence = _json_bytes({
                "schema": "d075-production-preprocessing-acceptance-v1", "scope": "real_november_fold_inner_fit",
                "accepted": True, "fit_support": binding["expected_fit"], "source_traversals": 2,
                "pbs_exit_status": 0, "application_exit_status": 0, "complete_bundle_verified": True,
                **{key: binding[key] for key in ("fold_id", "preprocessing", "decision_sha256", "schema_sha256",
                                                "split_intervals_sha256", "containment_sha256", "support_reference_sha256_lf")},
            })
            grant = _json_bytes({**binding, "owner_approved": True, "decision_reference": "synthetic fixture",
                                 "reviewed_by": "fixture", "reviewed_at_utc": "2000-01-01T00:00:00Z"})
            args = {"binding": binding, "approval": (grant, sha256(grant)),
                    "acquisition_acceptance": (evidence, sha256(evidence)), "contract": contract, "plan": plan}
            state, _ = check_production_learner_inputs(**args, artifact_bytes=raw)
            self.assertEqual(state.fit_row_count, 180)
            with self.assertRaisesRegex(PermissionError, "artifact bytes"):
                check_production_learner_inputs(**args, artifact_bytes=raw + b" ")

    def test_independent_model_fold_worker_matches_full_batch(self):
        with TemporaryDirectory() as directory:
            batch = Path(directory) / "batch"
            independent = Path(directory) / "independent"
            run_batch(batch, 1)
            run_batch(independent, 1, "ML3")
            summary = read_generated_batch(independent, fold=1, model="ML3")
            self.assertEqual(summary["model_ids"], ["ML3"])
            self.assertEqual(summary["validation_rows"], 120)
            a, b = [_strict_json((p / "ML3/result.json").read_bytes()) for p in (batch, independent)]
            for key in ("sample_membership_sha256", "sample_support", "validation_support", "metrics"):
                self.assertEqual(a[key], b[key])
            with self.assertRaises(ValueError):
                read_generated_batch(independent, fold=1, model="ML1")

    def test_bounded_ordering_and_coverage_match_existing_causal_windows(self):
        expected = {}
        flows = []
        for j, part in enumerate(("inner_fit", "inner_validation")):
            interval = (j * 100_000, (j + 1) * 100_000)
            scope = ("fixture", part, "capture", interval)
            expected[scope] = {"BENIGN": 6, "Syn": 6}
            for i in range(12):
                flows.append(Flow("fixture", part, "capture", "monitor", j * 12 + i, interval[0] + (i + 1) * 2_000,
                                  0.5, interval, (float(i),) * 59, i % 2, "Syn" if i % 2 else "BENIGN"))
        limits = {"max_rows": 30, "max_spool_bytes": 256 * 1024}
        with order_generated_segments(reversed(flows), expected_segments=expected, **limits) as read:
            self.assertEqual([item for scope in expected for item in read(scope)], flows)
        report = assess_generated_ordered_fold(reversed(flows), expected_segments=expected, fold="fixture",
                                               length=8, max_groups=1, max_pending=4, **limits)
        observed = sum(item["coverage"]["emitted_windows"] for parts in report["partition_coverage"].values() for item in parts)
        self.assertEqual(observed, len(list(build_generated_windows(flows, length=8))))
        with self.assertRaisesRegex(ValueError, "duplicate event"):
            with order_generated_segments([*flows, replace(flows[-1], ordinal=flows[0].ordinal)],
                                          expected_segments=expected, **limits):
                pass
        with self.assertRaisesRegex(ValueError, "row capacity"):
            with order_generated_segments(flows, expected_segments=expected, max_rows=3, max_spool_bytes=256 * 1024):
                pass
        volume = (replace(flows[0], ordinal=i, timestamp_ns=2_000 + i) for i in range(1000))
        with self.assertRaisesRegex(ValueError, "spool capacity"):
            with order_generated_segments(volume, expected_segments=expected, max_rows=1000, max_spool_bytes=64 * 1024):
                pass

    def test_taxonomy_gap_and_hierarchy_targets_stay_provisional_and_fit_only(self):
        report = review_november_development_feasibility()
        self.assertEqual(len(report["november_observed_raw_labels"]), 8)
        self.assertEqual(len(report["december_only_raw_labels"]), 11)
        self.assertEqual(len(report["still_missing_if_all_four_aliases_approved"]), 7)
        self.assertIn("DrDoS_UDP", report["still_missing_if_all_four_aliases_approved"])
        self.assertFalse(report["independent_holdout_established"])
        router = HierarchyRouter("binary", {"binary": {"ATTACK": "stage", "BENIGN": "normal"}, "stage": {"x": "leaf"}},
                                 leaf_ids={"normal", "leaf"})
        args = {"router": router, "labels": [("raw-x", 2)], "raw_to_leaf": {"raw-x": "leaf"}}
        self.assertEqual(list(generated_stage_targets(**args, fit_partition="inner_fit")),
                         [("binary", "ATTACK", "raw-x", 2), ("stage", "x", "raw-x", 2)])
        with self.assertRaisesRegex(ValueError, "fit-only"):
            list(generated_stage_targets(**args, fit_partition="inner_validation"))
