import unittest
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports/dataset/phase6/real_audit_analysis_20261218_001"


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


if __name__ == "__main__":
    unittest.main()
