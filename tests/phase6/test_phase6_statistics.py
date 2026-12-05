from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from ddos_detection_v2.data.cleaning import CleaningCounts, clean_numeric_feature
from ddos_detection_v2.data.config import load_config
from ddos_detection_v2.data.containment import CONTAINMENT_POLICY_SHA256, CONTAINMENT_POLICY_VERSION, fingerprint_intervals
from ddos_detection_v2.data.partitions import PartitionPlan
from ddos_detection_v2.data.phase6_statistics import (
    BottomKSampler, Phase6AuditCollector, Phase6AuditError, adjusted_fisher_pearson,
    average_ranks, encode_mi_feature, largest_remainder_attack_quotas,
    mutual_information_from_codes, rank_mi_scores, spearman_pairwise,
    type7_quantile, validate_fold3_release_token, write_aggregate_reports,
)
from ddos_detection_v2.data.pipeline import iter_prepared_rows
from ddos_detection_v2.data.preprocessing import PreparedRow


def plan_for(fold_id: str = "coverage_priority_3fold-fold-1") -> PartitionPlan:
    return PartitionPlan.from_dict({
        "protocol_id": "protocol_a_binary", "status": "approved_frozen",
        "manifest_id": f"synthetic-{fold_id}", "fold_id": fold_id,
        "outer_cutoff_utc": "2018-11-03T15:55:00+00:00", "minimum_embargo_minutes": 5,
        "approval_checks": {"binary_class_coverage_verified": True, "raw_attack_coverage_reviewed": True,
            "boundary_flow_id_audit_reviewed": True, "completed_flow_row_boundary_reviewed": True,
            "owner_approved": True},
        "inner_fit_intervals": [{"start_utc": "2018-11-03T09:00:00+00:00", "end_utc": "2018-11-03T10:00:00+00:00"}],
        "embargo_intervals": [{"start_utc": "2018-11-03T10:00:00+00:00", "end_utc": "2018-11-03T10:05:00+00:00"}],
        "inner_validation_intervals": [{"start_utc": "2018-11-03T10:05:00+00:00", "end_utc": "2018-11-03T11:00:00+00:00"}],
    })


def feature_config() -> dict:
    return load_config(ROOT / "configs/data/protocol_a_binary.json")


def prepared(plan: PartitionPlan, config: dict, *, label: str = "BENIGN", partition: str = "inner_fit",
             row_number: int = 2, marker: bool = True, values: dict | None = None,
             cleaning_counts: dict | None = None, reason: str = "eligible") -> PreparedRow:
    vector = {name: 1.0 for name in config["feature_allowlist"]}
    if values:
        vector.update(values)
    target = 0 if label.strip() == "BENIGN" else 1 if label.strip() in set(config["labels"]["known_attack_labels"]) else -1
    meta = {"synthetic_fixture": marker, "fold_id": plan.fold_id, "split_manifest_id": plan.manifest_id,
        "split_intervals_sha256": fingerprint_intervals(plan), "eligibility_policy_version": CONTAINMENT_POLICY_VERSION,
        "eligibility_policy_sha256": CONTAINMENT_POLICY_SHA256,
        "assigned_partition": partition, "source_relative_path": "CSV-03-11/03-11/synthetic.csv",
        "source_row_number": row_number, "Flow ID": "fixture-private-flow-id", "Source IP": "192.0.2.1"}
    if partition == "inner_fit":
        meta["interval_start_ns"] = None
        meta["interval_end_ns"] = None
    return PreparedRow(vector if partition == "inner_fit" else (values or {}), label, target, partition,
        cleaning_counts or {}, meta, partition in {"inner_fit", "inner_validation"}, reason, CONTAINMENT_POLICY_VERSION)


