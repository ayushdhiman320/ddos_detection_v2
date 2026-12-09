# Phase 6.3 — Synthetic benchmark acceptance and real-audit preparation checkpoint

Date: 2026-12-09. Decision: D056. Full benchmark interpretation: `PHASE6_SYNTHETIC_BENCHMARK_RESULTS_20261209.md`.

## Evidence

Owner-reported v5 target-HPC compatibility passed: exact Python 3.11.11/pandas 1.5.3/NumPy 1.26.4, Phase 5 84/84, Phase 6 48/48, total 132/132 in 5.666 seconds, compatibility exit 0, compile, three PBS syntax checks, disabled-runner assertion and bounded smoke runs. This claim is explicitly operator-reported; the v5 terminal transcript was not part of the supplied benchmark archive.

The supplied 9,219-byte benchmark tar archive independently matched SHA256 `1ed4f4ec5481a9e87edc6cdc0f204c8d817765425816be0a97b96cb6fcc69f85`. Its six required JSON/CSV files matched the archived members byte-for-byte. All four worker files matched summary JSON; 116 summary CSV scalar measurements reconciled; the application log's four workload records matched worker status/rows/time/RSS; scheduler accounting showed F/exit 0 and the application completion marker was present. `Stageout_status=1` is unexplained. Scheduler start/finish timestamps differ from application events by about 11–12 minutes although both elapsed counters are 175 seconds.

At 100,000 synthetic rows the integrated adapter streamed 7,451.76 unique synthetic rows/s, took 13.420 seconds streaming plus 62.581 seconds statistical finalization, and recorded 1.075 GiB worker peak RSS. The total 84.326 seconds includes generation/preparation and serialization. Largest attack/descriptive states reached their caps; natural sampling stayed below 100,000 and the largest MI raw-label state was 14,000/16,830. Two seeds produced equal realized synthetic sample sizes. No result is a real-data runtime or resource guarantee. The legacy `collection_wall_including_finalize_seconds` has inconsistent mode semantics; derived comparisons use source-stream and statistical-finalization fields. Full tables and limitations are in the formal report.

## Verification of frozen inputs and adapter code

The project loaders accepted the two D040 frozen manifests and independently verified both JSON support references against the hashed Phase 5 support CSV. All four inner-fit/validation assigned, eligible, excluded, BENIGN/ATTACK and raw-label counts reconcile. Seven-file November source count is 20,364,525 from the saved Phase 5 scan summary, not a new scan. Both local accepted artifacts passed integrity/provenance checks. Fold 2 artifact: `artifacts/preprocessing/protocol_a/fold-2/fold2_preprocessing_50426.mgmt01/preprocessing_artifact.json`, SHA256 `ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1`; manifest and feature/config/schema/interval/containment fingerprints match. Fold 1 artifact is documented by hash but supplies no MI values. Expected HPC path mirrors the verified project-relative path but has not been checked remotely during this turn.

Code review (without opening source data) confirms: exact seven-November-file allowlist; Dec path rejection; only frozen Protocol A Fold 1/Fold 2 plans; exact normalized header schema validation plus artifact schema fingerprint comparison; source size/mtime snapshots; independent fold references; fit-only statistics/samples; Fold 1 descriptive/no MI; Fold 2 MI with both seeds and verified existing medians; validation/outer support routing without feature-statistic/sampling/MI access; immutable aggregate-only reports; closed code gate. No medians were refit, and no source preflight was run.

## Visualization and accepted resources

Six synthetic-only figures were rendered from verified outputs and indexed. Backing CSVs, captions and evidence hashes/provenance are under `reports/figures/data/20261209_phase6_3_synthetic_benchmark_51193_001/`; figures are in `reports/figures/phase6_feature_engineering/20261209_phase6_3_synthetic_benchmark_51193_001/`. Original HPC logs/archive are locally preserved but ignored and not committed.

Accepted for future preparation: workq, 1 CPU, 8 GiB, 08:00:00, no GPU, chunk 20,000, Python 3.11.11/pandas 1.5.3/NumPy 1.26.4. This is not a real-input guarantee.

## Status and remaining gates

The final preparation archive contains the closed-gate source. It is not itself an authorization to run. No owner authorization is complete. The local draft says `owner_approved: false`. No qsub, real quota/dataset preflight, source CSV read, December access, Fold 3 statistics, feature selection or training occurred.

Before a future run: transfer and verify v6, perform its target-HPC compatibility check; obtain explicit run-specific owner approval binding the reviewed enabled commit/archive SHA, artifact SHA, exact source list, exact absolute paths and expiry; separately review the one-line code-gate activation and create a new immutable enabled release; confirm the expected remote Fold 2 artifact path/hash; run fail-closed storage preflight with current Lustre and filesystem values; then consider submission under the updated release. The v6 archive gate remains false. See `runbooks/phase6_3_real_audit_preparation_runbook_20261209.md`.

## Release verification and transfer identity

The isolated v6 ZIP contains 130 files (1,100,675 bytes); SHA256 is `f66f80c8f1b1bcee68c4266b17d9dac4273673202dae894485205fa3dfcfe352`, recorded in the adjacent `.sha256` sidecar. ZIP CRC and allowlist validation passed. A fresh extraction ran 132 tests successfully (Phase 5=84, Phase 6=48), compileall passed, and `--assert-disabled` passed without inspecting paths. Local compatibility probe exit 2 reflects Windows versions Python 3.14.6/pandas 3.1.2/NumPy 2.5.5 rather than pinned target versions; this is not HPC compatibility evidence. Local PBS syntax validation was unavailable: Git Bash failed to initialize its MSYS runtime and WSL returned access denied. The pinned HPC v6 compatibility and three PBS syntax checks remain pending. The downloaded owner authorization record is a private local draft with `owner_approved=false`; no gate was activated.
