from __future__ import annotations

import csv
import json
import math
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from ddos_detection_v2.data.artifacts import ArtifactError, load_artifact, save_new_artifact
from ddos_detection_v2.data.cleaning import CleaningCounts, clean_numeric_feature
from ddos_detection_v2.data.config import ConfigError, load_config
from ddos_detection_v2.data.labels import BinaryLabelMapper, UnknownLabelError
from ddos_detection_v2.data.partitions import (PartitionPlan, SplitPlanError, parse_timestamp,
    require_deployment_availability_gate, require_phase9_sequence_gate,
    sampled_flow_id_overlap, validate_fold_collection)
from ddos_detection_v2.data.preprocessing import PreparedRow, fit_preprocessor, transform_row
from ddos_detection_v2.data.pipeline import iter_prepared_rows, source_files
from ddos_detection_v2.data.quality import candidate_inner_split_from_temporal_report
from ddos_detection_v2.data.schema import SchemaError, normalize_headers, validate_required_columns, validate_schema
from ddos_detection_v2.data.chunk_reader import iter_csv_chunks
from ddos_detection_v2.data.containment import (CONTAINMENT_POLICY_SHA256,
    CONTAINMENT_POLICY_VERSION, fingerprint_intervals)


def frozen_plan(intervals=None, embargos=None, fit_intervals=None, manifest_id="fixture-v1"):
    return PartitionPlan.from_dict({
        "protocol_id": "protocol_a_binary", "status": "approved_frozen", "manifest_id": manifest_id,
        "outer_cutoff_utc": "2018-11-03T15:55:00+00:00",
        "approval_checks": {
            "binary_class_coverage_verified": True,
            "raw_attack_coverage_reviewed": True,
            "boundary_flow_id_audit_reviewed": True,
            "completed_flow_row_boundary_reviewed": True,
            "owner_approved": True,
        },
        "inner_fit_intervals": fit_intervals or [{"start_utc":"2018-11-03T09:00:00+00:00","end_utc":"2018-11-03T11:00:00+00:00"}],
        "inner_validation_intervals": intervals or [{"start_utc":"2018-11-03T11:00:00+00:00","end_utc":"2018-11-03T12:00:00+00:00"}],
        "embargo_intervals": embargos or [],
    })


def eligible_fixture_rows(rows, plan):
    fingerprint = fingerprint_intervals(plan)
    prepared = []
    for row in rows:
        eligible = row.partition in {"inner_fit", "inner_validation"}
        metadata = {
            **row.metadata, "assigned_partition": row.partition,
            "split_manifest_id": plan.manifest_id,
            "split_intervals_sha256": fingerprint,
            "eligibility_policy_sha256": CONTAINMENT_POLICY_SHA256,
            "fold_id": plan.fold_id,
        }
        prepared.append(replace(
            row, metadata=metadata, eligible=eligible,
            exclusion_reason="eligible" if eligible else "outer_diagnostic_not_requested",
            eligibility_policy_version=CONTAINMENT_POLICY_VERSION,
        ))
    return prepared


class SchemaAndLabelsTests(unittest.TestCase):
    def test_whitespace_normalization(self):
        cols, mapping = normalize_headers([" Label", "Timestamp  ", "  Source   IP "])
        self.assertEqual(cols, ["Label", "Timestamp", "Source IP"])
        self.assertEqual(mapping["Label"], " Label")

    def test_duplicate_normalized_headers_fail(self):
        with self.assertRaises(SchemaError):
            normalize_headers(["Label", " Label "])

    def test_missing_columns_fail(self):
        with self.assertRaises(SchemaError):
            validate_required_columns(["Label"], ["Label", "Timestamp"])

    def test_unexpected_schema_columns_fail(self):
        with self.assertRaises(SchemaError):
            validate_schema(["Label", "Mystery"], ["Label"])

    def test_known_raw_labels_and_unknown_rejection(self):
        mapper = BinaryLabelMapper("BENIGN", {"Syn", "UDP"})
        result = mapper.map(" Syn ")
        self.assertEqual(result.raw_label, " Syn ")
        self.assertEqual(result.target, 1)
        self.assertEqual(mapper.map("BENIGN").target, 0)
        with self.assertRaises(UnknownLabelError):
            mapper.map("PortScan")
        with self.assertRaises(UnknownLabelError):
            mapper.map("")

    def test_config_contract_and_inactive_protocol_b(self):
        config = load_config(ROOT / "configs/data/protocol_a_binary.json")
        self.assertEqual(len(config["feature_allowlist"]), 66)
        self.assertEqual(len(config["excluded_features"]), 16)
        with self.assertRaises(ConfigError):
            load_config(ROOT / "configs/data/protocol_b_hierarchical.template.json")

    def test_protocol_a_source_allowlist_excludes_december_group(self):
        config = load_config(ROOT / "configs/data/protocol_a_binary.json")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            nov = root / "CSV-03-11" / "03-11"; nov.mkdir(parents=True)
            dec = root / "CSV-01-12" / "01-12"; dec.mkdir(parents=True)
            (nov / "november.csv").write_text("sentinel", encoding="utf-8")
            (dec / "december.csv").write_text("must not be read", encoding="utf-8")
            paths = source_files(root, config)
            self.assertEqual([p.name for p in paths], ["november.csv"])


