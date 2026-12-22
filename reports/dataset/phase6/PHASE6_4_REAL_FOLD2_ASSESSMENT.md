# Phase 6.4 real Fold 2 assessment — verification and interpretation

Analysis version `phase64_real_fold2_v2_analysis_001`. Protocol A binary, November Fold 2 fit only. Assessment executed and aggregate review complete. D067 records formal owner acceptance and Phase 6.4 closure. Feature approval, the final Phase 6.5 decision and Phase 6.6 freeze are pending. See the [closure record](PHASE6_4_CLOSURE_RECORD.md).

## Independent verification

Activation V2 source commit `25642f29b09f3e1c2006d7728697c8ecb5260f97` matches the release receipt and direct application log. The downloaded results SHA256 is `bbaa5adb122ea61bb869321509fd026acd54a70491ff682e495d6303b09d0c5c`. The checksum sidecar, all 13 regular archive members and two directories, and the extracted inventory and file bytes agree. Of the ten assessment files, nine match their recorded provenance hashes. The provenance file itself is bound by the verified archive and its digest is recorded in the review receipt. The frozen config, schema order, split intervals, containment policy, support reference, registry, and two published implementation hashes matched the V2 receipt, repository, or release source blobs as applicable.

The bundle and directory identify `phase64_real_fold2_v2_001`. The application sets its own provenance `run_id` from the nested output basename `assessment`. The archived scheduler record and launcher log share one job identity and the log identifies the exact release. V2 authorization schema and recorded digest format are present. The private approval record was not required for this aggregate review, so its bytes and owner identity were not independently revalidated. Source stability and absence of row identifiers are runtime provenance claims. Source data, authorization records, scheduler logs, node and account details, and transferred archives are excluded from publication.

PBS state F, scheduler and application exit 0, stageout 0, run count 1, and the explicit completion marker agree. The scheduler reserved one CPU, 8 GiB, eight hours and no GPU on workq. Software was Python 3.11.11, pandas 1.5.3 and NumPy 1.26.4. Wrapper elapsed time **717.191 s** came from the application monotonic clock. PBS reported **11 min 57 s** and **95%** CPU utilization. Stream/setup took 707.768 s and sample finalization 5.831 s inside the 713.650 s collector measurement. Peak application RSS was **689.3 MiB** (722,800,640 bytes). The PBS memory field was **630.9 MiB** and uses distinct accounting. The synthetic wrapper previously took 37 s at 260,000 rows and included fixture generation and checks. Its application peak RSS was 708.7 MiB. These are different workloads with bounded sampling and distinct timing scopes. They provide operating observations without establishing a speedup or an HPC capacity guarantee.

Execution succeeded despite the continuing infrastructure clock discrepancy. Assuming the scheduler's unqualified timestamp was IST, the wrapper start appears 694 s earlier than the scheduler start. Host clock alignment and scheduler timezone could not be independently verified. Only monotonic wrapper and scheduler-reported elapsed durations are used for runtime. Stageout zero applies to this run.

## Population and conservation

| Fold 2 assignment | Assigned | Eligible | Excluded |
| --- | ---: | ---: | ---: |
| Inner fit | 6,473,835 | 6,473,810 | 25 |
| Inner validation, support only | 5,092,330 | 5,091,667 | 663 |
| Embargo | 2,989,932 | 0 | 2,989,932 |
| Outside assigned interval | 5,800,649 | 0 | 5,800,649 |
| Outer diagnostic, not requested | 7,779 | 0 | 7,779 |
| Total | 20,364,525 | 11,565,477 | 8,799,048 |

Fit containment excluded 19 MSSQL and six BENIGN flows under the flow-start completion-at-or-after-exclusive-end scenario. Validation containment excluded 633 flows under that scenario and 30 under the flow-completion start-before-inclusive-start scenario. Validation support comprises 3,275 BENIGN, 2,096,790 MSSQL and 2,991,602 UDP. Validation provided support counts only.

Eligible fit contained 12,047 BENIGN (0.1861%) and 6,461,763 ATTACK, split among LDAP 1,915,122, MSSQL 702,184, NetBIOS 3,657,497 and Portmap 186,960. The verifier reconciled 22 support records against the real-export dispositions and the frozen Phase 5 Fold 2 reference, plus binary and raw-label assignment counts for every partition and before/after containment counts for fit and validation from the Phase 5 support table. All 64 quality records reconcile by class, raw label and mutually exclusive disposition.

