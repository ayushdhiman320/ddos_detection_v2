# Phase 5 completed-flow support audit interpretation

**Audit:** `completed_flow_support_50289.mgmt01`  
**Scope:** Protocol A binary support only; November 3 source group; aggregate reports and execution logs.  
**Decision state:** Evidence for owner review. No split manifest or approval flag is activated by this interpretation.

## Execution and integrity

The PBS job `50289.mgmt01` finished in state `F` with exit status 0. The wrapper reports 187 seconds wall time, 184 seconds CPU time, one CPU, 136,840 KB memory and 477,592 KB virtual memory against an 8 GB allocation. The audit JSON reports 184.56 seconds elapsed, 1,022 chunks of 20,000 rows, Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4. The compute-node wrapper start is 14:33:07+05:30; the audit JSON interval is 14:33:10.215–14:36:14.775+05:30; the wrapper finish is 14:36:14+05:30 at whole-second precision. The reported elapsed values differ by 2.44 seconds. The downloaded evidence bundle has no scheduler-side start timestamp, so a scheduler-to-compute-node offset cannot be quantified. No cause is inferred for the observed timestamp or elapsed-time differences.

All eight required reports are present. The seven expected November files under `CSV-03-11/03-11` contributed 20,364,525 rows. This equals the existing November development pool (20,356,746) plus the separate outer validation tail (7,779). The reports and logs contain no December source access. Per-file byte sizes and nanosecond modification times were unchanged; `source_csvs_modified` is false. Malformed timestamps, unexpected dates, invalid durations and unknown labels are all zero. All fold row, binary-class and raw-label conservation checks pass. The support table has 360 unique `(fold_id, partition, support_type, label)` keys. Partition, disposition, boundary and support totals reconcile.

The two downloaded logs are byte-identical (3,083 bytes; SHA-256 `fa456c6a6ae03b9f0cf05d0b09b4535cefe48abd81f1ca0a045c0e9358e9f943`). They include the HPC account path, so the raw logs are not included in the repository; a redacted execution log and hash provenance are retained with the report when available. Size/mtime stability is the audit's source-integrity evidence; this is not a content checksum of the source CSVs.

## Retained support

Counts below are before → after containment. Percent excluded is relative to the assigned fit/validation population. All exclusions shown are unique boundary-crossing rows. No invalid-duration or unknown-label rows were removed.

| Fold / role | Partition | Rows | BENIGN | ATTACK | Excluded |
|---|---|---:|---:|---:|---:|
| F1 stress | Fit | 5,167 → 5,144 | 3,867 → 3,846 | 1,300 → 1,298 | 23 (0.44513%) |
| F1 stress | Validation | 5,764,656 → 5,764,646 | 6,725 → 6,717 | 5,757,931 → 5,757,929 | 10 (0.0001735%) |
| F2 primary | Fit | 6,473,835 → 6,473,810 | 12,053 → 12,047 | 6,461,782 → 6,461,763 | 25 (0.0003862%) |
| F2 primary | Validation | 5,092,330 → 5,091,667 | 3,288 → 3,275 | 5,089,042 → 5,088,392 | 663 (0.0130196%) |
| F3 primary | Fit | 14,556,097 → 14,555,464 | 16,841 → 16,830 | 14,539,256 → 14,538,634 | 633 (0.0043487%) |
| F3 primary | Validation | 4,890,238 → 4,890,145 | 5,008 → 4,922 | 4,885,230 → 4,885,223 | 93 (0.00190175%) |

Fold 1 excludes 33 rows overall (0.000572% of its 5,769,823 fit/validation rows); Fold 2 excludes 688 (0.00595% of 11,566,165); Fold 3 excludes 726 (0.003734% of 19,446,335). **Fold 1 fit is the exception to the under-0.02% partition statement: it loses 23/5,167 rows (0.44513%). The other five fit/validation partitions each lose under 0.02%.** Both binary classes remain represented in every fit and validation partition. The attack-to-benign ratio changes are small in absolute distribution terms: fit F1 0.33618→0.33749; F2 536.114→536.379; F3 863.325→863.852. Validation ratios: F1 856.198→857.217; F2 1,547.762→1,553.707; F3 975.485→992.528. **Fold 3 validation BENIGN support drops by 86/5,008 rows (1.717%, leaving 4,922).** This larger proportional loss in the smaller class remains visible even though only 93/4,890,238 total validation rows are excluded.

These are fold-specific assignment counts. Rolling-origin fold populations can overlap, and the same 7,779-row outer diagnostic appears separately in each fold report. Do not sum fold exclusions as if they were globally unique source records. No cross-fold unique-source exclusion count was computed.

### Raw attack-label support

No raw attack label with positive support in a partition disappears after containment. Per-label positive support changes are:

