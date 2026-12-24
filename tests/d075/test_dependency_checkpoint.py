"""Targeted generated regression checks for D075's production-preparation interfaces."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ddos_detection_v2.data.binary_batch import SCOPE, _write, label_support, summarize_generated_units
from ddos_detection_v2.data.binary_dl import BinaryTemporal, DLConfig, evaluate_generated_validation_segments, run_generated_dl
from ddos_detection_v2.data.binary_evaluation import BinaryMetrics, fold_metric_table
from ddos_detection_v2.data.binary_ml import MODELS, _sample_quotas
from ddos_detection_v2.data.binary_sequences import Flow, GeneratedSequenceReplay
from ddos_detection_v2.data.hierarchy_routing import HierarchyRouter, evaluate_generated_specialists
from ddos_detection_v2.data.learner_approval import learner_binding
from ddos_detection_v2.data.learner_batch_review import plan_learner_waves
from ddos_detection_v2.data.phase66_acquisition import load_frozen_scope
from ddos_detection_v2.data.phase66_representation import SCHEMA_SHA256, sha256
from ddos_detection_v2.data.protocol_b_review import GeneratedCaptureBlock, review_generated_leaf_coverage
from ddos_detection_v2.data.sequence_ordering import assess_generated_ordered_fold
from test_parallel_interfaces import ROOT, unit


def write_result_bundle(root, fold, models):
    """Exercise aggregation without fitting nine estimators again."""
    root.mkdir()
    files = {}
    for model in models:
        stage = root / model
        stage.mkdir()
        acc = BinaryMetrics()
        acc.update([0.1, 0.5 if fold == 2 else 0.4], [0, 1], ["BENIGN", "fixture-attack"])
        files[f"{model}/result.json"] = _write(stage / "result.json", {
            "status": "complete", "scope": SCOPE, "representation_sha256": SCHEMA_SHA256,
            "model_id": model, "fold_id": fold, "validation_support": {"BENIGN": 1, "fixture-attack": 1},
            **{field: sha256(f"fixture/{fold}/{field}".encode())
               for field in ("split_intervals_sha256", "sample_membership_sha256", "validation_eligibility_sha256")},
            "metrics": acc.report(),
        })
        checkpoint = f"generated_model.{('json' if model == 'ML3' else 'joblib')}"
        # The consolidator verifies the digest and never deserializes a checkpoint.
        (stage / checkpoint).write_bytes(b"fixture checkpoint bytes")
        files[f"{model}/{checkpoint}"] = sha256(b"fixture checkpoint bytes")
    digest = _write(root / "batch.json", {"scope": SCOPE, "fold_id": fold, "model_ids": list(models),
                                         "validation_rows": 2, "files": files})
    (root / "COMPLETE").write_bytes(f"{digest}\n".encode("ascii"))


class DependencyCheckpointTests(unittest.TestCase):
    def test_consolidation_accepts_mixed_units_and_keeps_stress_separate(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            outputs = []
            for model in MODELS:
                path = root / model
                write_result_bundle(path, 1, (model,))
                outputs.append((path, 1, model))
            for fold in (2, 3):
                path = root / str(fold)
                write_result_bundle(path, fold, tuple(MODELS))
                outputs.append((path, fold, None))
            summary = summarize_generated_units(outputs, require_complete=True)
            self.assertAlmostEqual(summary["ML1"]["primary_macro_f1_mean"], 2 / 3)
            self.assertEqual(len(list(fold_metric_table(summary))), 9)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                summarize_generated_units([*outputs, outputs[0]])
            with self.assertRaisesRegex(ValueError, "all nine"):
                summarize_generated_units(outputs[1:], require_complete=True)
            (root / "ML1" / "ML1" / "generated_model.joblib").write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError, "digest"):
                summarize_generated_units(outputs)

    def test_cpu_wave_planning_and_frozen_pilot_quotas(self):
        units = [unit(model) for model in MODELS]
        plan = plan_learner_waves(ROOT, units, available_cpus=5, available_ram_gib=24)
        self.assertEqual([len(wave["units"]) for wave in plan["waves"]], [2, 1])
        self.assertEqual(plan["waves"][0]["requested"], {"cpus": 5, "ram_gib": 24, "gpus": 0})
        self.assertFalse(plan["dispatch_enabled"])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            plan_learner_waves(ROOT, [*units, units[0]], available_cpus=5, available_ram_gib=24)
        for fold in (1, 2, 3):
            _, support = load_frozen_scope(ROOT, fold)
            context = units[0]["request"]
            prep = {**context["preprocessing"], "fold": fold}
            binding = learner_binding(ROOT, **{**context, "fold": fold, "preprocessing": prep,
                         "output_dir": f"/fixture/results/ML1/fold_{fold}/20261202/fixture"})
            self.assertEqual(_sample_quotas(label_support(support, "inner_fit"), 50_000,
                                           benign_min=10_000, attack_min=500), binding["fit_quotas"])

    def test_ordered_coverage_reconciles_independent_partitions_and_monitor_groups(self):
        counts = {"BENIGN": 16}
        segments, rows = {}, []
        for j, partition in enumerate(("inner_fit", "inner_validation")):
            interval = (j * 100_000, (j + 1) * 100_000)
            scope = ("fold-x", partition, "capture", interval)
            segments[scope] = counts
            for i in range(16):
                rows.append(Flow(*scope[:3], str(i % 2), j * 16 + i, interval[0] + (i + 1) * 2_000,
                                 0, interval, (1.,) * 59, 0, "BENIGN"))
        options = dict(expected_segments=segments, fold="fold-x", length=8, max_groups=2,
                       max_pending=4, max_rows=40, max_spool_bytes=256 * 1024)
        expected = {"inner_fit": counts, "inner_validation": counts}
        report = assess_generated_ordered_fold(reversed(rows), **options, expected_partitions=expected)
        totals = report["independently_reconciled_partition_coverage"]
        self.assertEqual([value["emitted_windows"] for value in totals.values()], [2, 2])
        with self.assertRaisesRegex(ValueError, "declared input cohort"):
            assess_generated_ordered_fold(rows, **options, expected_partitions={**expected, "inner_fit": {"BENIGN": 15}})

    def test_dl1_and_dl2_share_bounded_checkpointed_training(self):
        with TemporaryDirectory() as tmp:
            for model in ("DL1", "DL2"):
                report = run_generated_dl(DLConfig(model, length=8, hidden=4, channels=4, batch_size=5),
                                          Path(tmp) / model)
                self.assertEqual(report["metrics"]["threshold"], .5)
                self.assertEqual(report["metrics"]["evaluated_rows"], 33)
                self.assertEqual(len(report["fit_history"]), 2)
                for epoch in report["fit_history"]:
                    self.assertEqual((epoch["fit_rows"], epoch["tuning_rows"], epoch["train_steps"]), (32, 33, 7))

        scope = ("fold-x", "inner_validation", "capture", (0, 100_000))
        other = ("fold-x", "inner_validation", "other-capture", (0, 100_000))
        rows = [Flow(*scope[:3], "group", i, (i + 1) * 2_000, 0, scope[3], (1.,) * 59, 0, "BENIGN")
                for i in range(8)]
        replay = GeneratedSequenceReplay(scope, length=8, max_groups=1, max_pending=4)
        with self.assertRaisesRegex(ValueError, "complete window support"):
            evaluate_generated_validation_segments(
                BinaryTemporal(DLConfig("DL1", length=8)), [(replay, rows, {"BENIGN": 8})],
                fold="fold-x", expected_segments={scope: {"BENIGN": 8}, other: {"BENIGN": 2}})

    def test_specialists_only_receive_routed_observations(self):
        router = HierarchyRouter("binary", {"binary": {"normal": "benign", "attack": "specialist"},
                                             "specialist": {"specific": "leaf"}}, leaf_ids={"benign", "leaf"})
        routed = []

        def specialist(values):
            routed.extend(values)
            return ["specific"] * len(values)

        interface = {"binary": lambda values: ["normal" if x == "safe" else "attack" for x in values],
                     "specialist": specialist}
        data = [("BENIGN", "safe"), ("raw", "bad"), ("raw", "safe")]
        mapping = {"BENIGN": "benign", "raw": "leaf"}
        report = evaluate_generated_specialists(router, data, raw_to_leaf=mapping, specialists=interface, batch_size=2)
        self.assertEqual(routed, ["bad"])
        self.assertEqual(report["raw_end_to_end"]["raw"], {"support": 2, "correct": 1})
        with self.assertRaisesRegex(ValueError, "number of decisions"):
            evaluate_generated_specialists(router, data, raw_to_leaf=mapping,
                                           specialists={**interface, "specialist": lambda values: []}, batch_size=2)

    def test_protocol_b_reports_unsupported_holdout_without_assigning_a_split(self):
        blocks = [GeneratedCaptureBlock("fit", "dev", 0, 2, "fit", {"a": 1, "b": 2}),
                  GeneratedCaptureBlock("val", "dev", 2, 4, "validation", {"a": 3, "unknown": 4}),
                  GeneratedCaptureBlock("test", "held", 0, 4, "test", {"a": 5, "excluded": 1})]
        report = review_generated_leaf_coverage(blocks, raw_to_leaf={"a": "leaf-a", "b": "leaf-b", "excluded": None},
                                               expected_leaves={"leaf-a", "leaf-b"}, holdout_captures={"held"})
        self.assertTrue(report["fit_leaf_coverage_complete"])
        self.assertEqual(report["leaves_absent_from_independent_test"], ["leaf-b"])
        for row in report["partitions"].values():
            self.assertEqual(row["raw_rows"], row["supervised_rows"] + row["explicitly_out_of_scope_rows"]
                             + row["unresolved_rows"])