class CleaningAndPartitionTests(unittest.TestCase):
    def test_numeric_missing_nonfinite_nonnumeric_and_bwd_negative(self):
        counts = CleaningCounts()
        self.assertIsNone(clean_numeric_feature("Flow Bytes/s", "Infinity", counts))
        self.assertIsNone(clean_numeric_feature("Flow Packets/s", "-Infinity", counts))
        self.assertIsNone(clean_numeric_feature("Flow Bytes/s", "oops", counts))
        self.assertIsNone(clean_numeric_feature("Flow Bytes/s", "", counts))
        self.assertIsNone(clean_numeric_feature("Bwd Header Length", "-1", counts))
        self.assertEqual(clean_numeric_feature("Init_Win_bytes_forward", "-1", counts), -1.0)
        self.assertEqual(counts.nonfinite["Flow Bytes/s"], 1)
        self.assertEqual(counts.nonfinite["Flow Packets/s"], 1)
        self.assertEqual(counts.nonnumeric["Flow Bytes/s"], 1)
        self.assertEqual(counts.negative_masked["Bwd Header Length"], 1)

    def test_zero_duration_rates_are_undefined_and_preserved_as_missing(self):
        counts = CleaningCounts()
        self.assertIsNone(clean_numeric_feature("Flow Bytes/s", "12.0", counts, flow_duration=0.0))
        self.assertIsNone(clean_numeric_feature("Flow Packets/s", "Infinity", counts, flow_duration=0.0))
        self.assertEqual(counts.missing["Flow Bytes/s"], 1)

    def test_exact_partition_edges_and_embargo(self):
        plan = frozen_plan(
            fit_intervals=[
                {"start_utc":"2018-11-03T09:00:00+00:00","end_utc":"2018-11-03T10:30:00+00:00"},
                {"start_utc":"2018-11-03T10:35:00+00:00","end_utc":"2018-11-03T11:00:00+00:00"},
            ],
            embargos=[{"start_utc":"2018-11-03T10:30:00+00:00","end_utc":"2018-11-03T10:35:00+00:00"}],
        )
        self.assertEqual(plan.assign(parse_timestamp("2018-11-03T10:59:59+00:00")), "inner_fit")
        self.assertEqual(plan.assign(parse_timestamp("2018-11-03T11:00:00+00:00")), "inner_validation")
        self.assertEqual(plan.assign(parse_timestamp("2018-11-03T12:00:00+00:00")), "excluded")
        self.assertEqual(plan.assign(parse_timestamp("2018-11-03T10:30:00+00:00")), "embargo")
        self.assertEqual(plan.assign(parse_timestamp("2018-11-03T15:55:00+00:00")), "outer_validation")

    def test_unfrozen_split_rejected_and_outer_boundary_immutable(self):
        with self.assertRaises(SplitPlanError):
            PartitionPlan.from_dict({"status":"candidate_not_frozen"})
        with self.assertRaisesRegex(SplitPlanError, "review checks"):
            PartitionPlan.from_dict({
                "protocol_id":"protocol_a_binary", "status":"approved_frozen", "manifest_id":"bad",
                "outer_cutoff_utc":"2018-11-03T15:55:00+00:00",
                "inner_fit_intervals":[{"start_utc":"2018-11-03T09:00:00+00:00","end_utc":"2018-11-03T11:00:00+00:00"}],
                "inner_validation_intervals":[{"start_utc":"2018-11-03T11:00:00+00:00","end_utc":"2018-11-03T12:00:00+00:00"}],
            })
        plan = frozen_plan()
        self.assertEqual(plan.outer_cutoff_utc, parse_timestamp("2018-11-03T15:55:00+00:00"))

    def test_phase5_row_gate_is_independent_from_phase9_and_deployment_gates(self):
        checks = {
            "binary_class_coverage_verified": True,
            "raw_attack_coverage_reviewed": True,
            "boundary_flow_id_audit_reviewed": True,
            "completed_flow_row_boundary_reviewed": True,
            "owner_approved": True,
            "temporal_sequence_implementation_reviewed": False,
            "deployment_feature_availability_verified": False,
        }
        plan = PartitionPlan.from_dict({
            "protocol_id": "protocol_a_binary", "status": "approved_frozen", "manifest_id": "phase5-only",
            "outer_cutoff_utc": "2018-11-03T15:55:00+00:00", "approval_checks": checks,
            "inner_fit_intervals": [{"start_utc":"2018-11-03T09:00:00+00:00","end_utc":"2018-11-03T11:00:00+00:00"}],
            "inner_validation_intervals": [{"start_utc":"2018-11-03T11:00:00+00:00","end_utc":"2018-11-03T12:00:00+00:00"}],
        })
        self.assertEqual(plan.protocol_id, "protocol_a_binary")
        with self.assertRaisesRegex(SplitPlanError, "Phase 9 sequence gate is closed"):
            require_phase9_sequence_gate(checks)
        with self.assertRaisesRegex(SplitPlanError, "deployment gate is closed"):
            require_deployment_availability_gate(checks)
        require_phase9_sequence_gate({**checks, "temporal_sequence_implementation_reviewed": True})
        require_deployment_availability_gate({**checks, "deployment_feature_availability_verified": True})

    def test_protocol_a_fit_requires_new_row_boundary_flag_not_legacy_sequence_flag(self):
        manifest = {
            "protocol_id": "protocol_a_binary", "status": "approved_frozen", "manifest_id": "legacy-only",
            "outer_cutoff_utc": "2018-11-03T15:55:00+00:00",
            "approval_checks": {
                "binary_class_coverage_verified": True,
                "raw_attack_coverage_reviewed": True,
                "boundary_flow_id_audit_reviewed": True,
                "causal_sequence_boundary_reviewed": True,
                "owner_approved": True,
            },
            "inner_fit_intervals": [{"start_utc":"2018-11-03T09:00:00+00:00","end_utc":"2018-11-03T11:00:00+00:00"}],
            "inner_validation_intervals": [{"start_utc":"2018-11-03T11:00:00+00:00","end_utc":"2018-11-03T12:00:00+00:00"}],
        }
        with self.assertRaisesRegex(SplitPlanError, "completed_flow_row_boundary_reviewed"):
            PartitionPlan.from_dict(manifest)

    def test_grouped_multiple_intervals_and_overlap_checks(self):
        plan = frozen_plan(
            fit_intervals=[{"start_utc":"2018-11-03T09:00:00+00:00","end_utc":"2018-11-03T10:00:00+00:00"}],
            intervals=[
                {"start_utc":"2018-11-03T10:05:00+00:00","end_utc":"2018-11-03T10:10:00+00:00"},
                {"start_utc":"2018-11-03T11:00:00+00:00","end_utc":"2018-11-03T11:05:00+00:00"},
            ],
            embargos=[{"start_utc":"2018-11-03T10:00:00+00:00","end_utc":"2018-11-03T10:05:00+00:00"}],
        )
        self.assertEqual(plan.assign(parse_timestamp("2018-11-03T10:07:00+00:00")), "inner_validation")
        self.assertEqual(plan.assign(parse_timestamp("2018-11-03T10:30:00+00:00")), "excluded")
        with self.assertRaises(SplitPlanError):
            frozen_plan(intervals=[{"start_utc":"2018-11-03T10:00:00+00:00","end_utc":"2018-11-03T10:10:00+00:00"}])

    def test_fold_collection_requires_unique_ids_and_disjoint_validation(self):
        checks = {"binary_class_coverage_verified":True,"raw_attack_coverage_reviewed":True,"boundary_flow_id_audit_reviewed":True,"completed_flow_row_boundary_reviewed":True,"owner_approved":True}
        def manifest(fold_id, fit_end, emb_start, emb_end, val_start, val_end):
            return {"protocol_id":"protocol_a_binary","status":"approved_frozen","manifest_id":fold_id+"-manifest","fold_id":fold_id,"outer_cutoff_utc":"2018-11-03T15:55:00+00:00","minimum_embargo_minutes":5,"approval_checks":checks,
                    "inner_fit_intervals":[{"start_utc":"2018-11-03T09:15:00+00:00","end_utc":fit_end}],
                    "embargo_intervals":[{"start_utc":emb_start,"end_utc":emb_end}],
                    "inner_validation_intervals":[{"start_utc":val_start,"end_utc":val_end}]}
        first=manifest("fold-1","2018-11-03T09:55:00+00:00","2018-11-03T09:55:00+00:00","2018-11-03T10:00:00+00:00","2018-11-03T10:00:00+00:00","2018-11-03T10:30:00+00:00")
        second=manifest("fold-2","2018-11-03T10:35:00+00:00","2018-11-03T10:35:00+00:00","2018-11-03T10:40:00+00:00","2018-11-03T10:40:00+00:00","2018-11-03T11:00:00+00:00")
        plans=validate_fold_collection([first,second])
        self.assertEqual([plan.fold_id for plan in plans],["fold-1","fold-2"])
        second["inner_fit_intervals"][0]["end_utc"]="2018-11-03T10:20:00+00:00"
        second["embargo_intervals"][0]={"start_utc":"2018-11-03T10:20:00+00:00","end_utc":"2018-11-03T10:25:00+00:00"}
        second["inner_validation_intervals"][0]["start_utc"]="2018-11-03T10:25:00+00:00"
        with self.assertRaisesRegex(SplitPlanError,"validation intervals overlap"):
            validate_fold_collection([first,second])

    def test_manifest_enforces_minimum_embargo_and_complete_gap(self):
        base={"protocol_id":"protocol_a_binary","status":"approved_frozen","manifest_id":"embargo","fold_id":"fold-1","outer_cutoff_utc":"2018-11-03T15:55:00+00:00","minimum_embargo_minutes":5,
              "approval_checks":{"binary_class_coverage_verified":True,"raw_attack_coverage_reviewed":True,"boundary_flow_id_audit_reviewed":True,"completed_flow_row_boundary_reviewed":True,"owner_approved":True},
              "inner_fit_intervals":[{"start_utc":"2018-11-03T09:15:00+00:00","end_utc":"2018-11-03T09:55:00+00:00"}],
              "embargo_intervals":[{"start_utc":"2018-11-03T09:55:00+00:00","end_utc":"2018-11-03T10:00:00+00:00"}],
              "inner_validation_intervals":[{"start_utc":"2018-11-03T10:00:00+00:00","end_utc":"2018-11-03T10:30:00+00:00"}]}
        PartitionPlan.from_dict(base)
        short=dict(base); short["inner_validation_intervals"]=[{"start_utc":"2018-11-03T09:59:00+00:00","end_utc":"2018-11-03T10:30:00+00:00"}]; short["embargo_intervals"]=[{"start_utc":"2018-11-03T09:55:00+00:00","end_utc":"2018-11-03T09:59:00+00:00"}]
        with self.assertRaisesRegex(SplitPlanError,"shorter than minimum embargo"):
            PartitionPlan.from_dict(short)
        missing=dict(base); missing["embargo_intervals"]=[]
        with self.assertRaisesRegex(SplitPlanError,"do not cover"):
            PartitionPlan.from_dict(missing)

    def test_full_november_final_refit_role_requires_locked_decisions(self):
        manifest={"protocol_id":"protocol_a_binary","status":"approved_frozen","manifest_id":"final-refit-v1","fold_id":"protocol-a-final-refit","role":"final_refit","outer_cutoff_utc":"2018-11-03T15:55:00+00:00",
                  "approval_checks":{"binary_class_coverage_verified":True,"raw_attack_coverage_reviewed":True,"boundary_flow_id_audit_reviewed":True,"completed_flow_row_boundary_reviewed":True,"owner_approved":True,"model_selection_locked":True,"final_refit_approved":True},
                  "inner_fit_intervals":[{"start_utc":"2018-11-03T00:00:00+00:00","end_utc":"2018-11-03T15:55:00+00:00"}]}
        plan=PartitionPlan.from_dict(manifest)
        self.assertEqual(plan.role,"final_refit")
        self.assertEqual(plan.assign(parse_timestamp("2018-11-03T12:00:00+00:00")),"inner_fit")
        self.assertEqual(plan.assign(parse_timestamp("2018-11-03T15:55:00+00:00")),"outer_validation")
        manifest["approval_checks"]["final_refit_approved"]=False
        with self.assertRaisesRegex(SplitPlanError,"final-refit manifest"):
            PartitionPlan.from_dict(manifest)

    def test_bounded_flow_id_overlap_is_only_a_screening_signal(self):
        result = sampled_flow_id_overlap({"a", "b", ""}, {"b", "c"})
        self.assertEqual(result["shared_sample_ids"], 1)
        self.assertIn("not proof", result["limitation"])

    def test_coverage_reports_missing_raw_label(self):
        from ddos_detection_v2.data.partitions import validate_partition_coverage
        issues = validate_partition_coverage({"inner_fit":{"BENIGN":4,"Syn":3},"inner_validation":{"BENIGN":1,"Syn":2}}, {"Syn","UDP"})
        self.assertTrue(any("UDP" in item for item in issues))


