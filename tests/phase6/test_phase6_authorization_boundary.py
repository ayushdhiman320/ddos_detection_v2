from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from ddos_detection_v2.data import phase6_authorization as auth
from ddos_detection_v2.data.phase6_source_adapter import run_protocol_a_fold12_source_audit


class AuthorizationBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.dataset = self.root / "dataset"
        self.dataset.mkdir()
        self.artifact = self.root / "artifact.json"
        self.artifact.write_bytes(b"synthetic phase5 artifact")
        self.archive = self.root / "v8.zip"
        self.archive.write_bytes(b"synthetic release archive")
        self.output = self.root / "new-output"
        self.authorization_path = self.root / "authorization.json"
        self.commit = "a" * 40
        self.release = auth.EXPECTED_RELEASE_ID
        self.support = {"fold1_fit_eligible_rows": 14, "fold2_fit_eligible_rows": 42,
                        "november_source_rows": 63}
        self.hashes = {
            "release_archive_sha256": hashlib.sha256(self.archive.read_bytes()).hexdigest(),
            "fold2_artifact_sha256": hashlib.sha256(self.artifact.read_bytes()).hexdigest(),
            "release_manifest_sha256": "1" * 64,
            "release_file_index_sha256": "2" * 64,
            "feature_config_sha256": "3" * 64,
            "fold1_manifest_sha256": "4" * 64,
            "fold2_manifest_sha256": "5" * 64,
            "fold1_support_reference_sha256": "6" * 64,
            "fold2_support_reference_sha256": "7" * 64,
            "support_report_sha256": "8" * 64,
        }
        self.identity = {"release_id": self.release, "source_commit_sha": self.commit,
                         "manifest_sha256": self.hashes["release_manifest_sha256"],
                         "checksum_file_sha256": self.hashes["release_file_index_sha256"],
                         "archive_sha256": self.hashes["release_archive_sha256"],
                         **{key: value for key, value in self.hashes.items()
                            if key not in {"release_archive_sha256", "fold2_artifact_sha256", "release_manifest_sha256",
                                           "release_file_index_sha256"}}}
        self.record = self.make_record()
        self.patches = [
            patch.object(auth, "EXPECTED_DATASET_ROOT", str(self.dataset.resolve())),
            patch.object(auth, "EXPECTED_FOLD2_ARTIFACT_PATH", str(self.artifact.resolve())),
            patch.object(auth, "EXPECTED_FOLD2_ARTIFACT_SHA256", self.hashes["fold2_artifact_sha256"]),
            patch.object(auth, "EXPECTED_OUTPUT_DIR", str(self.output.resolve())),
            patch.object(auth, "EXPECTED_SUPPORT", self.support),
            patch("ddos_detection_v2.data.release_identity.verify_release_archive",
                  return_value=self.identity),
        ]
        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)

    def tearDown(self):
        self.temp.cleanup()

    def make_record(self):
        now = datetime.now(timezone.utc)
        return {
            "authorization_id": "synthetic-test-only",
            "decision_reference": "synthetic fixture authorization test",
            "reviewed_by": "synthetic test identity",
            "reviewed_at_utc": (now - timedelta(minutes=1)).isoformat(),
            "expires_at_utc": (now + timedelta(hours=1)).isoformat(),
            "owner_approved": True,
            "release_id": self.release,
            "reviewed_commit_sha": self.commit,
            "release_archive_path": str(self.archive.resolve()),
            **self.hashes,
            "protocol_id": "protocol_a_binary",
            "fold_ids": list(auth.EXPECTED_FOLD_IDS),
            "source_files": list(auth.EXPECTED_SOURCE_FILES),
            "dataset_root": str(self.dataset.resolve()),
            "fold2_artifact_path": str(self.artifact.resolve()),
            "chunk_size": 20_000,
            "expected_support": self.support.copy(),
            "resource_request": {"queue": "workq", "cpus": 1, "memory": "8gb", "walltime": "08:00:00", "gpu": False},
            "output_dir": str(self.output.resolve()),
        }

    def write_record(self):
        self.authorization_path.write_text(json.dumps(self.record), encoding="utf-8")
        return self.authorization_path

    def authorize(self):
        return auth.authorize_real_audit_from_file(
            authorization_file=self.authorization_path, dataset_root=self.dataset,
            artifact_path=self.artifact, output_dir=self.output,
            release_archive_path=self.archive, code_root=ROOT,
            expected_release_id=self.release, expected_commit_sha=self.commit)

    def test_valid_synthetic_record_uses_shared_file_backed_validator(self):
        self.write_record()
        record, identity = self.authorize()
        self.assertEqual(record["authorization_id"], "synthetic-test-only")
        self.assertEqual(identity, self.identity)

    def test_missing_private_authorization_file_fails(self):
        with self.assertRaises(FileNotFoundError):
            self.authorize()

    def test_malformed_private_authorization_fails(self):
        self.authorization_path.write_text("{broken", encoding="utf-8")
        with self.assertRaises(json.JSONDecodeError):
            self.authorize()

    def test_unapproved_record_fails(self):
        self.record["owner_approved"] = False
        self.write_record()
        with self.assertRaisesRegex(ValueError, "does not explicitly approve"):
            self.authorize()

    def test_expired_record_fails(self):
        self.record["expires_at_utc"] = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
        self.write_record()
        with self.assertRaisesRegex(ValueError, "expired"):
            self.authorize()

    def test_timezone_naive_review_and_expiry_fail(self):
        for key, value in (("reviewed_at_utc", "2026-12-17T12:00:00"),
                           ("expires_at_utc", "2027-01-01T12:00:00")):
            with self.subTest(key=key):
                record = self.make_record()
                record[key] = value
                self.authorization_path.write_text(json.dumps(record), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "timezone"):
                    self.authorize()

    def test_expiry_is_rechecked_when_record_is_reloaded_at_execution_boundary(self):
        self.write_record()
        self.authorize()  # earlier CLI-style validation
        self.record["expires_at_utc"] = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
        self.write_record()
        with self.assertRaisesRegex(ValueError, "expired"):
            self.authorize()  # source-adapter boundary reload

    def test_release_id_and_commit_mismatches_fail(self):
        for key, value, message in (("release_id", "other-release", "release ID"),
                                    ("reviewed_commit_sha", "b" * 40, "reviewed commit")):
            with self.subTest(key=key):
                self.record[key] = value
                self.write_record()
                with self.assertRaisesRegex(ValueError, message):
                    self.authorize()
                self.record = self.make_record()

    def test_manifest_and_file_index_bindings_are_checked(self):
        for key, message in (("release_manifest_sha256", "release manifest checksum"),
                             ("release_file_index_sha256", "release file-index checksum")):
            with self.subTest(key=key):
                self.record[key] = "9" * 64
                self.write_record()
                with self.assertRaisesRegex(ValueError, message):
                    self.authorize()
                self.record = self.make_record()

    def test_dataset_and_output_paths_are_bound(self):
        for key, message in (("dataset_root", "dataset_root"), ("output_dir", "output_dir")):
            with self.subTest(key=key):
                self.record[key] = str(self.root / "substitution")
                self.write_record()
                with self.assertRaisesRegex(ValueError, message):
                    self.authorize()
                self.record = self.make_record()

    def test_source_allowlist_fold_scope_and_artifact_binding_are_checked(self):
        mutations = (("source_files", ["December.csv"], "source allowlist"),
                     ("fold_ids", ["coverage_priority_3fold-fold-3"], "Fold 1/Fold 2"),
                     ("fold2_artifact_sha256", "9" * 64, "artifact SHA256"))
        for key, value, message in mutations:
            with self.subTest(key=key):
                self.record[key] = value
                self.write_record()
                with self.assertRaisesRegex(ValueError, message):
                    self.authorize()
                self.record = self.make_record()

    def test_disabled_global_gate_fails_before_release_verification(self):
        self.write_record()
        with patch.object(auth, "REAL_DATA_EXECUTION_ENABLED", False), \
             patch("ddos_detection_v2.data.release_identity.verify_release_archive") as verify:
            with self.assertRaisesRegex(ValueError, "gate is disabled"):
                self.authorize()
            verify.assert_not_called()

    def test_existing_output_is_rejected_before_release_verification(self):
        self.output.mkdir()
        self.write_record()
        with patch("ddos_detection_v2.data.release_identity.verify_release_archive") as verify:
            with self.assertRaisesRegex(ValueError, "already exists"):
                self.authorize()
            verify.assert_not_called()

    def test_invalid_run_records_never_reach_adapter_source_or_publication_boundaries(self):
        cases = [
            ("unapproved", lambda r: r.update(owner_approved=False), "does not explicitly approve"),
            ("expired", lambda r: r.update(expires_at_utc=(datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat()), "expired"),
            ("naive_time", lambda r: r.update(reviewed_at_utc="2026-12-17T12:00:00"), "timezone"),
            ("release", lambda r: r.update(release_id="wrong-release"), "release ID"),
            ("commit", lambda r: r.update(reviewed_commit_sha="b"*40), "reviewed commit"),
            ("protocol", lambda r: r.update(protocol_id="protocol_b"), "Protocol A binary"),
            ("fold", lambda r: r.update(fold_ids=["coverage_priority_3fold-fold-3"]), "Fold 1/Fold 2"),
            ("allowlist", lambda r: r.update(source_files=["December.csv"]), "source allowlist"),
            ("dataset", lambda r: r.update(dataset_root=str(self.root/"wrong-dataset")), "dataset_root"),
            ("artifact_path", lambda r: r.update(fold2_artifact_path=str(self.root/"wrong-artifact")), "fold2_artifact_path"),
            ("artifact_hash", lambda r: r.update(fold2_artifact_sha256="9"*64), "artifact SHA256"),
            ("output", lambda r: r.update(output_dir=str(self.root/"wrong-output")), "output_dir"),
            ("manifest", lambda r: r.update(release_manifest_sha256="9"*64), "release manifest checksum"),
            ("file_index", lambda r: r.update(release_file_index_sha256="9"*64), "release file-index checksum"),
            ("archive_path", lambda r: r.update(release_archive_path=str(self.root/"wrong.zip")), "release archive path"),
            ("chunk_size", lambda r: r.update(chunk_size=10), "chunk size"),
            ("resources", lambda r: r.update(resource_request={"cpus": 2}), "resource request"),
        ]

        def invoke(path):
            return run_protocol_a_fold12_source_audit(
                dataset_root=self.dataset, output_dir=self.output, fold2_artifact_path=self.artifact,
                project_root=ROOT, authorization_file=path, release_archive_path=self.archive,
                release_id=self.release, reviewed_commit_sha=self.commit)

        with patch("ddos_detection_v2.data.phase6_source_adapter.schema_fingerprint",
                   side_effect=AssertionError("source headers must not open")) as headers, \
             patch("ddos_detection_v2.data.phase6_source_adapter._collect_fold_pair",
                   side_effect=AssertionError("source rows must not iterate")) as rows, \
             patch("ddos_detection_v2.data.phase6_source_adapter.write_fold12_aggregate_reports",
                   side_effect=AssertionError("aggregates must not publish")) as publish:
            for label, mutate, message in cases:
                with self.subTest(label=label):
                    self.record = self.make_record()
                    mutate(self.record)
                    self.write_record()
                    with self.assertRaisesRegex(ValueError, message):
                        invoke(self.authorization_path)
                    headers.assert_not_called()
                    rows.assert_not_called()
                    publish.assert_not_called()
            with self.subTest(label="missing_file"):
                with self.assertRaises(FileNotFoundError):
                    invoke(self.root/"missing-owner-record.json")
                headers.assert_not_called()
                rows.assert_not_called()
                publish.assert_not_called()
            with self.subTest(label="malformed_file"):
                self.authorization_path.write_text("{bad json", encoding="utf-8")
                with self.assertRaises(json.JSONDecodeError):
                    invoke(self.authorization_path)
                headers.assert_not_called()
                rows.assert_not_called()
                publish.assert_not_called()
            with self.subTest(label="disabled_gate"):
                self.write_record()
                with patch.object(auth, "REAL_DATA_EXECUTION_ENABLED", False):
                    with self.assertRaisesRegex(ValueError, "gate is disabled"):
                        invoke(self.authorization_path)
                headers.assert_not_called()
                rows.assert_not_called()
                publish.assert_not_called()


if __name__ == "__main__":
    unittest.main()