## Sampling, MI and what can be reproduced

The two fixed seeds were 20261205 and 20261206. Each has a 100,000-row natural sample, 25,000 ATTACK-conditioned rows, the 12,047-row BENIGN census, and a 5,000-row descriptive sample per supported attack label. Natural and ATTACK-conditioned summaries answer different population questions. Raw-label summaries use their own sampling frame. The BENIGN census repeats across seeds.

The MI starting sample is a separate 24,094-row balanced fit sample per seed. Its ATTACK allocation was independently reproduced by largest remainder as LDAP 3,570, MSSQL 1,309, NetBIOS 6,819 and Portmap 349. The estimator uses a separate pairwise complete-case mask for each comparator. Candidate and comparator share that retained sample within each pair and seed. Retained prevalence can shift substantially from 50%. Comparisons across different pairs or seeds are descriptive and depend on support, prevalence and encoding. There is no natural-sample or ATTACK-only binary MI estimate here.

We checked the 384 distribution, 108 signed Spearman, 72 MI and 1,176 seed-sensitivity records. All 72 contingency tables reproduce raw plug-in MI, the first-order adjustment and the floored adjusted MI within 1e-12 absolute tolerance. For occupied predictor bins and two classes, the subtracted term is `(k_x - 1)/(2n)` nats. This approximate correction is particularly limited for severely sparse or imbalanced tables. Discrete levels and Type-7 equal-frequency edges were checked for ordered finite values, valid category counts and frozen bin limits. The underlying encoded values and bin membership cannot be reconstructed from the contingency tables. Exported seed deltas were cross-checked against original values. Membership hash shapes, scope coverage and scale-to-natural-sample links reconcile. The underlying bottom-k membership, seed overlap, feature rank pairs, quantile inputs, individual fingerprints, and live stability checks cannot be independently regenerated from the available aggregates. Two seeds illustrate sensitivity with shared source data. They are not independent experiments or uncertainty intervals.

## Candidate evidence

Percentages refer to the eligible Fold 2 fit population. Output missingness for ratios follows the exact dispositions. The log rows use exact cleaned-input domain support plus positive scale and finite monotonic endpoint checks. There was zero propagated missingness and no invalid-domain, nonfinite-input, fractional-count or numerical-failure disposition for these six candidates. Zero denominators, one-sided inputs, and insufficient packet counts are reported as separate structural exclusions. The [exact quality table](phase64_real_fold2_v2_analysis_001/candidate_quality_exact.csv) contains all class and raw-label counts. The [candidate evidence matrix](phase64_real_fold2_v2_analysis_001/candidate_evidence_matrix.csv) records the provisional decisions.

| Candidate | Valid or supported | Missing | BENIGN valid | ATTACK valid | Recommendation for owner review |
| --- | ---: | ---: | ---: | ---: | --- |
| LOG-DURATION | 6,473,810 (100%) | 0 | 12,047 | 6,461,763 | Carry forward as a replacement candidate for scale conditioning |
| LOG-BWD-BYTES | 6,473,810 (100%) | 0 | 12,047 | 6,461,763 | Keep as a lower-priority replacement candidate |
| SHARE-PACKETS | 6,473,810 (100%) | 0 | 12,047 | 6,461,763 | Retain as an interpretable append candidate for redundancy review |
| SHARE-BYTES | 6,471,491 (99.9642%) | 2,319 (0.0358%) | 10,040 | 6,461,451 | Defer append recommendation pending missingness and redundancy review |
| ASYM-PACKET-SIZE | 8,500 (0.1313%) | 6,465,310 (99.8687%) | 7,599 | 901 | Defer append under current semantics |
| CV-IAT-FLOW | 21,885 (0.3381%) | 6,451,925 (99.6619%) | 9,676 | 12,209 | Defer append under current semantics |

### LOG-DURATION — tail compression

`log1p(Flow Duration / s)`, with duration and scale in the same exported units. Full fit contains 6,246,593 positive observations and 227,217 zeros. Both scales equal 1, with 96,425 and 96,489 positive observations in the 100,000-row natural samples. The outputs for both seeds use the reference scale from seed 20261205. The exact input interval [0, 119,947,408] maps to [0, 18.6026]. The natural median is 0.6931, p99 is 3.9512, and concentration at the modal value remains 73.27% and 73.22%. Natural adjusted Fisher–Pearson skewness changed from 49.79 to 3.92 and 51.42 to 3.95 across seeds. BENIGN median was 9.964 versus 0.693 for the ATTACK samples. Signed Spearman is +1 to numerical precision and contingency tables are identical to Flow Duration within each seed. Raw/adjusted MI was 0.396458/0.396271 and 0.401836/0.401649 nats on 12,047 BENIGN and 12,047 ATTACK. This is a candidate replacement for numerical conditioning. Exported duration units and timing semantics are still subject to the completed-flow contract and capture effects.