class SamplingAndStatisticsTests(unittest.TestCase):
    def test_bottom_k_is_order_and_chunk_independent(self):
        rows = [(np.asarray([float(i)]), "CSV-03-11/03-11/synthetic.csv", i) for i in range(100)]
        a = BottomKSampler(9, 20261205, "fold-1", 1)
        b = BottomKSampler(9, 20261205, "fold-1", 1)
        for value, path, ordinal in rows:
            a.add(value, path, ordinal)
        for start, end in ((0, 17), (17, 42), (42, 85)):
            for value, path, ordinal in rows[start:end]:
                b.add(value, path, ordinal)
        for value, path, ordinal in rows[85:]:
            b.add(value, path, ordinal)
        np.testing.assert_array_equal(a.matrix(), b.matrix())
        self.assertEqual(a.seen, 100)

    def test_bottom_k_hash_collision_uses_utf8_path_then_ordinal(self):
        sampler = BottomKSampler(1, 20261205, "fold-1", 1)
        sampler.add_with_key(np.asarray([1.0]), (7, b"CSV-03-11/03-11/z.csv", 0))
        sampler.add_with_key(np.asarray([2.0]), (7, b"CSV-03-11/03-11/a.csv", 9))
        sampler.add_with_key(np.asarray([3.0]), (7, b"CSV-03-11/03-11/a.csv", 2))
        np.testing.assert_array_equal(sampler.matrix(), np.asarray([[3.0]]))

    def test_hash_key_rejects_absolute_parent_and_december_paths(self):
        sampler = BottomKSampler(1, 20261205, "fold-1", 1)
        for path in ("/home/user/a.csv", "CSV-03-11/../x.csv", "CSV-01-12/01-12/a.csv"):
            with self.subTest(path=path), self.assertRaises(Phase6AuditError):
                sampler.add(np.asarray([1.0]), path, 0)

    def test_largest_remainder_exact_ties_and_capacity_redistribution(self):
        self.assertEqual(largest_remainder_attack_quotas({"b": 1, "a": 1, "c": 8}, 3), {"a": 0, "b": 0, "c": 3})
        self.assertEqual(largest_remainder_attack_quotas({"b": 1, "a": 1}, 1), {"a": 1, "b": 0})
        self.assertEqual(largest_remainder_attack_quotas({"a": 1, "b": 100, "c": 100}, 50), {"a": 0, "b": 25, "c": 25})
        self.assertEqual(sum(largest_remainder_attack_quotas({"a": 2, "b": 3}, 99).values()), 5)

    def test_type7_quantile_and_adjusted_skewness(self):
        self.assertEqual(type7_quantile([0.0, 10.0], 0.25), 2.5)
        self.assertAlmostEqual(type7_quantile([0, 10, 20, 30], 0.5), 15.0)
        self.assertAlmostEqual(adjusted_fisher_pearson([1, 2, 3, 4, 5]), 0.0)
        self.assertIsNone(adjusted_fisher_pearson([1, 1, 1]))
        self.assertIsNone(adjusted_fisher_pearson([1, 2]))

    def test_average_ranks_and_pairwise_spearman_support(self):
        np.testing.assert_array_equal(average_ranks(np.asarray([5, 5, 8, 1])), [2.5, 2.5, 4.0, 1.0])
        matrix = np.asarray([[1.0, 2.0], [2.0, 4.0], [3.0, np.nan], [4.0, 8.0]])
        result = spearman_pairwise(matrix, ["x", "y"], minimum_n=3)
        self.assertEqual(result[0]["pairwise_valid_n"], 3)
        self.assertAlmostEqual(result[0]["spearman_rho"], 1.0)
        self.assertEqual(spearman_pairwise(matrix[:2], ["x", "y"], minimum_n=3)[0]["status"], "insufficient_pairwise_support")

    def test_spearman_excludes_nominal_fields(self):
        matrix = np.tile(np.arange(101, dtype=float).reshape(-1, 1), (1, 4))
        names = ["Source Port", "Protocol", "Inbound", "duration"]
        pairs = spearman_pairwise(matrix, names, minimum_n=100)
        self.assertEqual([(p["feature_left"], p["feature_right"]) for p in pairs], [])

    def test_MI_independent_perfect_constant_and_adjustment(self):
        independent = mutual_information_from_codes(np.asarray([0, 0, 1, 1]), np.asarray([0, 1, 0, 1]))
        self.assertAlmostEqual(independent["raw_mi_nats"], 0.0, places=12)
        self.assertEqual(independent["adjusted_mi_nats"], 0.0)
        perfect = mutual_information_from_codes(np.asarray([0, 0, 1, 1]), np.asarray([0, 0, 1, 1]))
        self.assertAlmostEqual(perfect["raw_mi_nats"], math.log(2.0), places=12)
        self.assertAlmostEqual(perfect["first_order_adjustment_nats"], 0.125)
        self.assertAlmostEqual(perfect["adjusted_mi_nats"], math.log(2.0) - 0.125)
        constant = mutual_information_from_codes(np.asarray([4, 4, 4, 4]), np.asarray([0, 0, 1, 1]))
        self.assertEqual(constant["raw_mi_nats"], 0.0)
        self.assertEqual(constant["effective_x_categories"], 1)

    def test_MI_missing_imputation_pooling_and_degenerate_bins(self):
        x = np.asarray([1.0] * 60 + [2.0] * 50 + [3.0] * 41)
        encoded, info = encode_mi_feature("Source Port", x)
        self.assertEqual(info["retained_values"], [1.0, 2.0])
        self.assertEqual(info["other_sample_n"], 41)
        self.assertEqual(len(np.unique(encoded)), 3)  # two retained levels plus OTHER.
        constant_codes, constant_info = encode_mi_feature("continuous_fixture", np.ones(20))
        self.assertEqual(len(np.unique(constant_codes)), 1)
        self.assertEqual(constant_info["method"], "observed_discrete_levels")
        imputed = np.asarray([1.0, 1.0, 2.0, 2.0])  # NaN was replaced by the fit-only median before estimator call.
        codes, _ = encode_mi_feature("fixture", imputed)
        score = mutual_information_from_codes(codes, np.asarray([0, 0, 1, 1]))
        self.assertEqual(score["sample_n"], 4)
        binned, bin_info = encode_mi_feature("continuous", np.arange(40, dtype=float))
        self.assertLessEqual(bin_info["effective_bins"], 16)
        self.assertEqual(len(binned), 40)

    def test_mi_ranking_tie_rule_is_feature_order(self):
        ranked = rank_mi_scores([{"feature": "b", "adjusted_mi_nats": 1.0},
                                 {"feature": "a", "adjusted_mi_nats": 1.0}], ["a", "b"])
        self.assertEqual([r["feature"] for r in ranked], ["a", "b"])


