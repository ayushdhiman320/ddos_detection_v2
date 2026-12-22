# D070 batched binary development plan

The shared binary ML track prepares ML1 Logistic Regression, ML2 Random Forest and ML3 XGBoost together. The parallel track prepares genuine completed-flow sequences and DL1 BiLSTM plus DL2 CNN-BiLSTM. This checkpoint authorizes planning only for the model and sequence tracks. No model or sequence implementation was added.

| Model | Preliminary pilot request per fold/job | Readiness dependency |
| --- | --- | --- |
| ML1 Logistic Regression | 1 CPU, 8 GiB, 0 GPU | Verified B standard-scaling artifact and sparse/dense bounded loader choice. |
| ML2 Random Forest | 4 CPUs, 16 GiB, 0 GPU | Verified B identity-scaling artifact, capped trees/depth/sampling and measured memory. |
| ML3 XGBoost | 4 CPUs, 16 GiB, 0 GPU | Verified B identity-scaling artifact, target library and CPU histogram compatibility. |
| DL1 BiLSTM | 4 CPUs, 16 GiB host RAM, 1 GPU | Genuine causal windows, verified sequence artifact, available GPU and framework/runtime test. |
| DL2 CNN-BiLSTM | 4 CPUs, 16 GiB host RAM, 1 GPU | Same grouping/window protocol as DL1, measured activation and batch memory. |

These requests are planning estimates for bounded pilots. Review walltime, queue allocations, estimator threads, per-user limits and available toolchain before submission. Start with at most two CPU jobs and one GPU job concurrently if authorized, then adjust based on measured memory and queue policy. Group arrays only when resource and lifecycle requirements match. ML2/ML3 can share compatible immutable per-fold B preprocessing state, subject to an explicit artifact profile-compatibility check. ML1 uses its standard-profile artifact. DL requires independently validated sequence loading, input availability and matching standard preprocessing. No feature-axis pseudo-sequences.

Create explicit model/fold/seed run manifests, immutable outputs and distinct checkpoint directories. Fix deterministic fit sampling, benign/raw-label minimums, class weighting or sampling policy, and seeds before job submission. Never rebalance validation. Record per-job timings, support and failures. Retry a failed unit using a new run ID with referenced provenance rather than overwriting a result. Add consolidator checks for expected model/fold pairs, failures, artifact/schema consistency and missing units before reporting. Preserve D040 binary macro-F1 per fold and the unweighted Fold 2/Fold 3 average, separate Fold 1 stress results, ATTACK recall, BENIGN FPR, balanced accuracy, confusion matrices and per-label recall/support. Use the fixed 0.5 score threshold where applicable. Fit-only grouped temporal OOF remains the requirement for any separately approved calibration. Final validation is natural prevalence. December remains locked.

After operational B freeze, real independent per-fold artifacts and explicit model-training approval, eligible ML jobs may launch together. No ML1 completion prerequisite exists for another independently ready ML configuration. DL may join only after Phase 9 genuine sequence validation and target GPU/runtime acceptance. Preserve completed-flow causal grouping and windows within allowed chronology and partition boundaries. Fold jobs are execution units within the fixed 14 core and two optional configurations.
