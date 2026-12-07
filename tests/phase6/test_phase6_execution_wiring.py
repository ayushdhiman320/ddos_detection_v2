from __future__ import annotations

import json
import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from run_phase6_real_audit import validate_owner_authorization


class Phase6ExecutionWiringTests(unittest.TestCase):
    def test_disabled_cli_rejects_before_touching_any_supplied_path(self):
        result = subprocess.run([sys.executable, str(ROOT / "scripts/run_phase6_real_audit.py"),
            "--real-data", "--dataset-root", str(ROOT / "definitely_missing_dataset"),
            "--fold2-artifact", str(ROOT / "definitely_missing_artifact"),
            "--output-dir", str(ROOT / "missing_output"), "--authorization-file", str(ROOT / "missing_approval")],
            cwd=ROOT, capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 3)
        self.assertIn("disabled", result.stderr)

    def test_owner_record_rejects_nonapproval_and_wrong_protocol_before_file_access(self):
        base = {"authorization_id": "future-owner-record", "decision_reference": "future-review",
            "reviewed_by": "owner", "reviewed_at_utc": "2026-12-07T00:00:00Z",
            "expires_at_utc": "2027-12-07T00:00:00Z", "owner_approved": False,
            "protocol_id": "protocol_a_binary", "fold_ids": ["coverage_priority_3fold-fold-1", "coverage_priority_3fold-fold-2"],
            "source_files": ["LDAP.csv", "MSSQL.csv", "NetBIOS.csv", "Portmap.csv", "Syn.csv", "UDP.csv", "UDPLag.csv"]}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            dataset, artifact, output = root / "no_dataset", root / "no_artifact", root / "no_output"
            with self.assertRaisesRegex(ValueError, "does not explicitly approve"):
                validate_owner_authorization(base, dataset_root=dataset, artifact_path=artifact, output_dir=output,
                    release_archive_path=root / "no_archive")
            base["owner_approved"] = True
            base["protocol_id"] = "protocol_b"
            with self.assertRaisesRegex(ValueError, "Protocol A binary"):
                validate_owner_authorization(base, dataset_root=dataset, artifact_path=artifact, output_dir=output,
                    release_archive_path=root / "no_archive")

    def test_owner_record_binds_archive_and_artifact_checksums(self):
        from run_phase6_real_audit import EXPECTED_FOLD_IDS, EXPECTED_SOURCE_FILES
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            dataset, artifact, archive, output = (root / "dataset", root / "artifact.zip", root / "release.zip", root / "output")
            artifact.write_bytes(b"synthetic artifact fixture")
            archive.write_bytes(b"synthetic release fixture")
            record = {"authorization_id": "fixture-only", "decision_reference": "fixture-review",
                "reviewed_by": "synthetic-test", "reviewed_at_utc": "2026-12-07T00:00:00Z",
                "expires_at_utc": "2027-12-07T00:00:00Z", "owner_approved": True,
                "reviewed_commit_sha": "a" * 40, "release_archive_sha256": "0" * 64,
                "fold2_artifact_sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
                "protocol_id": "protocol_a_binary", "fold_ids": EXPECTED_FOLD_IDS,
                "source_files": EXPECTED_SOURCE_FILES, "dataset_root": str(dataset.resolve()),
                "fold2_artifact_path": str(artifact.resolve()), "output_dir": str(output.resolve())}
            with self.assertRaisesRegex(ValueError, "release archive checksum"):
                validate_owner_authorization(record, dataset_root=dataset, artifact_path=artifact,
                    output_dir=output, release_archive_path=archive)
            record["release_archive_sha256"] = hashlib.sha256(archive.read_bytes()).hexdigest()
            record["fold2_artifact_sha256"] = "f" * 64
            with self.assertRaisesRegex(ValueError, "artifact checksum"):
                validate_owner_authorization(record, dataset_root=dataset, artifact_path=artifact,
                    output_dir=output, release_archive_path=archive)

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
        self.assertNotIn("#PBS -d", benchmark + real)
        self.assertIn("--authorization-file", real)
        self.assertIn("--release-archive", real)


if __name__ == "__main__":
    unittest.main()
