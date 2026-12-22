# D071 restricted Fold 3 aggregate interpretation

Only the eligibility CSV and the approved fit-support and quality fields from the fit-run JSON were interpreted. The archive and both member digests were revalidated before interpretation. Frozen Fold 3 plan, interval, containment and support-reference identities agree. The exact checker output is in [verification.json](verification.json).

| Routing partition | Assigned | Eligible | Excluded |
| --- | ---: | ---: | ---: |
| Inner fit | 14,556,097 | 14,555,464 | 633 |
| Inner validation, routing only | 4,890,238 | 4,890,145 | 93 |
| Embargo | 875,240 | 0 | 875,240 |
| Outside assigned intervals | 35,171 | 0 | 35,171 |
| Outer diagnostic, routing only | 7,779 | 0 | 7,779 |
| **Total** | **20,364,525** | **19,445,609** | **918,916** |

Eligible fit support was **16,830 BENIGN** and **14,538,634 ATTACK**. Raw ATTACK support was LDAP 1,915,122, MSSQL 5,787,453, NetBIOS 3,657,497, Portmap 186,960 and UDP 2,991,602. These are the preserved exporter labels. Per-feature valid plus missing counts conserve the entire eligible fit population.

The original 66-input Phase 5 fit reported 468,347 cleaned missing cells each in Flow Bytes/s and Flow Packets/s and 46 masked negative Bwd Header Length values. The other input columns had complete exact fit-value counts. The reported total is 936,740 missing **cells**. It does not identify the number of unique affected rows or their class-specific overlap. The reported standard scaler had no recorded zero-variance features; standard scaling does not establish nonzero IQR. No fitted medians, scaler centers or vectors were analyzed.

The historical support and whole-fit pre-engineering quality requirements are satisfied. A separate confirmation still needs the engineered B availability by class/raw label, seven fixed pairwise finite signed ranks for both classes and seeds, positive natural-sample scale estimate/support, and paired log distributions with endpoint checks. Aggregate marginals cannot reconstruct any of those measurements. The D068 decision is unchanged. No excluded member, original source row, validation feature distribution, preview or December data was used.

[Targeted activation review](../PHASE6_6_D071_FOLD3_ACTIVATION_REVIEW.md)
