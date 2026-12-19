# Phase 6.4 HPC synthetic verification results • 2026-12-19

The owner accepted target-HPC synthetic verification of **phase6_4_fold2_preflight_v1**, source commit **b260ada332c4e61a6b6193584c751afe4da296e4**. This closes verification for that release and workload. The real activation release is a separate review item. The evidence contains generated data only.

## Independent checks

The downloaded SHA256 was **d6e9ccd3897eab463d1a7502a760376257998ff7063b652be0002acb21eed257**. All **13 archived files**, including **10 assessment files**, matched their extracted bytes. The **nine output hashes** in assessment provenance matched. The archived log's release identity matches the published preflight receipt. The exact config, manifest, support reference and registry digests match the assessment provenance. The direct application exit record, scheduler exit and completion marker agree on success.

The verifier reconciled 30 support records, 64 candidate quality records, 384 sampled distribution records, 108 correlation records, 72 MI records and 1,176 seed-sensitivity records. It checked support and reason conservation, candidate domains, scale membership and monotone endpoint arithmetic, correlation support and status, and consistent seed subtraction. Matching complete-case class support and target entropy were verified. MI and first-order adjustment were independently recomputed from exported contingency tables. Aggregate checks cannot reconstruct individual bottom-k membership, positive sample values, pairwise source ranks or the underlying host clocks. Runtime source stability and the reported memory measurements are provenance claims corroborated by the recorded reports, without independent host counters.

| Synthetic partition | Assigned | Eligible | Excluded |
|---|---:|---:|---:|
| Inner fit | 156,000 | 130,000 | 26,000 |
| Inner validation | 26,000 | 26,000 | 0 |
| Embargo | 26,000 | 0 | 26,000 |
| Outer validation | 26,000 | 0 | 26,000 |
| Outside intervals | 26,000 | 0 | 26,000 |
| Total | 260,000 | 156,000 | 104,000 |

Eligible fit support was 6,500 BENIGN and 123,500 ATTACK. Both seeds retained 100,000 natural and 25,000 ATTACK observations plus four saturated 12,047-entry attack-label heaps. The BENIGN census was 6,500. Each original balanced MI sample was 6,500 per class before pair-specific validity checks.

## Target environment and resources

The verified job used Python **3.11.11**, pandas **1.5.3**, NumPy **1.26.4**, and 20,000-row chunks. The target tests discovered **22**, with **21 passed**, **one skipped** for the optional plotting dependency, and **zero failed**. The direct app marker was present and the real-data gate was closed. Scheduler state was F, scheduler Exit_status=0, application exit 0, and Stageout_status=1. This is consistent with complete direct project-owned output and a stageout flag whose cause remains unknown.

The scheduler and wrapper each reported 37 seconds. The scheduler recorded 34 CPU seconds and a separate CPU utilization field of 72%. The Python workload reported **31.636 s** end to end, including **8.984 s** fixture generation and **22.345 s** collector time before provenance serialization. The collector includes **14.476 s** stream/setup and **7.841 s** statistical finalization, plus about **0.027 s** residual publication and bookkeeping. Finalization is nested inside the collector. The wrapper includes verification, dependency tests and other work outside the Python workload.

| Memory field | Observed |
|---|---:|
| Scheduler mem | 644,896 KiB |
| Scheduler vmem | 921,632 KiB |
| Application Linux peak RSS | 743,153,664 bytes (708.7 MiB) |
| Application Linux RSS after finalization | 740,577,280 bytes (706.3 MiB) |
| Prior local Windows peak working set | 606,498,816 bytes (578.4 MiB) |

The prior Windows workload took **62.860 s**. These are single cross-environment observations with different system software, CPU and I/O contexts. The two peak memory counters are distinct. No controlled speedup or guaranteed real-data runtime follows. Retain **one CPU, 8 GiB, eight hours, no GPU**, and the 7 GiB Linux current-RSS guard.

The scheduler log has no timezone offset. It reports start 13:27:09 and completion 13:27:47 on December 19. The wrapper records 07:45:38Z and 07:46:15Z. Assuming IST for the scheduler, the application start appears **11 min 31 s earlier** than scheduler start and the completion appears **11 min 32 s earlier**. That timezone assumption and the underlying offset remain unresolved. Use direct logging and review trusted compute-node UTC before a future private approval window.

## Reproduction and figures

The numerical inputs are in [verification.json](../../figures/data/20261219_phase64_hpc_synthetic_001/verification.json). The [figure provenance](../../figures/data/20261219_phase64_hpc_synthetic_001/figure_provenance.json) records captions, software, and the input hash. The figure index contains three portable entries covering runtime, memory and sample saturation. No assessment was rerun to render these figures.

The verifier script, **scripts/verify_phase64_hpc_evidence.py**, accepts the private archive, expected SHA256, extraction root and scheduler archive-member path and refuses an existing output directory. The renderer **scripts/plot_phase64_hpc_verification.py** consumes the sanitized versioned summary. Keep the original archive, logs, and scheduler output private and unchanged. See the [activation runbook](../../../runbooks/phase64_fold2_activation_runbook.md) for the separate release.

## Activation-package preparation verification

Local suites passed 84 data-pipeline, 77 Phase 6, 8 analysis, and 27 Phase 6.4 tests. The real launcher and PBS wrapper passed local Bash syntax checks. The same 27 Phase 6.4 tests passed in an isolated activation extraction. Its real entry point refused the unauthenticated request before source access. The exact activation extraction passed integrity checks before and after the suite, and the accepted preflight ZIP retained its original digest. See the [activation receipt](PHASE6_4_ACTIVATION_RECEIPT_v1.json) for the immutable identities. Target verification of the activation package and actual real execution remain separate pending steps.
