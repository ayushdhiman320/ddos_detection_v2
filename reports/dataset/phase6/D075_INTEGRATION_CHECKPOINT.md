# D075 binary, Phase 9 and taxonomy integration checkpoint

The approved D074 Fold 1 operator workflow can continue independently. This implementation uses built-in generated fixtures and a pinned published aggregate. It introduces no model, feature method or experiment slot. The immutable Fold 1 release, run authorization and operator instructions were outside the changes.

## Track A · ML1–ML3

The batch adapter consumes model-specific B artifacts and reuses D068 transformation, the existing Logistic Regression, Random Forest and XGBoost constructors and the D040 accumulator. Generated execution verifies all three artifact identities, fit support and eligibility before fitting any of the generated models. One fit replay selects a shared bounded cohort with per-label heaps using the existing stable hash order, protected strata and largest-remainder quotas. The helper defaults to the proposed 50,000-row cap and protected strata for future review. The runnable fixture applies its explicitly smaller 100-row cap and existing reduced smoke settings.

One distinct validation replay cleans validation features only, streams all eligible rows in batches, and accumulates natural-prevalence class and raw-label metrics without retaining per-row scores. Fit and validation replays reconcile to the independent reference and each other. Checkpoint reload, member digests and a final atomic marker gate generated batch consolidation. The existing fold summarizer keeps Fold 1 separate and computes the unweighted Fold 2/3 macro-F1 mean. Generated metrics stay in local fixture outputs. Changing the cap or the weighting of real model fits remains a separate decision.

The verified production artifact loader from acquisition remains a prerequisite for the real learner adapter. The new real-batch entry point refuses before inspecting source or artifact inputs. An acquisition approval does not grant learner execution. The next CPU review must bind the real model/fold artifacts, accepted support, separate source and pilot/training scope, vetted learner release and live resource limits. No claim is made about production throughput from the synthetic trials.

## Track B · Phase 9 and DL1/DL2

The new bounded replay consumes one ordered capture, fold, partition and interval at a time. It retains a capped completion heap and a fixed history per monitored group. It admits a history flow only when its latest plausible completion precedes the anchor timestamp, and rejects histories with ambiguous order between historical timestamp interpretations. It uses the same duration conversion as containment, including fractional microseconds, and retains original duration and context separately from the transformed 59-value feature vector. Coverage reconciles excluded boundary rows, cold starts, ambiguous histories and emitted windows, with raw anchor-label counts. Ordering violations, segment changes and memory bounds fail closed.

The generated bridge transforms eligible prepared rows using the existing fitted B adapter and hands `[batch, sequence_length, 59]` tensors to the existing DL1 and DL2 evaluation path. Both remain the same model configurations. The CUDA helper requires exactly one scheduler-visible device. Live GPU binding remains unconfirmed. Before real sequence activation, review the upstream canonical ordering and event identity checks, the capture and monitored grouping policy, real coverage and approved storage limits, and verify the target CUDA path independently. Real sequence construction and DL training remain closed.

## Track C · Phase 4 and Protocol B

The review reader checks the exact published Phase 4 aggregate inventory hash. Its support reporting uses the November aggregate column only. It preserves 19 raw labels, includes the unresolved alias and WebDDoS decisions and leaves every hierarchy mapping provisional. The generated block checker rejects overlapping blocks within a capture and reports empty partitions, missing supervised labels and unmapped labels while preserving raw support. It exercises a held-out block contract while authorizing no source inventory or partition assignment. Protocol B remains inactive and December remains locked.

## Reproduction and owner review

Run from the repository with the existing local `ddos_env`-compatible CPU test stack. Choose unused output paths. The batch command writes tiny generated checkpoints and metric reports in the selected directory. Keep generated artifacts and metrics out of scientific performance reporting.

```text
python -B scripts/run_d075_integration.py --synthetic-batch --fold 1 --output <new-local-generated-directory>
python -B scripts/run_d075_integration.py --taxonomy-review --output <new-aggregate-review-json>
```

The regression suite exercises all three folds and the five existing binary model interfaces. With `src` and `scripts` on `PYTHONPATH`, run `python -B -m unittest discover -s tests/d075 -v` and `python -B -m unittest discover -s tests/binary -q`. The shared acquisition refactor is checked with `tests/phase66/test_phase66_paths.py` and the dedicated activation suite using the existing local producer stack.

| Local verification | Result |
| --- | --- |
| D075 integration | 8 passed. Nine ML model/fold runs shared three 100-row fit cohorts and scored all 120 generated eligible validation rows per fold. The sequence replay matched the existing builder and emitted 26 windows in the reference segment. Both DL models scored that same window view. |
| Existing binary tests | 11 passed, including generated round trips and source refusal. |
| Affected acquisition path tests | 9 passed using the local producer environment. |
| Activation regression suite | 5 passed using the local producer environment. |

All changed Python modules compiled locally. The three real CLI routes refused before creating output, and the taxonomy CLI produced the 19-label review from the pinned inventory. The activation ZIP retained its D074 digest. Target-HPC verification of the changed ML and Phase 9 code is pending.

Batch the next owner review around independently verified Fold 1 evidence when it arrives, the still-pending ML pilot and learner activation proposal, Phase 9 real sequencing and GPU checks, and taxonomy/Protocol B data scope. Keep their gates independent. The 14 core configurations and two deferred options remain fixed.
