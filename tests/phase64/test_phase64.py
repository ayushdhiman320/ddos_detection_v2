import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from ddos_detection_v2.data.phase64_assessment import FOLD_ID, FitAssessment, collect_source, load_contract, matched_mi
from ddos_detection_v2.data.phase64_features import (
    BWD_BYTES, BWD_PACKETS, FWD_BYTES, FWD_PACKETS, INPUTS, REASONS,
    LogScale, candidate_representation, estimate_scale, evaluate,
)
from ddos_detection_v2.data.phase64_release import RELEASE_ID, REQUIRED_PATHS, authorization_window, check_release
from ddos_detection_v2.data.phase64_runtime import RSS_LIMIT_BYTES, enforce_memory_limit
from ddos_detection_v2.data.release_identity import (
    CHECKSUM_INDEX_NAME, MANIFEST_NAME, create_release_checksum_file, create_release_manifest,
)
from run_phase64_assessment import generate_fixture, main


def check(candidate, *vectors, **kwargs):
    return evaluate(candidate, dict(zip(INPUTS[candidate], vectors)), fold_id=FOLD_ID, **kwargs)


def reasons(result):
    return [REASONS[i] for i in result.reason]


def table(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class NumericalTests(unittest.TestCase):
    def test_log_formulas_type7_and_units(self):
        for candidate in ("LOG-DURATION", "LOG-BWD-BYTES"):
            x = np.arange(1., 101.)
            scale = estimate_scale(candidate, x, FOLD_ID, 20261205)
            self.assertEqual((scale.value, scale.positive_n), (50.5, 100))
            np.testing.assert_allclose(check(candidate, x, scale=scale).values, np.log1p(x / 50.5))
            scaled = estimate_scale(candidate, x * 1000, FOLD_ID, 20261205)
            np.testing.assert_allclose(check(candidate, x * 1000, scale=scaled).values,
                                       check(candidate, x, scale=scale).values)

    def test_log_defer_sparse_or_invalid_scale(self):
        candidate = "LOG-DURATION"
        scale = estimate_scale(candidate, np.r_[[-2, 0, np.inf, np.nan], np.ones(99)], FOLD_ID, 20261205)
        self.assertEqual((scale.positive_n, scale.value), (99, None))
        self.assertEqual(reasons(check(candidate, [0, 1, np.nan], scale=scale)),
                         ["scale_deferred", "scale_deferred", "missing_input"])
        invalid = LogScale(candidate, FOLD_ID, 20261205, 100, 100, np.inf)
        self.assertEqual(reasons(check(candidate, [1], scale=invalid)), ["scale_deferred"])

    def test_log_overflow_and_fold_isolation(self):
        name = "LOG-BWD-BYTES"
        scale = estimate_scale(name, np.repeat(np.finfo(float).tiny, 100), FOLD_ID, 20261205)
        result = check(name, [0, np.finfo(float).max], scale=scale)
        self.assertEqual(result.values[0], 0)
        self.assertTrue(np.isfinite(result.values[1]))
        with self.assertRaisesRegex(ValueError, "cross-candidate"):
            evaluate(name, {BWD_BYTES: [1]}, fold_id="different-fold", scale=scale)
        with self.assertRaisesRegex(ValueError, "cross-candidate"):
            check("LOG-DURATION", [1], scale=scale)

    def test_packet_share_domains_and_endpoints(self):
        result = check("SHARE-PACKETS", [3, 0, 3, 0, np.nan, np.inf, -1, 2.5],
                       [1, 3, 0, 0, 2, 2, 2, 2])
        np.testing.assert_allclose(result.values[:3], [.75, 0, 1])
        self.assertTrue(np.isnan(result.values[3:]).all())
        self.assertEqual(reasons(result), ["eligible"] * 3 + ["zero_denominator", "missing_input",
                         "nonfinite_input", "invalid_domain", "fractional_packet_count"])
        self.assertEqual(result.flags["one_sided"].tolist()[:4], [False, True, True, False])

    def test_byte_share_extremes_and_swap(self):
        x = np.finfo(float).max
        first = check("SHARE-BYTES", [x, 2, 0], [x, 6, 7]).values
        second = check("SHARE-BYTES", [x, 6, 7], [x, 2, 0]).values
        np.testing.assert_allclose(first, [.5, .25, 0])
        np.testing.assert_allclose(first + second, 1)
        np.testing.assert_allclose(first[1:], check("SHARE-BYTES", [20, 0], [60, 70]).values)

    def test_asymmetry_signed_zeros_and_direction_guards(self):
        r = check("ASYM-PACKET-SIZE", [2, 4, 2, 2, 0, 9], [2, 2, 4, 0, 0, 0],
                  [4, 4, 4, 4, 4, 4], [5, 5, 5, 0, 5, 5])
        np.testing.assert_allclose(r.values, [0, 1 / 3, -1 / 3, np.nan, np.nan, 1], equal_nan=True)
        self.assertEqual(reasons(r)[3:5], ["one_sided", "zero_denominator"])
        x = np.finfo(float).max
        self.assertEqual(check("ASYM-PACKET-SIZE", [x], [x], [1], [1]).values[0], 0)

    def test_iat_support_and_overflow(self):
        r = check("CV-IAT-FLOW", [2, 0, 2, 2, -1, 1e308], [4, 4, 0, 1, 2, 1e-308],
                  [1, 2, 2, 2, 2, 2], [2, 2, 2, 0, 2, 2])
        np.testing.assert_allclose(r.values, [.5, 0, np.nan, np.nan, np.nan, np.nan], equal_nan=True)
        self.assertEqual(reasons(r)[2:], ["zero_denominator", "insufficient_packets", "invalid_domain", "numerical_failure"])
        self.assertAlmostEqual(check("CV-IAT-FLOW", [2000], [4000], [2], [1]).values[0], .5)

    def test_directional_iat_screen_only(self):
        for name in ("CV-IAT-FWD", "CV-IAT-BWD"):
            with self.assertRaisesRegex(ValueError, "support screening"):
                check(name, [1], [2], [4])
            result = check(name, [1, 1], [1, 0], [2, 1], screen_only=True)
            self.assertTrue(np.isnan(result.values).all())
            self.assertEqual(reasons(result), ["insufficient_packets", "zero_denominator"])
            self.assertTrue(result.flags["insufficient_packets"].all())

    def test_representation_keeps_baseline_separate(self):
        cfg, *_ = load_contract()
        names = cfg["feature_allowlist"]
        baseline = {name: np.array([4.0]) for name in names}
        with self.assertRaisesRegex(ValueError, "requires a valid fold-specific scale"):
            candidate_representation(baseline, names, fold_id=FOLD_ID, scales={})
        scales = {name: estimate_scale(name, np.ones(100), FOLD_ID, 20261205)
                  for name in ("LOG-DURATION", "LOG-BWD-BYTES")}
        p = candidate_representation(baseline, names, fold_id=FOLD_ID, scales=scales)
        self.assertEqual((len(p), len(baseline)), (70, 66))
        self.assertEqual(p[list(p)[names.index(BWD_BYTES)]].shape, (1,))
        self.assertNotIn(BWD_BYTES, p)
        self.assertEqual(baseline[BWD_BYTES][0], 4)

    def test_mi_compares_identical_population(self):
        rows = matched_mi("SHARE-PACKETS", np.array([.1, np.nan, .4, .9]),
                          {FWD_PACKETS: np.array([1, 2, 3, 4]), BWD_PACKETS: np.array([1, 2, np.nan, 4])},
                          np.array([0, 0, 1, 1]), 20261205)
        for row in rows:
            retained = 3 if row["comparator"] == FWD_PACKETS else 2
            self.assertEqual((row["original_support"], row["retained_support"]), (4, retained))
            self.assertEqual((row["retained_benign"], row["retained_attack"]), (1, retained - 1))
            self.assertEqual(row["sample_n"], retained)
        mixed = matched_mi("candidate", np.array([1, 2, 3, 4]),
                           {"a": np.array([1, np.nan, 3, 4]), "b": np.array([1, 2, 3, 4])},
                           np.array([0, 0, 1, 1]), 20261205)
        self.assertEqual([(r["comparator"], r["retained_support"]) for r in mixed],
                         [("a", 3), ("a", 3), ("b", 4), ("b", 4)])
        short = matched_mi("candidate", np.array([2, np.nan]), {"original": np.array([1, 2])},
                           np.array([0, 1]), 20261205)
        self.assertEqual(short[0]["status"], "insufficient_class_support")


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.temp = Path(folder.name)
        self.fixture = self.temp / "source"
        self.expected = generate_fixture(self.fixture, 700)

    def collect(self, name, chunk=111):
        out = self.temp / name
        collect_source(self.fixture, out, synthetic_fixture=True, chunk_size=chunk,
                       synthetic_reference=self.expected)
        return out

    def test_versioned_outputs_and_provenance(self):
        out = self.collect("test-001")
        provenance = json.loads((out / "assessment_provenance.json").read_text())
        self.assertEqual(provenance["status"], "complete")
        self.assertFalse(provenance["real_execution_enabled"])
        self.assertFalse(provenance["contains_row_identifiers"])
        self.assertEqual(set(provenance["output_sha256"]), {
            "support.csv", "candidate_quality_exact.csv", "candidate_distribution_sampled.csv",
            "candidate_spearman.csv", "candidate_mi.csv", "candidate_seed_sensitivity.csv",
            "candidate_scale_diagnostics.json", "performance.json", "ASSESSMENT_INTERPRETATION.md"})
        for filename, expected in provenance["output_sha256"].items():
            self.assertEqual(hashlib.sha256((out / filename).read_bytes()).hexdigest(), expected)
        with self.assertRaises(FileExistsError):
            self.collect("test-001")

    def test_chunk_order_and_statistical_repeatability(self):
        a = self.collect("one", 41)
        b = self.collect("two", 243)
        for filename in ("support.csv", "candidate_quality_exact.csv", "candidate_distribution_sampled.csv",
                         "candidate_spearman.csv", "candidate_mi.csv", "candidate_seed_sensitivity.csv",
                         "candidate_scale_diagnostics.json"):
            self.assertEqual((a / filename).read_bytes(), (b / filename).read_bytes(), filename)
        pa, pb = (json.loads((p / "assessment_provenance.json").read_bytes()) for p in (a, b))
        self.assertEqual([s["membership_sha256"] for s in pa["samples"]],
                         [s["membership_sha256"] for s in pb["samples"]])
        self.assertNotEqual(pa["samples"][0]["membership_sha256"]["natural"], "")

    def test_containment_and_reason_conservation(self):
        out = self.collect("test-002")
        support = table(out / "support.csv")
        self.assertTrue(any(row["partition"] == "inner_fit" and row["disposition"] == "excluded" for row in support))
        exact = table(out / "candidate_quality_exact.csv")
        fit = self.expected["partitions"]["inner_fit"]["eligible_rows"]
        for row in exact:
            self.assertEqual(sum(int(row[f"disposition_{name}"]) for name in REASONS), int(row["rows"]))
            if row["scope"] == "all_fit":
                self.assertEqual(int(row["rows"]), fit)
        self.assertTrue(any(int(row.get("flag_nonfinite_removed_by_cleaning") or 0) for row in exact))
        self.assertTrue(any(int(row.get("flag_fractional_packet_count") or 0) for row in exact))
        for row in exact:
            if row["candidate"] in ("LOG-DURATION", "LOG-BWD-BYTES"):
                self.assertEqual(sum(int(row[f"flag_log_{part}"]) for part in
                                     ("finite_positive", "zero", "cleaned_missing", "invalid_negative")),
                                 int(row["rows"]))

    def test_fixture_allowlist_and_december_rejection(self):
        november = self.fixture / "CSV-03-11" / "03-11"
        shutil.copyfile(november / "LDAP.csv", november / "unexpected.csv")
        with self.assertRaisesRegex(ValueError, "allowlist"):
            self.collect("reject")
        self.assertFalse((self.temp / "reject").exists())
        with self.assertRaises(PermissionError):
            collect_source(self.temp / "CSV-01-12", None)

    def test_real_gate_is_before_paths_and_no_lower_level_bypass(self):
        with (patch("ddos_detection_v2.data.phase64_release.REAL_DATA_EXECUTION_ENABLED", False),
              patch("ddos_detection_v2.data.phase64_assessment.load_contract", side_effect=AssertionError("path access"))):
            with self.assertRaises(PermissionError):
                collect_source(self.fixture, self.temp / "reject")
            self.assertEqual(main(["--real-data"]), 3)
            self.assertEqual(main(["--assert-real-disabled"]), 0)
        with self.assertRaisesRegex(ValueError, "fixture marker"):
            collect_source(self.temp, self.temp / "reject", synthetic_fixture=True,
                           synthetic_reference=self.expected)

    def test_failure_publishes_only_diagnostics(self):
        self.expected["partitions"]["inner_fit"]["eligible_rows"] += 1
        with self.assertRaisesRegex(ValueError, "support reference mismatch"):
            self.collect("fail")
        data = json.loads((self.temp / "fail/assessment_provenance.json").read_text())
        self.assertEqual((data["status"], data["partial_files"]), ("failed", []))
        with self.assertRaises(FileExistsError):
            self.collect("fail")

    def test_output_cannot_target_a_source_group(self):
        target = self.temp / "CSV-01-12" / "invalid-output"
        with self.assertRaisesRegex(ValueError, "outside source trees"):
            collect_source(self.fixture, target, synthetic_fixture=True, synthetic_reference=self.expected)
        self.assertFalse(target.exists())

    def test_memory_safeguard(self):
        with patch("ddos_detection_v2.data.phase64_runtime.current_rss_bytes", return_value=RSS_LIMIT_BYTES):
            with self.assertRaisesRegex(MemoryError, "7 GiB"):
                enforce_memory_limit()

    def test_time_gate_and_real_fixture_separation(self):
        from datetime import datetime, timezone
        now = datetime(2026, 12, 18, 12, tzinfo=timezone.utc)
        self.assertEqual(authorization_window("2026-12-18T11:59:00Z", "2026-12-18T12:10:00Z", now=now).minute, 10)
        for start, end in [("2026-12-18T12:11:00Z", "2026-12-18T12:30:00Z"),
                           ("2026-12-18T11:00:00Z", "2026-12-18T12:00:00Z"),
                           ("2026-12-18T11:00:00Z", "2026-12-20T11:00:00Z")]:
            with self.assertRaises(PermissionError):
                authorization_window(start, end, now=now)
        with self.assertRaisesRegex(PermissionError, "refuses synthetic"):
            collect_source(self.fixture, self.temp / "closed", synthetic_reference=self.expected)
        copy = self.temp / "copied-marker"
        shutil.copytree(self.fixture, copy)
        with self.assertRaisesRegex(ValueError, "in-process"):
            collect_source(copy, self.temp / "closed", synthetic_fixture=True, synthetic_reference=self.expected)
        with (patch("ddos_detection_v2.data.phase64_release.REAL_DATA_EXECUTION_ENABLED", True),
              patch("ddos_detection_v2.data.phase64_assessment.source_files", side_effect=AssertionError("source access"))):
            with self.assertRaisesRegex(PermissionError, "incomplete"):
                collect_source(self.fixture, self.temp / "closed")

    def test_phase64_release_inventory_and_tamper(self):
        root = self.temp / RELEASE_ID
        archive = self.temp / "release.zip"
        for name in REQUIRED_PATHS:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"synthetic package identity fixture\n")
        commit = "a" * 40
        manifest = create_release_manifest(root, REQUIRED_PATHS, source_commit_sha=commit,
                                           release_id=RELEASE_ID, approved_release_id=RELEASE_ID)
        (root / MANIFEST_NAME).write_bytes(json.dumps(manifest).encode())
        (root / CHECKSUM_INDEX_NAME).write_bytes(create_release_checksum_file(manifest))
        with zipfile.ZipFile(archive, "x") as zf:
            for name in REQUIRED_PATHS | {MANIFEST_NAME, CHECKSUM_INDEX_NAME}:
                zf.write(root / name, arcname=f"{RELEASE_ID}/{name}")
        binding = {"release_id": RELEASE_ID, "reviewed_commit_sha": commit,
                   "release_archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
                   "release_manifest_sha256": hashlib.sha256((root / MANIFEST_NAME).read_bytes()).hexdigest(),
                   "release_file_index_sha256": manifest["checksum_file_sha256"]}
        self.assertEqual(check_release(root, archive, commit, binding)["release_id"], RELEASE_ID)
        extra = root / "tests/extra.py"
        extra.write_bytes(b"unexpected")
        with self.assertRaisesRegex(ValueError, "exact inventory"):
            check_release(root, archive, commit, binding)
        extra.unlink()
        (root / "scripts/run_phase64_assessment.py").write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError, "differs"):
            check_release(root, archive, commit, binding)

    def test_pinned_approval_and_quotas(self):
        config, plan, _, ids, quotas = load_contract()
        self.assertEqual((plan.fold_id, len(config["feature_allowlist"]), len(config["excluded_features"])),
                         (FOLD_ID, 66, 16))
        self.assertEqual(quotas, {"LDAP": 3570, "MSSQL": 1309, "NetBIOS": 6819, "Portmap": 349})
        with self.assertRaises(ValueError):
            FitAssessment(20_001)
        relative = Path(ids["config"]["path"])
        p = self.temp / relative
        p.parent.mkdir(parents=True)
        p.write_text("{}")
        with self.assertRaisesRegex(ValueError, "unapproved config"):
            load_contract(self.temp)

    @unittest.skipUnless(importlib.util.find_spec("matplotlib"), "optional plotting dependency")
    def test_synthetic_plot_keeps_provenance_and_refuses_overwrite(self):
        source = self.collect("plot-input")
        out = self.temp / "figure"
        command = [sys.executable, "-B", str(ROOT / "scripts/plot_phase64_assessment.py"),
                   "--input", str(source), "--output", str(out)]
        subprocess.run(command, check=True, capture_output=True)
        self.assertEqual(len(list(out.glob("synthetic_candidate_validity.*"))), 3)
        provenance = json.loads((out / "figure_provenance.json").read_text())
        self.assertEqual(provenance["scope"], "synthetic_only")
        self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