- F1 fit: all 1,300 attack rows are raw label `Portmap`; 1,298 remain and 2 are excluded. BENIGN support is 3,867→3,846.
- F1 validation: LDAP 1,914,812→1,914,811; NetBIOS 3,657,497 unchanged; Portmap 185,622→185,621.
- F2 fit: LDAP 1,915,122 unchanged; MSSQL 702,203→702,184; NetBIOS 3,657,497 unchanged; Portmap 186,960 unchanged.
- F2 validation: MSSQL 2,096,818→2,096,790; UDP 2,992,224→2,991,602.
- F3 fit: LDAP 1,915,122 unchanged; MSSQL 5,787,453 unchanged; NetBIOS 3,657,497 unchanged; Portmap 186,960 unchanged; UDP 2,992,224→2,991,602.
- F3 validation: Syn 4,882,806→4,882,800; UDP 551→550; UDPLag 1,873 unchanged.

Validation-only raw labels relative to retained fit support are LDAP and NetBIOS in F1, UDP in F2, and Syn and UDPLag in F3. These reflect the fold coverage design and are not newly created by containment. Across all three validation sets, seven raw attack labels occur: LDAP, NetBIOS, Portmap, MSSQL, UDP, Syn and UDPLag. The primary selection folds F2+F3 jointly cover MSSQL, UDP, Syn and UDPLag. Keep F1 as a separate low-data/unseen-attack stress evaluation; primary model selection remains the unweighted mean of F2 and F3 macro-F1, with each fold reported separately.

### Boundary and outer-tail detail

Boundary exclusions by fold: F1 fit end 23; validation end 9 and start 1; outer diagnostic start 5. F2 fit end 25; validation end 633 and start 30; outer diagnostic start 5. F3 fit end 633; validation end 58 and start 35; outer diagnostic start 5. For primary folds, F2 validation loses 13 BENIGN and 650 ATTACK rows; F3 validation loses 86 BENIGN and 7 ATTACK rows. These are primary unique boundary-reason totals, not additive scenario-failure counts.

The separate November outer diagnostic tail has 7,779 assigned rows (6,607 BENIGN, 1,172 ATTACK). Under containment 7,774 remain diagnostically contained (6,603 BENIGN, 1,171 ATTACK), and 5 are excluded (4 BENIGN, 1 ATTACK). This does not revise its original assignment and is not a model-selection population.

## Readiness and limitations

The measured support is adequate for the approved binary development direction: containment removes under 0.02% in five of six fit/validation partitions, with Fold 1 fit losing 0.44513%; it does not eliminate a binary class or any previously represented raw attack label. The exact approved intervals remain support-suitable on these aggregate results. This conclusion is about support, not statistical independence, event uniqueness, Flow ID disjointness, predictive performance or adequacy of an eventual model.

**Implementation is ready for owner review; the row-boundary gate remains inactive.** The shared loader now applies containment to the exact interval selected after timestamp routing; fit and both scaler passes consume only eligible fit rows; validation and opt-in outer diagnostic transforms require the matching fold artifact. Eligibility reports aggregate by fold, partition, binary class, raw label, disposition and reason, and are stored with policy and interval fingerprints. Synthetic tests compare loader and audit eligibility and verify that excluded rows and holdouts do not affect fit statistics. No real-source data was read or fitted.

1. Review the implementation checkpoint and the synthetic verification results.
2. Run the expanded synthetic compatibility probe under the target HPC Python 3.11/pandas 1.5.3/NumPy 1.26.4 environment before any source-data fit.
3. Explicitly approve activation of the **Phase 5 row-boundary gate only**. Keep Phase 9 sequence and deployment availability approvals independent and false. Do not infer manifest freeze authorization from this code review.

Timestamp timezone/export semantics and recurring Flow ID interpretation remain limitations. Audit completion and owner review do not establish row-level independence or causal sequence/deployment readiness. Keep sequence causality and deployment feature-availability gates separate. Do not use the November outer diagnostic for model selection, open December, fit preprocessing, train, or start Protocol B under this result.

## Figures and provenance

The output-driven plotting utility renders only from the eight saved aggregate reports and never opens source CSVs. Five figures were generated with `.venv-plot` (Python 3.14.6, Matplotlib 3.11.2, NumPy 2.5.5, pandas 3.1.2) under `reports/figures/phase5_preprocessing/20261204_support_audit_002/`; machine-readable inputs, captions and provenance are under `reports/figures/data/20261204_support_audit_002/`. The first layout attempt is retained as superseded; the corrected run is indexed as pilot. No measured audit report was modified.

## Subsequent owner approval — 2026-12-04

After this audit interpretation, the owner explicitly activated the Phase 5 `completed_flow_row_boundary_reviewed` gate and approved freezing the accepted Protocol A binary intervals. Three independent `approved_frozen` manifest copies are recorded under `configs/splits/approved_frozen/` and in Decision D045. The audit itself remains aggregate support evidence; it does not establish statistical independence, Flow ID disjointness, sequence causality, or deployment feature availability. Phase 9 and deployment gates remain false, and December remains locked.
