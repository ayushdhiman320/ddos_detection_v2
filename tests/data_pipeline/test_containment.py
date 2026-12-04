from __future__ import annotations

import csv
import json
import math
import sys
import tempfile
import unittest
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from audit_completed_flow_support import frame_records, make_routing, utc  # noqa: E402
from ddos_detection_v2.data.artifacts import ArtifactError, save_new_artifact  # noqa: E402
from ddos_detection_v2.data.config import load_config  # noqa: E402
from ddos_detection_v2.data.containment import (  # noqa: E402
    CONTAINMENT_POLICY_SHA256, CONTAINMENT_POLICY_VERSION,
    datetime_to_utc_ns, evaluate_completed_flow_ns, fingerprint_intervals,
)
from ddos_detection_v2.data.eligibility import EligibilityAccumulator  # noqa: E402
from ddos_detection_v2.data.labels import BinaryLabelMapper  # noqa: E402
from ddos_detection_v2.data.partitions import PartitionPlan, SplitPlanError, validate_fold_collection  # noqa: E402
from ddos_detection_v2.data.pipeline import iter_prepared_rows  # noqa: E402
from ddos_detection_v2.data.preprocessing import (  # noqa: E402
    PreparedRow, fit_preprocessor, transform_prepared_row,
)
from ddos_detection_v2.data.support_audit import Interval, RoutingIntervals, evaluate_two_scenario_containment  # noqa: E402


def plan_for(manifest="synthetic-fold-1", fold="coverage_priority_3fold-fold-1", multi=False):
    fits = [{"start_utc": "2018-11-03T09:00:00+00:00", "end_utc": "2018-11-03T10:00:00+00:00"}]
    doc = {
        "protocol_id": "protocol_a_binary", "status": "approved_frozen", "manifest_id": manifest,
        "fold_id": fold, "role": "cross_validation", "minimum_embargo_minutes": 5,
        "outer_cutoff_utc": "2018-11-03T15:55:00+00:00",
        "approval_checks": {"binary_class_coverage_verified": True, "raw_attack_coverage_reviewed": True,
            "boundary_flow_id_audit_reviewed": True, "owner_approved": True,
            "completed_flow_row_boundary_reviewed": True},
        "inner_fit_intervals": fits,
        "embargo_intervals": [{"start_utc": "2018-11-03T10:00:00+00:00", "end_utc": "2018-11-03T10:05:00+00:00"}],
        "inner_validation_intervals": [{"start_utc": "2018-11-03T10:05:00+00:00", "end_utc": "2018-11-03T10:10:00+00:00"}],
    }
    return PartitionPlan.from_dict(doc), doc


def row_for(plan, values, raw, target, part, eligible, reason="eligible"):
    return PreparedRow(
        values, raw, target, part, {}, {
            "assigned_partition": part, "fold_id": plan.fold_id, "split_manifest_id": plan.manifest_id,
            "split_intervals_sha256": fingerprint_intervals(plan), "eligibility_policy_version": CONTAINMENT_POLICY_VERSION,
            "eligibility_policy_sha256": CONTAINMENT_POLICY_SHA256,
        }, eligible, reason, CONTAINMENT_POLICY_VERSION,
    )


def fixture_rows(config):
    return [
        ("2018-11-03T09:00:00Z", "0", "BENIGN"),
        ("2018-11-03T09:59:59.999999999Z", "0.001", "LDAP"),  # end exactly at B
        ("2018-11-03T09:00:00.000000001Z", "0.001", "BENIGN"),  # T-D == A
        ("2018-11-03T09:00:00Z", "0.0014", "Syn"),  # rounds to 1 ns; crosses start
        ("2018-11-03T09:02:00Z", "-1", "BENIGN"),
        ("2018-11-03T09:02:01Z", "Infinity", "BENIGN"),
        ("2018-11-03T09:02:02Z", "", "BENIGN"),
        ("2018-11-03T09:03:00Z", "0", "unknown-attack"),
        ("2018-11-03T10:00:00Z", "0", "MSSQL"),  # embargo
        ("2018-11-03T09:59:59Z", "1000000", "UDP"),  # flow crosses into embargo
        ("2018-11-03T10:05:00Z", "0", "LDAP"),  # validation inclusive start
        ("2018-11-03T10:05:00.000000001Z", "0.001", "UDP"),
        ("2018-11-03T16:00:00Z", "0", "Syn"),  # explicit outer diagnostic only
        ("2018-11-04T00:00:00Z", "0", "Syn"),  # unexpected date
        ("invalid-time", "0", "BENIGN"),
    ]


