# Phase 6.5 Fold 2 feature review proposal

**Historical proposal** · D067 closed Phase 6.4 and authorized preparation of this evidence package. D068 subsequently accepted the package and locked its exact Fold 2 feature decision for research. See the [closure-readiness record](PHASE6_5_CLOSURE_READINESS_D068.md) for current gates. This proposal does not close Phase 6.5, freeze Phase 6.6, or activate any feature. The [methodology](PHASE6_5_FEATURE_SELECTION_METHODOLOGY.md) defines the criteria and their evidence limits.

## Proposed representation

| Representation | Inputs | Proposed changes |
| --- | ---: | --- |
| A · frozen ordered reference | 66 | Existing feature names, order, cleaning and 16 exclusions preserved. |
| B · `protocol_a_binary_fold2_evidence_proposal_v1` | 59 | 58 original inputs in relative order, one same-column duration replacement, seven proposed omissions and zero appends. |

The count follows the evidence for individual changes. No target count was imposed. The machine-readable specification contains both ordered lists, actions and reasons. It is a non-executable research proposal under the reports tree. Changing the inputs would require a separately reviewed loader/representation contract.

| Proposed omission | Representative | Evidence and limit |
| --- | --- | --- |
| Subflow Fwd Packets | Total Fwd Packets | Rank agreement +1 in both classes and seeds, matching exported summaries in all eight scopes, and equal MI encodings and tables in both seeds. Directional count is easier to interpret while exporter subflow segmentation is unresolved. |
| Subflow Bwd Packets | Total Backward Packets | Same aggregate checks agree. Preserve the explicit directional packet count. |
| Subflow Fwd Bytes | Total Length of Fwd Packets | Same aggregate checks agree. Preserve the explicit forward-byte total. |
| Subflow Bwd Bytes | Total Length of Bwd Packets | Same aggregate checks agree. Preserve the explicit backward-byte total and its original units in B. |
| Avg Fwd Segment Size | Fwd Packet Length Mean | Minimum observed rho 0.9999981. Matching missing counts and MI contingency tables, with minor exported moment and encoded-edge differences. Packet-length mean has the clearer definition. |
| Avg Bwd Segment Size | Bwd Packet Length Mean | Minimum observed rho 0.9999999. Matching missing counts and MI encodings/tables, with differences in aggregate moments or maximum in some scopes. Keep the backward packet-length mean. |
| Packet Length Variance | Packet Length Std | Minimum observed rho 0.9999999 and equal MI contingency tables under different encodings. Keep standard deviation in original packet-length units. Historical population/sample convention and row-wise squaring equivalence are unresolved. |

The seven pairs meet the inherited 0.95 cue and the stricter 0.99 and 0.999 sensitivity checks in each of two class samples and two seeds, with 12,047 paired BENIGN and 25,000 paired ATTACK observations per seed. This narrow shortlist uses semantics, quality and MI corroboration in addition to rank agreement. The four subflow statistics are aggregate-matching alias candidates. The segment statistics are empirical near-aliases consistent with the comparative exporter interpretation. Variance is a possible same-estimator algebraic relation. None is classified as a verified row-wise duplicate.

The corrected audit identified 55 unique BENIGN and 171 unique ATTACK pairs at 0.95, with 54 overlapping pairs. Most of this evidence does not establish enough to change B. Flow-duration/rate, directional-length/extrema, IAT, packet-size and Active/Idle associations can reflect different mechanisms across classes or structural concentration. Retaining inputs is appropriate when an apparently related field may capture distinct traffic behavior. Exact/sampled records and supporting pair references are included for every baseline feature.

### Baseline quality and interpretation

- Only Flow Bytes/s, Flow Packets/s and Bwd Header Length had exact fit missing values. The two flow-rate columns have 227,217 missing values each on the same zero-duration rows, including 138 BENIGN and 227,079 ATTACK. Bwd Header Length had 17 masked negatives. The unique affected-row union is bounded by 227,217–227,234. Retain the approved masks and eligible zero-duration rows.
- The Phase 6.3 Fold 2 exact SD screen found no near-constant feature. Both pre-imputation natural samples flagged 52 of 66 features as zero IQR. Sparse or class-concentrated tails may survive that screen. Phase 5 standard scaling did not emit the optional robust-scaler quartile measure. No exact population-wide IQR claim follows.
- Balanced fit MI ranks were stable over 65 measured features across the two seeds (Spearman 0.9994755, top-10 Jaccard 1.0). Four fit attack labels and the shared 12,047-row BENIGN census limit the inference. Inbound is retained for research comparability with unknown semantics and no MI. The three nominal flow-key fields remain unchanged, with service/capture, historical orientation and encoding risks explicitly flagged. Rare flags, initial window `-1` values, and unconfirmed Active/Idle exporter thresholds retain their documented limitations.

### Engineered candidates

