from __future__ import annotations

import csv
import hashlib
import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stderr
from io import StringIO

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from ddos_detection_v2.data.config import load_config
from ddos_detection_v2.data.artifacts import save_new_artifact
from ddos_detection_v2.data.containment import CONTAINMENT_POLICY_SHA256, fingerprint_intervals
from ddos_detection_v2.data.phase6_source_adapter import (
    FOLD_IDS, Phase6SourceAdapterError, _collect_fold_pair, _load_plans, _load_references, _snapshot,
)
from ddos_detection_v2.data.partitions import PartitionPlan
from ddos_detection_v2.data.phase6_statistics import Phase6AuditCollector, Phase6AuditError
from ddos_detection_v2.data.preprocessing import FittedState
from ddos_detection_v2.data.pipeline import iter_prepared_rows, iter_prepared_rows_multi_fold
from ddos_detection_v2.data.phase6_source_adapter import run_protocol_a_fold12_source_audit
from ddos_detection_v2.data.phase6_statistics import write_aggregate_reports


def load_plans():
    manifests = []
    for n in (1, 2):
        path = ROOT / f"configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_{n}_v1_20261204.approved_frozen.json"
        manifests.append(PartitionPlan.from_dict(json.loads(path.read_text(encoding="utf-8"))))
    return {plan.fold_id: plan for plan in manifests}


def build_fixture(root: Path, config: dict, *, mutate_fold1_validation: bool = False):
    source = root / "CSV-03-11" / "03-11"
    source.mkdir(parents=True)
    headers = list(dict.fromkeys(config["metadata_columns"] + config["feature_allowlist"] + config["excluded_features"]))
    rows = [
        ("2018-11-03T15:00:00+05:30", "BENIGN", "1000", "Infinity"),
        ("2018-11-03T15:00:01+05:30", "Portmap", "1000", "12.0"),
        ("2018-11-03T15:40:00+05:30", "BENIGN", "1000", "12.0"),
        ("2018-11-03T15:40:01+05:30", "LDAP", "1000", "12.0"),
        ("2018-11-03T16:15:00+05:30", "BENIGN", "1000", "12.0"),
        ("2018-11-03T16:15:01+05:30", "UDP", "1000", "12.0"),
        ("2018-11-03T15:24:59+05:30", "BENIGN", "2000000", "12.0"),
        ("2018-11-03T15:25:00+05:30", "BENIGN", "0", "Infinity"),
        ("2018-11-03T16:05:00+05:30", "Syn", "1000", "12.0"),
    ]
    for file_index, name in enumerate(("LDAP.csv", "MSSQL.csv", "NetBIOS.csv", "Portmap.csv", "Syn.csv", "UDP.csv", "UDPLag.csv")):
        with (source / name).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=headers)
            writer.writeheader()
            for row_index, (timestamp, label, duration, flow_bytes) in enumerate(rows):
                values = {key: "1" for key in headers}
                values.update({"Timestamp": timestamp, "Label": label, "Flow Duration": duration,
                    "Flow Bytes/s": flow_bytes, "Flow ID": f"fixture-{file_index}-{row_index}",
                    "Source IP": "192.0.2.1", "Destination IP": "192.0.2.2", "Unnamed: 0": str(row_index)})
                if row_index == 1:
                    values["Packet Length Mean"] = ""
                if mutate_fold1_validation and row_index == 2:
                    values["Flow Bytes/s"] = "987654321.0"
                    values["Packet Length Mean"] = "987654321.0"
                writer.writerow(values)
    return root