class CompletedFlowPredicateTests(unittest.TestCase):
    def test_inclusive_start_exclusive_end_and_zero_duration(self):
        start = pd.Timestamp("2018-11-03T09:00:00Z")
        end = pd.Timestamp("2018-11-03T09:10:00Z")
        a, b = datetime_to_utc_ns(start), datetime_to_utc_ns(end)
        self.assertTrue(evaluate_completed_flow_ns(a, 0, a, b).eligible)
        self.assertTrue(evaluate_completed_flow_ns(a + 1, 0.001, a, b).eligible)
        self.assertFalse(evaluate_completed_flow_ns(b - 1, 0.001, a, b).eligible)  # completion == B
        self.assertFalse(evaluate_completed_flow_ns(a, 0.001, a, b).eligible)  # T-D < A

    def test_duration_validation_and_nanosecond_precision(self):
        t = datetime_to_utc_ns(pd.Timestamp("2018-11-03T09:05:00Z"))
        for value in (-1, None, float("nan"), float("inf"), "", "not-numeric"):
            self.assertFalse(evaluate_completed_flow_ns(t, value, t - 10_000, t + 10_000).eligible, value)
        self.assertTrue(evaluate_completed_flow_ns(t, 0.0014, t - 1, t + 2).eligible)
        self.assertFalse(evaluate_completed_flow_ns(t, 0.0016, t - 1, t + 2).eligible)

    def test_audit_scalar_helper_uses_same_nanosecond_policy(self):
        start = pd.Timestamp("2018-11-03T09:00:00Z")
        end = pd.Timestamp("2018-11-03T09:10:00Z")
        interval = Interval(start.to_pydatetime(), end.to_pydatetime())
        test_values = [
            ("2018-11-03T09:00:00Z", 0),
            ("2018-11-03T09:00:00.000000001Z", 0.001),
            ("2018-11-03T09:00:00Z", 0.0014),
            ("2018-11-03T09:09:59.999999999Z", 0.001),
        ]
        for raw, duration in test_values:
            ts = pd.Timestamp(raw)
            shared = evaluate_completed_flow_ns(ts.value, duration, start.value, end.value)
            audit = evaluate_two_scenario_containment(ts, duration, interval)
            self.assertEqual(shared.eligible, audit.eligible, raw)

    def test_disjoint_fit_intervals_are_never_merged(self):
        plan = PartitionPlan(
            "protocol_a_binary", "approved_frozen", pd.Timestamp("2018-11-03T15:55:00Z").to_pydatetime(),
            ((pd.Timestamp("2018-11-03T09:00:00Z").to_pydatetime(), pd.Timestamp("2018-11-03T10:00:00Z").to_pydatetime()),
             (pd.Timestamp("2018-11-03T10:05:00Z").to_pydatetime(), pd.Timestamp("2018-11-03T10:06:00Z").to_pydatetime())),
            ((pd.Timestamp("2018-11-03T10:20:00Z").to_pydatetime(), pd.Timestamp("2018-11-03T10:30:00Z").to_pydatetime()),),
            (), "multi-fit", "coverage_priority_3fold-fold-1", 0, "cross_validation",
        )
        t = pd.Timestamp("2018-11-03T10:05:00Z")
        routed, bounds = plan.assign_ns(t.value)
        self.assertEqual(routed, "inner_fit")
        self.assertEqual(bounds, (pd.Timestamp("2018-11-03T10:05:00Z").value, pd.Timestamp("2018-11-03T10:06:00Z").value))
        # It would fit the combined 09:00–10:06 envelope, but crosses this assigned interval's start.
        decision = evaluate_completed_flow_ns(t.value, 1_000_000, *bounds)
        self.assertFalse(decision.eligible)
        self.assertEqual(decision.primary_boundary, "partition_start")

    def test_timestamp_at_embargo_has_no_model_interval(self):
        plan, _ = plan_for()
        part, bounds = plan.assign_ns(pd.Timestamp("2018-11-03T10:00:00Z").value)
        self.assertEqual(part, "embargo")
        self.assertIsNotNone(bounds)
        self.assertNotIn(part, {"inner_fit", "inner_validation"})


