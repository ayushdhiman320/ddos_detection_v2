from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import zipfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from ddos_detection_v2.data.release_identity import (  # noqa: E402
    CHECKSUM_INDEX_NAME, MANIFEST_NAME, REQUIRED_RELEASE_PATHS, create_release_checksum_file,
    create_release_manifest, ensure_project_import_root,
    verify_project_import_origins, verify_release_archive,
)

RELEASE_ID = "phase6_3_real_audit_activation_v8_20261217"
COMMIT = "a" * 40


class ReleaseIdentityTests(unittest.TestCase):
    def _make_release(self, base: Path):
        root = base / RELEASE_ID
        paths = set(REQUIRED_RELEASE_PATHS)
        paths.update({"src/ddos_detection_v2/__init__.py", "src/ddos_detection_v2/data/__init__.py",
                      "src/ddos_detection_v2/data/release_identity.py", "scripts/extra_check.py",
                      "hpc/jobs/extra.pbs"})
        for relative in paths:
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"fixture:{relative}\n", encoding="utf-8")
        manifest = create_release_manifest(root, paths, source_commit_sha=COMMIT, release_id=RELEASE_ID)
        manifest_bytes = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
        index_bytes = create_release_checksum_file(manifest)
        (root / MANIFEST_NAME).write_bytes(manifest_bytes)
        (root / CHECKSUM_INDEX_NAME).write_bytes(index_bytes)
        archive = base / "release.zip"
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for relative in sorted(paths):
                zf.write(root / relative, f"{RELEASE_ID}/{relative}")
            zf.writestr(f"{RELEASE_ID}/{MANIFEST_NAME}", manifest_bytes)
            zf.writestr(f"{RELEASE_ID}/{CHECKSUM_INDEX_NAME}", index_bytes)
        auth = {"release_id": RELEASE_ID, "reviewed_commit_sha": COMMIT,
                "release_archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
                "release_manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
                "release_file_index_sha256": hashlib.sha256(index_bytes).hexdigest()}
        return root, archive, auth

    def test_valid_manifest_and_extracted_release_match_verified_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            root, archive, auth = self._make_release(Path(temp))
            identity = verify_release_archive(code_root=root, archive_path=archive,
                authorization=auth, expected_release_id=RELEASE_ID, expected_commit_sha=COMMIT)
            self.assertEqual(identity["release_id"], RELEASE_ID)
            self.assertEqual(identity["source_commit_sha"], COMMIT)
            self.assertEqual(identity["archive_sha256"], auth["release_archive_sha256"])
            self.assertEqual(len(identity["manifest_sha256"]), 64)
            self.assertEqual(identity["checksum_file_sha256"], auth["release_file_index_sha256"])

    def test_tampered_extracted_execution_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root, archive, auth = self._make_release(Path(temp))
            (root / "scripts/run_phase6_real_audit.py").write_text("tampered\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "differs from the verified archive"):
                verify_release_archive(code_root=root, archive_path=archive, authorization=auth,
                    expected_release_id=RELEASE_ID, expected_commit_sha=COMMIT)

    def test_tampered_checksum_index_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root, archive, auth = self._make_release(Path(temp))
            (root / CHECKSUM_INDEX_NAME).write_text("tampered\n", encoding="ascii")
            with self.assertRaisesRegex(ValueError, "checksum index is missing or modified"):
                verify_release_archive(code_root=root, archive_path=archive, authorization=auth,
                    expected_release_id=RELEASE_ID, expected_commit_sha=COMMIT)

    def test_modified_archive_fails_authorization_digest(self):
        with tempfile.TemporaryDirectory() as temp:
            root, archive, auth = self._make_release(Path(temp))
            archive.write_bytes(archive.read_bytes() + b"tamper")
            with self.assertRaisesRegex(ValueError, "archive checksum"):
                verify_release_archive(code_root=root, archive_path=archive, authorization=auth,
                    expected_release_id=RELEASE_ID, expected_commit_sha=COMMIT)

    def test_mismatched_source_commit_and_release_id_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root, archive, auth = self._make_release(Path(temp))
            auth["reviewed_commit_sha"] = "b" * 40
            with self.assertRaisesRegex(ValueError, "reviewed commit"):
                verify_release_archive(code_root=root, archive_path=archive, authorization=auth,
                    expected_release_id=RELEASE_ID, expected_commit_sha="b" * 40)
            auth["reviewed_commit_sha"] = COMMIT
            auth["release_id"] = "another-release"
            with self.assertRaisesRegex(ValueError, "release ID"):
                verify_release_archive(code_root=root, archive_path=archive, authorization=auth,
                    expected_release_id=RELEASE_ID, expected_commit_sha=COMMIT)

    def test_missing_critical_support_reference_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root, archive, auth = self._make_release(Path(temp))
            target = f"{RELEASE_ID}/configs/splits/protocol_a_binary_fold2_audit_reference_v1.json"
            with zipfile.ZipFile(archive, "r") as zf:
                original = {name: zf.read(name) for name in zf.namelist() if name != target}
            with zipfile.ZipFile(archive, "w") as zf:
                for name, payload in original.items():
                    zf.writestr(name, payload)
            auth["release_archive_sha256"] = hashlib.sha256(archive.read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError, "archive members do not exactly match"):
                verify_release_archive(code_root=root, archive_path=archive, authorization=auth,
                    expected_release_id=RELEASE_ID, expected_commit_sha=COMMIT)

    def test_extra_execution_module_in_extraction_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root, archive, auth = self._make_release(Path(temp))
            extra = root / "src/ddos_detection_v2/data/substituted.py"
            extra.write_text("# unmanifested\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "inventory has missing or substituted files"):
                verify_release_archive(code_root=root, archive_path=archive, authorization=auth,
                    expected_release_id=RELEASE_ID, expected_commit_sha=COMMIT)

    def test_missing_manifest_entry_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root, archive, auth = self._make_release(Path(temp))
            (root / "hpc/jobs/phase6_3_fold12_real_audit.pbs").unlink()
            with self.assertRaisesRegex(ValueError, "is missing or not regular"):
                verify_release_archive(code_root=root, archive_path=archive, authorization=auth,
                    expected_release_id=RELEASE_ID, expected_commit_sha=COMMIT)

    def test_import_fallback_from_another_checkout_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            src = base / "src"
            (src / "ddos_detection_v2").mkdir(parents=True)
            with self.assertRaisesRegex(ValueError, "outside the verified release"):
                ensure_project_import_root(src)
            with self.assertRaisesRegex(ValueError, "outside the verified release"):
                verify_project_import_origins(src)


if __name__ == "__main__":
    unittest.main()
