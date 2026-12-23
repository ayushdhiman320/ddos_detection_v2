# D072 Fold 3 interpretation and target CPU acceptance

**Disposition.** The authorized November Fold 3 confirmation corroborates the locked Fold 2 Representation B decision for the specified descriptive checks. The downloaded target `ddos_env` evidence supports CPU synthetic compatibility acceptance for ML1–ML3 and DL1–DL2. Operational freeze and real preprocessing still require owner decisions. GPU compatibility is blocked at scheduler device visibility. No production release is activated.

## Evidence verification

Both downloaded archives match their sidecars. The verifier checks the exact regular-file inventory, matches every member with the reviewed extraction, and independently verifies the Fold 3 result digest, the activation release receipt and frozen D068, split, containment and support identities. It reconstructs totals from the aggregate rows and checks stratum, pair and sample inventories. It compares the CPU receipt to the reviewed source ZIP, stack and generated bridge reference. It also checks the complete downloaded unit test log. [Verification receipt and numerical tables](d072_followup_verification_v1/)

The Fold 3 result SHA256 is `07b4cd06217525c89664778c6f1749e3d0057aad8ea39763effe7660c929ff2e`. The archived application exit status is 0. The archived application receipt records 1,275.559 seconds, 858,796,032 bytes peak RSS and one source traversal. The owner reported 1,275.59 seconds, PBS exit 0 and a verified completion marker. The runtime difference is approximately 0.03 seconds. Use the application receipt for local provenance. The scheduler log and separate completion marker are absent from this download.

## Fold 3 descriptive interpretation

The 20,364,525 routed rows reconcile to 14,556,097 inner-fit assignments, 4,890,238 inner-validation assignments, 875,240 embargo rows, 7,779 outer diagnostic assignments and 35,171 excluded before those partitions. Of the fit assignments, 633 fail eligibility. Only the 14,555,464 eligible fit rows inform feature statistics. The other partitions supply routing support only. Frozen validation eligibility independently reconciles to 4,890,145 rows.

| Eligible inner-fit support | Fold 2 | Fold 3 |
| --- | ---: | ---: |
| Total | 6,473,810 | 14,555,464 |
| BENIGN | 12,047 | 16,830 |
| ATTACK | 6,461,763 | 14,538,634 |
| LDAP | 1,915,122 | 1,915,122 |
| MSSQL | 702,184 | 5,787,453 |
| NetBIOS | 3,657,497 | 3,657,497 |
| Portmap | 186,960 | 186,960 |
| UDP | 0 | 2,991,602 |

The larger Fold 3 fit interval adds extensive MSSQL and UDP support, with BENIGN decreasing from 0.186% to 0.116% of eligible fit. Rolling-origin fit intervals overlap. The two BENIGN seed views are a census of the same support, and ATTACK seed samples can share rows. These checks establish descriptive stability under the specified scopes. They do not establish statistical independence, exporter identity, detection quality or temporal generalization.

### Seven predeclared pairs

All 28 signed observations are measured and exceed +0.999, clearing +0.95, +0.99 and +0.999 in every class/seed view. Each BENIGN and ATTACK observation has 16,830 and 25,000 finite pairs respectively. The minima below summarize four observations per pair. Near-unity rank agreement supports the existing omissions and does not prove rowwise equality or an exact exporter formula. [Signed pair/seed evidence](d072_followup_verification_v1/pair_seed_comparison.csv)

| Omitted → retained | Fold 2 minimum ρ | Fold 3 minimum ρ |
| --- | ---: | ---: |
| Subflow Fwd Packets → Total Fwd Packets | 1 | 1 |
| Subflow Bwd Packets → Total Backward Packets | 1 | 1 |
| Subflow Fwd Bytes → Total Length of Fwd Packets | 1 | 1 within floating-point precision |
| Subflow Bwd Bytes → Total Length of Bwd Packets | 1 | 1 |
| Avg Fwd Segment Size → Fwd Packet Length Mean | 0.9999980616 | 0.9999977971 |
| Avg Bwd Segment Size → Bwd Packet Length Mean | 0.9999999410 | 0.9999999642 |
| Packet Length Variance → Packet Length Std | 0.9999998998 | 0.9999998773 |

### Availability and conditioning