def fixture_references():
    files = ["LDAP.csv", "MSSQL.csv", "NetBIOS.csv", "Portmap.csv", "Syn.csv", "UDP.csv", "UDPLag.csv"]
    fold1, fold2 = FOLD_IDS
    def partition(assigned, eligible, excluded, benign, attack):
        return {"assigned_rows": assigned, "eligible_rows": eligible, "excluded_rows": excluded,
            "eligible_binary_class_rows": {"ATTACK": sum(attack.values()) if isinstance(attack, dict) else attack, "BENIGN": benign},
            "eligible_raw_attack_label_rows": {key: value for key, value in attack.items()} if isinstance(attack, dict) else {"Portmap": attack}}
    f1_fit = partition(21, 14, 7, 7, {"Portmap": 7})
    f1_fit.update({"assigned_binary_class_rows": {"BENIGN": 14, "ATTACK": 7},
        "assigned_raw_label_rows": {"BENIGN": 14, "Portmap": 7},
        "eligible_raw_label_rows": {"BENIGN": 7, "Portmap": 7},
        "excluded_binary_class_rows": {"BENIGN": 7}, "excluded_raw_label_rows": {"BENIGN": 7}})
    f1_val = partition(14, 14, 0, 7, {"LDAP": 7})
    f1_val.update({"assigned_binary_class_rows": {"BENIGN": 7, "ATTACK": 7},
        "assigned_raw_label_rows": {"BENIGN": 7, "LDAP": 7},
        "eligible_raw_label_rows": {"BENIGN": 7, "LDAP": 7}})
    f2_fit = partition(42, 42, 0, 28, {"LDAP": 7, "Portmap": 7})
    f2_fit.update({"assigned_binary_class_rows": {"BENIGN": 28, "ATTACK": 14},
        "assigned_raw_label_rows": {"BENIGN": 28, "LDAP": 7, "Portmap": 7},
        "eligible_raw_label_rows": {"BENIGN": 28, "LDAP": 7, "Portmap": 7}})
    f2_val = partition(14, 14, 0, 7, {"UDP": 7})
    f2_val.update({"assigned_binary_class_rows": {"BENIGN": 7, "ATTACK": 7},
        "assigned_raw_label_rows": {"BENIGN": 7, "UDP": 7},
        "eligible_raw_label_rows": {"BENIGN": 7, "UDP": 7}})
    return {
        fold1: {"reference_id": "synthetic-fold1", "fold_id": fold1, "source_files": files, "partitions": {
            "inner_fit": f1_fit, "inner_validation": f1_val}},
        fold2: {"reference_id": "synthetic-fold2", "fold_id": fold2, "source_files": files, "partitions": {
            "inner_fit": f2_fit, "inner_validation": f2_val}},
    }


