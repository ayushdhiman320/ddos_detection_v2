from __future__ import annotations

import sys
import json
import tempfile
import shutil
import csv
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from ddos_detection_v2.data.support_audit import (  # noqa: E402
    Interval, RoutingIntervals, assign_timestamp, count_dispositions_once,
    evaluate_two_scenario_containment,
)
from argparse import Namespace
from audit_completed_flow_support import frame_records, frame_records_scalar_reference, load_manifests, run  # noqa: E402

UTC = timezone.utc
BASE = datetime(2018, 11, 3, 9, 0, tzinfo=UTC)


class SupportAuditTests(unittest.TestCase):
    def setUp(self):
        self.part = Interval(BASE, BASE + timedelta(minutes=10))
        self.routes = RoutingIntervals(
            fit=(self.part,), embargo=(Interval(BASE + timedelta(minutes=10), BASE + timedelta(minutes=15)),),
            validation=(Interval(BASE + timedelta(minutes=15), BASE + timedelta(minutes=20)),),
            outer_cutoff=BASE + timedelta(hours=1), outer_end=BASE + timedelta(hours=2),
        )

    def test_both_scenarios_contained(self):
        got = evaluate_two_scenario_containment(BASE + timedelta(minutes=5), 1_000_000, self.part)
        self.assertTrue(got.eligible)

    def test_start_scenario_crossing_exclusive_end_is_rejected(self):
        got = evaluate_two_scenario_containment(BASE + timedelta(minutes=9), 60_000_000, self.part)
        self.assertFalse(got.eligible)
        self.assertEqual(got.primary_boundary, "partition_end")
        self.assertFalse(got.start_scenario_contained)

    def test_completion_scenario_crossing_inclusive_start_is_rejected(self):
        got = evaluate_two_scenario_containment(BASE + timedelta(seconds=30), 60_000_000, self.part)
        self.assertFalse(got.eligible)
        self.assertEqual(got.primary_boundary, "partition_start")
        self.assertFalse(got.completion_scenario_contained)

    def test_both_boundaries_fail_once(self):
        got = evaluate_two_scenario_containment(BASE, 600_000_000, self.part)
        self.assertFalse(got.eligible)
        self.assertEqual(got.primary_boundary, "partition_start_and_end")
        self.assertEqual(count_dispositions_once([got.primary_reason]), {got.primary_reason: 1})

    def test_zero_duration_is_allowed_at_inclusive_start(self):
        got = evaluate_two_scenario_containment(BASE, 0, self.part)
        self.assertTrue(got.eligible)

    def test_exact_exclusive_end_and_embargo_route(self):
        self.assertEqual(assign_timestamp(self.part.end, self.routes)[0], "embargo")
        got = evaluate_two_scenario_containment(self.part.end - timedelta(seconds=1), 1_000_000, self.part)
        self.assertFalse(got.eligible)

    def test_negative_nan_and_non_numeric_durations_fail_closed(self):
        for value in (-1, float("nan"), float("inf"), "bad"):
            got = evaluate_two_scenario_containment(BASE, value, self.part)
            self.assertFalse(got.eligible)
            self.assertEqual(got.primary_boundary, "invalid_duration")

    def test_manifest_collection_rejects_changed_endpoints_or_activated_flags(self):
        source_dir = ROOT / "configs" / "splits" / "approved_candidates"
        self.assertEqual(len(load_manifests(source_dir)), 3)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            for path in source_dir.glob("coverage_priority_3fold-fold-*.json"):
                shutil.copy2(path, target / path.name)
            candidate = target / "coverage_priority_3fold-fold-1.json"
            doc = json.loads(candidate.read_text(encoding="utf-8"))
            doc["inner_fit_intervals"][0]["end_utc"] = "2018-11-03T09:56:00+00:00"
            candidate.write_text(json.dumps(doc), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_manifests(target)
            doc["inner_fit_intervals"][0]["end_utc"] = "2018-11-03T09:55:00+00:00"
            doc["approval_checks"]["completed_flow_row_boundary_reviewed"] = True
            candidate.write_text(json.dumps(doc), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_manifests(target)

    def test_frame_aggregation_conserves_rows_and_raw_labels(self):
        frame = pd.DataFrame({
            "Timestamp": [BASE.isoformat(), (BASE + timedelta(minutes=9)).isoformat(), (BASE + timedelta(minutes=10)).isoformat(), (BASE + timedelta(minutes=15)).isoformat(), (BASE + timedelta(minutes=20)).isoformat(), "not-a-time"],
            "Flow Duration": [0, 60_000_000, 0, 0, 0, 4],
            "Label": ["BENIGN", "LDAP", "UDP-lag", "BENIGN", "MSSQL", "MSSQL"],
        })
        c, support, boundary, unknown, malformed, invalid, unexpected = frame_records(frame, self.routes, "BENIGN", {"LDAP", "MSSQL"})
        scalar = frame_records_scalar_reference(frame, self.routes, "BENIGN", {"LDAP", "MSSQL"})
        self.assertEqual((c, support, boundary, unknown, malformed, invalid, unexpected), scalar)
        self.assertEqual(sum(c[(part, "assigned")] for part in ("inner_fit", "embargo", "inner_validation", "outer_validation", "excluded", "invalid_timestamp")), 6)
        self.assertEqual(c[("inner_fit", "retained")], 1)
        self.assertEqual(c[("inner_fit", "excluded_boundary_containment")], 1)
        self.assertEqual(c[("embargo", "excluded_by_design")], 1)
        self.assertEqual(c[("inner_validation", "retained")], 1)
        self.assertEqual(c[("excluded", "excluded_by_design")], 1)
        self.assertEqual(malformed, 1)
        self.assertEqual(support[("inner_fit", "after", "binary", "BENIGN")], 1)
        self.assertEqual(support[("inner_fit", "before", "raw_attack", "LDAP")], 1)
        self.assertTrue(any(key[1] == "partition_end" for key, _ in boundary))
        self.assertGreaterEqual(unknown[("embargo", "UDP-lag")], 1)
        self.assertEqual((invalid, unexpected), (0, 0))

    def test_vector_scalar_parity_preserves_timestamp_and_duration_nanoseconds(self):
        frame = pd.DataFrame({
            "Timestamp": [
                "2018-11-03T09:00:00.000000001Z",
                "2018-11-03T09:09:59.999999999Z",
                "2018-11-03T09:05:00.000000000Z",
                "2018-11-03T09:00:00Z",
            ],
            "Flow Duration": [0.001, 0.001, 1.0006, 0.0005],
            "Label": ["BENIGN", "LDAP", "MSSQL", "UDP"],
        })
        vector = frame_records(frame, self.routes, "BENIGN", {"LDAP", "MSSQL", "UDP"})
        scalar = frame_records_scalar_reference(frame, self.routes, "BENIGN", {"LDAP", "MSSQL", "UDP"})
        self.assertEqual(vector, scalar)

    def test_end_to_end_seven_file_fixture_writes_aggregate_only_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            dataset = base / "dataset"
            source = dataset / "CSV-03-11" / "03-11"
            source.mkdir(parents=True)
            time_values = ["2018-11-03T09:20:00Z", "2018-11-03T09:54:59Z", "2018-11-03T09:55:00Z", "2018-11-03T16:00:00Z"]
            for name in ("LDAP.csv", "MSSQL.csv", "NetBIOS.csv", "Portmap.csv", "Syn.csv", "UDP.csv", "UDPLag.csv"):
                pd.DataFrame({"  Timestamp ": time_values, "Flow  Duration": [0, 2_000_000, 0, 0], " Label ": ["BENIGN", "LDAP", "UDP-lag", "MSSQL"]}).to_csv(source / name, index=False)
            out = base / "reports" / "fixture-run"
            args = Namespace(
                dataset_root=str(dataset),
                manifest_dir=str(ROOT / "configs" / "splits" / "approved_candidates"),
                feature_config=str(ROOT / "configs" / "data" / "protocol_a_binary.json"),
                schema_file=str(ROOT / "reports" / "dataset" / "phase5" / "completed_flow_support_schema_v1.json"),
                output_dir=str(out), run_id="synthetic_fixture", chunksize=2,
            )
            self.assertEqual(run(args), 0)
            summary = json.loads((out / "audit_summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["status"], "complete")
            self.assertEqual(summary["source_rows"], 28)
            self.assertTrue(all(v["conserved"] for v in summary["row_conservation_by_fold"].values()))
            self.assertFalse(summary["source_csvs_modified"])
            self.assertFalse((out / "source_rows.csv").exists())
            self.assertEqual(summary["gate_evidence_status"], "audit_complete_owner_review_required_not_gate_approved")
            self.assertTrue(summary["parser_conventions"]["headers"].startswith("trim and collapse whitespace"))
            self.assertEqual(set(summary["data_quality_totals"]) - {"unknown_labels_by_fold"}, {"malformed_timestamps", "unexpected_timestamp_dates", "invalid_durations"})
            self.assertTrue(summary["source_file_stability"]["all_unchanged_by_size_and_mtime"])
            self.assertTrue(summary["required_report_files_present"])
            with (out / "support_before_after.csv").open(encoding="utf-8-sig", newline="") as stream:
                support_rows = list(csv.DictReader(stream))
            keys = [(r["fold_id"], r["partition"], r["support_type"], r["label"]) for r in support_rows]
            self.assertEqual(len(keys), len(set(keys)), "support rows must be unique by fold/partition/type/label")
            with (out / "partition_counts.csv").open(encoding="utf-8-sig", newline="") as stream:
                part_rows = list(csv.DictReader(stream))
            for row in part_rows:
                matching = [r for r in support_rows if r["fold_id"] == row["fold_id"] and r["partition"] == row["partition"]]
                if row["partition"] in {"inner_fit", "inner_validation"}:
                    after_total = sum(int(r["after_rows"]) for r in matching if r["support_type"] == "binary")
                    self.assertEqual(after_total, int(row["retained_model_rows"]))
                    after_attack = next(int(r["after_rows"]) for r in matching if r["support_type"] == "binary" and r["label"] == "ATTACK")
                    raw_after = sum(int(r["after_rows"]) for r in matching if r["support_type"] == "raw_attack")
                    self.assertEqual(raw_after, after_attack)
                    before_attack = next(int(r["before_rows"]) for r in matching if r["support_type"] == "binary" and r["label"] == "ATTACK")
                    raw_before = sum(int(r["before_rows"]) for r in matching if r["support_type"] == "raw_attack")
                    self.assertEqual(raw_before, before_attack)
                if row["partition"] in {"embargo", "excluded", "invalid_timestamp"}:
                    self.assertTrue(all(r["after_rows"] == "NA" for r in matching))
            outer_support = [r for r in support_rows if r["fold_id"] == "coverage_priority_3fold-fold-1" and r["partition"] == "outer_validation" and r["support_type"] == "binary"]
            self.assertEqual(sum(int(r["after_rows"]) for r in outer_support), 7, outer_support)


if __name__ == "__main__":
    unittest.main()