| Candidate | Proposed action | Evidence |
| --- | --- | --- |
| LOG-DURATION | Replace Flow Duration in B's estimator vector at the inherited position. | Full valid domain support and reference scale 1 under both seeds. Natural skew falls from 49.79/51.42 to 3.92/3.95. Ranks and matched MI stay unchanged. Numerical conditioning is the rationale. The monotone operation provides no claim of new information or tested predictive gain. |
| LOG-BWD-BYTES | Secondary replacement candidate, deferred from B. | Extreme zero mass persists. The positive counts 112 and 137 are close to the 100-row scale-support floor. Approximate conditioning gains coexist with scale values 188 and 166 under the two seeds and uncertain byte accounting. |
| SHARE-PACKETS | Optional deterministic append for redundancy review, absent from B. | Fully supported but concentrated near one and nearly inverse-rank to backward count in natural and ATTACK samples. Determined by inputs already present and dependent on exporter orientation. |
| SHARE-BYTES | Defer, keep registry entry. | 2,007 BENIGN versus 312 ATTACK unavailable; lower matched MI than forward byte volume and strong dependence on backward bytes. |
| ASYM-PACKET-SIZE | Defer, keep registry entry. | One-sided capture dominates exclusions. Four retained ATTACK observations per seed in matched MI are inadequate for a comparative conclusion. |
| CV-IAT-FLOW | Defer, keep registry entry. | Strongly class-dependent packet/denominator support and only 25/18 matched ATTACK observations. |
| CV-IAT-FWD and CV-IAT-BWD | Support screens only. | No transformed feature or MI was assessed. |

## Future fit contract and budget

If B is later approved, keep original parsed Flow Duration for split routing, two-scenario completed-flow containment and baseline rate cleaning. Build estimator inputs after existing cleaning and routing. Evaluate the transformation before imputation so missing inputs propagate and zero maps to zero. Reuse the approved assessment convention for estimating a positive log scale within each eligible fold fit only, using the deterministic natural sample, reference seed 20261205 and Type-7 positive median with at least 100 positives. A scale with inadequate positive support defers B for that fold and requires owner review. The observed Fold 2 scale is evidence and cannot be borrowed by other folds. A sensitivity seed remains diagnostic.

Each eligible future development fold needs separate fit-only candidate scale, imputation state and model-appropriate scaler tied to its exact schema, split, containment policy, sampling specification and algorithm versions. Keep the existing scaling profiles (standard for logistic regression and the neural baselines, no scaling for Random Forest or XGBoost) unless a separate approved decision changes them. Transform held-out records with that fold's frozen training-derived parameters. Preserve the final ordered names, masks, dtype and sentinel rules in any later authorized implementation. A Phase 5 baseline artifact cannot bind or safely transform B's reduced/engineered schema. There is no new fit or operational artifact in this checkpoint.

A remains the reproducible reference for E01–E03 and other approved comparators applicable to the protocol. B is a potential representation choice inside the existing portfolio after reconciliation and owner approval. This proposal adds no paired training requirement, model configurations or per-candidate experiments. O01 already covers optional **stage-specific** selection, but that is a separate question from a shared binary representation; this checkpoint does not reinterpret it as authorization for B or activate hierarchical work. O02 confidence-aware routing is unaffected. E04's binary versus attack-classification scope and E09–E14's group-count/evaluation-view accounting still require reconciliation. Comparing A and B as two independently trained configurations would require an explicit approved mapping under the 14+2 budget.

No model-based selection is recommended now. If later requested to test multivariate redundancy, a small fit-only, temporally grouped, predeclared importance study would need the estimator and support caps approved before implementation, model selection isolated from the protected validation and December sets, grouped out-of-fold estimates, defined uncertainty and stopping rules, and explicit accounting within an approved configuration. Random Forest and other model-based importance remain out of scope here.

## Verification

All 205 local tests passed (84 data pipeline, 77 Phase 6, 30 Phase 6.4 and 14 analysis). The new aggregate review tests reproduce every published numerical output byte-for-byte, reject mismatched input digests and existing destinations, preserve the ordered reference and proposed output positions, and keep unmeasured results explicit. The builder reconciled 528 exact quality records, 924 distribution rows, 130 balanced MI rows and 452 signed correlation screening records. Verified both pilot figure indexes and six plot files, 14 core plus two optional portfolio entries, and syntax. Configurations, source code for the production pipeline, HPC files and private handoff remained unchanged.

## Owner checkpoint

1. Review the seven pair-level proposals and their replacement or retention rationale. Decide whether to retain any of the seven sources if historical equivalence is too uncertain.
2. Decide whether to accept the exact 59-column proposal and LOG-DURATION contract, or request a versioned revision while Fold 3 remains locked. Resolve whether Inbound, nominal ports, window sentinels or direction semantics require additional evidence before any later use.
3. Before any proposed Fold 3 confirmation, lock and owner-approve the exact ordered feature list and omissions, formula/metadata and cleaning boundaries, fit-only scale/imputation/scaling rules, contingency for unavailable scale, Fold 2 source-evidence/proposal hashes, and a predeclared descriptive confirmation specification. This includes what will be reported and how disagreements will be handled. Fold 3 may report stability under separate release approval; it cannot tune the locked Fold 2 proposal. Preserve disclosure of the prior Phase 5 bounded-preview/preprocessing aggregate exposure.
4. Keep Phase 6.5 open until the feature decision is owner-approved. Phase 6.6 freeze and any real execution are separate authorizations. Keep December, Protocol B, sequence construction and deployment inactive. No additional HPC job, preprocessing refit, transformed dataset, or ML/DL training occurred here.

[Ordered 66-feature evidence matrix](phase65_fold2_review_001/baseline_feature_evidence.csv) · [Per-feature actions](phase65_fold2_review_001/provisional_feature_decisions.csv) · [Proposed representation JSON](phase65_fold2_review_001/proposed_representation_v1.json) · [Redundancy groups](phase65_fold2_review_001/redundancy_group_evidence.csv) · [Engineered candidate review](phase65_fold2_review_001/engineering_candidate_review.csv) · [Reproducibility and hashes](phase65_fold2_review_001/provenance.json) · [Figure index](../../figures/FIGURE_INDEX.csv)