def fixture_identity(plan, config):
    config_sha = hashlib.sha256(json.dumps(config, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"fold_id": plan.fold_id, "split_manifest_id": plan.manifest_id,
        "feature_order": config["feature_allowlist"], "resolved_config_sha256": config_sha,
        "containment_policy_sha256": CONTAINMENT_POLICY_SHA256,
        "split_intervals_sha256": fingerprint_intervals(plan), "artifact_file_sha256": "c" * 64,
        "fitted_state_sha256": "a" * 64, "schema_fingerprint_sha256": "b" * 64,
        "artifact_verification_mode": "synthetic_fixture"}


def synthetic_pair(root, config, plans, *, chunk_size):
    return _collect_fold_pair(root, config, plans, fixture_references(), chunk_size=chunk_size,
        medians={name: 1.0 for name in config["feature_allowlist"]},
        artifact_identity=fixture_identity(plans[FOLD_IDS[1]], config), synthetic_fixture=True)


class Phase6ProductionAdapterSyntheticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = load_config(ROOT / "configs/data/protocol_a_binary.json")
        cls.plans = load_plans()

    def test_one_pass_pair_has_overlapping_independent_fold_populations(self):
        with tempfile.TemporaryDirectory() as temp:
            root = build_fixture(Path(temp) / "dataset", self.config)
            reports, traversed = synthetic_pair(root, self.config, self.plans, chunk_size=2)
            self.assertEqual(traversed, 63)
            self.assertEqual(reports[FOLD_IDS[0]]["all_rows"], 63)
            self.assertEqual(reports[FOLD_IDS[1]]["all_rows"], 63)
            self.assertEqual(reports[FOLD_IDS[0]]["source_traversal"]["unique_source_records_traversed_once"], 63)
            self.assertTrue(reports[FOLD_IDS[0]]["source_traversal"]["fold_populations_are_overlapping"])
            self.assertEqual(reports[FOLD_IDS[0]]["fit_rows"], 14)
            self.assertEqual(reports[FOLD_IDS[1]]["fit_rows"], 42)
            self.assertEqual(reports[FOLD_IDS[0]]["support_reference_check"]["matched"], True)
            self.assertEqual(reports[FOLD_IDS[1]]["support_reference_check"]["matched"], True)

    def test_frozen_independent_supports_include_assigned_eligible_excluded_class_and_raw_counts(self):
        refs = _load_references(ROOT)
        plans = _load_plans(ROOT)
        self.assertEqual(set(refs), set(plans))
        self.assertEqual(refs[FOLD_IDS[0]]["partitions"]["inner_fit"]["eligible_rows"], 5_144)
        self.assertEqual(refs[FOLD_IDS[0]]["partitions"]["inner_fit"]["eligible_binary_class_rows"],
                         {"ATTACK": 1_298, "BENIGN": 3_846})
        self.assertEqual(refs[FOLD_IDS[1]]["partitions"]["inner_fit"]["eligible_rows"], 6_473_810)
        self.assertEqual(refs[FOLD_IDS[1]]["partitions"]["inner_fit"]["eligible_binary_class_rows"],
                         {"ATTACK": 6_461_763, "BENIGN": 12_047})
        self.assertEqual(sum(refs[FOLD_IDS[1]]["partitions"]["inner_fit"]["excluded_binary_class_rows"].values()), 25)
        self.assertTrue(refs[FOLD_IDS[1]]["source_report_sha256"])

    def test_multi_fold_statistics_match_independent_single_fold_passes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = build_fixture(Path(temp) / "dataset", self.config)
            pair, _ = synthetic_pair(root, self.config, self.plans, chunk_size=4)
            independent = {}
            for fold_id in FOLD_IDS:
                plan = self.plans[fold_id]
                collector = Phase6AuditCollector(plan=plan, feature_order=self.config["feature_allowlist"], config=self.config)
                for row in iter_prepared_rows(root, self.config, plan, chunk_size=3, feature_partitions={"inner_fit"}):
                    collector.observe(replace(row, metadata={**row.metadata, "synthetic_fixture": True}))
                independent[fold_id] = collector.finalize(
                    medians={name: 1.0 for name in self.config["feature_allowlist"]} if fold_id == FOLD_IDS[1] else None,
                    preprocessing_artifact_identity=fixture_identity(plan, self.config) if fold_id == FOLD_IDS[1] else None,
                    support_reference=fixture_references()[fold_id])
            for fold_id in FOLD_IDS:
                self.assertEqual(pair[fold_id]["partition_counts"], independent[fold_id]["partition_counts"])
                self.assertEqual(pair[fold_id]["class_support"], independent[fold_id]["class_support"])
                self.assertEqual(pair[fold_id]["raw_label_support"], independent[fold_id]["raw_label_support"])
                self.assertEqual(pair[fold_id]["feature_quality_exact"], independent[fold_id]["feature_quality_exact"])
                self.assertEqual(pair[fold_id]["feature_distribution_sampled"], independent[fold_id]["feature_distribution_sampled"])
                self.assertEqual(pair[fold_id]["mi"], independent[fold_id]["mi"])

    def test_validation_feature_mutation_does_not_change_that_folds_statistics(self):
        with tempfile.TemporaryDirectory() as temp:
            root_a = build_fixture(Path(temp) / "a", self.config)
            root_b = build_fixture(Path(temp) / "b", self.config, mutate_fold1_validation=True)
            reports_a, _ = synthetic_pair(root_a, self.config, self.plans, chunk_size=5)
            reports_b, _ = synthetic_pair(root_b, self.config, self.plans, chunk_size=5)
            self.assertEqual(reports_a[FOLD_IDS[0]]["feature_quality_exact"], reports_b[FOLD_IDS[0]]["feature_quality_exact"])
            self.assertNotEqual(reports_a[FOLD_IDS[1]]["feature_quality_exact"], reports_b[FOLD_IDS[1]]["feature_quality_exact"])

    def test_chunk_size_independence_ordinals_and_cleaning_counters(self):
        with tempfile.TemporaryDirectory() as temp:
            root = build_fixture(Path(temp) / "dataset", self.config)
            one, _ = synthetic_pair(root, self.config, self.plans, chunk_size=1)
            whole, _ = synthetic_pair(root, self.config, self.plans, chunk_size=100)
            for fold_id in FOLD_IDS:
                self.assertEqual(one[fold_id]["partition_counts"], whole[fold_id]["partition_counts"])
                self.assertEqual(one[fold_id]["feature_quality_exact"], whole[fold_id]["feature_quality_exact"])
                self.assertEqual(one[fold_id]["sample_manifest"], whole[fold_id]["sample_manifest"])
            seen_ordinals = []
            for mapping in iter_prepared_rows_multi_fold(root, self.config,
                    [self.plans[FOLD_IDS[0]], self.plans[FOLD_IDS[1]]], chunk_size=1):
                seen_ordinals.append(mapping[FOLD_IDS[0]].metadata["source_row_number"])
            self.assertEqual(seen_ordinals[:9], list(range(2, 11)))
            flow_bytes = next(row for row in one[FOLD_IDS[1]]["feature_quality_exact"] if row["feature"] == "Flow Bytes/s")
            packet_mean = next(row for row in one[FOLD_IDS[1]]["feature_quality_exact"] if row["feature"] == "Packet Length Mean")
            self.assertGreater(flow_bytes["positive_infinity_n"], 0)
            self.assertGreater(packet_mean["missing_token_n"], 0)
            duration = next(row for row in one[FOLD_IDS[1]]["feature_quality_exact"] if row["feature"] == "Flow Duration")
            self.assertGreater(duration["zero_n"], 0)
            rate_zero = next(row for row in one[FOLD_IDS[1]]["rate_duration_audit"]
                if row["raw_label"] == "BENIGN" and row["feature"] == "Flow Bytes/s")
            self.assertGreater(rate_zero["zero_duration_rows"], 0)

    def test_cleaning_is_shared_only_when_any_fold_needs_fit_features(self):
        with tempfile.TemporaryDirectory() as temp:
            root = build_fixture(Path(temp) / "dataset", self.config)
            with patch("ddos_detection_v2.data.pipeline._clean_source_features",
                       wraps=__import__("ddos_detection_v2.data.pipeline", fromlist=["_clean_source_features"])._clean_source_features) as cleaner:
                rows = list(iter_prepared_rows_multi_fold(root, self.config,
                    [self.plans[FOLD_IDS[0]], self.plans[FOLD_IDS[1]]], chunk_size=11))
            self.assertEqual(len(rows), 63)
            self.assertEqual(cleaner.call_count, 42)  # six fit-eligible rows per file, once each.
            for mapping in rows:
                if mapping[FOLD_IDS[0]].partition == "inner_validation":
                    self.assertEqual(mapping[FOLD_IDS[0]].values, {})

    def test_synthetic_report_is_aggregate_only_and_immutable(self):
        with tempfile.TemporaryDirectory() as temp:
            root = build_fixture(Path(temp) / "dataset", self.config)
            reports, _ = synthetic_pair(root, self.config, self.plans, chunk_size=20)
            output_dir = Path(temp) / "phase6_synthetic_fold1_001"
            report_path = write_aggregate_reports(reports[FOLD_IDS[0]], output_dir)
            first_bytes = {path.name: path.read_bytes() for path in output_dir.iterdir() if path.is_file()}
            joined = b"\n".join(first_bytes.values())
            for private_value in (b"fixture-0-0", b"192.0.2.1", b"192.0.2.2"):
                self.assertNotIn(private_value, joined)
            self.assertTrue(report_path.exists())
            with self.assertRaises(FileExistsError):
                write_aggregate_reports(reports[FOLD_IDS[0]], output_dir)
            self.assertEqual(first_bytes, {path.name: path.read_bytes() for path in output_dir.iterdir() if path.is_file()})

    def test_cli_requires_release_authorization_before_path_access(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import run_phase6_real_audit
        absent = Path(tempfile.gettempdir()) / "phase6-must-not-open-this-dataset"
        with patch.object(sys, "argv", ["run_phase6_real_audit.py", "--real-data", "--dataset-root", str(absent),
                "--fold2-artifact", str(absent / "artifact.json"), "--output-dir", str(absent / "reports")]), redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit) as error:
                run_phase6_real_audit.main()
            self.assertEqual(error.exception.code, 2)
        self.assertFalse(absent.exists())

    def test_december_candidate_is_rejected_without_opening_it(self):
        with tempfile.TemporaryDirectory() as temp:
            root = build_fixture(Path(temp) / "dataset", self.config)
            december = Path(temp) / "CSV-01-12" / "01-12" / "DrDoS_DNS.csv"
            december.parent.mkdir(parents=True)
            december.write_text("must not be read\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "outside the approved Protocol A source glob"):
                list(iter_prepared_rows(root, self.config, self.plans[FOLD_IDS[0]],
                    only_paths=[december], chunk_size=1))

    def test_unknown_raw_label_fails_closed_during_adapter_routing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = build_fixture(Path(temp) / "dataset", self.config)
            csv_path = root / "CSV-03-11" / "03-11" / "LDAP.csv"
            with csv_path.open("r", encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream))
                fieldnames = list(rows[0])
            rows[0]["Label"] = "Unknown Synthetic Label"
            with csv_path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(Phase6SourceAdapterError, "unknown labels fail closed"):
                synthetic_pair(root, self.config, self.plans, chunk_size=2)

    def test_support_mismatch_and_fold3_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = build_fixture(Path(temp) / "dataset", self.config)
            bad_refs = fixture_references()
            bad_refs[FOLD_IDS[0]]["partitions"]["inner_fit"]["eligible_rows"] += 1
            with self.assertRaisesRegex(ValueError, "support reference mismatch"):
                _collect_fold_pair(root, self.config, self.plans, bad_refs, chunk_size=10,
                    medians={name: 1.0 for name in self.config["feature_allowlist"]},
                    artifact_identity=fixture_identity(self.plans[FOLD_IDS[1]], self.config), synthetic_fixture=True)
            fold3 = PartitionPlan.from_dict(json.loads((ROOT / "configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_3_v1_20261204.approved_frozen.json").read_text()))
            with self.assertRaisesRegex(Phase6SourceAdapterError, "exactly frozen Fold 1 and Fold 2"):
                _collect_fold_pair(root, self.config, {**self.plans, fold3.fold_id: fold3}, fixture_references(), chunk_size=10)

    def test_extra_source_file_and_stale_snapshot_fail_before_acceptance(self):
        with tempfile.TemporaryDirectory() as temp:
            root = build_fixture(Path(temp) / "dataset", self.config)
            extra = root / "CSV-03-11" / "03-11" / "WebDDoS.csv"
            extra.write_text("not opened\n", encoding="utf-8")
            with self.assertRaisesRegex(Phase6SourceAdapterError, "source inventory differs"):
                synthetic_pair(root, self.config, self.plans, chunk_size=20)

    def test_stale_source_snapshot_fails_before_row_iteration(self):
        with tempfile.TemporaryDirectory() as temp:
            root = build_fixture(Path(temp) / "dataset", self.config)
            paths = sorted((root / "CSV-03-11" / "03-11").glob("*.csv"))
            snapshot = _snapshot(paths, root.resolve())
            first = next(iter(snapshot))
            snapshot[first]["mtime_ns"] += 1
            with self.assertRaisesRegex(Phase6SourceAdapterError, "changed before row traversal"):
                _collect_fold_pair(root, self.config, self.plans, fixture_references(), chunk_size=1,
                    initial_snapshot=snapshot, synthetic_fixture=True)

    def test_wrong_fold_artifact_fails_before_source_header_open(self):
        with tempfile.TemporaryDirectory() as temp:
            temp_root = Path(temp)
            dataset = build_fixture(temp_root / "dataset", self.config)
            fold1_path = ROOT / "configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_1_v1_20261204.approved_frozen.json"
            split_doc = json.loads(fold1_path.read_text(encoding="utf-8"))
            plan = self.plans[FOLD_IDS[0]]
            features = self.config["feature_allowlist"]
            state = FittedState(protocol_id="protocol_a_binary", config_version=self.config["config_version"],
                split_manifest_id=plan.manifest_id, feature_order=features,
                imputation_values={name: 1.0 for name in features},
                imputation_methods={name: {"method": "synthetic_fixture"} for name in features},
                scaler_kind="standard", scaler_center={name: 0.0 for name in features},
                scaler_scale={name: 1.0 for name in features}, scaler_statistics={name: {} for name in features},
                fit_row_count=1, fit_target_counts={"BENIGN": 1}, fit_raw_label_counts={"BENIGN": 1},
                cleaning_counts={}, random_seed=1,
                containment_policy_version="protocol-a-completed-flow-v1",
                containment_policy_sha256=CONTAINMENT_POLICY_SHA256,
                split_intervals_sha256=fingerprint_intervals(plan),
                eligibility_report={"aggregate_rows": [{}], "aggregate_sha256": "c" * 64})
            artifact = save_new_artifact(temp_root / "fold1_artifact", state, config=self.config,
                split_manifest=split_doc, schema_fingerprint="b" * 64)
            with patch("ddos_detection_v2.data.phase6_source_adapter.schema_fingerprint",
                       side_effect=AssertionError("CSV header must not be opened before artifact fold validation")):
                with self.assertRaisesRegex(Phase6AuditError, "fold/config/feature/interval/containment identity"):
                    run_protocol_a_fold12_source_audit(dataset_root=dataset,
                        output_dir=temp_root / "phase6_audit_fold12_test_001",
                        fold2_artifact_path=artifact, project_root=ROOT)
            self.assertFalse((temp_root / "phase6_audit_fold12_test_001").exists())


if __name__ == "__main__":
    unittest.main()
