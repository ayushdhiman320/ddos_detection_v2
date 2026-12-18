# Phase 6.3 real audit analysis figures

All plots read only downloaded Fold 1/Fold 2 aggregates and use Matplotlib Agg. PNGs are 300 DPI; PDFs are vector. No source CSV, row-level observation, December output or Fold 3 statistical output was used.

1. **Fit quality summary** (`phase6_3_fit_quality_summary`): exact all-fit missing-cell percentages, number of natural-sample features with zero sample IQR by seed, and eligible zero-duration fit rows. IQR is sample-only; Fold 1 zero-duration count is small relative to Fold 2 on the common axis.
2. **Fold 2 MI screening** (`phase6_3_fold2_mi_screen`): top 20 adjusted univariate MI values across two balanced fit-only seeds, in nats. Ranks are not selections.
3. **Fold 2 BENIGN Spearman matrix** (`phase6_3_fold2_benign_spearman`): seed-20261205 class-conditional matrix for the 62 numeric-scope features. Undefined entries remain blank/NaN.
4. **Fold 2 ATTACK Spearman matrix** (`phase6_3_fold2_attack_spearman`): same scope for ATTACK. Constant-rank undefined pairs remain blank, not zero.
5. **HPC per-file throughput** (`phase6_3_hpc_per_file_throughput`): logged file row count divided by per-file progress time. Descriptive rates only.

Not rendered: histograms/KDEs/violins (raw rows are unavailable), redundant heatmaps for both seeds, standalone raw-adjusted MI delta and rank scatter (tables retain those values), a separate support-flow chart, or synthetic-versus-real speed chart (workloads differ too much for a useful direct comparison). Numerical values and provenance are retained alongside the figures.
