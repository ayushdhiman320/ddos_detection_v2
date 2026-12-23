"""Generated-only tests for the Fold 3 candidate; no private approval files."""
import csv
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from ddos_detection_v2.data import phase66_fold3_activation as a

RELEASE_SHA = "a" * 64


class ActivationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / a.RELEASE_ID
        self.root.mkdir()
        self.project = self.base / "project"
        self.project.mkdir()
        self.plan, self.ref = a.load_frozen_scope(ROOT, 3)
        self.context = {
            "run_id": "generated", "output_dir": str(self.project / "generated"),
            "project_root": str(self.project), "dataset_root": str(self.base / "fixture"),
            "lustre_mount": str(self.base), "approval_path": str(self.base / "in_memory_only"),
            "source_inventory_sha256": "b" * 64,
            "release": {"extracted_tree": str(self.root), "archive_path": str(self.base / "fixture.zip"),
                        "release_id": a.RELEASE_ID, "source_commit_sha": "c" * 40,
                        "archive_sha256": RELEASE_SHA, "manifest_sha256": RELEASE_SHA, "file_index_sha256": RELEASE_SHA},
        }

    def binding(self):
        with patch.object(a, "load_frozen_scope", return_value=(self.plan, self.ref)):
            return a.expected_binding(self.root, self.context)

    def test_checkout_and_bad_or_missing_approval_refuse_before_source(self):
        with patch.object(a, "inventory_metadata") as inventory:
            with self.assertRaises(PermissionError):
                a.run_authorized(self.base, {})
            with patch.object(a, "load_frozen_scope", return_value=(self.plan, self.ref)):
                with self.assertRaisesRegex(PermissionError, "approval missing"):
                    a.cli_preflight(self.root, self.context)
                with self.assertRaisesRegex(PermissionError, "approval missing"):
                    a.run_authorized(self.root, self.context)
        inventory.assert_not_called()

    def test_exact_approval_contract_and_release_binding(self):
        binding = self.binding()
        record = {**binding, "owner_approved": True, "authorization_id": "fixture",
                  "reviewed_by": "test", "decision_reference": "fixture", "reviewed_at_utc": "fixture provenance"}
        for amendments in ({"owner_approved": False}, {"explicit_activation_approval": False},
                           {"scope": "December"}, {"model": "Logistic Regression"},
                           {"release": {**binding["release"], "archive_sha256": "d"*64}},
                           {"expires_at_utc": "not-supported"}, {"source_allowlist": []},
                           {"output_dir": str(self.base / "wrong")}):
            bad = json.dumps({**record, **amendments}).encode()
            with self.subTest(amendments=list(amendments)), self.assertRaises(PermissionError):
                a.validate_run_approval(bad, binding, lambda release: release)
        with self.assertRaises(PermissionError):
            a.validate_run_approval(json.dumps(record).encode(), binding, lambda release: {})
        payload = json.dumps(record).encode()
        self.assertEqual(a.validate_run_approval(payload, binding, lambda release: release), a.sha256(payload))

    def test_candidate_release_checks_exact_extracted_identity(self):
        release = self.context["release"]
        identity = {"fold3_manifest": a.FOLD_HASHES[3][0], "fold3_support": a.FOLD_HASHES[3][1]}
        with patch.object(a, "verify_release_archive", return_value=identity) as verifier, \
             patch.object(a, "verify_project_import_origins"), patch.object(a, "load_contract"), \
             patch.object(a, "load_frozen_scope"):
            self.assertEqual(a.verify_release(self.root, release), release)
        self.assertTrue(verifier.call_args.kwargs["strict_inventory"])
        self.assertEqual(verifier.call_args.kwargs["required_paths"], a.REQUIRED)
        with self.assertRaises(PermissionError):
            a.verify_release(self.root, {**release, "extracted_tree": str(self.base)})

    def test_tampering_after_claim_blocks_source(self):
        binding = self.binding()
        with patch.object(a, "_check_approval", return_value=(binding, a.sha256(b"original"))), \
             patch.object(a, "_versions", return_value=a.VERSIONS), patch.object(a, "_quota"), \
             patch.object(a, "check_storage"), patch.object(a, "enforce_memory_limit"), \
             patch.dict(os.environ, {"PBS_JOBID": "fixture"}), \
             patch.object(a, "read_private_approval", return_value=b"changed"), \
             patch.object(a, "inventory_metadata") as inventory:
            with self.assertRaisesRegex(PermissionError, "changed after output claim"):
                a.run_authorized(self.root, self.context)
        inventory.assert_not_called()
        leaf = Path(binding["output_dir"])
        self.assertEqual((leaf / "exit_status").read_text(), "1\n")
        self.assertFalse((leaf / "confirmation.json").exists())
        with patch.object(a, "_check_approval", return_value=(binding, "irrelevant")):
            with self.assertRaisesRegex(PermissionError, "already claimed"):
                a.cli_preflight(self.root, self.context)

    def test_storage_block_prevents_claim(self):
        binding = self.binding()
        with patch.object(a, "_check_approval", return_value=(binding, "current")):
            with self.assertRaisesRegex(PermissionError, "changed after CLI"):
                a.run_authorized(self.root, self.context, cli_approval_sha="previous")
        with patch.object(a, "_check_approval", return_value=(binding, "never-used")), \
             patch.object(a, "_versions", return_value=a.VERSIONS), patch.object(a, "_quota"), \
             patch.object(a, "check_storage", side_effect=OSError("headroom")), \
             patch.object(a, "enforce_memory_limit"), patch.dict(os.environ, {"PBS_JOBID": "fixture"}):
            with self.assertRaisesRegex(OSError, "headroom"):
                a.run_authorized(self.root, self.context)
        self.assertFalse(Path(binding["output_dir"]).exists())

    def make_generated_sources(self):
        contract = a.load_contract(ROOT)
        source = Path(self.context["dataset_root"])
        headers = list(dict.fromkeys(contract.baseline["metadata_columns"] + list(contract.input_order)
                                     + contract.baseline["excluded_features"]))
        stamp = self.plan.inner_fit_intervals[0][0].replace(minute=16).isoformat()
        for i, name in enumerate(a.SOURCE_ALLOWLIST):
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=headers)
                writer.writeheader()
                if i == 0:
                    for count in range(1, 421):
                        row = dict.fromkeys(headers, str(count))
                        row.update(Timestamp=stamp, Label="LDAP" if count % 2 else "BENIGN")
                        writer.writerow(row)
        return contract, source

    def test_stat_review_never_opens_csv(self):
        _, source = self.make_generated_sources()
        with patch.object(Path, "open", side_effect=AssertionError("no file open in stat probe")):
            digest = a.inventory_metadata(source)
        self.assertEqual(len(digest), 64)
        unexpected = source / "CSV-03-11/03-11/unexpected.csv"
        unexpected.write_text("generated")
        with self.assertRaisesRegex(PermissionError, "inventory differs"):
            a.inventory_metadata(source)

    def test_generated_one_pass_and_output_integrity(self):
        contract, source = self.make_generated_sources()
        binding = self.binding()
        binding["source_inventory_sha256"] = a.inventory_metadata(source)
        ref = {"fold_id": self.plan.fold_id, "reference_id": "fixture", "partitions": {
            "inner_fit": {"assigned_rows": 420, "eligible_rows": 420, "excluded_rows": 0,
                          "eligible_binary_class_rows": {"BENIGN":210,"ATTACK":210},
                          "eligible_raw_attack_label_rows": {"LDAP":210}}}}
        payload = b"generated in-memory authorization test only"
        with patch.object(a, "_check_approval", return_value=(binding, a.sha256(payload))), \
             patch.object(a, "_versions", return_value=a.VERSIONS), patch.object(a, "_quota"), \
             patch.object(a, "check_storage"), patch.object(a, "enforce_memory_limit"), \
             patch.dict(os.environ, {"PBS_JOBID": "generated"}), patch.object(a, "SOURCE_ROWS", 420), \
             patch.object(a, "read_private_approval", return_value=payload), \
             patch.object(a, "load_contract", return_value=contract), \
             patch.object(a, "load_frozen_scope", return_value=(self.plan,ref)):
            self.assertEqual(a.run_authorized(self.root, self.context), 0)
        out = Path(binding["output_dir"])
        raw = (out / "confirmation.json").read_bytes()
        receipt = json.loads((out / "verification.json").read_bytes())
        self.assertEqual(receipt["result_sha256"], a.sha256(raw))
        self.assertEqual(receipt["source_traversals"], 1)
        self.assertEqual(len(json.loads(raw)["redundancy_pair_seed"]), 28)
        self.assertEqual((out / "exit_status").read_text(), "0\n")
