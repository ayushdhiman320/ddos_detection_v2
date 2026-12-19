# Phase 6.3 corrected figure captions

- **Fit quality.** Exact missing-cell proportions and zero-duration counts, with separately sampled zero-IQR indicators. The Phase 6 flag measures Q25 = Q75 in the pre-imputation natural sample. Backing data: fold_summary.csv.
- **Fold 2 MI.** Top adjusted fit-only MI scores across the two balanced seeds. Scores are descriptive. Backing data: fold2_fit_only_mi_all_seeds.csv.
- **Fold 2 BENIGN and ATTACK Spearman.** Signed pairwise finite rank correlations for seed 20261205, all 62 numeric inputs in config order. Gray is undefined. Measured zero is at the color scale midpoint. The diagonal is a guide where a feature has a measured pair. The minimum finite pair support is 100. Backing data: the two Spearman matrices and fold2_spearman_strong_pair_seed_evidence.csv.
- **Throughput.** Rows divided by transcribed reported per-file elapsed seconds. Backing data: hpc_per_file_performance.csv. Timing scope differs from the end-to-end total.

All five figures use saved aggregates. See analysis_provenance.json for hashes and versions.