class GateAndCollectorTests(unittest.TestCase):
    def setUp(self):
        self.config = feature_config()
        self.features = self.config["feature_allowlist"]
        self.plan = plan_for()

    def collector(self, plan=None, token=None):
        return Phase6AuditCollector(plan=plan or self.plan, feature_order=self.features,
            config=self.config, release_token=token,
            expected_fold2_schema_sha256="schema-fingerprint",
            expected_fold2_evidence_sha256="evidence-fingerprint")

    def test_fit_only_accumulator_does_not_inspect_validation_values(self):
        collector = self.collector()
        row = prepared(self.plan, self.config, label="BENIGN", row_number=2)
        collector.observe(row)
        validation = prepared(self.plan, self.config, label="Syn", partition="inner_validation", row_number=3,
            values={"unlisted_sensitive": "should-not-be-read"})
        collector.observe(validation)
        report = collector.finalize()
        self.assertEqual(report["fit_rows"], 1)
        self.assertEqual(report["all_rows"], 2)
        self.assertEqual(report["class_support"], {"BENIGN": 1})
        self.assertEqual(report["feature_quality_exact"][0]["finite_n"], 1)

    def test_collector_requires_synthetic_marker_and_safe_paths(self):
        with self.assertRaisesRegex(Phase6AuditError, "synthetic-fixture"):
            self.collector().observe(prepared(self.plan, self.config, marker=False))
        row = prepared(self.plan, self.config)
        bad_meta = {**row.metadata, "source_relative_path": "CSV-01-12/01-12/private.csv"}
        with self.assertRaisesRegex(Phase6AuditError, "November"):
            self.collector().observe(replace(row, metadata=bad_meta))

    def test_unknown_label_and_date_fail_closed(self):
        unknown = prepared(self.plan, self.config, label="UnknownLabel", row_number=2)
        with self.assertRaisesRegex(Phase6AuditError, "unknown labels"):
            self.collector().observe(unknown)
        bad = prepared(self.plan, self.config, label="Syn", partition="excluded", reason="unexpected_timestamp_date")
        with self.assertRaisesRegex(Phase6AuditError, "malformed timestamps"):
            self.collector().observe(bad)

    def test_fold3_requires_correct_owner_locked_release_token(self):
        plan3 = plan_for("coverage_priority_3fold-fold-3")
        for token in (None, {}, {"status": "draft"},
                      {"status": "owner_approved_locked", "decision_record_id": "D", "approved_by": "owner",
                       "fold2_schema_sha256": "wrong", "fold2_evidence_sha256": "evidence-fingerprint"}):
            with self.subTest(token=token), self.assertRaises(Phase6AuditError):
                self.collector(plan3, token)
        token = {"status": "owner_approved_locked", "decision_record_id": "D060", "approved_by": "owner",
                 "fold2_schema_sha256": "schema-fingerprint", "fold2_evidence_sha256": "evidence-fingerprint"}
        collector = self.collector(plan3, token)
        collector.observe(prepared(plan3, self.config, label="BENIGN"))
        report = collector.finalize()
        self.assertEqual(report["fold3_release"]["decision_record_id"], "D060")
        self.assertTrue(report["synthetic_only"])

    def test_fit_only_mi_uses_exact_benign_census_equal_attack_and_existing_medians(self):
        plan2 = plan_for("coverage_priority_3fold-fold-2")
        collector = Phase6AuditCollector(plan=plan2, feature_order=self.features, config=self.config,
            capacities={"natural": 10, "attack": 10, "label": 10})
        collector.observe(prepared(plan2, self.config, label="BENIGN", row_number=2,
            values={"Flow Bytes/s": None}, cleaning_counts={"missing": {"Flow Bytes/s": 1}}))
        collector.observe(prepared(plan2, self.config, label="BENIGN", row_number=3))
        collector.observe(prepared(plan2, self.config, label="Syn", row_number=4))
        collector.observe(prepared(plan2, self.config, label="UDP", row_number=5))
        medians = {name: 1.0 for name in self.features}
        config_sha = hashlib.sha256(json.dumps(self.config, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
        identity = {"fold_id": plan2.fold_id, "split_manifest_id": plan2.manifest_id,
            "feature_order": self.features, "resolved_config_sha256": config_sha,
            "containment_policy_sha256": CONTAINMENT_POLICY_SHA256,
            "fitted_state_sha256": "a" * 64, "schema_fingerprint_sha256": "b" * 64}
        report = collector.finalize(medians=medians, preprocessing_artifact_identity=identity)
        self.assertEqual(report["mi_status"], "calculated_synthetic_fixture_only")
        self.assertEqual(len(report["mi"]), 130)  # 65 eligible features × two fixed seeds.
        self.assertEqual(report["mi"][0]["benign_n"], 2)
        self.assertEqual(report["mi"][0]["attack_n"], 2)
        self.assertNotIn("Inbound", {r["feature"] for r in report["mi"]})
        self.assertEqual(sum(report["mi"][0]["attack_label_quotas"].values()), 2)
        self.assertEqual(report["preprocessing_artifact_identity"]["fitted_state_sha256"], "a" * 64)

    def test_MI_rejects_wrong_fold_or_missing_phase5_artifact_fingerprint(self):
        plan2 = plan_for("coverage_priority_3fold-fold-2")
        collector = Phase6AuditCollector(plan=plan2, feature_order=self.features, config=self.config)
        collector.observe(prepared(plan2, self.config, label="BENIGN"))
        medians = {name: 1.0 for name in self.features}
        with self.assertRaisesRegex(Phase6AuditError, "artifact identity"):
            collector.finalize(medians=medians)

    def test_support_reference_is_checked_before_report_acceptance(self):
        collector = self.collector()
        collector.observe(prepared(self.plan, self.config, label="BENIGN"))
        reference = {"fold_id": self.plan.fold_id, "partitions": {"inner_fit": {
            "assigned_rows": 1, "eligible_rows": 1, "excluded_rows": 0,
            "eligible_binary_class_rows": {"BENIGN": 1}, "eligible_raw_attack_label_rows": {}}}}
        report = collector.finalize(support_reference=reference)
        self.assertTrue(report["support_reference_check"]["matched"])

    def test_frozen_manifests_assign_half_open_fit_validation_embargo_edges(self):
        paths = sorted((ROOT / "configs/splits/approved_frozen").glob("protocol_a_binary_coverage_priority_3fold_fold_*.approved_frozen.json"))
        self.assertEqual(len(paths), 3)
        for path in paths:
            manifest = json.loads(path.read_text(encoding="utf-8"))
            plan = PartitionPlan.from_dict(manifest)
            for start, end in plan.inner_fit_intervals:
                self.assertEqual(plan.assign(start), "inner_fit")
                self.assertEqual(plan.assign(end), "embargo")
            for start, end in plan.inner_validation_intervals:
                self.assertEqual(plan.assign(start), "inner_validation")
            for start, end in plan.embargo_intervals:
                self.assertEqual(plan.assign(start), "embargo")
                self.assertNotEqual(plan.assign(end), "embargo")

    def test_pipeline_cleaning_counters_preserve_behavior_and_infinity_signs(self):
        counts = CleaningCounts()
        self.assertIsNone(clean_numeric_feature("Flow Bytes/s", "Infinity", counts, flow_duration=0.0))
        self.assertEqual(counts.nonfinite["Flow Bytes/s"], 1)
        self.assertEqual(counts.positive_infinity["Flow Bytes/s"], 1)
        self.assertIsNone(clean_numeric_feature("Flow Packets/s", "-Infinity", counts, flow_duration=0.0))
        self.assertEqual(counts.negative_infinity["Flow Packets/s"], 1)
        self.assertEqual(counts.zero_duration_undefined.get("Flow Bytes/s", 0), 0)
        self.assertIsNone(clean_numeric_feature("Flow Bytes/s", "1.0", counts, flow_duration=0.0))
        self.assertEqual(counts.zero_duration_undefined["Flow Bytes/s"], 1)
        self.assertEqual(clean_numeric_feature("Fwd Packets/s", "3.0", counts, flow_duration=0.0), 3.0)
        self.assertIsNone(clean_numeric_feature("Bwd Header Length", "-1", counts, flow_duration=1.0))

    def test_existing_reader_cleaner_parity_and_chunk_invariance(self):
        headers = self.config["metadata_columns"] + self.features + self.config["excluded_features"]
        self.assertEqual(len(headers), 88)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "dataset"
            source_dir = root / "CSV-03-11" / "03-11"
            source_dir.mkdir(parents=True)
            source = source_dir / "synthetic.csv"
            rows = []
            for i, (label, timestamp, duration) in enumerate([
                ("BENIGN", "2018-11-03T09:30:00+00:00", "0"),
                ("Syn", "2018-11-03T09:31:00+00:00", "10"),
                ("UDP", "2018-11-03T09:32:00+00:00", "-1"),
                ("BENIGN", "2018-11-03T10:06:00+00:00", "1"),
                ("UDP", "2018-11-03T10:01:00+00:00", "1"),
            ]):
                row = {name: "1" for name in headers}
                row.update({"Timestamp": timestamp, "Label": label, "Flow ID": f"private-{i}",
                    "Source IP": "192.0.2.1", "Destination IP": "192.0.2.2", "Flow Duration": duration,
                    "Flow Bytes/s": "Infinity" if i == 0 else "2", "Flow Packets/s": "-Infinity" if i == 0 else "3",
                    "Fwd Packets/s": "5", "Bwd Header Length": "-4" if i == 1 else "4",
                    "Init_Win_bytes_forward": "-1"})
                rows.append(row)
            with source.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=headers)
                writer.writeheader()
                writer.writerows(rows)

            outputs = []
            for chunk_size in (1, 3):
                collector = self.collector()
                for row in iter_prepared_rows(root, self.config, self.plan, chunk_size=chunk_size):
                    collector.observe(replace(row, metadata={**row.metadata, "synthetic_fixture": True}))
                outputs.append(collector.finalize())
            for output in outputs:
                output.pop("started_utc")
                output.pop("finished_utc")
                output.pop("runtime_seconds")
            self.assertEqual(outputs[0], outputs[1])
            result = outputs[0]
            self.assertEqual(result["fit_rows"], 2)
            self.assertEqual(result["partition_counts"]["embargo|excluded"], 1)
            self.assertEqual(result["partition_counts"]["inner_fit|excluded"], 1)
            self.assertEqual(result["invalid_duration_excluded_rows"], 1)
            self.assertEqual(result["invalid_duration_by_support"][0]["rows"], 1)
            self.assertEqual(result["class_support"], {"ATTACK": 1, "BENIGN": 1})
            bwd = next(row for row in result["feature_quality_exact"]
                       if row["scope"] == "all_fit" and row["feature"] == "Bwd Header Length")
            self.assertEqual(bwd["negative_masked_n"], 1)
            win = next(row for row in result["feature_quality_exact"]
                       if row["scope"] == "all_fit" and row["feature"] == "Init_Win_bytes_forward")
            self.assertEqual(win["initial_window_minus_one_n"], 2)

    def test_aggregate_writer_is_immutable_and_contains_no_row_identifiers(self):
        collector = self.collector()
        collector.observe(prepared(self.plan, self.config, label="BENIGN"))
        report = collector.finalize()
        with tempfile.TemporaryDirectory() as tmp:
            path = write_aggregate_reports(report, Path(tmp) / "phase6_synthetic_unit_001")
            payload = path.read_text(encoding="utf-8")
            self.assertNotIn("fixture-private-flow-id", payload)
            self.assertNotIn("192.0.2.1", payload)
            with self.assertRaises(FileExistsError):
                write_aggregate_reports(report, Path(tmp) / "phase6_synthetic_unit_001")

    def test_source_manifests_and_active_config_unchanged(self):
        targets = [ROOT / "configs/data/protocol_a_binary.json", *sorted((ROOT / "configs/splits/approved_frozen").glob("*.json"))]
        before = {p: p.read_bytes() for p in targets}
        collector = self.collector()
        collector.observe(prepared(self.plan, self.config))
        collector.finalize()
        self.assertEqual(before, {p: p.read_bytes() for p in targets})


if __name__ == "__main__":
    unittest.main()