### LOG-BWD-BYTES — compress a very sparse positive tail

`log1p(Total Length of Bwd Packets / s)`. The exact fit has 8,044 positives and 6,465,766 zeros. Natural samples contain 112 and 137 positive values, close to the 100-positive floor, with medians of 188 and 166 exported bytes. Only 188 was applied. Exact input [0, 58,429,504] maps to [0, 12.6469]. Natural p99 remains zero. Natural skewness fell from 295.06 to 62.80 and 257.67 to 54.94, with zeros comprising 99.888% and 99.863% of each natural sample. BENIGN median is 0.0619 versus zero in the ATTACK samples. Spearman is +1 and both seeds preserve the original feature's contingency table. Raw/adjusted MI was 0.256947/0.256864 and 0.257009/0.256926 nats at 12,047 rows per class. The tail is compressible, but scale stability is weaker and the interpretation depends on exporter byte accounting and on whether a reverse direction is observed.

### SHARE-PACKETS — forward count fraction

`Total Fwd Packets / (Total Fwd Packets + Total Backward Packets)`, dimensionless in [0,1]. All rows in every supported class and attack label were valid. Natural p01 and p99 were both 1. The mode at 1 represented 99.861% and 99.827% of natural output and 99.980% and 99.972% of ATTACK output. The BENIGN median was 0.5. Natural skewness was −28.52 and −25.58. Exact forward fraction adds an interpretable representation of direction, with near-total negative rank association with backward count in natural and ATTACK samples. Natural rho with Down/Up Ratio was −0.8693 and −0.8570. Raw/adjusted MI of 0.287355/0.287292 nats repeated across seeds with complete 12,047+12,047 support. It exceeded forward count (adjusted 0.190199–0.191784) and Down/Up Ratio (0.259370), and trailed backward count (0.345098–0.345125) on those matched rows. The ratio is algebraically determined by its two inputs. Direction assignment and one-sided capture behavior may explain apparent discrimination and limit transfer.

### SHARE-BYTES — forward byte fraction

`Total Length of Fwd Packets / (Total Length of Fwd Packets + Total Length of Bwd Packets)`, dimensionless in [0,1]. All 2,319 missing outputs had zero denominator. This affects 2,007 BENIGN flows (16.6597%) and 312 ATTACK flows (0.0048%), including LDAP 74, MSSQL 23, NetBIOS 116 and Portmap 99. Natural p01 through p99 were 1 among finite output, natural skewness was −33.40 and −30.20, and the dominant point mass exceeded 99.8%. BENIGN median was 0.4091, with conditional ATTACK median 1. Natural/ATTACK correlations with backward bytes and Subflow Bwd Bytes were approximately −1, and forward-byte correlations were weak in those samples. Each MI pair retained 10,040 BENIGN and 12,047 ATTACK (54.54% ATTACK). Raw/adjusted candidate MI was 0.337355/0.337242 and 0.337441/0.337328 nats. It slightly trailed backward bytes and clearly trailed forward bytes (adjusted 0.482087 and 0.481774), with the corresponding tested subflow columns yielding equal MI. These equalities do not establish exporter aliasing beyond the evidence. The class-conditional zero denominator and exporter accounting limit its appeal as an append.

### ASYM-PACKET-SIZE — directional mean size difference

`(Fwd Packet Length Mean - Bwd Packet Length Mean) / (abs(Fwd Packet Length Mean) + abs(Bwd Packet Length Mean))`, dimensionless in [−1,1] after the packet-direction support checks. Principal exclusions were 6,462,991 one-sided rows and 2,319 zero denominators. Valid ATTACK flows by label were LDAP 142, MSSQL 14, NetBIOS 298 and Portmap 447. BENIGN validity was 63.08%, ATTACK validity 0.0139%. Natural sample valid counts were 119 and 148, with medians −0.157 and −0.182, observed bounds [−1,1] and skewness 0.773 and 0.648. ATTACK-conditioned samples had five and seven valid rows. Natural rho with backward mean was −0.724 and −0.787; ATTACK Spearman was undefined below the minimum support. The matched MI retained 7,599 BENIGN and four ATTACK in each seed. Candidate raw MI was 0.000614 and 0.000705 nats, and all candidate/comparator adjusted scores were zero. Missingness reflects direction availability and could act as a capture shortcut. Four ATTACK cases per seed cannot support a reliable informativeness conclusion.

