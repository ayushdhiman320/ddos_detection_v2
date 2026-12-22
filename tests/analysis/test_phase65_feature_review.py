"""Check the Phase 6.5 aggregate review without any private or source data."""
import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "scripts/prepare_phase65_feature_review.py"
MODULE = importlib.util.spec_from_file_location("phase65_review_builder", SOURCE)
builder = importlib.util.module_from_spec(MODULE)
MODULE.loader.exec_module(builder)
OUTPUT = ROOT / "reports/dataset/phase6/phase65_fold2_review_001"


class Phase65ReviewTests(unittest.TestCase):
    def test_reproduces_published_tables_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "new_review"
            self.assertEqual(builder.build(output), (66, 59))
            for path in output.iterdir():
                self.assertEqual(path.read_bytes(), (OUTPUT / path.name).read_bytes(), path.name)
            with self.assertRaises(FileExistsError):
                builder.build(output)

    def test_reference_order_proposal_guards_and_actions(self):
        spec = json.loads((OUTPUT / "proposed_representation_v1.json").read_bytes())
        config = json.loads(builder.CONFIG.read_bytes())
        a = spec["reference_A"]
        b = spec["proposal_B"]
        self.assertEqual(a["features"], config["feature_allowlist"])
        self.assertEqual(a["preserved_exclusions"], config["excluded_features"])
        self.assertEqual(len(set(a["preserved_exclusions"])), 16)
        self.assertEqual([r["baseline_feature"] for r in spec["decision_rows"]], a["features"])
        self.assertEqual([r["output_feature"] for r in spec["decision_rows"] if r["output_feature"]], b["features"])
        self.assertEqual([r["output_position_in_B"] for r in spec["decision_rows"] if r["output_feature"]],
                         list(range(1, 60)))
        self.assertEqual(b["features"][a["features"].index("Flow Duration")], "LOG-DURATION")
        self.assertEqual(len(set(b["proposed_omissions"])), 7)
        self.assertEqual(b["proposed_appends"], [])
        self.assertFalse(spec["approved"] or spec["frozen"] or spec["executable"])
        self.assertFalse(spec["reuse_phase5_artifacts_for_B"])
        self.assertEqual(spec["holdout_policy"]["fold3_feature_statistics"], "locked")
        self.assertEqual(spec["holdout_policy"]["december"], "locked")
        self.assertEqual(spec["experiment_budget"], {"core": 14, "optional": 2, "new_configurations_authorized": 0})

    def test_pairs_and_unmeasured_mi_remain_explicit(self):
        with (OUTPUT / "redundancy_group_evidence.csv").open(encoding="utf-8", newline="") as file:
            groups = list(csv.DictReader(file))
        self.assertEqual(len(groups), 7)
        self.assertTrue(all(row["rowwise_identity_established"] == "False" for row in groups))
        self.assertTrue(all(row["all_four_abs_rho_ge_0999"] == "True" for row in groups))
        with (OUTPUT / "baseline_feature_evidence.csv").open(encoding="utf-8", newline="") as file:
            rows = {r["baseline_feature"]: r for r in csv.DictReader(file)}
        self.assertEqual(len(rows), 66)
        self.assertEqual(rows["Inbound"]["mi_status"], "not_screened_unverified_semantics")
        self.assertEqual(rows["Inbound"]["mi_adjusted_mi_nats_20261205"], "")
        self.assertEqual(rows["Flow Bytes/s"]["raw::BENIGN_missing_n"], "138")
        self.assertEqual(rows["Flow Packets/s"]["ATTACK_missing_n"], "227079")

    def test_portable_byte_check_rejects_value_edits(self):
        data = builder.capture(builder.CONFIG, {}, builder.CONFIG_SHA)
        self.assertEqual(builder.sha(data), builder.CONFIG_SHA)
        with self.assertRaisesRegex(ValueError, "Evidence digest mismatch"):
            builder.capture(builder.CONFIG, {}, "0" * 64)


if __name__ == "__main__":
    unittest.main()