class FittingTests(unittest.TestCase):
    def rows(self, validation_value=10000.0, test_value=-999.0):
        return [
            PreparedRow({"x": 1.0, "Bwd Header Length": 2.0, "Init_Win_bytes_forward": -1.0}, "BENIGN", 0, "inner_fit"),
            PreparedRow({"x": 3.0, "Bwd Header Length": None, "Init_Win_bytes_forward": 3.0}, "Syn", 1, "inner_fit"),
            PreparedRow({"x": None, "Bwd Header Length": 4.0, "Init_Win_bytes_forward": 5.0}, "UDP", 1, "inner_fit"),
            PreparedRow({"x": validation_value, "Bwd Header Length": 9000.0, "Init_Win_bytes_forward": 9000.0}, "UDP", 1, "inner_validation"),
            PreparedRow({"x": test_value, "Bwd Header Length": -9.0, "Init_Win_bytes_forward": -9.0}, "Syn", 1, "outer_validation"),
        ]

    def fit(self, rows, scaler="none", seed=7):
        plan = frozen_plan(manifest_id="fixture-v1")
        rows = eligible_fixture_rows(rows, plan)
        return fit_preprocessor(lambda: iter(rows), protocol_id="protocol_a_binary", config_version="test", split_manifest_id="fixture-v1", feature_order=["x","Bwd Header Length","Init_Win_bytes_forward"], scaler_kind=scaler, seed=seed, reservoir_rows=100, max_exact_values_per_feature=100, split_plan=plan)

    def test_exact_median_uses_fit_rows_only_and_preserves_minus_one(self):
        state = self.fit(self.rows())
        self.assertEqual(state.fit_row_count, 3)
        self.assertEqual(state.imputation_values["x"], 2.0)
        self.assertEqual(state.imputation_values["Bwd Header Length"], 3.0)
        self.assertEqual(state.imputation_values["Init_Win_bytes_forward"], 3.0)
        self.assertEqual(state.imputation_methods["x"]["method"], "exact_sorted_values")
        self.assertTrue(state.imputation_methods["x"]["exact"])

    def test_validation_and_test_changes_do_not_change_fitted_parameters(self):
        a = self.fit(self.rows(validation_value=10000.0, test_value=-10000.0), scaler="standard")
        b = self.fit(self.rows(validation_value=-1e90, test_value=1e90), scaler="standard")
        self.assertEqual(a.to_dict(), b.to_dict())

    def test_standard_scaler_incremental_stats_and_zero_variance(self):
        rows = [PreparedRow({"x":2.0,"Bwd Header Length":7.0,"Init_Win_bytes_forward":-1.0},"BENIGN",0,"inner_fit") for _ in range(4)]
        state = self.fit(rows, scaler="standard")
        self.assertEqual(state.scaler_center["x"], 2.0)
        self.assertEqual(state.scaler_scale["x"], 1.0)
        self.assertTrue(state.scaler_statistics["x"]["zero_variance"])

    def test_standard_scaler_merges_median_imputations_in_one_source_pass(self):
        plan = frozen_plan(manifest_id="single-pass")
        rows = eligible_fixture_rows([
            PreparedRow({"x":0.0},"BENIGN",0,"inner_fit"),
            PreparedRow({"x":2.0},"Syn",1,"inner_fit"),
            PreparedRow({"x":None},"Syn",1,"inner_fit"),
        ], plan)
        calls = []
        def factory():
            calls.append(1)
            return iter(rows)
        state = fit_preprocessor(factory, protocol_id="protocol_a_binary", config_version="test",
            split_manifest_id=plan.manifest_id, feature_order=["x"], scaler_kind="standard",
            split_plan=plan, reservoir_rows=100, max_exact_values_per_feature=100)
        self.assertEqual(len(calls), 1)
        self.assertEqual(state.imputation_values["x"], 1.0)
        self.assertAlmostEqual(state.scaler_center["x"], 1.0)
        self.assertAlmostEqual(state.scaler_statistics["x"]["variance"], 2.0 / 3.0)
        self.assertEqual(state.scaler_statistics["x"]["imputed_count"], 1)

    def test_robust_scaler_uses_single_source_pass(self):
        rows = self.rows()
        plan = frozen_plan(manifest_id="robust-single-pass")
        rows = eligible_fixture_rows(rows, plan)
        calls = []
        def factory():
            calls.append(1)
            return iter(rows)
        state = fit_preprocessor(factory, protocol_id="protocol_a_binary", config_version="test",
            split_manifest_id=plan.manifest_id, feature_order=["x"], scaler_kind="robust",
            split_plan=plan, reservoir_rows=100, max_exact_values_per_feature=100)
        self.assertEqual(len(calls), 1)
        self.assertEqual(state.imputation_values["x"], 2.0)
        self.assertEqual(state.scaler_center["x"], 2.0)
        self.assertEqual(state.scaler_scale["x"], 1.0)

    def test_robust_scaler_is_deterministic_and_handles_zero_iqr(self):
        rows = self.rows()
        a = self.fit(rows, scaler="robust", seed=13)
        b = self.fit(rows, scaler="robust", seed=13)
        self.assertEqual(a.scaler_center, b.scaler_center)
        self.assertEqual(a.scaler_scale, b.scaler_scale)
        self.assertTrue(all(v > 0 for v in a.scaler_scale.values()))

    def test_no_valid_fit_values_fails_without_fallback(self):
        plan = frozen_plan(manifest_id="s")
        rows = eligible_fixture_rows([PreparedRow({"x":None},"BENIGN",0,"inner_fit")], plan)
        with self.assertRaisesRegex(ValueError, "no valid inner-fit"):
            fit_preprocessor(lambda: iter(rows), protocol_id="protocol_a_binary", config_version="1", split_manifest_id="s", feature_order=["x"], split_plan=plan)

    def test_fold1_sized_population_uses_exact_medians_and_zero_variance_scale_one(self):
        plan = frozen_plan(manifest_id="fold1-small-fit-fixture")
        rows = [PreparedRow({"x":float(i), "constant":7.0}, "BENIGN", 0, "inner_fit") for i in range(5144)]
        rows = eligible_fixture_rows(rows, plan)
        state = fit_preprocessor(
            lambda: iter(rows), protocol_id="protocol_a_binary", config_version="test",
            split_manifest_id=plan.manifest_id, feature_order=["x", "constant"],
            scaler_kind="standard", split_plan=plan, reservoir_rows=25000,
            max_exact_values_per_feature=25000,
        )
        self.assertTrue(all(state.imputation_methods[name]["exact"] for name in state.feature_order))
        self.assertEqual(state.imputation_values["x"], 2571.5)
        self.assertEqual(state.scaler_statistics["constant"]["zero_variance"], True)
        self.assertEqual(state.scaler_scale["constant"], 1.0)

    def test_transform_order_and_finiteness(self):
        state = self.fit(self.rows(), scaler="standard")
        transformed = transform_row({"x":None,"Bwd Header Length":-3.0,"Init_Win_bytes_forward":-1.0}, state)
        self.assertEqual(len(transformed), 3)
        self.assertTrue(all(math.isfinite(v) for v in transformed))

    def test_chunk_size_independence_of_reservoir_fit(self):
        rows = [PreparedRow({"x":float(i),"Bwd Header Length":float(i+1),"Init_Win_bytes_forward":-1.0 if i%2 else float(i)},"Syn",1,"inner_fit") for i in range(500)]
        a = self.fit(rows, scaler="robust", seed=19)
        b = self.fit(list(rows), scaler="robust", seed=19)
        self.assertEqual(a.to_dict(), b.to_dict())