### CV-IAT-FLOW — relative gap variability

`Flow IAT Std / Flow IAT Mean`, dimensionless and nonnegative, with positive mean and at least three packets. The exclusive exclusions were 227,217 zero denominators and 6,224,708 insufficient-packet flows. Valid ATTACK support was LDAP 2,392, MSSQL 2,289, NetBIOS 6,857 and Portmap 671. BENIGN validity was 80.32% versus 0.189% for ATTACK. Natural samples retained 315 and 333 finite cases, with median about 1.732, p99 6.428 and 5.929, maxima 28.562 and 15.947, and skewness 9.79 and 5.76. In the ATTACK-conditioned samples only 50 and 42 values were finite and Spearman was undefined. Natural rho with duration was +0.742 and +0.716, and with IAT maximum +0.734 and +0.699. Matched MI retained 9,676 BENIGN and only 25 or 18 ATTACK. Raw/adjusted candidate MI was 0.003759/0.002986 and 0.002687/0.001913 nats. Slight matched advantages over individual timing baselines arise in this tiny retained population and do not establish extra information. The near-1.732 concentration and exporter handling of gap counts and standard deviation with short flows require semantic review. Small denominators affect tails.

Directional IAT variants remain support screens only. CV-IAT-FWD supported 15,862 flows (0.2450%) and CV-IAT-BWD 3,243 (0.0501%). Neither has a transformed output, MI estimate, or feature recommendation.

## Owner decisions and reproducibility

Keep the frozen ordered 66-feature baseline and 16 exclusions. If the owner advances feature review, consider duration compression first as a same-column replacement; keep backward-byte compression secondary. Treat packet share as an optional deterministic append requiring joint redundancy and directional semantics review. Defer the three remaining ratio candidates on current evidence. These priorities express evidence strength under the approved design and preserve the existing experiment budget. Univariate association and first-order adjusted MI cannot establish predictive performance, independent multivariate information, robust attack-family coverage, or December generalization. All six candidates remain provisional.

The reviewed exports did not resolve exporter units and directional conventions, Flow ID recurrence and timestamp semantics, availability at a real deployment, correlation support on thin groups, role of missingness as a capture proxy, or whether the fit-only patterns transfer. No source rows, Fold 3 feature statistics or December data were accessed for this review. No HPC job, fit, selection, transformed dataset, or V2.0 ML/DL training occurred during the review, and no V2.0 models have been trained.

Local regression suites passed 201 tests (84 data pipeline, 77 Phase 6, 30 Phase 6.4 and 10 analysis). The analysis suite includes known-answer MI and checksum, inventory and tamper checks. A fresh verification reproduced the numerical outputs byte-for-byte and an existing output directory was refused. Figure provenance, 21 image/vector files, seven index entries, portability and status vocabulary were checked.

From the repository root, verify into a **new** versioned directory. The raw result bundle stays local.

```powershell
$p = 'hpc/results/phase6/phase64_real_fold2_v2_001'
$analysis = 'reports/dataset/phase6/phase64_real_fold2_v2_analysis_reproduction_001'
python -B scripts/verify_phase64_real_results.py --archive "$p.tar.gz" --sidecar "$p.tar.gz.sha256" --extracted-root "${p}_verified" --output $analysis
.venv-plot/Scripts/python.exe -B scripts/plot_phase64_real_results.py --input $analysis --output reports/figures/phase6_feature_engineering/phase64_real_fold2_v2_analysis_reproduction_001
```

The renderer also accepts the committed versioned numerical inputs. [Verification receipt](phase64_real_fold2_v2_analysis_001/verification.json) · [Recomputed MI with contingency tables](phase64_real_fold2_v2_analysis_001/candidate_mi_recomputed.csv) · [Figure provenance](../../figures/phase6_feature_engineering/phase64_real_fold2_v2_analysis_001/figure_provenance.json) · [Global figure index](../../figures/FIGURE_INDEX.csv)
