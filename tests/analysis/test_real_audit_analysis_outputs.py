import unittest
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports/dataset/phase6/real_audit_analysis_20261218_002"
sys.path.insert(0, str(ROOT / "scripts"))
from analyze_phase6_real_audit_results import verify_mi


class RealAuditAnalysisOutputTests(unittest.TestCase):
    def test_integrated_table_preserves_full_ordered_baseline(self):
        d = pd.read_csv(OUT / "provisional_66_feature_evidence.csv")
        self.assertEqual(len(d), 66)
        self.assertEqual(d.feature_index.tolist(), list(range(1, 67)))
        self.assertEqual(d.feature.nunique(), 66)
        self.assertTrue(d.provisional_investigation_recommendation.notna().all())

    def test_fold_support_and_quality_totals(self):
        d = pd.read_csv(OUT / "fold_summary.csv").set_index("fold")
        self.assertEqual(int(d.loc["Fold 1", "inner_fit_rows"]), 5144)
        self.assertEqual(int(d.loc["Fold 2", "inner_fit_rows"]), 6473810)
        self.assertEqual(int(d.loc["Fold 2", "missing_cells"]), 454451)
        self.assertTrue(d.support_conservation_all_match.astype(bool).all())
        self.assertEqual(int(d.loc["Fold 1", "all_source_rows_each_fold_overlap_do_not_sum"]), 20364525)
        self.assertEqual(int(d.loc["Fold 2", "all_source_rows_each_fold_overlap_do_not_sum"]), 20364525)
        support = pd.read_csv(OUT / "partition_support_conservation.csv")
        self.assertTrue(support.assignment_conserves.astype(bool).all())
        self.assertEqual(int(support.query("fold == 'Fold 2' and partition == 'inner_validation'").iloc[0].excluded), 663)
        exclusions = pd.read_csv(OUT / "containment_exclusions_by_reason.csv")
        self.assertEqual(int(exclusions.query("fold == 'Fold 2' and partition == 'inner_validation'").rows.sum()), 663)

    def test_mi_seed_sensitivity_is_reproducible(self):
        d = pd.read_csv(OUT / "fold2_mi_rank_comparison.csv")
        self.assertEqual(len(d), 65)
        corr = np.corrcoef(d.rank_seed_20261205.to_numpy(), d.rank_seed_20261206.to_numpy())[0, 1]
        self.assertAlmostEqual(corr, 0.9994755244755245, places=12)
        top1 = set(d.nsmallest(10, "rank_seed_20261205").feature)
        top2 = set(d.nsmallest(10, "rank_seed_20261206").feature)
        self.assertEqual((len(top1 & top2), len(top1 | top2)), (10, 10))

    def test_high_correlation_pair_table_keys_are_unique(self):
        d = pd.read_csv(OUT / "fold2_spearman_high_correlation_pairs.csv")
        self.assertFalse(d.duplicated(["binary_class", "pair"]).any())
        summary = pd.read_csv(OUT / "fold2_spearman_high_correlation_summary.csv").set_index("binary_class")
        self.assertEqual(int(summary.loc["BENIGN", "unique_pairs"]), 55)
        self.assertEqual(int(summary.loc["ATTACK", "unique_pairs"]), 171)
        self.assertEqual(summary.qualifying_pair_seed_observations.to_dict(), {"BENIGN": 110, "ATTACK": 303})
        seeds = pd.read_csv(OUT / "fold2_spearman_strong_pair_seed_evidence.csv")
        self.assertFalse(seeds.duplicated(["pair", "binary_class", "seed"]).any())
        self.assertTrue(seeds.groupby(["pair", "binary_class"]).size().eq(2).all())
        qualifies = seeds.status.eq("measured") & seeds.spearman_rho.abs().ge(.95)
        self.assertEqual(seeds[qualifies].groupby("binary_class").size().to_dict(), {"BENIGN": 110, "ATTACK": 303})
        self.assertTrue(seeds.loc[seeds.status.eq("measured"), "pairwise_valid_n"].ge(100).all())
        self.assertTrue(seeds.loc[~seeds.status.eq("measured"), "spearman_rho"].isna().all())
        evidence = pd.read_csv(OUT / "provisional_66_feature_evidence.csv")
        for cls, counts in {"benign": (55, 110, 55), "attack": (171, 303, 132)}.items():
            for field, total in zip(("unique_pairs", "pair_seed_observations", "pairs_replicated_both_seeds"), counts):
                self.assertEqual(evidence[f"{cls}_abs_rho_ge_095_{field}"].sum(), 2 * total)

    def test_matrices_keep_undefined_features(self):
        config = json.loads((ROOT / "configs/data/protocol_a_binary.json").read_text(encoding="utf-8"))
        order = [name for name in config["feature_allowlist"]
                 if name not in {"Source Port", "Destination Port", "Protocol", "Inbound"}]
        for cls, undefined in (("benign", 0), ("attack", 5)):
            d = pd.read_csv(OUT / f"fold2_{cls}_spearman_matrix.csv", index_col=0)
            self.assertEqual(d.shape, (62, 62))
            self.assertEqual(d.index.tolist(), order)
            self.assertEqual(d.columns.tolist(), order)
            self.assertEqual(d.isna().all(axis=1).sum(), undefined)
            np.testing.assert_allclose(d, d.T, equal_nan=True)

    def test_independent_mi_calculation_and_tie_rejection(self):
        artifact = json.loads((OUT / "fold2_mi_seed_sensitivity.json").read_text())
        mi = pd.read_csv(OUT / "fold2_fit_only_mi_all_seeds.csv")
        config = json.loads((ROOT / "configs/data/protocol_a_binary.json").read_text(encoding="utf-8"))
        order = [name for name in config["feature_allowlist"] if name != "Inbound"]
        result = verify_mi(mi, order, artifact["original"])
        self.assertEqual(result, artifact)
        tie = mi[(mi.seed == 20261205) & mi.adjusted_mi_nats.duplicated(keep=False)]
        tied = next(frame for _, frame in tie.groupby("adjusted_mi_nats") if len(frame) > 1)
        a, b = tied.index[:2]
        mi.loc[[a, b], "rank"] = mi.loc[[b, a], "rank"].to_numpy()
        with self.assertRaisesRegex(ValueError, "V8 ordering"):
            verify_mi(mi, order, artifact["original"])

    def test_missing_bounds_and_output_hashes(self):
        bounds = json.loads((OUT / "fold2_missing_row_union_bounds.json").read_text())
        self.assertEqual((bounds["lower"], bounds["upper"], bounds["exact"]), (227217, 227234, None))
        provenance = json.loads((OUT / "analysis_provenance.json").read_text())
        hashed = provenance["output_sha256"]
        self.assertEqual(set(hashed), {p.relative_to(OUT).as_posix() for p in OUT.rglob("*")
                                      if p.is_file() and p.name != "analysis_provenance.json"})
        for path, expected in hashed.items():
            self.assertEqual(hashlib.sha256((OUT / path).read_bytes()).hexdigest(), expected, path)

    def test_portable_index_and_corrected_figures(self):
        index = pd.read_csv(ROOT / "reports/figures/FIGURE_INDEX.csv")
        self.assertFalse(index.figure_id.duplicated().any())
        self.assertFalse(set(index.status) - {"exploratory", "pilot", "final", "superseded"})
        for path in index.figure_file_paths.str.split(";").explode():
            self.assertIsNone(re.match(r"(?:[A-Za-z]:|/|\\)", path))
            self.assertTrue((ROOT / path).is_file(), path)
        current = index[index.experiment_or_run_id.eq("20261218_phase6_3_real_audit_analysis_002")]
        self.assertEqual(len(current), 5)
        for path in current.source_report_or_metrics_file.str.split(";").explode():
            self.assertTrue((ROOT / path).is_file(), path)


if __name__ == "__main__":
    unittest.main()
