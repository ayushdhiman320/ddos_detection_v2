"""Generated fixtures for the unfrozen Representation B contract."""
from __future__ import annotations

from contextlib import redirect_stderr
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from io import StringIO
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

import run_phase66_synthetic as runner
from ddos_detection_v2.data import phase66_representation as b
from ddos_detection_v2.data.containment import CONTAINMENT_POLICY_SHA256, CONTAINMENT_POLICY_VERSION, fingerprint_intervals
from ddos_detection_v2.data.phase64_features import LogScale, estimate_scale, evaluate
from ddos_detection_v2.data.pipeline import iter_prepared_rows
from ddos_detection_v2.data.preprocessing import PreparedRow, fit_preprocessor


class RepresentationBTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract = b.load_contract(runner.ROOT)
        cls.plan = runner.load_fixture_plan()
        cls.temp = tempfile.TemporaryDirectory(prefix="phase66-test-")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name).resolve()
        cls.results = cls.root / "fixture_standard"
        cls.result = runner.run_generated(cls.results, rows=520, chunk_size=11)
        cls.path = cls.results / "preprocessing_b.json"
        cls.doc = json.loads(cls.path.read_bytes())
        cls.inventory = cls.doc["source_inventory_sha256"]

    def fixture_rows(self, fit_n=100, held_extreme=1e9):
        normal = {key: 1.0 for key in self.contract.input_order}
        normal.update({"Init_Win_bytes_forward": -1.0, "Init_Win_bytes_backward": -1.0})
        shared = {
            "fold_id": self.plan.fold_id, "split_manifest_id": self.plan.manifest_id,
            "split_intervals_sha256": fingerprint_intervals(self.plan),
            "eligibility_policy_sha256": CONTAINMENT_POLICY_SHA256,
            "source_relative_path": "CSV-03-11/03-11/LDAP.csv",
        }
        for i in range(fit_n + 3):
            part = "inner_fit" if i < fit_n + 1 else ("inner_validation" if i == fit_n + 1 else "embargo")
            eligible = i != fit_n and part != "embargo"
            x = float(i + 1) if i < fit_n else held_extreme
            target = i % 2
            yield PreparedRow({**normal, "Flow Duration": x, "Total Fwd Packets": float(i + 1)},
                              "LDAP" if target else "BENIGN", target, part, {},
                              {**shared, "assigned_partition": part, "source_row_number": i + 2},
                              eligible, "eligible" if eligible else "fixture_exclusion", CONTAINMENT_POLICY_VERSION)

    def fit_rows(self, rows, model="Logistic Regression"):
        return b._fit_generated(self.contract, self.plan, model, rows, self.inventory)

    def load(self, path=None, plan=None, model="Logistic Regression", inventory=None):
        return b._load_artifact(path or self.path, self.contract, plan or self.plan, model,
                                inventory or self.inventory)

    def modified_artifact(self, name, update, *, rehash_state=False):
        doc = deepcopy(self.doc)
        update(doc)
        if rehash_state:
            doc["fit_state_sha256"] = b.sha256(b._json_bytes(doc["fit_state"]))
        return b._save_new_artifact(self.root / name, doc)

    def test_exact_schema_actions_and_baseline_unchanged(self):
        proposal = self.contract.proposal
        self.assertEqual(len(self.contract.input_order), 66)
        self.assertEqual(len(self.contract.output_order), 59)
        omitted = set(self.contract.input_order) - set(self.contract.output_order) - {"Flow Duration"}
        self.assertEqual(omitted, {
            "Subflow Fwd Packets", "Subflow Bwd Packets", "Subflow Fwd Bytes", "Subflow Bwd Bytes",
            "Avg Fwd Segment Size", "Avg Bwd Segment Size", "Packet Length Variance",
        })
        self.assertEqual(self.contract.output_order[3], "LOG-DURATION")
        self.assertEqual(set(self.contract.output_order) - set(self.contract.input_order), {"LOG-DURATION"})
        self.assertEqual(proposal["source_exclusions"], self.contract.baseline["excluded_features"])
        self.assertEqual(len(proposal["source_exclusions"]), 16)
        self.assertFalse(proposal["operationally_frozen"] or proposal["real_execution_enabled"])

    def test_zero_missing_bad_inputs_sentinel_and_overflow(self):
        row = next(self.fixture_rows())
        scale = LogScale("LOG-DURATION", self.plan.fold_id, 20261205, 100, 100, 1e-310)
        b._check_scale(scale, self.contract, self.plan)
        for val in (None, -1.0, math.nan, math.inf, -math.inf, 0.0, 1e308):
            with self.subTest(value=val):
                original = replace(row, values={**row.values, "Flow Duration": val})
                transformed = b._project(original, self.contract, scale)
                y = transformed.values["LOG-DURATION"]
                if val is None or not math.isfinite(val) or val < 0:
                    self.assertIsNone(y)
                else:
                    ref = evaluate("LOG-DURATION", {"Flow Duration": [val]}, fold_id=self.plan.fold_id, scale=scale)
                    self.assertTrue(math.isfinite(y))
                    self.assertAlmostEqual(y, float(ref.values[0]))
                self.assertIs(original.values["Flow Duration"], val)
                self.assertEqual(transformed.values["Init_Win_bytes_backward"], -1)
                self.assertIs(original.metadata, transformed.metadata)
        with self.assertRaisesRegex(ValueError, "order"):
            b._project(replace(row, values=dict(reversed(list(row.values.items())))), self.contract, scale)

    def test_real_routing_rules_before_synthetic_projection(self):
        folder = self.root / "routing"
        paths = runner._write_fixture(folder, self.contract, self.plan, 520)
        rows = list(iter_prepared_rows(folder, self.contract.baseline, self.plan, chunk_size=7, only_paths=list(paths)))
        self.assertEqual(len(rows), 520)
        in_fit = [r for r in rows if r.partition == "inner_fit" and r.eligible]
        self.assertEqual(len(in_fit), 156)
        zero = next(r for r in in_fit if r.values["Flow Duration"] == 0)
        self.assertIsNone(zero.values["Flow Bytes/s"])
        self.assertIsNone(zero.values["Flow Packets/s"])
        scale = LogScale("LOG-DURATION", self.plan.fold_id, 20261205, 100, 100, 1.0)
        projected = b._project(zero, self.contract, scale)
        self.assertEqual(projected.values["LOG-DURATION"], 0)
        self.assertIsNone(projected.values["Flow Bytes/s"])
        self.assertEqual(zero.values["Flow Duration"], 0)
        self.assertTrue(any(r.partition == "embargo" and not r.eligible for r in rows))
        self.assertTrue(any(r.exclusion_reason == "invalid_duration" for r in rows))
        self.assertTrue(any("exclusive_end" in r.exclusion_reason for r in rows))
        self.assertTrue(any(r.partition == "inner_validation" and r.eligible for r in rows))
        wrong_inventory = folder / "CSV-01-12"
        wrong_inventory.mkdir()
        foreign = wrong_inventory / "December.csv"
        foreign.write_text("not a permitted November input\n", encoding="ascii")
        with self.assertRaisesRegex(ValueError, "outside the approved"):
            list(iter_prepared_rows(folder, self.contract.baseline, self.plan, only_paths=[foreign]))
        bad_plan = replace(self.plan, outer_cutoff_utc=self.plan.outer_cutoff_utc + timedelta(minutes=1))
        with self.assertRaisesRegex(ValueError, "outer Protocol A boundary"):
            list(iter_prepared_rows(folder, self.contract.baseline, bad_plan))

    def test_positive_threshold_and_fit_only_support(self):
        with self.assertRaisesRegex(ValueError, "defer this fold"):
            self.fit_rows(lambda: self.fixture_rows(99))
        doc = self.fit_rows(lambda: self.fixture_rows(100))
        altered = self.fit_rows(lambda: self.fixture_rows(100, held_extreme=3e12))
        self.assertEqual(doc, altered)
        self.assertEqual(doc["fit_state"]["fit_row_count"], 100)
        self.assertEqual(doc["log_scale_samples"][0]["estimate"]["value"], 50.5)

    def test_invalid_or_foreign_scale_refused(self):
        args = LogScale("LOG-DURATION", self.plan.fold_id, 20261205, 100, 100, 1.0)
        for value in (0.0, -1.0, math.inf, math.nan, None):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "scale unavailable or invalid"):
                b._check_scale(replace(args, value=value), self.contract, self.plan)
        for changed in (replace(args, fold_id="wrong-fold"), replace(args, seed=20261206)):
            with self.assertRaisesRegex(ValueError, "scale scope"):
                b._check_scale(changed, self.contract, self.plan)

    def test_diagnostic_seed_never_used_to_transform_fit(self):
        expected = self.fit_rows(self.fixture_rows)

        def changed_diagnostic(candidate, data, fold, seed):
            scale = estimate_scale(candidate, data, fold, seed)
            return replace(scale, value=900.) if seed == 20261206 else scale

        with patch.object(b, "estimate_scale", side_effect=changed_diagnostic):
            alternate = self.fit_rows(self.fixture_rows)
        self.assertNotEqual(alternate["log_scale_samples"][1]["estimate"]["value"],
                            expected["log_scale_samples"][1]["estimate"]["value"])
        self.assertEqual(alternate["fit_state"], expected["fit_state"])
        with patch.object(b, "estimate_scale", side_effect=lambda candidate, data, fold, seed:
                          replace(changed_diagnostic(candidate, data, fold, seed), value=None)
                          if seed == 20261206 else changed_diagnostic(candidate, data, fold, seed)):
            deferred = self.fit_rows(self.fixture_rows)
        self.assertIsNone(deferred["log_scale_samples"][1]["estimate"]["value"])
        self.assertEqual(deferred["fit_state"], expected["fit_state"])

    def test_chunk_and_file_argument_order_determinism(self):
        original = runner._write_fixture

        def reversed_paths(*args):
            return tuple(reversed(original(*args)))

        with patch.object(runner, "_write_fixture", side_effect=reversed_paths):
            comparison = runner.run_generated(self.root / "deterministic", rows=520, chunk_size=163)
        self.assertEqual(comparison["artifact_sha256"], self.result["artifact_sha256"])

    def test_model_profiles_and_round_trip(self):
        doc, state, scale = self.load()
        self.assertEqual(doc, self.doc)
        self.assertEqual(state.scaler_kind, "standard")
        row = next(self.fixture_rows())
        output = b._transform_generated(row, self.contract, self.plan, state, scale)
        approved = b._fit_generated(self.contract, self.plan, "Random Forest", self.fixture_rows, self.inventory)
        path = b._save_new_artifact(self.root / "none", approved)
        _, none, fitted_scale = self.load(path, model="Random Forest")
        self.assertEqual(none.scaler_kind, "none")
        self.assertEqual(b._transform_generated(row, self.contract, self.plan, none, fitted_scale)[-10],
                         b._project(row, self.contract, fitted_scale).values[self.contract.output_order[-10]])
        np.testing.assert_array_equal(output, b._transform_generated(row, self.contract, self.plan, self.load()[1], scale))
        for wrong in ("Random Forest", "XGBoost", "BiLSTM"):
            with self.assertRaisesRegex(ValueError, "profile differs"):
                self.load(model=wrong)
        with self.assertRaisesRegex(ValueError, "unsupported"):
            self.fit_rows(self.fixture_rows, "unapproved")

    def test_shape_fold_inventory_and_malformed_state_rejection(self):
        with self.assertRaisesRegex(ValueError, "fold"):
            self.load(plan=replace(self.plan, fold_id="wrong_fold"))
        with self.assertRaisesRegex(ValueError, "source"):
            self.load(inventory="1" * 64)
        with self.assertRaisesRegex(ValueError, "representation"):
            self.load(self.modified_artifact("wrong_rep", lambda doc: doc.update(representation_id="A")))
        with self.assertRaisesRegex(ValueError, "identity"):
            self.load(self.modified_artifact("wrong_order",
                      lambda doc: doc["fit_state"]["feature_order"].reverse(), rehash_state=True))
        with self.assertRaisesRegex(ValueError, "parameter"):
            self.load(self.modified_artifact("missing_param", lambda doc:
                      doc["fit_state"]["imputation_values"].pop("LOG-DURATION"), rehash_state=True))
        with self.assertRaisesRegex(ValueError, "fitted state checksum"):
            self.load(self.modified_artifact("bad_state_digest", lambda doc: doc.update(fit_state_sha256="0"*64)))
        with self.assertRaisesRegex(ValueError, "eligibility inventory"):
            self.load(self.modified_artifact("bad_eligibility", lambda doc:
                      doc["fit_state"]["eligibility_report"].update(aggregate_sha256="0"*64), rehash_state=True))
        _, state, scale = self.load()
        row = next(self.fixture_rows())
        with self.assertRaisesRegex(ValueError, "row eligibility"):
            b._transform_generated(replace(row, metadata={**row.metadata, "fold_id": "wrong"}),
                                   self.contract, self.plan, state, scale)

    def test_checksum_incomplete_bundle_and_no_overwrite(self):
        directory = self.root / "immutable"
        artifact = b._save_new_artifact(directory, self.doc)
        with self.assertRaises(FileExistsError):
            b._save_new_artifact(directory, self.doc)
        payload = artifact.read_bytes()
        artifact.write_bytes(payload + b" ")
        with self.assertRaisesRegex(ValueError, "file checksum"):
            self.load(artifact)
        artifact.write_bytes(payload)
        artifact.with_suffix(".json.sha256").unlink()
        with self.assertRaisesRegex(ValueError, "invalid or incompatible"):
            self.load(artifact)
        with self.assertRaises(FileExistsError):
            runner.run_generated(self.results, rows=520)

    def test_A_fitter_compatibility(self):
        state = fit_preprocessor(self.fixture_rows, protocol_id="protocol_a_binary",
                                 config_version=self.contract.baseline["config_version"], split_manifest_id=self.plan.manifest_id,
                                 feature_order=list(self.contract.input_order), split_plan=self.plan)
        self.assertEqual(len(state.feature_order), 66)
        self.assertEqual(state.imputation_values["Flow Duration"], 50.5)
        self.assertEqual(state.imputation_values["Init_Win_bytes_forward"], -1.0)
        with self.assertRaisesRegex(ValueError, "identity"):
            a = self.modified_artifact("baseline_state", lambda doc: doc.update(fit_state=state.to_dict()), rehash_state=True)
            self.load(a)

    def test_approximate_imputation_is_preserved(self):
        doc = self.fit_rows(lambda: self.fixture_rows(25001), model="XGBoost")
        methods = doc["fit_state"]["imputation_methods"]
        self.assertTrue(all(not method["exact"] and method["sample_values_used"] == 25000
                            and method["seed"] == 20261202 for method in methods.values()))
        self.assertEqual(doc["log_scale_samples"][0]["estimate"]["sample_n"], 25001)

    def test_real_gate_before_file_access_and_config_tamper(self):
        with patch.object(runner, "run_generated") as generated, redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            runner.main(["--real-data", "--output-dir", str(self.root / "must_not_exist")])
        generated.assert_not_called()
        self.assertFalse((self.root / "must_not_exist").exists())
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            runner.main(["--synthetic", "--dataset-root", "not-allowed", "--output-dir", str(self.root / "no")])
        fake = self.root / "fake_checkout" / b.CONFIG_PATH
        fake.parent.mkdir(parents=True)
        config = {**self.contract.proposal, "real_execution_enabled": True, "operationally_frozen": True}
        fake.write_text(json.dumps(config), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "pinned document mismatch"):
            b.load_contract(self.root / "fake_checkout")


if __name__ == "__main__":
    unittest.main()
