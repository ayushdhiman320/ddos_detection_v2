"""Closed acquisition/replay and targeted Fold 3 tests on generated fixtures only."""
from __future__ import annotations

from contextlib import redirect_stderr
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import run_phase66_paths as runner
from ddos_detection_v2.data import phase66_acquisition as a
from ddos_detection_v2.data import phase66_fold3_confirmation as c
from ddos_detection_v2.data.phase66_representation import load_contract


class SyntheticAcquisitionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="phase66-acquisition-test-")
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.contract = load_contract(runner.ROOT)

    def fixture(self, fold, name="fixture", rows=520, size=17):
        plan, _ = a.load_frozen_scope(runner.ROOT, fold)
        root = self.base / name
        reference = runner._fixture(root, self.contract, plan, rows)
        return root, plan, reference, a._BoundRows(root, self.contract, plan, reference, size)

    def test_closed_cli_and_source_adapters(self):
        for operation, gate in zip(runner.OPERATIONS, (a.refuse_production_fit, c.refuse_real_confirmation)):
            with patch.object(runner, "run_fixture") as run, redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                runner.main(["--operation", operation, "--real-data", "--output-dir", str(self.base / "no")])
            run.assert_not_called()
            with self.assertRaisesRegex(PermissionError, "before input"):
                gate(self.base / "no")
        self.assertFalse((self.base / "no").exists())

    def test_two_pass_support_and_chunk_determinism(self):
        root, plan, support, replay = self.fixture(2)
        first = a._fit_bound_generated(self.contract, plan, "Logistic Regression", replay)
        other = a._BoundRows(root, self.contract, plan, support, 101)
        second = a._fit_bound_generated(self.contract, plan, "Logistic Regression", other)
        self.assertEqual(first, second)
        self.assertEqual(replay.passes, 2)
        self.assertEqual(first["fit_state"]["fit_row_count"], 156)
        self.assertEqual(first["log_scale_samples"][0]["estimate"]["positive_n"], 104)
        self.assertEqual(first["fit_state"]["fit_target_counts"], {"ATTACK":102, "BENIGN":54})

    def test_change_and_support_fail_closed(self):
        root, plan, reference, replay = self.fixture(2)
        list(replay())
        target = root / a.SOURCE_ALLOWLIST[0]
        with target.open("a", encoding="utf-8") as s:
            s.write("\n")
        with self.assertRaisesRegex(ValueError, "changed before"):
            list(replay())
        root, plan, reference, _ = self.fixture(2, "support_bad")
        bump = deepcopy(reference)
        bump["partitions"]["inner_fit"]["eligible_rows"] += 1
        with self.assertRaisesRegex(ValueError, "support reference mismatch"):
            list(a._BoundRows(root, self.contract, plan, bump, 100)())
        bump["fold_id"] = "different"
        with self.assertRaisesRegex(ValueError, "fold reference"):
            a._BoundRows(root, self.contract, plan, bump, 100)

    def test_november_inventory_and_path_binding(self):
        root, plan, support, replay = self.fixture(2)
        (root / a.NOVEMBER_RELATIVE / "December.csv").write_text("synthetic unexpected name\n")
        with self.assertRaisesRegex(ValueError, "exact November"):
            a._BoundRows(root, self.contract, plan, support, 20)
        with self.assertRaisesRegex(ValueError, "capture groups"):
            self.binding(root / "CSV-01-12")

    def test_memory_and_storage_guards(self):
        _, _, _, replay = self.fixture(2)
        with patch.object(a, "enforce_memory_limit", side_effect=MemoryError("limit")), self.assertRaises(MemoryError):
            list(replay())
        with patch.object(a.shutil, "disk_usage") as usage, self.assertRaisesRegex(OSError, "headroom"):
            usage.return_value.free = 0
            a.claim_output(self.base / "low_space")
        self.assertFalse((self.base / "low_space").exists())
        with self.assertRaises(ValueError):
            a.check_storage(self.base, quota_probe=("bad df", "bad quota", "/generated"))

    def binding(self, dataset_root=None, output=None):
        plan, reference = a.load_frozen_scope(runner.ROOT, 2)
        release = {"release_id":"mock-release","source_commit_sha":"a"*40,"archive_sha256":"b"*64,
                   "manifest_sha256":"c"*64,"file_index_sha256":"d"*64,"extracted_tree":str(self.base/"mock-release"),
                   "archive_path":str(self.base/"mock-release.zip")}
        return a._run_binding("representation_b_fit", 2, plan, reference,
                              release=release, dataset_root=dataset_root or self.base/"data",
                              output_dir=output or self.base/"future_output", approval_path=self.base/"none.json",
                              source_inventory_sha256="e"*64,model="Logistic Regression")

    def test_approval_and_release_tampering_and_atomic_claim(self):
        binding = self.binding()
        approval = {**binding,"owner_approved":True,"authorization_id":"fixture-in-memory","reviewed_by":"fixture",
                    "decision_reference":"fixture","reviewed_at_utc":"synthetic provenance only"}
        payload = json.dumps(approval).encode()
        verify = lambda identity: dict(identity)
        digest = a.validate_run_approval(payload, binding, verify)
        a.confirm_unchanged_approval(payload,digest)
        for invalid in ({**approval,"owner_approved":False},{**approval,"fold_id":"wrong"},
                        {**approval,"expires_at_utc":"disallowed"},{**approval,"resources":{"cpus":2}}):
            with self.assertRaises(PermissionError):
                a.validate_run_approval(json.dumps(invalid).encode(),binding,verify)
        with self.assertRaises(PermissionError):
            a.validate_run_approval(payload,binding,lambda ident:{**ident,"file_index_sha256":"f"*64})
        with self.assertRaises(PermissionError):
            a.validate_run_approval(b'{"schema":1,"schema":2}',binding,verify)
        with self.assertRaises(PermissionError):
            a.verify_bound_release(binding["release"],activation_id="",required_paths=set())
        with self.assertRaises(PermissionError):
            a._claim_verified_context(binding,lambda:payload,verify,None)
        with patch.object(a, "check_storage"), self.assertRaisesRegex(PermissionError, "changed"):
            from unittest.mock import Mock
            a._claim_verified_context(binding,Mock(side_effect=[payload,payload+b" "]),verify,("x","y","z"))
        self.assertTrue(Path(binding["output_dir"]).is_dir())
        with patch.object(a, "check_storage"), self.assertRaises(FileExistsError):
            a._claim_verified_context(binding,lambda:payload,verify,("x","y","z"))

    def test_focused_confirmation_scope_and_unavailable_pairs(self):
        _, plan, _, replay = self.fixture(3, rows=520)
        result = c._confirm_bound_generated(self.contract,plan,replay)
        self.assertEqual(replay.passes,1)
        self.assertEqual(len(result["redundancy_pair_seed"]),28)
        self.assertEqual({(r["feature_left"],r["feature_right"]) for r in result["redundancy_pair_seed"]},set(c.PAIRS))
        self.assertEqual(result["classification"],"indeterminate")
        self.assertTrue(any(r["spearman_rho"] is None for r in result["redundancy_pair_seed"]))
        self.assertEqual({r["feature"] for r in result["feature_quality_exact"] if r["scope"]=="all_fit"},set(self.contract.output_order))
        self.assertEqual(result["log_duration_diagnostics"]["finite_output_endpoints"][0],0)
        self.assertEqual([x["seed"] for x in result["log_duration_diagnostics"]["scale_estimates"]],[20261205,20261206])
        _, wrong_plan, _, wrong = self.fixture(2,"wrong")
        with self.assertRaisesRegex(ValueError,"frozen Fold 3"):
            c._confirm_bound_generated(self.contract,wrong_plan,wrong)

    def test_confirmation_scale_and_replication_on_constructed_aliases(self):
        output = self.base / "out"
        details = runner.run_fixture("fold3_descriptive_confirmation",output,rows=1800)
        self.assertEqual(details["source_passes"],1)
        self.assertEqual(details["classification"],"corroborated")
        doc=json.loads((output/"confirmation.json").read_bytes())
        self.assertTrue(all(row["spearman_rho"] > .999 for row in doc["redundancy_pair_seed"]))
        self.assertTrue(doc["owner_review_required"])
        with self.assertRaises(FileExistsError):
            runner.run_fixture("fold3_descriptive_confirmation",output,rows=1800)

    def test_scale_support_failure_is_reported_in_confirmation_and_blocks_fit(self):
        import csv

        for fold in (2, 3):
            with self.subTest(fold=fold):
                root, plan, support, _ = self.fixture(fold, f"insufficient_{fold}")
                for relative in a.SOURCE_ALLOWLIST:
                    path = root / relative
                    with path.open(encoding="utf-8", newline="") as stream:
                        reader = csv.DictReader(stream)
                        headers, rows = reader.fieldnames, list(reader)
                    for row in rows:
                        if row["Flow Duration"].isdigit() and 1 < int(row["Flow Duration"]) < 9000000:
                            row["Flow Duration"] = "0"
                    with path.open("w", encoding="utf-8", newline="") as stream:
                        writer = csv.DictWriter(stream, fieldnames=headers)
                        writer.writeheader()
                        writer.writerows(rows)
                replay = a._BoundRows(root, self.contract, plan, support, 29)
                if fold == 2:
                    with self.assertRaisesRegex(ValueError, "defer this fold"):
                        a._fit_bound_generated(self.contract, plan, "Logistic Regression", replay)
                else:
                    result = c._confirm_bound_generated(self.contract, plan, replay)
                    self.assertEqual(result["classification"], "material_concern")
                    self.assertIsNone(result["log_duration_diagnostics"]["finite_output_endpoints"])
                    self.assertTrue(result["owner_review_required"])


if __name__=="__main__":
    unittest.main()