All 59 eligible inputs have finite values in each measured stratum. There are no recorded invalid-after-cleaning values under the collector's checks. The same three columns account for unavailable values in both folds. `Flow Bytes/s` and `Flow Packets/s` each have 468,347 unavailable values in Fold 3 (3.218% of fit, 201 BENIGN and 468,146 ATTACK), versus 227,217 per feature in Fold 2 (3.510%). `Bwd Header Length` has 46 masked negatives in Fold 3, all BENIGN, versus 17 in Fold 2. These are per-feature counts. The export does not establish a joint missing-row count. The collector supplies no dedicated `-1` sentinel tallies and no direct full-row transform or dependency-scope proof. Sentinel behavior remains a synthetic verification and exporter/deployment limitation. [Exact availability by class and raw label](d072_followup_verification_v1/feature_availability.csv)

The positive-only Type-7 median scale is 1 exported duration unit in both folds and seeds. Positive support out of 100,000 natural sampled rows is 96,425/96,489 in Fold 2 and 96,766/96,781 in Fold 3 for seeds 20261205/20261206 respectively. The first seed supplies each fold's reference scale. Fold 3's exact cleaned input range 0 to 119,995,583 maps to finite outputs 0 to 18.6029655. Both natural seed samples have 100,000 finite paired observations and rank agreement +1. Valid zeros were preserved. These scale values remain descriptive until a separately approved acquisition run re-estimates and verifies its state.

At the reference seed, Fold 2 original p99 is 51 and Fold 3 p99 is 218,451 in exported units. On the paired log scale, p99 is 3.9512 and 12.2943. Original Q1/median/Q3 is 1/1/1 for Fold 2 versus 1/1/2 for Fold 3. Skew drops from 49.79 to 3.92 in Fold 2 and from 69.23 to 2.26 in Fold 3. The second seed shows the same broad pattern. This is a real fit-population shift under the fixed sample convention, with preserved support and no identified material contradiction to log conditioning. The figure and table support a conditioning claim only, and give no reason to retune D068. [Paired duration values](d072_followup_verification_v1/duration_comparison.csv) · [Measured figure](../../figures/phase6_feature_engineering/d072_fold3_confirmation_v1/d072_paired_duration_skew.pdf)

## CPU acceptance and independent GPU blocker

Accept `ddos_env` for the **generated CPU compatibility scope** of release `binary_ddos_env_synthetic_v1` with ZIP SHA256 `e727a9fadf206923c967e41021a2dad2a83e500e9f123c3994129e02aaa652d7`. Independently verified the exact target stack, all 48 bridge vectors with zero absolute error, all five checkpoint smokes and 11 passing tests without skips in 5.151 seconds. The archived tests include the closed-runner assertion. Local ZIP, manifest and index match their reviewed hashes. Target before/after release checks, standalone closed gate output and scheduler identity/completion are owner-reported; the downloaded CPU bundle contains only the result JSON and test log. This acceptance covers the model environment for generated CPU fixtures and the JSON bridge. Production artifact and training acceptance remain separate.

The GPU attempt was blocked before either CUDA model smoke. The owner reported eight visible GPUs after requesting one H100, with `PBS_GPUFILE`, `CUDA_VISIBLE_DEVICES` and `NVIDIA_VISIBLE_DEVICES` unset. Driver 570.124.06 reported CUDA 12.8, and PyTorch was built for CUDA 12.1. These are inventory observations. The next GPU attempt requires cluster-confirmed device isolation for one allocated device. Preserve the one-visible-device safeguard and avoid local device selection. DL additionally remains gated on Phase 9. The CPU ML preparation has no dependency on this GPU blocker.

## Next owner checkpoint

Review the descriptive result, the CPU acceptance and the [operational freeze and batch plan](PHASE6_6_D072_B_ACQUISITION_AND_ML_PLAN.md). The frozen research schema and existing splits remain authoritative. The prior Phase 5 Fold 3 aggregate and bounded-preview exposure remains disclosed, along with unresolved timestamp semantics, Flow ID recurrence and exporter/deployment limitations. No additional source access, December access, real artifact fit, sequence activation, HPC submission or real training took place during this review.

## Reproduction

Run from the project root using the two named local downloads, their verified extractions and both reviewed local transfer ZIPs and receipts. Use unused, project-owned output paths. The verifier publishes only the allowed aggregate tables and receipt. The plot uses that CSV and can also be reproduced from the committed table alone.

```text
python -B scripts/verify_d072_followup.py --output reports/dataset/phase6/d072_followup_verification_recheck
python -B scripts/plot_d072_fold3_confirmation.py --table reports/dataset/phase6/d072_followup_verification_v1/duration_comparison.csv --output reports/figures/phase6_feature_engineering/d072_fold3_confirmation_recheck
```

Local generated regression checks passed 22 Phase 6.6 tests, 7 dedicated activation tests and 11 binary tests. The separate 11-test target result is recorded above.
