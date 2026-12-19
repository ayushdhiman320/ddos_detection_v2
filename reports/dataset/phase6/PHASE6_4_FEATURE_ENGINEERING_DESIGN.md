# Phase 6.4 feature engineering design

**Status** | Owner review pending. Every candidate is unapproved. This checkpoint contains design and planning only.

The unchanged ordered 66-feature configuration and its 16 exclusions remain the control. Use Fold 2 eligible inner-fit evidence for decisions. Fold 1 remains descriptive stress evidence. Keep Fold 3 statistics locked until the Fold 2 decision and evidence are frozen and separately authorized for release. December source data remains locked. Protocol B remains inactive. The 14 core configurations and two optional enhancements are preserved. No V2.0 ML or DL models have been trained.

Read with the [closure correction report](PHASE6_3_CLOSURE_CORRECTIONS.md), [corrected feature evidence](real_audit_analysis_20261218_002/provisional_66_feature_evidence.csv), [semantic inventory](feature_semantics_availability_inventory_v1.csv), [registry](feature_engineering_candidate_registry_v1.csv), and [assessment specification](PHASE6_4_FIT_ONLY_ASSESSMENT_SPEC.md).

## Candidate set

| ID | Exact inputs | Proposed formula and role |
|---|---|---|
| LOG-DURATION | `Flow Duration` | `log1p(x / s)` replaces this column only in a separate candidate representation. |
| LOG-BWD-BYTES | `Total Length of Bwd Packets` | `log1p(x / s)` replaces this column only in a separate candidate representation. |
| SHARE-PACKETS | `Total Fwd Packets`, `Total Backward Packets` | `f / (f + b)` appends a forward packet share. |
| SHARE-BYTES | `Total Length of Fwd Packets`, `Total Length of Bwd Packets` | `f / (f + b)` appends a forward byte share. |
| ASYM-PACKET-SIZE | `Fwd Packet Length Mean`, `Bwd Packet Length Mean` | `(f - b) / (abs(f) + abs(b))` appends a signed size imbalance. |
| CV-IAT-FLOW | `Flow IAT Std`, `Flow IAT Mean` | `std / mean` appends relative whole-flow timing dispersion. |
| CV-IAT-FWD | `Fwd IAT Std`, `Fwd IAT Mean` | Same ratio for forward gaps. Reserve pending directional evidence. |
| CV-IAT-BWD | `Bwd IAT Std`, `Bwd IAT Mean` | Same ratio for backward gaps. Reserve pending directional evidence. |

The Fold 2 natural sample for seed 20261205 gives duration median/Q75 1 and P99 51 in exported units, with skewness about 49.8. Backward bytes have median, Q75, and P99 all at zero, with skewness about 295.1. Duration tests compression on a feature with a supported positive center. Backward bytes tests a sparse positive tail and exposes whether the positive support is too thin for a defensible scale. A log cannot remove the point mass at zero. Flow IAT Min is highly skewed (about 288.3) but its sampled P99 of 50 closely tracks duration's 51 and it belongs to a timing family already represented here. Defer it, the directional packet rates with duration-related semantics, and the remaining zero-IQR flags. Forward bytes has a populated distribution and lower skewness (about 5.0). It is used for byte share and is outside the initial log comparison.

## Transform semantics and parameter contract

- Apply approved input cleaning first. Compute candidates from valid pre-imputation inputs so a missing numerator or denominator cannot become a synthetic share or ratio. Propagate missingness. Preserve the baseline imputer in the separate control. For an optional later fit-only MI comparison, any candidate imputation must be estimated independently from its eligible fit sample and reported as a separate view.
- Both logs require finite nonnegative values. Zero maps to zero. For each column independently, propose the Type-7 median among strictly positive, finite values in the fixed natural fit sample. Record seed, sample identity and hash, valid and positive counts, method, units, scale, and fold/config/manifest linkage. Require at least 100 positive observations as a proposed estimation floor, plus a finite positive scale. Ordinary median or IQR equal to zero is not an error and is never used as a fallback divisor. If the positive subset fails the floor or the scale is invalid, defer that candidate. Quantify scale variation with the second seed. Freeze the chosen reference-seed parameter before any later transform outside fit, and reuse the exact parameter without re-estimation. Evaluate in float64 using a stable equivalent when direct division would overflow. Invalid results become missing with a reason counter. Output is dimensionless and nonnegative. No clipping is proposed.
- Both shares require finite nonnegative counts or totals. Only one observed positive direction yields 0 or 1. A zero total is undefined. Compute with overflow-safe normalization by the larger operand. For packet share, fractional counts are invalid and should be counted. Historical bytes may represent exporter payload bytes. Do not substitute wire bytes.
- Packet-size asymmetry requires finite nonnegative directional means in the same units. Both zero gives missing. A verified one-sided flow gives a signed endpoint only if the exporter uses a valid zero mean for the absent direction. Until that convention is verified, use the directional packet counts as validity guards and mark one-sided or ambiguous records missing. With both directions supported, a valid zero-byte packet mean is allowed. The result is dimensionless in [-1, 1]. Compute with a scaled denominator to avoid overflow.
- IAT variability requires finite nonnegative standard deviation and strictly positive finite mean in matching units. Zero standard deviation gives zero with sufficient gaps. Zero mean or insufficient gaps gives missing. A proposed support guard is at least three packets in the matching whole-flow or directional sequence to ensure two gaps. Confirm this guard against the historical exporter first. A finite but very large ratio is retained and flagged for review. Forward/backward variants add directional information only if supported, interpretable, and materially different from flow-level evidence. The backward mean is zero through P99 in the reference natural sample. Assess directional support before authorizing either reserve.

## Interpretation and disposition

All inputs are consumed at completed-flow export. Historical direction orientation, byte accounting, packet-length zero conventions, IAT units, gap accounting, standard-deviation convention and timeout/finalization behavior require exporter evidence and later production parity. A within-flow formula does not establish early availability. Shares, asymmetry and IAT ratios are deterministic functions of retained predictors, and logs are monotonic on their valid domain. Scenario-specific traffic, directionality, service behavior and exporter defaults may dominate any association.

Use paired fit-only comparisons with support and caveats. A logarithm may improve numeric conditioning or tails without improving MI. Spearman can remain unchanged under a strictly monotone mapping. Equal-frequency MI can stay unchanged as well, apart from ties, numerical effects, and the handling of missing values. No statistic grants approval or triggers removal. Compare replacements and appends as separate representations with the original schema reproducible. Select neither candidates nor a final schema in this checkpoint.
