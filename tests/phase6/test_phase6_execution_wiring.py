from __future__ import annotations

import json
import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import run_phase6_real_audit
from run_phase6_real_audit import validate_owner_authorization


class Phase6ExecutionWiringTests(unittest.TestCase):
    def test_gate_assertions_check_both_states_without_path_access(self):
        cases = ((False, "--assert-disabled", 0, "CLOSED"),
                 (True, "--assert-disabled", 1, "OPEN"),
                 (True, "--assert-enabled", 0, "OPEN"),
                 (False, "--assert-enabled", 1, "CLOSED"),
                 (True, "--gate-status", 0, "authorization still required"))
        for enabled, option, expected_status, expected_text in cases:
            with self.subTest(enabled=enabled, option=option):
                stdout, stderr = StringIO(), StringIO()
                with patch.object(run_phase6_real_audit, "REAL_DATA_EXECUTION_ENABLED", enabled), \
                     patch.object(sys, "argv", ["run_phase6_real_audit.py", option]), \
                     redirect_stdout(stdout), redirect_stderr(stderr):
                    status = run_phase6_real_audit.main()
                self.assertEqual(status, expected_status)
                self.assertIn(expected_text, stdout.getvalue() + stderr.getvalue())
                self.assertIn("no paths inspected", stdout.getvalue() + stderr.getvalue())

    def test_enabled_real_data_cli_rejects_unapproved_record_before_source_access(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            auth_path = root / "unapproved.json"
            auth_path.write_text(json.dumps({"owner_approved": False}), encoding="utf-8")
            missing_dataset, missing_artifact, output = root / "missing_dataset", root / "missing_artifact", root / "new_output"
            result = subprocess.run([sys.executable, str(ROOT / "scripts/run_phase6_real_audit.py"),
                "--real-data", "--dataset-root", str(missing_dataset),
                "--fold2-artifact", str(missing_artifact), "--output-dir", str(output),
                "--authorization-file", str(auth_path), "--release-archive", str(root / "missing_release.zip"),
                "--release-id", "phase6_3_real_audit_activation_v7_20261217",
                "--reviewed-commit-sha", "a" * 40], cwd=ROOT, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 1)
            self.assertIn("does not explicitly approve", result.stderr)
            self.assertFalse(missing_dataset.exists())
            self.assertFalse(missing_artifact.exists())
            self.assertFalse(output.exists())

    def test_owner_record_rejects_nonapproval_and_wrong_protocol_before_file_access(self):
        base = {"authorization_id": "future-owner-record", "decision_reference": "future-review",
            "reviewed_by": "owner", "reviewed_at_utc": "2026-12-07T00:00:00Z",
            "expires_at_utc": "2027-12-07T00:00:00Z", "owner_approved": False,
            "release_id": "future-release", "reviewed_commit_sha": "a"*40,
            "release_archive_sha256": "b"*64, "fold2_artifact_sha256": "c"*64,
            "release_manifest_sha256": "4"*64,
            "release_file_index_sha256": "5"*64,
            "release_archive_path": "future.zip",
            "feature_config_sha256": "d"*64, "fold1_manifest_sha256": "e"*64,
            "fold2_manifest_sha256": "f"*64, "fold1_support_reference_sha256": "1"*64,
            "fold2_support_reference_sha256": "2"*64, "support_report_sha256": "3"*64,
            "protocol_id": "protocol_a_binary", "fold_ids": ["coverage_priority_3fold-fold-1", "coverage_priority_3fold-fold-2"],
            "source_files": ["LDAP.csv", "MSSQL.csv", "NetBIOS.csv", "Portmap.csv", "Syn.csv", "UDP.csv", "UDPLag.csv"]}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            dataset, artifact, output = root / "no_dataset", root / "no_artifact", root / "no_output"
            with self.assertRaisesRegex(ValueError, "does not explicitly approve"):
                validate_owner_authorization(base, dataset_root=dataset, artifact_path=artifact, output_dir=output,
                    release_archive_path=root / "no_archive", code_root=ROOT,
                    expected_release_id="phase6_3_real_audit_activation_v7_20261217", expected_commit_sha="a"*40)
            base["owner_approved"] = True
            base["release_id"] = "phase6_3_real_audit_activation_v7_20261217"
            base["protocol_id"] = "protocol_b"
            with self.assertRaisesRegex(ValueError, "Protocol A binary"):
                validate_owner_authorization(base, dataset_root=dataset, artifact_path=artifact, output_dir=output,
                    release_archive_path=root / "no_archive", code_root=ROOT,
                    expected_release_id="phase6_3_real_audit_activation_v7_20261217", expected_commit_sha="a"*40)

    def test_expired_authorization_fails_before_archive_or_source_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            record = {"owner_approved": True, "authorization_id": "expired", "decision_reference": "review",
                "reviewed_by": "owner", "reviewed_at_utc": "2026-01-01T00:00:00Z",
                "expires_at_utc": "2026-01-02T00:00:00Z",
                "release_id": "phase6_3_real_audit_activation_v7_20261217", "reviewed_commit_sha": "a"*40,
                "release_archive_sha256": "b"*64, "fold2_artifact_sha256": "ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1",
                "release_manifest_sha256": "4"*64,
                "release_file_index_sha256": "5"*64,
                "release_archive_path": str(root / "not-read.zip"),
                "feature_config_sha256": "c"*64, "fold1_manifest_sha256": "d"*64,
                "fold2_manifest_sha256": "e"*64, "fold1_support_reference_sha256": "f"*64,
                "fold2_support_reference_sha256": "1"*64, "support_report_sha256": "2"*64,
                "protocol_id": "protocol_a_binary", "fold_ids": ["coverage_priority_3fold-fold-1", "coverage_priority_3fold-fold-2"],
                "source_files": ["LDAP.csv", "MSSQL.csv", "NetBIOS.csv", "Portmap.csv", "Syn.csv", "UDP.csv", "UDPLag.csv"]}
            with self.assertRaisesRegex(ValueError, "expired"):
                validate_owner_authorization(record, dataset_root=root / "no_dataset", artifact_path=root / "no_artifact",
                    output_dir=root / "no_output", release_archive_path=root / "not-read.zip", code_root=ROOT,
                    expected_release_id="phase6_3_real_audit_activation_v7_20261217", expected_commit_sha="a"*40)

    def test_authorization_release_mismatch_fails_before_archive_path_access(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            record = {"owner_approved": True, "authorization_id": "mismatch", "decision_reference": "review",
                "reviewed_by": "owner", "reviewed_at_utc": "2026-12-01T00:00:00Z",
                "expires_at_utc": "2027-01-01T00:00:00Z",
                "release_id": "phase6_3_real_audit_prepared_v6_20261209", "reviewed_commit_sha": "a"*40,
                "release_archive_sha256": "b"*64, "fold2_artifact_sha256": "ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1",
                "release_manifest_sha256": "4"*64,
                "release_file_index_sha256": "5"*64,
                "release_archive_path": str(root / "not-read.zip"),
                "feature_config_sha256": "c"*64, "fold1_manifest_sha256": "d"*64,
                "fold2_manifest_sha256": "e"*64, "fold1_support_reference_sha256": "f"*64,
                "fold2_support_reference_sha256": "1"*64, "support_report_sha256": "2"*64,
                "protocol_id": "protocol_a_binary", "fold_ids": ["coverage_priority_3fold-fold-1", "coverage_priority_3fold-fold-2"],
                "source_files": ["LDAP.csv", "MSSQL.csv", "NetBIOS.csv", "Portmap.csv", "Syn.csv", "UDP.csv", "UDPLag.csv"]}
            with self.assertRaisesRegex(ValueError, "release ID"):
                validate_owner_authorization(record, dataset_root=root / "no_dataset", artifact_path=root / "no_artifact",
                    output_dir=root / "no_output", release_archive_path=root / "not-read.zip", code_root=ROOT,
                    expected_release_id="phase6_3_real_audit_activation_v7_20261217", expected_commit_sha="a"*40)
    def test_synthetic_benchmark_smoke_creates_aggregate_only_measurement_products(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "smoke"
            result = subprocess.run([sys.executable, str(ROOT / "scripts/benchmark_phase6_3_synthetic.py"),
                "--smoke", "--output-dir", str(output)], cwd=ROOT, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("SYNTHETIC ONLY", result.stdout)
            summary = json.loads((output / "benchmark_summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["provenance"], "synthetic_fixture_only")
            self.assertEqual({item["workload"]["mode"] for item in summary["workloads"]}, {"collector", "adapter"})
            self.assertTrue((output / "benchmark_summary.csv").is_file())
            self.assertTrue(all(item["exit_status"] == 0 for item in summary["workloads"]))
            serialized = (output / "benchmark_summary.json").read_text(encoding="utf-8")
            self.assertNotIn("192.0.2.1", serialized)
            self.assertNotIn("synthetic-0", serialized)

    def test_benchmark_and_real_pbs_resources_and_safety_guards(self):
        benchmark = (ROOT / "hpc/jobs/phase6_3_synthetic_benchmark.pbs").read_text(encoding="utf-8")
        real = (ROOT / "hpc/jobs/phase6_3_fold12_real_audit.pbs").read_text(encoding="utf-8")
        self.assertIn("#PBS -q workq", benchmark)
        self.assertIn("#PBS -l select=1:ncpus=1:mem=8gb", benchmark)
        self.assertIn("#PBS -l walltime=00:30:00", benchmark)
        self.assertIn("--chunksize 20000", benchmark)
        self.assertIn("#PBS -l walltime=08:00:00", real)
        self.assertIn("AUTHORIZATION_FILE", real)
        self.assertIn("RELEASE_ID", real)
        self.assertIn("REVIEWED_COMMIT_SHA", real)
        self.assertIn("RELEASE_ARCHIVE_SHA256", real)
        self.assertIn("RELEASE_MANIFEST_SHA256", real)
        self.assertIn("RELEASE_FILE_INDEX_SHA256", real)
        self.assertNotIn("#PBS -d", benchmark + real)
        self.assertIn("--authorization-file", real)
        self.assertIn("--release-archive", real)
        self.assertIn('--release-id "$RELEASE_ID"', real)
        self.assertIn('--reviewed-commit-sha "$REVIEWED_COMMIT_SHA"', real)
        runbook = (ROOT / "runbooks/phase6_3_activation_v7_runbook_20261217.md").read_text(encoding="utf-8")
        self.assertIn('qsub -v "DATASET_ROOT=', runbook)
        self.assertIn("RELEASE_ID=phase6_3_real_audit_activation_v7_20261217", runbook)
        self.assertIn("RELEASE_FILE_INDEX_SHA256=$RELEASE_FILE_INDEX_SHA256", runbook)


if __name__ == "__main__":
    unittest.main()
