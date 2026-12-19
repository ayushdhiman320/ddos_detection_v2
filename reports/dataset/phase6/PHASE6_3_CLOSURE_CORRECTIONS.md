# Phase 6.3 aggregate analysis closure corrections

D062 records final owner acceptance and closure of Phase 6.3 at the subsequent correction checkpoint. The owner had provisionally accepted the real V8 results reviewed at `64acd81f87e28c14590b84979b677b15f8984bb5`. The corrections use the same 23 downloaded report members and the same fit scope. The original download and analysis `001` are immutable. The corrected [run 002](real_audit_analysis_20261218_002/analysis_provenance.json) records the parent digest, input report digests, config and inventory digests, renderer digest, dependency versions, and hashes of all derived files. The underlying audit was not rerun.

## Corrections and measured results

| Screen at absolute rho ≥ 0.95 | Unique unordered pairs | Qualifying pair-seed observations | Pairs qualifying in both seeds |
|---|---:|---:|---:|
| BENIGN | 55 | 110 | 55 |
| ATTACK | 171 | 303 | 132 |

Both seed-20261205 heatmaps now use the same 62 numeric features in frozen feature order. Five entirely undefined ATTACK features were previously dropped from the axes. Undefined cells remain NaN and render in dark gray, distinct from the scale midpoint at zero. The accompanying strong-pair evidence includes both seeds for every pair qualifying in at least one seed, preserving the signed coefficient, pairwise finite N, seed, class, and status even for the companion seed. The integrated table separately counts unique neighbors, pair-seed observations and replicated neighbors per feature. The 54 cross-class pairs still describe threshold overlap, with no redundancy or deletion verdict.

The independent MI check reconstructs the V8 ordering by descending adjusted MI then frozen feature order on exact score ties, yielding distinct ordinal positions. Using the squared rank differences on the common feature set and the top-10 sets, it reproduces **65 common features**, **0.9994755244755245 rank Spearman**, **10 intersection**, **10 union** and **1.0 Jaccard**. The versioned JSON retains both calculations and their agreement. This rechecks ranking and sensitivity from exported scores, not raw-observation MI estimation.

The exact unique missing-row union is unavailable. In Fold 2 eligible fit, both rate columns are missing on the same 227,217 zero-duration records, and the 17 masked backward-header values may overlap that set. The union bound is **227,217–227,234**. The 454,451 figure counts missing cells.

## Zero-IQR interpretation

The Phase 5 fit wrapper selected standard scaling. `preprocessing.py` computes moments in that branch and emits `zero_variance`. Its optional robust branch uses an independently seeded uniform row reservoir, capped at 25,000 by default, to calculate quartiles after median imputation. Only that branch emits `zero_iqr`. The fit report builds `zero_iqr_features` from those scaler flags. An empty list in the accepted standard-scaler fit does not establish that any quartile test was performed. The Phase 5 approximate median reservoir is a separate computation.

Phase 6 reports coincident Q25 and Q75 among finite pre-imputation observations in each natural bottom-k sample, a Fold 1 fit census and up to 100,000 Fold 2 fit rows per seed. The counts are 17 and 52 respectively in each seed. Sampling, finite-value populations, and imputation differ from the optional Phase 5 robust diagnostic. They do not establish a precise cause for any observed difference. The outputs do not support replacing the Phase 5 result with a full-population quartile claim.

## Reproduce the checks

From the repository root with pandas, NumPy and Matplotlib, use the previously downloaded **aggregate** evidence and a new run ID:

```powershell
$env:PYTHONPATH = 'src'
python -B scripts/analyze_phase6_real_audit_results.py --input hpc/results/phase6/reports/dataset/phase6/phase6_audit_fold12_20261217_v8_001 --output reports/dataset/phase6/real_audit_analysis_reproduction_001
python -B -m unittest discover -s tests/data_pipeline -q
python -B -m unittest discover -s tests/phase6 -q
python -B -m unittest discover -s tests/analysis -q
```

Successful regeneration returns exit 0. Input hash, support, feature-order, correlation and MI checks fail on mismatches. Repeating the same output directory fails instead of overwriting it. The analysis tests check committed outputs, including provenance digests, matrix dimensions and undefined cells, per-seed evidence counts, missing bounds and global figure index integrity. They run separately from the exact-count Phase 6 release suite and require no private inputs. Regenerated PDF bytes may differ because of rendering metadata.

Checkpoint verification on the local plotting environment passed 84 data-pipeline, 77 Phase 6 release, and 8 aggregate-analysis tests (169 total). This run establishes local behavior only.

The earlier independent review checked archive and extracted-member identity, the supplied scheduler and application records, and the Fold 2 artifact bytes and identities. Repeating archive-level or operator checks requires privately supplied archive, logs or artifact. Current regeneration checks all expected member digests against the original analysis and independently reconciles counts against frozen references. It does not establish operator authorization authenticity, source metadata stability on HPC, scheduler causation, or exporter semantics. The stageout flag, startup failure and clock discrepancy remain unresolved.

Five corrected figures were inspected at full size and registered as pilot with repository-relative paths, numeric backing and captions. The original five are marked superseded. The global index was normalized to its documented vocabulary, and six stale paths for two historical chart entries were repaired by pointing to existing files. Dense 62-feature heatmaps are intended for full-size or vector inspection.

## Next decision

Review the [Phase 6.4 design](PHASE6_4_FEATURE_ENGINEERING_DESIGN.md) and [proposed assessment](PHASE6_4_FIT_ONLY_ASSESSMENT_SPEC.md). Authorization covers this checkpoint only. Candidate implementation and any source traversal require separate approval. Keep the 66-feature control, Fold 1 descriptive role, Fold 2-only decision policy, Fold 3 and December locks, and all experiment and deployment gates.
