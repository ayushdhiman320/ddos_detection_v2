# Phase 6.3 aggregate audit — independent verification record

**Date:** 2026-12-18
**Input run:** `phase6_audit_fold12_20261217_v8_001`
**Use:** Local verification of the downloaded V8 aggregate output before scientific interpretation. This report does not replace the HPC-generated provenance or authorize feature selection.

For executable aggregate checks and the limits of reproduction from the public checkout, see [closure corrections](PHASE6_3_CLOSURE_CORRECTIONS.md). This historical record retains the prior private archive, artifact and execution checks.

## Checks performed

1. Recomputed SHA256 of the downloaded result archive: `15753066a9c79cbcd933489a8d6142b057162b2ba3d07737fca79fee4287d948` (matches supplied expected digest). The archive filename and private execution identifiers are intentionally omitted from the public record.
2. Enumerated tar members under the named audit run and extracted tree: exactly 23 files in each. Compared SHA256 bytes for each relative path: all 23 match. Duplicate basenames are resolved by complete relative path.
3. Checked expected output schema: root provenance plus one fold directory each for Fold 1 and Fold 2; seven aggregate products per fold (six CSV tables and one aggregate JSON) plus per-fold provenance, sample manifest, MI seed report and interpretation note. Feature tables have 66 feature identities in config order; Fold 2 MI has 65 ranked features per seed; Fold 1 MI is `no_rows` by design.
4. Checked support CSV grouping and row uniqueness by `(partition, binary_class, raw_label, disposition, exclusion_reason)`, and reconciled totals with per-fold aggregate JSON and the frozen Phase 5 independent support report. All four fit/validation support records match. For each partition assigned = eligible + excluded. Both per-fold `support_reference_check.matched` values are true.
5. Reconciled exact feature-quality totals between CSV and aggregate JSON; both all-fit feature vectors contain 66 rows. The Phase 6 Fold 2 missing-cell total equals the 454,451 count in the accepted Phase 5 Fold 2 report.
6. Recomputed and checked the Fold 2 artifact SHA256 against the audit's identity record: `ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1`. Its loaded JSON identifies `coverage_priority_3fold-fold-2`, fit support 6,473,810, fitted-state SHA `09d8ef1db0f46887b00c79602bd221d52ea03908156d6c769b4c1b23937f8cff`, schema SHA `1f40a6a3c755ef0fe81585b51992f586a51ef996f50c21805c3e3d4281a82405`, config SHA `d2039d2a8bad568bb1b12939835851f68af98de58986a5008f1d65ca67202b7e`, split-manifest ID and the ordered 66-feature allowlist. The audit's resolved feature config fingerprint `1ca8934c5f01d3994cda0edecb75161ab89d841b16833e54218f286f4f896cc9` matches the V8 packaged config digest. This is local artifact-file verification; it does not independently rerun a fit.
7. Checked root provenance execution identity against the approved V8 release details supplied for review: release ID, source commit, release archive digest, manifest/index digest and frozen manifest/support fingerprints agree. Root and fold provenance report seven November input files, 20,364,525 unique rows traversed once, overlapping folds, no December access and no private row sample persistence.
8. Recomputed MI rank correlation by Pearson correlation of the exported integer ranks (equivalent to Spearman for rank vectors with no ties in rank positions); result 0.9994755244755245. Recomputed top-10 intersection/union 10/10.
9. Checked Spearman pair outputs: exactly 1,891 eligible unordered pairs per class per seed (62 numeric features), pairwise N is at least 100 for measured pairs, and undefined ATTACK statuses remain distinct from numerical zero.
10. Generated derived tables and figures with the reproducible analysis script. No input archive or extracted original report was edited.

## Evidence classes

### Independently verified locally

- Archive digest, inventory and extracted bytes.
- V8 release ZIP SHA256 `f7c760546c26804a08ebe023d2271bf7fcb6b1c83539df07ae1bde3b264fbf2b`; packaged feature configuration digest `1ca8934c5f01d3994cda0edecb75161ab89d841b16833e54218f286f4f896cc9`; ZIP contains the expected release manifest. The reported manifest digest is `11bbf6f7eab06ba3296a91cba96be4ecddc832e3b15e9be1f723a7370f08e130`, and file-index digest is `e469177be4ab730223c58f39dadf02cc61a9ac0845b3296ce997e3e2de0e9a9c`.
- Local Fold 2 preprocessing artifact file digest and basic artifact identity/schema.
- CSV/JSON schemas, row counts, feature keys, fit-scope quality arithmetic, support conservation arithmetic, MI rank sensitivity and derived table/plot generation.
- Numerical calculations from the supplied HPC progress and scheduler fields, as transcribed in the analysis deliverables.

### Provenance/operator assertions checked for internal consistency

- That the V8 authorization record was valid at run time; that its review identity and expiry were authentic; and that the HPC process loaded precisely the reviewed extracted release. These are represented by the release identity/provenance evidence and owner-submitted execution transcript, not by inspecting private authorization contents.
- The audit's source before/after stability status and no-December/no-row-sample statements. The aggregate provenance claims these; local inspection verifies that paths and fields are consistent, not the underlying remote filesystem events.
- Scheduler successful exit, marker, software versions, resource values, stageout status and clock discrepancy are based on the downloaded private log/scheduler evidence. Those records were inspected but are intentionally not included in public Git.

### Interpretation / not established

- `stable_before_after` means the implementation's recorded before/after source-file checks passed; it does not prove general immutability or absence of every concurrent mutation.
- Root source totals are unique for one traversal. Fold-level row counts represent the same full population and overlap; do not sum them.
- Reported exact counters are aggregate counters, not row-level audit access. Unique affected-row union counts are unavailable for overlapping missing categories.
- Strong correlations and MI rankings are screening statistics. They do not prove causal importance, duplicate features, leakage, model utility, or generalization.
- Source timestamp timezone/semantics, Flow ID recurrence meaning, exact historical CICFlowMeter-V3 build/feature availability, and HPC stageout/clock anomalies remain unresolved.

## Excluded materials

No raw scheduler text, execution log, private retry launcher, authorization record, original result archive, original extracted reports, source CSV, dataset, or model artifact is added to the public analysis commit. The locally present private evidence remains untouched.
