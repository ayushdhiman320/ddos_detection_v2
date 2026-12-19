"""Activation guard regressions using isolated temporary roots and in-memory records."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from ddos_detection_v2.data.containment import CONTAINMENT_POLICY_SHA256, fingerprint_intervals
from ddos_detection_v2.data.phase64_assessment import collect_source, load_contract
from ddos_detection_v2.data.phase64_release import (
    CRITICAL_PATHS, EXPECTED_SUPPORT, FOLD_ID, NOVEMBER_RELATIVE, RELEASE_ID, RESOURCES, SOURCE_FILES, authorize,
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
        now = datetime.now(timezone.utc)
        self.record = {
            "schema": "phase64-owner-authorization-v1", "protocol_id": "protocol_a_binary",
            "owner_approved": True, "authorization_id": "fixture", "reviewed_by": "fixture",
            "decision_reference": "fixture", "reviewed_at_utc": (now-timedelta(minutes=1)).isoformat(),
            "expires_at_utc": (now+timedelta(hours=1)).isoformat(),
            "fold_id": FOLD_ID, "release_id": RELEASE_ID, "reviewed_commit_sha": self.sha,
            "dataset_root": str(self.dataset), "output_dir": str(self.out), "code_root": str(self.code),
            "release_archive_path": str(self.archive),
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
        identity, _ = self.checked_record()
        self.assertEqual(identity["fold2_manifest_sha256"], "b"*64)
        for changes in (
            {"owner_approved": "true"}, {"release_id": "older-release"}, {"reviewed_commit_sha": "f"*40},
            {"fold_id": "coverage_priority_3fold-fold-3"}, {"source_files": ["CSV-01-12/LDAP.csv"]},
            {"split_intervals_sha256": "wrong"}, {"resources": RESOURCES | {"cpus": 2}},
            {"fold2_manifest_sha256": "wrong"}, {"fold2_support_reference_sha256": "wrong"},
        ):
            with self.subTest(changes=changes), self.assertRaises(PermissionError):
                self.checked_record(changes)

    def test_archive_failure_and_existing_output(self):
        with self.assertRaisesRegex(ValueError, "changed archive"):
            self.checked_record(archive_error=ValueError("changed archive"))
        self.out.mkdir()
        with self.assertRaisesRegex(PermissionError, "new directory"):
            self.checked_record()

    def test_expired_and_future_review(self):
        now = datetime.now(timezone.utc)
        for changes in ({"reviewed_at_utc": (now+timedelta(minutes=2)).isoformat()},
                        {"expires_at_utc": (now-timedelta(seconds=1)).isoformat()}):
            with self.assertRaises(PermissionError):
                self.checked_record(changes)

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
        simulated_deadline = datetime.now(timezone.utc) + timedelta(hours=1)
        marker = self.dataset / ".phase64_synthetic_fixture.json"
        marker.touch()
        with (patch("ddos_detection_v2.data.phase64_release.REAL_DATA_EXECUTION_ENABLED", True),
              patch("ddos_detection_v2.data.phase64_assessment.authorize",
                    return_value=({}, simulated_deadline)),
              patch("ddos_detection_v2.data.phase64_assessment.schema_fingerprint",
                    side_effect=AssertionError("source header opened"))):
            with self.assertRaisesRegex(PermissionError, "synthetic fixture roots"):
                collect_source(self.dataset, self.out)
            marker.unlink()
            # Return a fabricated inventory without creating or accessing CSVs.
            with patch("ddos_detection_v2.data.phase64_assessment.source_files",
                       return_value=[self.dataset / NOVEMBER_RELATIVE / "unknown.csv"]):
                with self.assertRaisesRegex(ValueError, "allowlist"):
                    collect_source(self.dataset, self.out)
        self.assertFalse(self.out.exists())