class LoaderContainmentTests(unittest.TestCase):
    def _write_dataset(self, dataset: Path, config, rows):
        source = dataset / "CSV-03-11" / "03-11"
        source.mkdir(parents=True)
        headers = sorted(set(config["metadata_columns"]) | set(config["feature_allowlist"]) | set(config["excluded_features"]))
        path = source / "LDAP.csv"
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=headers)
            writer.writeheader()
            for timestamp, duration, label in rows:
                record = {name: "0" for name in headers}
                record.update({"Timestamp": timestamp, "Flow Duration": duration, "Label": label})
                writer.writerow(record)
        return path

    def test_loader_matches_audit_eligibility_reports_and_conserves(self):
        config = load_config(ROOT / "configs/data/protocol_a_binary.json")
        plan, _ = plan_for()
        fixture = fixture_rows(config)
        with tempfile.TemporaryDirectory() as tmp:
            dataset = Path(tmp) / "dataset"
            source = self._write_dataset(dataset, config, fixture)
            by_chunk = []
            for chunk_size in (1, 4, 100):
                report = EligibilityAccumulator()
                prepared = list(iter_prepared_rows(dataset, config, plan, chunk_size=chunk_size,
                    only_paths=[source], eligibility_report=report))
                report_rows = report.rows()
                by_chunk.append((prepared, report_rows))
            self.assertEqual(by_chunk[0], by_chunk[1])
            self.assertEqual(by_chunk[0], by_chunk[2])
            prepared, report_rows = by_chunk[0]
            self.assertEqual(len(prepared), len(fixture))
            self.assertEqual(sum(r.eligible for r in prepared), 4)
            reasons = Counter(r.exclusion_reason for r in prepared if not r.eligible)
            self.assertEqual(reasons["invalid_duration"], 3)
            self.assertEqual(reasons["unknown_label"], 1)
            self.assertEqual(reasons["embargo"], 1)
            self.assertEqual(reasons["flow_start_scenario_completion_at_or_after_exclusive_end"], 2)
            self.assertEqual(reasons["flow_completion_scenario_start_before_inclusive_start"], 1)
            self.assertEqual(reasons["unexpected_timestamp_date"], 1)
            self.assertEqual(reasons["invalid_timestamp"], 1)
            self.assertEqual(reasons["outer_diagnostic_not_requested"], 1)
            self.assertEqual(sum(r["rows"] for r in report_rows), len(fixture))

            frame = pd.DataFrame(fixture, columns=["Timestamp", "Flow Duration", "Label"])
            routes = make_routing({
                "fold_id": plan.fold_id,
                "inner_fit_intervals": [{"start_utc":"2018-11-03T09:00:00Z", "end_utc":"2018-11-03T10:00:00Z"}],
                "embargo_intervals": [{"start_utc":"2018-11-03T10:00:00Z", "end_utc":"2018-11-03T10:05:00Z"}],
                "inner_validation_intervals": [{"start_utc":"2018-11-03T10:05:00Z", "end_utc":"2018-11-03T10:10:00Z"}],
                "outer_cutoff_utc":"2018-11-03T15:55:00Z",
            }, utc("2018-11-04T00:00:00Z"))
            audit = frame_records(frame, routes, "BENIGN", set(config["labels"]["known_attack_labels"]))
            for part in ("inner_fit", "inner_validation"):
                loader_n = sum(r.eligible for r in prepared if r.partition == part)
                self.assertEqual(loader_n, audit[0][(part, "retained")])
                loader_raw = Counter(r.raw_label for r in prepared if r.eligible and r.partition == part and r.target == 1)
                for raw, count in loader_raw.items():
                    self.assertEqual(count, audit[1][(part, "after", "raw_attack", raw)])

    def test_fit_feature_cleaning_can_skip_validation_without_skipping_eligibility(self):
        config = load_config(ROOT / "configs/data/protocol_a_binary.json")
        plan, _ = plan_for()
        rows = fixture_rows(config)
        with tempfile.TemporaryDirectory() as tmp:
            dataset = Path(tmp) / "dataset"
            source = self._write_dataset(dataset, config, rows)
            all_rows = list(iter_prepared_rows(dataset, config, plan, only_paths=[source]))
            fit_only = list(iter_prepared_rows(dataset, config, plan, only_paths=[source], feature_partitions={"inner_fit"}))
        self.assertEqual([(r.partition,r.eligible,r.exclusion_reason) for r in all_rows],
                         [(r.partition,r.eligible,r.exclusion_reason) for r in fit_only])
        for full, optimized in zip(all_rows, fit_only):
            if optimized.partition == "inner_validation" and optimized.eligible:
                self.assertEqual(optimized.values, {})
                self.assertTrue(full.values)

    def test_outer_transform_is_opt_in_and_december_source_rejected(self):
        config = load_config(ROOT / "configs/data/protocol_a_binary.json")
        plan, _ = plan_for()
        fixture = [("2018-11-03T16:00:00Z", "0", "Syn")]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "dataset"
            source = self._write_dataset(root, config, fixture)
            default = list(iter_prepared_rows(root, config, plan, only_paths=[source]))
            explicit = list(iter_prepared_rows(root, config, plan, only_paths=[source], include_outer_diagnostic=True))
            self.assertFalse(default[0].eligible)
            self.assertEqual(default[0].exclusion_reason, "outer_diagnostic_not_requested")
            self.assertTrue(explicit[0].eligible)
            december = root / "CSV-01-12" / "01-12" / "december.csv"
            december.parent.mkdir(parents=True)
            december.write_text("not opened by Protocol A", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "outside the approved Protocol A source glob"):
                list(iter_prepared_rows(root, config, plan, only_paths=[december]))

    def test_fit_and_transform_are_exclusion_and_validation_safe(self):
        plan, _ = plan_for()
        base = [
            row_for(plan, {"x": 0.0}, "BENIGN", 0, "inner_fit", True),
            row_for(plan, {"x": 2.0}, "Syn", 1, "inner_fit", True),
            row_for(plan, {"x": 1e12}, "UDP", 1, "inner_fit", False, "partition_end"),
            row_for(plan, {"x": -1e12}, "Syn", 1, "inner_validation", True),
            row_for(plan, {"x": 4e12}, "Syn", 1, "outer_validation", True),
        ]
        states = {}
        for scaler in ("standard", "robust"):
            state = fit_preprocessor(lambda: iter(base), protocol_id="protocol_a_binary", config_version="test",
                split_manifest_id=plan.manifest_id, feature_order=["x"], scaler_kind=scaler, split_plan=plan,
                reservoir_rows=100, max_exact_values_per_feature=100)
            changed_holdouts = [*base[:3], row_for(plan, {"x": 9e99}, "Syn", 1, "inner_validation", True), base[4]]
            state2 = fit_preprocessor(lambda: iter(changed_holdouts), protocol_id="protocol_a_binary", config_version="test",
                split_manifest_id=plan.manifest_id, feature_order=["x"], scaler_kind=scaler, split_plan=plan,
                reservoir_rows=100, max_exact_values_per_feature=100)
            self.assertEqual(state.imputation_values, state2.imputation_values)
            self.assertEqual(state.scaler_center, state2.scaler_center)
            self.assertEqual(state.scaler_scale, state2.scaler_scale)
            self.assertEqual(state.fit_row_count, 2)
            if scaler == "standard":
                self.assertEqual(state.scaler_center["x"], 1.0)
            self.assertEqual(state.eligibility_report["policy_version"], CONTAINMENT_POLICY_VERSION)
            self.assertEqual(state.eligibility_report["policy_sha256"], CONTAINMENT_POLICY_SHA256)
            self.assertTrue(all(state.eligibility_report["conservation_checks"].values()))
            states[scaler] = state

        state = states["standard"]
        validation_row = base[3]
        self.assertEqual(transform_prepared_row(validation_row, state, expected_partition="inner_validation", split_manifest_id=plan.manifest_id), [-1e12 - 1.0])
        self.assertEqual(transform_prepared_row(base[4], state, expected_partition="outer_validation", split_manifest_id=plan.manifest_id), [4e12 - 1.0])
        excluded_validation = row_for(plan, {"x": 9e12}, "Syn", 1, "inner_validation", False, "partition_end")
        with self.assertRaisesRegex(ValueError, "failed completed-flow eligibility"):
            transform_prepared_row(excluded_validation, state, expected_partition="inner_validation", split_manifest_id=plan.manifest_id)
        other_plan, _ = plan_for(manifest="other-fold", fold="coverage_priority_3fold-fold-2")
        wrong_fold_row = row_for(other_plan, {"x": 1.0}, "Syn", 1, "inner_validation", True)
        with self.assertRaisesRegex(ValueError, "corresponding fold"):
            transform_prepared_row(wrong_fold_row, state, expected_partition="inner_validation", split_manifest_id=other_plan.manifest_id)

    def test_unapproved_manifest_remains_rejected(self):
        pending = json.loads((ROOT / "configs/splits/approved_candidates/coverage_priority_3fold-fold-1.json").read_text(encoding="utf-8"))
        with self.assertRaises(SplitPlanError):
            PartitionPlan.from_dict(pending)

    def test_all_frozen_protocol_a_fold_manifests_load_with_independent_gates(self):
        frozen_dir = ROOT / "configs/splits/approved_frozen"
        candidate_dir = ROOT / "configs/splits/approved_candidates"
        docs = []
        for number in (1, 2, 3):
            frozen_path = frozen_dir / f"protocol_a_binary_coverage_priority_3fold_fold_{number}_v1_20261204.approved_frozen.json"
            frozen = json.loads(frozen_path.read_text(encoding="utf-8"))
            candidate_path = candidate_dir / f"coverage_priority_3fold-fold-{number}.json"
            candidate = json.loads(candidate_path.read_text(encoding="utf-8"))
            plan = PartitionPlan.from_dict(frozen)
            self.assertEqual(frozen["inner_fit_intervals"], candidate["inner_fit_intervals"])
            self.assertEqual(frozen["inner_validation_intervals"], candidate["inner_validation_intervals"])
            self.assertEqual(frozen["embargo_intervals"], candidate["embargo_intervals"])
            self.assertEqual(frozen["metric_threshold_policy"], candidate["metric_threshold_policy"])
            self.assertEqual(frozen["evaluation_role"], candidate["evaluation_role"])
            self.assertEqual(frozen["outer_protocol"], candidate["outer_protocol"])
            self.assertTrue(frozen["approval_checks"]["completed_flow_row_boundary_reviewed"])
            self.assertFalse(frozen["approval_checks"]["temporal_sequence_implementation_reviewed"])
            self.assertFalse(frozen["approval_checks"]["deployment_feature_availability_verified"])
            self.assertEqual(frozen["split_intervals_sha256"], fingerprint_intervals(plan))
            self.assertNotEqual(frozen["manifest_id"], candidate["manifest_id"])
            docs.append(frozen)
        plans = validate_fold_collection(docs)
        self.assertEqual(len(plans), 3)
        tampered = dict(docs[1])
        tampered["split_intervals_sha256"] = "0" * 64
        with self.assertRaisesRegex(SplitPlanError, "interval fingerprint"):
            PartitionPlan.from_dict(tampered)


if __name__ == "__main__":
    unittest.main()
