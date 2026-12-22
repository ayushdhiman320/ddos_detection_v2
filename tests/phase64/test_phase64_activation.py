"""Activation guard regressions using isolated temporary roots and in-memory records."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import tempfile
from threading import Barrier
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from ddos_detection_v2.data.containment import CONTAINMENT_POLICY_SHA256, fingerprint_intervals
from ddos_detection_v2.data.phase64_assessment import collect_source, load_contract
from ddos_detection_v2.data.phase64_release import (
    AUTHORIZATION_SCHEMA, CRITICAL_PATHS, EXPECTED_SUPPORT, FOLD_ID, NOVEMBER_RELATIVE,
    RELEASE_ID, RESOURCES, SOURCE_FILES, authorize, confirm_authorization,
)
from run_phase64_assessment import main


class ActivationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.dataset = self.root / "fixture-dataset"
        self.dataset.mkdir()
        self.out = self.root / "output"
        self.code = self.root / RELEASE_ID
        self.archive = self.root / "fixture.zip"
        _, plan, _, _, _ = load_contract()
        self.interval = fingerprint_intervals(plan)
        self.sha = "a" * 40
        self.options = {
            "authorization_file": self.root / "mock-record-never-written.json",
            "code_root": self.code, "archive_path": self.archive, "commit": self.sha,
            "dataset_root": self.dataset, "output_dir": self.out, "chunk_size": 20000,
            "interval_sha": self.interval, "containment_sha": CONTAINMENT_POLICY_SHA256,
        }
        self.record = {
            "schema": AUTHORIZATION_SCHEMA, "protocol_id": "protocol_a_binary",
            "owner_approved": True, "authorization_id": "fixture", "reviewed_by": "fixture",
            "decision_reference": "fixture", "reviewed_at_utc": "2026-12-22T05:00:00Z",
            "fold_id": FOLD_ID, "release_id": RELEASE_ID, "reviewed_commit_sha": self.sha,
            "dataset_root": str(self.dataset), "output_dir": str(self.out), "code_root": str(self.code),
            "release_archive_path": str(self.archive),
            "authorization_path": str(self.options["authorization_file"]),
            "source_files": [f"{NOVEMBER_RELATIVE}/{name}" for name in SOURCE_FILES],
            "resources": RESOURCES, "chunk_size": 20000, "expected_support": EXPECTED_SUPPORT,
            "split_intervals_sha256": self.interval, "containment_policy_sha256": CONTAINMENT_POLICY_SHA256,
            **dict.fromkeys(CRITICAL_PATHS, "b"*64),
            **dict.fromkeys(("release_archive_sha256", "release_manifest_sha256", "release_file_index_sha256"), "c"*64),
        }

    def checked_record(self, changes=None, *, archive_error=None):
        # Records only exist as values in the test process. No file is written.
        record = self.record | (changes or {})
        with (patch("ddos_detection_v2.data.phase64_release.REAL_DATA_EXECUTION_ENABLED", True),
              patch("ddos_detection_v2.data.phase64_release.Path.read_bytes",
                    return_value=json.dumps(record).encode()),
              patch("ddos_detection_v2.data.phase64_release.verify_project_import_origins"),
              patch("ddos_detection_v2.data.phase64_release.check_release",
                    return_value=dict.fromkeys(CRITICAL_PATHS, "b"*64), side_effect=archive_error)):
            return authorize(**self.options)

    def test_record_scope_and_exact_input_binding(self):
        identity, approval = self.checked_record()
        self.assertEqual(identity["fold2_manifest_sha256"], "b"*64)
        self.assertEqual(approval["schema"], AUTHORIZATION_SCHEMA)
        self.assertEqual(approval["reviewed_at_utc"], self.record["reviewed_at_utc"])
        self.assertEqual(len(approval["record_sha256"]), 64)
        for changes in (
            {"owner_approved": "true"}, {"owner_approved": False}, {"release_id": "older-release"},
            {"reviewed_commit_sha": "f"*40}, {"protocol_id": "protocol_b"},
            {"fold_id": "coverage_priority_3fold-fold-3"}, {"source_files": ["CSV-01-12/LDAP.csv"]},
            {"source_files": [*self.record["source_files"], "unknown.csv"]},
            {"split_intervals_sha256": "wrong"}, {"containment_policy_sha256": "wrong"},
            {"resources": RESOURCES | {"cpus": 2}}, {"resources": RESOURCES | {"cpus": True}},
            {"fold2_manifest_sha256": "wrong"}, {"fold2_support_reference_sha256": "wrong"},
            {"output_dir": str(self.root / "another-run")}, {"chunk_size": 10000},
            {"dataset_root": str(self.root / "different-root")}, {"authorization_id": "../invalid"},
            {"expected_support": EXPECTED_SUPPORT | {"fit_eligible": 2}}, {"authorization_path": "different"},
            {"schema": "phase64-owner-authorization-v1"}, {"expires_at_utc": "2026-12-23T00:00:00Z"},
        ):
            with self.subTest(changes=changes), self.assertRaises(PermissionError):
                self.checked_record(changes)

    def test_archive_failure_and_existing_output(self):
        with self.assertRaisesRegex(ValueError, "changed archive"):
            self.checked_record(archive_error=ValueError("changed archive"))
        self.out.mkdir()
        with self.assertRaisesRegex(PermissionError, "new directory"):
            self.checked_record()

    def test_informational_approval_time_and_simulated_clock_skew(self):
        review = {"reviewed_at_utc": "2026-12-22T05:00:00Z"}
        for clock in (1797915600, 1797915600 - 691, 1797915600 + 86400 * 3):
            with patch("time.time", return_value=clock):
                _, evidence = self.checked_record(review)
                self.assertEqual(evidence["reviewed_at_utc"], review["reviewed_at_utc"])
        for review_time in ("1900-01-01T00:00:00Z", "2099-12-22T00:00:00Z"):
            self.assertEqual(self.checked_record({"reviewed_at_utc": review_time})[1]["reviewed_at_utc"], review_time)

    def test_withdrawal_and_changed_bytes(self):
        _, approval = self.checked_record()
        with patch("ddos_detection_v2.data.phase64_release.REAL_DATA_EXECUTION_ENABLED", True):
            with self.assertRaisesRegex(PermissionError, "missing or malformed"):
                authorize(**self.options)
        with self.assertRaisesRegex(PermissionError, "withdrawn"):
            confirm_authorization(self.options["authorization_file"], approval["record_sha256"])
        with patch("ddos_detection_v2.data.phase64_release.Path.read_bytes", return_value=b"{}"):
            with self.assertRaisesRegex(PermissionError, "changed"):
                confirm_authorization(self.options["authorization_file"], approval["record_sha256"])
        for malformed in (b"{", b'{"owner_approved":false,"owner_approved":true}'):
            with (patch("ddos_detection_v2.data.phase64_release.REAL_DATA_EXECUTION_ENABLED", True),
                  patch("ddos_detection_v2.data.phase64_release.Path.read_bytes", return_value=malformed)):
                with self.assertRaisesRegex(PermissionError, "malformed"):
                    authorize(**self.options)
        with (patch("ddos_detection_v2.data.phase64_release.REAL_DATA_EXECUTION_ENABLED", True),
              patch("ddos_detection_v2.data.phase64_assessment.authorize", return_value=({}, approval)),
              patch("ddos_detection_v2.data.phase64_assessment.source_files",
                    side_effect=AssertionError("source accessed after withdrawal"))):
            with self.assertRaisesRegex(PermissionError, "withdrawn"):
                collect_source(self.dataset, self.out, authorization_file=self.options["authorization_file"])
        status = json.loads((self.out / "assessment_provenance.json").read_bytes())
        self.assertEqual((status["status"], status["stage"]), ("failed", "run_claim"))

    def test_december_root_is_rejected_even_with_matching_record(self):
        self.options["dataset_root"] = self.root / "CSV-01-12"
        with self.assertRaisesRegex(PermissionError, "capture group"):
            self.checked_record({"dataset_root": str(self.options["dataset_root"])})

    def test_cli_and_direct_adapter_require_approval_before_source_access(self):
        with (patch("ddos_detection_v2.data.phase64_release.REAL_DATA_EXECUTION_ENABLED", True),
              patch("ddos_detection_v2.data.phase64_assessment.source_files", side_effect=AssertionError("source accessed"))):
            with self.assertRaisesRegex(PermissionError, "incomplete"):
                main(["--real-data"])
            with self.assertRaisesRegex(PermissionError, "incomplete"):
                collect_source(self.dataset, self.out)
            with self.assertRaisesRegex(PermissionError, "synthetic support"):
                collect_source(self.dataset, self.out, synthetic_reference={})

    def test_authorized_flow_still_rejects_fixture_roots_and_unknown_sources_before_open(self):
        marker = self.dataset / ".phase64_synthetic_fixture.json"
        marker.touch()
        with (patch("ddos_detection_v2.data.phase64_release.REAL_DATA_EXECUTION_ENABLED", True),
              patch("ddos_detection_v2.data.phase64_assessment.authorize",
                    return_value=({}, {"record_sha256": "fixture"})),
              patch("ddos_detection_v2.data.phase64_assessment.confirm_authorization"),
              patch("ddos_detection_v2.data.phase64_assessment.schema_fingerprint",
                    side_effect=AssertionError("source header opened"))):
            with self.assertRaisesRegex(PermissionError, "synthetic fixture roots"):
                collect_source(self.dataset, self.out)
            marker.unlink()
            # Return a fabricated inventory without creating or accessing CSVs.
            with patch("ddos_detection_v2.data.phase64_assessment.source_files",
                       return_value=[self.dataset / NOVEMBER_RELATIVE / "unknown.csv"]):
                with self.assertRaisesRegex(ValueError, "allowlist"):
                    collect_source(self.dataset, self.out.with_name("unknown"))
        self.assertTrue((self.out / "assessment_provenance.json").is_file())

    def test_concurrent_calls_claim_once_before_source_inventory(self):
        barrier = Barrier(2)

        def same_valid_record(**kwargs):
            barrier.wait(timeout=10)
            return {}, {"record_sha256": "fixture"}

        def attempt():
            try:
                collect_source(self.dataset, self.out)
            except (FileExistsError, ValueError) as exc:
                return type(exc)

        with (patch("ddos_detection_v2.data.phase64_release.REAL_DATA_EXECUTION_ENABLED", True),
              patch("ddos_detection_v2.data.phase64_assessment.authorize", side_effect=same_valid_record),
              patch("ddos_detection_v2.data.phase64_assessment.confirm_authorization"),
              patch("ddos_detection_v2.data.phase64_assessment.source_files",
                    side_effect=ValueError("stop before opening data")) as inventory,
              ThreadPoolExecutor(2) as pool):
            self.assertCountEqual(pool.map(lambda _: attempt(), range(2)), [ValueError, FileExistsError])
            inventory.assert_called_once()
        status = json.loads((self.out / "assessment_provenance.json").read_bytes())
        self.assertEqual(status["status"], "failed")