class ArtifactsAndChunkReaderTests(unittest.TestCase):
    def test_artifact_roundtrip_and_no_overwrite(self):
        plan = frozen_plan(manifest_id="s1")
        rows = eligible_fixture_rows([PreparedRow({"x":1.0},"BENIGN",0,"inner_fit"), PreparedRow({"x":3.0},"Syn",1,"inner_fit")], plan)
        state = fit_preprocessor(lambda: iter(rows), protocol_id="protocol_a_binary", config_version="1", split_manifest_id="s1", feature_order=["x"], split_plan=plan)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run-1"
            cfg = {"protocol_id":"protocol_a_binary", "config_version":"1", "cleaning":{}}
            split = {
                "protocol_id":"protocol_a_binary", "status":"approved_frozen", "manifest_id":"s1",
                "outer_cutoff_utc":"2018-11-03T15:55:00+00:00",
                "approval_checks": {
                    "binary_class_coverage_verified": True, "raw_attack_coverage_reviewed": True,
                    "boundary_flow_id_audit_reviewed": True, "completed_flow_row_boundary_reviewed": True,
                    "owner_approved": True,
                },
                "inner_fit_intervals":[{"start_utc":"2018-11-03T09:00:00+00:00","end_utc":"2018-11-03T11:00:00+00:00"}],
                "inner_validation_intervals":[{"start_utc":"2018-11-03T11:00:00+00:00","end_utc":"2018-11-03T12:00:00+00:00"}],
            }
            saved = save_new_artifact(out, state, config=cfg, split_manifest=split, schema_fingerprint="abc")
            loaded, manifest = load_artifact(saved)
            self.assertEqual(loaded.to_dict(), state.to_dict())
            self.assertTrue(manifest["quality_verification"]["all_imputation_values_finite"])
            self.assertEqual(manifest["containment_policy"]["version"], CONTAINMENT_POLICY_VERSION)
            self.assertEqual(manifest["containment_policy"]["sha256"], state.containment_policy_sha256)
            self.assertTrue((out / "eligibility_report.csv").is_file())
            with self.assertRaises(ArtifactError):
                save_new_artifact(out, state, config=cfg, split_manifest=split, schema_fingerprint="abc")

    def test_artifact_records_fold_id_and_rejects_cross_fold_state_reuse(self):
        rows=[PreparedRow({"x":1.0},"BENIGN",0,"inner_fit"),PreparedRow({"x":3.0},"Syn",1,"inner_fit")]
        checks={"binary_class_coverage_verified":True,"raw_attack_coverage_reviewed":True,"boundary_flow_id_audit_reviewed":True,"completed_flow_row_boundary_reviewed":True,"owner_approved":True}
        def split(fold_id,manifest_id,fit_end,emb_end,val_end):
            emb_start=fit_end
            val_start=emb_end
            return {"protocol_id":"protocol_a_binary","status":"approved_frozen","manifest_id":manifest_id,"fold_id":fold_id,"minimum_embargo_minutes":5,"outer_cutoff_utc":"2018-11-03T15:55:00+00:00","approval_checks":checks,
                    "inner_fit_intervals":[{"start_utc":"2018-11-03T09:00:00+00:00","end_utc":fit_end}],
                    "embargo_intervals":[{"start_utc":emb_start,"end_utc":emb_end}],
                    "inner_validation_intervals":[{"start_utc":val_start,"end_utc":val_end}]}
        fold1=split("fold-1","fold-1-manifest","2018-11-03T10:00:00+00:00","2018-11-03T10:05:00+00:00","2018-11-03T10:30:00+00:00")
        fold2=split("fold-2","fold-2-manifest","2018-11-03T10:30:00+00:00","2018-11-03T10:35:00+00:00","2018-11-03T11:00:00+00:00")
        plan1 = PartitionPlan.from_dict(fold1); plan2 = PartitionPlan.from_dict(fold2)
        rows1 = eligible_fixture_rows(rows, plan1)
        rows2 = eligible_fixture_rows([PreparedRow({"x":100.0},"BENIGN",0,"inner_fit"),PreparedRow({"x":200.0},"Syn",1,"inner_fit")], plan2)
        state=fit_preprocessor(lambda:iter(rows1),protocol_id="protocol_a_binary",config_version="1",split_manifest_id="fold-1-manifest",feature_order=["x"],split_plan=plan1)
        state2=fit_preprocessor(lambda:iter(rows2),protocol_id="protocol_a_binary",config_version="1",split_manifest_id="fold-2-manifest",feature_order=["x"],split_plan=plan2)
        cfg={"protocol_id":"protocol_a_binary","config_version":"1","cleaning":{}}
        with tempfile.TemporaryDirectory() as tmp:
            saved=save_new_artifact(Path(tmp)/"fold-1",state,config=cfg,split_manifest=fold1,schema_fingerprint="abc")
            _,manifest=load_artifact(saved)
            self.assertEqual(manifest["fold_id"],"fold-1")
            saved2=save_new_artifact(Path(tmp)/"fold-2",state2,config=cfg,split_manifest=fold2,schema_fingerprint="abc")
            loaded2,manifest2=load_artifact(saved2)
            self.assertEqual(manifest2["fold_id"],"fold-2")
            self.assertNotEqual(loaded2.imputation_values["x"],state.imputation_values["x"])
            with self.assertRaisesRegex(ArtifactError,"does not match fitted state"):
                save_new_artifact(Path(tmp)/"fold-2-reuse",state,config=cfg,split_manifest=fold2,schema_fingerprint="abc")

    def test_chunk_reader_chunk_size_and_schema_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tiny.csv"
            path.write_text(" Label , Timestamp ,x\nBENIGN,2018-11-03T10:00:00,1\nSyn,2018-11-03T10:05:00,2\nUDP,2018-11-03T10:10:00,3\n", encoding="utf-8")
            one = [r for c in iter_csv_chunks(path, 1) for r in c]
            two = [r for c in iter_csv_chunks(path, 2) for r in c]
            self.assertEqual(one, two)
            self.assertEqual(one[0]["Label"], "BENIGN")

    def test_candidate_split_report_exposes_syn_only_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "blocks.csv"
            with path.open("w", newline="", encoding="utf-8") as stream:
                w = csv.DictWriter(stream, fieldnames=["scope","bucket_start_utc","rows_with_valid_timestamp","raw_label_counts_json"])
                w.writeheader()
                w.writerow({"scope":"ALL","bucket_start_utc":"2018-11-03T10:00:00+00:00","rows_with_valid_timestamp":850,"raw_label_counts_json":json.dumps({"BENIGN":10,"UDP":840})})
                w.writerow({"scope":"ALL","bucket_start_utc":"2018-11-03T10:05:00+00:00","rows_with_valid_timestamp":150,"raw_label_counts_json":json.dumps({"BENIGN":20,"Syn":130})})
            report = candidate_inner_split_from_temporal_report(path, outer_cutoff_utc="2018-11-03T10:10:00+00:00", fit_fraction=.85)
            self.assertEqual(report["candidate_inner_validation_start_utc"], "2018-11-03T10:05:00+00:00")
            self.assertEqual(report["inner_validation_raw_label_counts"], {"BENIGN":20,"Syn":130})
            self.assertEqual(report["status"], "candidate_not_frozen")

    def test_prepared_csv_pipeline_is_chunk_size_independent_and_keeps_rows(self):
        config = load_config(ROOT / "configs/data/protocol_a_binary.json")
        with tempfile.TemporaryDirectory() as tmp:
            dataset = Path(tmp) / "dataset" / "CSV-03-11" / "03-11"
            dataset.mkdir(parents=True)
            source = dataset / "fixture.csv"
            headers = config["metadata_columns"] + config["feature_allowlist"] + config["excluded_features"]
            # Metadata and candidate columns are distinct in this schema.
            with source.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=headers)
                writer.writeheader()
                for i, label in enumerate(("BENIGN", "UDP", "Syn", "BENIGN")):
                    row = {name: "0" for name in headers}
                    row.update({"Label": label, "Timestamp": f"2018-11-03T10:{i:02d}:00+00:00", "Flow ID": f"f{i}", "Source IP":"a", "Destination IP":"b", "Flow Duration":"0" if i == 0 else "10", "Flow Bytes/s":"Infinity" if i == 0 else str(i * 2), "Flow Packets/s":"Infinity" if i == 0 else str(i)})
                    writer.writerow(row)
            plan = frozen_plan(
                fit_intervals=[{"start_utc":"2018-11-03T10:00:00+00:00","end_utc":"2018-11-03T10:03:00+00:00"}],
                intervals=[{"start_utc":"2018-11-03T10:03:00+00:00","end_utc":"2018-11-03T10:04:00+00:00"}],
            )
            rows1 = list(iter_prepared_rows(dataset.parents[1], config, plan, chunk_size=1))
            rows2 = list(iter_prepared_rows(dataset.parents[1], config, plan, chunk_size=3))
            self.assertEqual(rows1, rows2)
            self.assertEqual(len(rows1), 4)
            self.assertIsNone(rows1[0].values["Flow Bytes/s"])
            self.assertIsNone(rows1[0].values["Flow Packets/s"])
            self.assertEqual(rows1[0].partition, "inner_fit")
            self.assertEqual(rows1[3].partition, "inner_validation")
            self.assertNotIn("Label", config["feature_allowlist"])
            self.assertNotIn("Flow ID", config["feature_allowlist"])


if __name__ == "__main__":
    unittest.main()
