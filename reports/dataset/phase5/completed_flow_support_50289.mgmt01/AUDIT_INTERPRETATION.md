# Phase 5 completed-flow support audit interpretation

**Audit:** `completed_flow_support_50289.mgmt01`  
**Scope:** Protocol A binary support only; November 3 source group; aggregate reports and execution logs.  
**Decision state:** Evidence for owner review. No split manifest or approval flag is activated by this interpretation.

## Execution and integrity

The PBS job `50289.mgmt01` finished in state `F` with exit status 0. The wrapper reports 187 seconds wall time, 184 seconds CPU time, one CPU, 136,840 KB memory and 477,592 KB virtual memory against an 8 GB allocation. The audit JSON reports 184.56 seconds elapsed, 1,022 chunks of 20,000 rows, Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4. The JSON interval (14:33:10–14:36:14 local HPC time) fits within wrapper start/finish (14:33:07–14:36:14); the 2.44-second elapsed difference is wrapper/setup overhead, not a material discrepancy.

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

Fold 1 excludes 33 rows overall (0.000572% of its 5,769,823 fit/validation rows); Fold 2 excludes 688 (0.00595% of 11,566,165); Fold 3 excludes 726 (0.003734% of 19,446,335). Both binary classes remain represented in every fit and validation partition. The attack-to-benign ratio changes are small in absolute distribution terms: fit F1 0.33618→0.33749; F2 536.114→536.379; F3 863.325→863.852. Validation ratios: F1 856.198→857.217; F2 1,547.762→1,553.707; F3 975.485→992.528. The F3 validation BENIGN count drops 86 (1.717% of its small benign support), leaving 4,922; this needs to be visible in reporting despite the tiny total-row exclusion rate.

### Raw attack-label support

No raw attack label with positive support in a partition disappears after containment. Per-label positive support changes are:

- F1 fit: no raw attack labels are present in this low-data interval; 2 attack rows are excluded.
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

The measured support is adequate for the approved binary development direction: containment removes well under 0.02% of any fit/validation partition and does not eliminate a binary class or any previously represented raw attack label. The exact approved intervals remain support-suitable on these aggregate results. This conclusion is about support, not statistical independence, event uniqueness, Flow ID disjointness, predictive performance or adequacy of an eventual model.

**The row-boundary gate is not ready for approval or activation.** The current `iter_prepared_rows` path assigns a partition using timestamp only and does not apply both completed-flow containment scenarios. `fit_preprocessor` trusts `PreparedRow.partition == "inner_fit"`; transformation likewise has no containment check. Thus the audit's excluded rows are not yet guaranteed to be excluded by actual preprocessing. Before the first source-data fit:

1. Apply the same half-open, two-scenario predicate in the reusable partition-aware loader after timestamp routing, using the exact assigned interval bounds. Preserve zero-duration behavior and raw labels.
2. Emit aggregate exclusion counts by fold, partition and reason, with row/class/raw-label conservation; do not expose row identifiers.
3. Ensure fit consumes only eligible fit rows and validation/test transformations route through the same eligibility rule while using the fit-only artifact unchanged.
4. Add synthetic checks for inclusive starts, exclusive ends, zero duration, invalid durations, both scenarios, partition/fold routing, chunk-size invariance and conservation. Compare loader eligibility with the audit on fixtures.
5. Review the changed code and evidence, then obtain explicit owner approval before activating any row gate or frozen manifest.

Timestamp timezone/export semantics and recurring Flow ID interpretation remain limitations. Audit completion and owner review do not establish row-level independence or causal sequence/deployment readiness. Keep sequence causality and deployment feature-availability gates separate. Do not use the November outer diagnostic for model selection, open December, fit preprocessing, train, or start Protocol B under this result.

## Figures and provenance

The output-driven plotting utility is configured to render from the eight saved aggregate reports only and never opens source CSVs. Local rendering could not run in this Windows workspace because Python 3.14.6 has none of NumPy, pandas or Matplotlib installed and network package installation is unavailable. No fabricated or substitute figures were created. The report numbers above are directly transcribed from the downloaded aggregate CSV/JSON outputs; install the project plotting dependencies in an approved local environment, then render a new immutable versioned figure run and update `reports/figures/FIGURE_INDEX.csv` before publication use.
