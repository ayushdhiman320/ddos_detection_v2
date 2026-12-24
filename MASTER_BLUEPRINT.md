# DDoS Detection V2.0
## Revised Master Project Blueprint, Research Methodology and Codex Development Specification

---

# 1. Instructions and context synchronization

We have discussed and substantially refined the research methodology and proposed model architecture of DDoS Detection V2.0 with ChatGPT.

This document describes the updated research direction, experimental scope, proposed architecture, development roadmap and implementation constraints.

You must integrate this specification with the existing repository, completed work, previous master blueprint, Decision.md, flow.md, important_paper.md and HPC documentation.

Do not restart the project.

Do not discard completed scripts, reports, audits or previous findings.

Do not generate the entire codebase at once.

Do not begin model training prematurely.

Where this specification explicitly revises an earlier architectural decision, record the revision. Where it introduces a provisional research decision, do not treat that decision as finalized.

If there are conflicts with the previous authoritative blueprint, identify them and request approval before implementing conflicting changes.

In particular, the existing December 1 test-data restriction remains active until explicitly revised.

Development must proceed incrementally, with user review and approval at important research checkpoints.

---

# 2. Project overview

**Project name:** DDoS Detection V2.0

**Project type:** College faculty-guided minor research project with a planned research paper and working real-time detection system.

**Primary dataset:** CICDDoS2019.

**Research domain:** Network intrusion detection, DDoS attack classification, hierarchical machine learning and temporal deep learning.

**Proposed model name:** BAH-CNN-BiLSTM.

**Full name:** Behavior-Driven Asymmetric Hierarchical CNN-BiLSTM.

**Proposed research paper title:**

A Behavior-Driven Asymmetric Hierarchical CNN-BiLSTM Framework for Real-Time DDoS Attack Detection and Fine-Grained Classification.

The title and model acronym are working names and may be revised later.

## 2.1 Primary objectives

1. Detect malicious DDoS traffic from network flow observations.
2. Distinguish benign traffic from attack traffic.
3. Identify the underlying attack mechanism.
4. Identify behavior-driven reflection attack subfamilies.
5. Classify the specific attack type using specialized classifiers.
6. Compare the proposed architecture against traditional machine learning and deep learning baselines.
7. Evaluate the impact of behavior-driven grouping and asymmetric classification depth.
8. Develop a working real-time detection and monitoring system.
9. Produce reproducible research results suitable for a research paper.

The primary objective is not simply to achieve high accuracy. The methodology must be scientifically defensible, leakage-controlled, reproducible and computationally feasible.

---

# 3. Current project status

The following work has already been completed.

## Phase 0 — HPC and workspace inspection

Completed.

## Phase 1 — Dataset discovery and profiling

Completed.

Existing profiling scripts and reports must be preserved.

## Phase 2 — Binary split design and assignment audit

Completed as a read-only audit.

No permanent split datasets were created.

## Phase 3 — Training-only exploratory data analysis

Complete and accepted by the owner on 2026-12-02. The training-only EDA and focused feature-quality audit are documented in `reports/dataset/phase3/eda_binary_train_20261128_001/`. No preprocessing or model training was performed.

The owner approved Protocol A binary cleaning: 16 exclusions from 82 candidates, leaving 66; flow-rate undefined values to NaN; train-only median imputation; retain valid zero durations; preserve rows; mask invalid negative `Bwd Header Length`; preserve initial-window -1 provisionally; exclude metadata; retain ports/protocol provisionally; no arbitrary clipping. See `EDA_INTERPRETATION.md` and `feature_decision_table.csv`. Reassess these choices independently for Protocol B.

## Current status authority

D049 closed Phase 5 for the three frozen Protocol A binary folds and their independent fit-only artifacts and previews. D060 records the V8 Fold 1/Fold 2 statistical audit and aggregate analysis. D062 closes Phase 6.3 after the owner accepted the analysis corrections. D066 and D067 record Phase 6.4 assessment and closure. D068 fixes the ordered 59-feature research decision with seven omissions and LOG-DURATION as its sole replacement. D069 closes Phase 6.5 and adopts the canonical portfolio and shared B assignment for the five binary configurations. D070–D073 cover targeted Fold 3 confirmation, generated implementations and target compatibility evidence. D074 approves the exact Phase 6.6 operational freeze and one conditional Fold 1 acquisition. Later fold fits, training, real Phase 9 sequence activation, Protocol B, December and deployment still require their own approvals. Earlier checkpoint entries below describe their historical states. See [Project Status](PROJECT_STATUS.md) and [Decision.md](Decision.md).

## Dependency-based execution strategy (D075)

The phase numbers define scientific gates and deliverables. Preparation proceeds in four parallel tracks as dependencies permit.

| Track | Preparation | Release gate |
| --- | --- | --- |
| A · Binary ML | Continue the exact approved Fold 1 workflow and review its returned evidence. Prepare the independent Fold 2/3 contexts, ML1–ML3 production adapter, bounded pilot and shared scoring together. | Fold 1 acceptance and separate Fold 2/3 approvals before those fits. Verified fold/model artifacts and separate pilot or training approval before each authorized model job. |
| B · Deep learning | Develop genuine Phase 9 windows and DL1–DL2 using generated fixtures. Resolve scheduler GPU binding in parallel. | Real sequence activation and loader/artifact validation, confirmed single-device allocation and a passing target CUDA check, followed by distinct training approval. |
| C · Multiclass and hierarchy | Use authorized aggregate evidence for Phase 4 and Protocol B methodology. Prepare ML4–ML6, DL3–DL4, Phase 8 and H1–H3/P1 with reusable components. | Exact taxonomy, source and split approval, independent fit-only artifacts, required class support, and Phase 9 for temporal systems. Freeze behavior-driven groups only from authorized training-side evidence before applying the approved evaluation protocol. |
| D · Deployment and research documentation | Prepare methodology, architecture diagrams, inference and dashboard interfaces and reproducible reporting alongside the other tracks. | Verified outputs before reporting performance and explicit approval plus exporter, completed-flow availability and serving parity evidence before live deployment claims or activation. |

Keep D068, D074, D040, the frozen intervals and containment, both ordered representations, all 16 exclusions and the D069 portfolio authoritative. The 14 core slots are ML1–ML6, DL1–DL4, H1–H3 and P1. P2 and P3 are deferred until the core configurations and essential project deliverables are complete. The earlier Phase 4 suggestion of a second full Protocol B matrix remains historical. No additional slots, feature methods or models enter the current plan. Unchanged accepted artifacts, code paths and environments keep their verification status within the accepted scope. Relevant changes require targeted regression and target checks where they affect target behavior. The roughly 15-working-day target is a planning horizon conditioned on benchmarks, infrastructure, availability and explicit approvals. See the [dependency graph and critical path](EXPERIMENT_PLAN.md#d075-dependency-based-core-execution-plan).

The preparation interfaces stream ordered completed-flow windows and independently reconcile raw-label support by segment and frozen partition. DL1/DL2 use shared fit-only tuning, checkpoint reload and held-out evaluation. The hard hierarchy uses supplied routes with true-path fit targets and bounded specialist evaluation on the routed population. H1/H2 retain mechanism-level routing, H3 retains service-based asymmetry, and P1 requires separately approved training-side behavioral grouping. See the [activation review and verification](reports/dataset/phase6/D075_INTEGRATION_CHECKPOINT.md#dependency-checkpoint-while-fold-1-is-queued).

## Work pending at the original blueprint checkpoint

- Final attack taxonomy and canonical mappings.
- Protocol B hierarchical dataset split.
- Dataset-level preprocessing fit/transform, using the implemented reusable pipeline after the internal split is frozen.
- Feature engineering.
- Feature selection.
- Preprocessing artifacts.
- Temporal sequence construction.
- ML model implementation and training.
- Deep learning model implementation and training.
- Behavior-driven hierarchy construction.
- Hierarchical model training.
- Final evaluation.
- Real-time deployment.

No cleaned dataset, permanent row-level split files, trained models or completed training experiments currently exist in this project.

Do not confuse results from any older DDoS project with this restarted research project.

---

# 4. Workspace and HPC environment

Local Windows repository:

`E:\ddos_detection_v2`

HPC project directory:

`/home/richa.kumari/ayushminor/ddos_detection_v2`

HPC source dataset:

`/home/richa.kumari/ayushminor/dataset`

Current Python environment used for profiling:

`/home/soft/anaconda3/envs/pandas1.5.3/bin/python`

Job scheduler: PBS.

Previously used queue: workq.

Profiling jobs have used one CPU and no GPU.

Compute-intensive jobs must run on allocated compute nodes, not on the HPC login node.

The current profiling environment is not automatically assumed to support PyTorch GPU training.

Before deep learning development, separately inspect:

- Available GPU nodes.
- CUDA version.
- NVIDIA driver compatibility.
- PyTorch installation.
- GPU architecture support.
- Available CPU and RAM resources.
- PBS resource request syntax.
- Installed ML libraries.

Do not assume that previous HPC environments or GPU configurations are compatible.

## 4.1 User workflow

The user uploads project scripts to HPC manually.

Whenever new files need to be uploaded, provide:

- Exact local file paths.
- Exact Windows PowerShell SCP commands.
- Exact HPC destination paths.
- Exact HPC submission commands.
- Job monitoring commands.
- Output verification commands.
- Commands to download the resulting reports.

Clearly distinguish Windows PowerShell commands from commands executed inside the HPC shell.

Do not require uploading every local research markdown document to HPC.

Do not invent the SSH hostname, job ID or output filename if it has not been established.

---

# 5. Dataset profile and verified findings

The completed Phase 1 profiling covered:

- 18 CSV files.
- 70,427,637 observations.
- 31,055,543,940 bytes.
- 88 matching ordered columns.
- Zero timestamp parsing failures.
- 249,152 rows containing at least one blank cell.
- Approximately 4.09 million infinite numeric field values, mainly in flow-rate columns.
- 113,828 benign observations.
- 70,313,809 attack observations.

Benign traffic represents approximately 0.1616% of the complete dataset.

The dataset is severely imbalanced.

No separate benign-only CSV was found in the listed dataset directory.

Benign observations are mixed into attack CSV files.

Labels must always be obtained from the Label column, not inferred from filenames.

Some CSV files contain multiple attack labels.

## 5.1 Raw label distribution

| Raw label | Count |
|---|---:|
| BENIGN | 113,828 |
| DrDoS_DNS | 5,071,011 |
| DrDoS_LDAP | 2,179,930 |
| DrDoS_MSSQL | 4,522,492 |
| DrDoS_NetBIOS | 4,093,279 |
| DrDoS_NTP | 1,202,642 |
| DrDoS_SNMP | 5,159,870 |
| DrDoS_SSDP | 2,610,611 |
| DrDoS_UDP | 3,134,645 |
| LDAP | 1,915,122 |
| MSSQL | 5,787,453 |
| NetBIOS | 3,657,497 |
| Portmap | 186,960 |
| Syn | 6,473,789 |
| TFTP | 20,082,580 |
| UDP | 3,867,155 |
| UDP-lag | 366,461 |
| UDPLag | 1,873 |
| WebDDoS | 439 |

## 5.2 Mixed-label examples

- CSV-03-11 LDAP.csv contains LDAP and NetBIOS.
- CSV-03-11 MSSQL.csv contains MSSQL and LDAP.
- CSV-03-11 UDP.csv contains UDP and MSSQL.
- CSV-03-11 UDPLag.csv contains Syn, UDP and UDPLag.
- CSV-01-12 UDPLag.csv contains UDP-lag and WebDDoS.

Never use filenames as ground-truth attack labels.

## 5.3 Flow ID overlap findings

The approximate bottom-k/KMV scan covered all 18 files.

Shared hashes were observed in:

- 43/55 within CSV-01-12 file pairs.
- 13/21 within CSV-03-11 file pairs.
- 7/77 cross-date file pairs.

The largest approximate overlap was between DrDoS_DNS.csv and DrDoS_SNMP.csv, with approximately 588,634 shared unique IDs and estimated Jaccard similarity of 0.0742.

A targeted audit verified 2,723 exact Flow ID strings in deterministic 20,000-ID samples from the two files.

The sampled per-ID time intervals did not overlap.

Median time gap was approximately 66.49 minutes.

These findings indicate that Flow ID strings can recur across separate capture periods.

They do not establish that all matching Flow IDs represent duplicate flow events.

Do not:

- Use Flow ID alone as a split grouping key.
- Remove all repeated Flow IDs as duplicates.
- Include Flow ID as a model input.
- Treat approximate overlap estimates as exact full-dataset counts.
- Treat within-chunk duplicate counts as exact global duplicate counts.

---

# 6. Revised proposed architecture

The previous conventional hierarchy is being extended into a behavior-driven asymmetric hierarchical architecture.

The proposed system has five operational phases and a maximum of four classification stages.

## Phase 1 — Data preparation and feature engineering

Responsibilities:

- Dataset loading.
- Schema normalization.
- Label mapping.
- Leakage-controlled partitioning.
- Missing and infinite value handling.
- Redundancy removal.
- Domain-based feature engineering.
- Feature selection.
- Training-only preprocessing.
- Class imbalance handling.
- Causal temporal sequence construction.

## Phase 2 — Binary attack detection

Classification Stage 1.

Input: Preprocessed flow observations or causal temporal sequences.

Output:

- BENIGN
- ATTACK

Benign traffic exits immediately.

Attack traffic proceeds to the mechanism classifier.

## Phase 3 — Mechanism-based attack-family classification

Classification Stage 2.

Candidate main attack families:

1. Reflection/amplification.
2. Direct UDP flooding.
3. TCP SYN flooding.

These families are based on attack mechanisms rather than arbitrary application service categories.

Exact family membership must be verified before implementation.

## Phase 4 — Behavior-driven reflection subfamily identification

Classification Stage 3, applied only to the reflection branch.

Reflection attacks will be divided into empirically learned subfamilies using training-only behavioral analysis.

The number and membership of these subfamilies must not be manually finalized in advance.

Candidate numbers of subfamilies:

- Two.
- Three.
- Four.

Other attack families bypass this stage.

## Phase 5 — Specific attack type classification

Classification Stage 4 for non-singleton reflection subfamilies.

Each learned reflection subfamily has a specialist classifier.

The direct UDP branch has its own attack-type specialist.

The SYN branch can exit deterministically if it contains only one attack type.

Singleton reflection subfamilies must also exit deterministically rather than training unnecessary one-class classifiers.

## 6.1 Architecture flow

```
Network Traffic
       |
       v
Data Preparation and Feature Engineering
       |
       v
Binary Attack Detector
       |
       +------ BENIGN --> Early Exit
       |
       v
     ATTACK
       |
       v
Mechanism-Based Family Classifier
       |
       +------ TCP SYN --> Early Exit: SYN
       |
       +------ Direct UDP Flood
       |              |
       |              v
       |       UDP Type Specialist
       |              |
       |              +--> UDP
       |              +--> UDP-Lag
       |
       +------ Reflection / Amplification
                      |
                      v
           Behavior-Driven Subfamily Classifier
                      |
             +--------+--------+
             |        |        |
             v        v        v
          Group A  Group B  Group C...
             |        |        |
             v        v        v
          Specialist Classifiers
             |        |        |
             +--------+--------+
                      |
                      v
              Specific Attack Type
                      |
                      v
           Final Prediction and Alert
```

The groups A, B and C above are placeholders, not actual discovered attack subfamilies.

## 6.2 Asymmetric inference depth

| Traffic | Classifiers executed |
|---|---:|
| BENIGN | 1 |
| SYN | 2 |
| Direct UDP flood | 3 |
| Reflection attack | Up to 4 |

These counts assume the provisional taxonomy and ordinary hard routing.

The final model will contain approximately 4 + K - S trainable classifiers, where:

- K is the number of learned reflection subfamilies.
- S is the number of singleton reflection subfamilies.

For example, three non-singleton reflection subfamilies would produce seven trainable classifiers.

The actual number is determined experimentally.

---

# 7. Attack taxonomy and label unification

The raw dataset contains 19 labels including BENIGN.

We need a separate canonical label mapping.

Original source labels must always be preserved.

Never overwrite the original Label column in the source dataset.

## 7.1 Candidate canonical mapping

| Raw label | Candidate canonical label |
|---|---|
| BENIGN | BENIGN |
| DrDoS_DNS | DNS |
| DrDoS_LDAP | LDAP |
| LDAP | LDAP |
| DrDoS_MSSQL | MSSQL |
| MSSQL | MSSQL |
| DrDoS_NetBIOS | NetBIOS |
| NetBIOS | NetBIOS |
| DrDoS_NTP | NTP |
| DrDoS_SNMP | SNMP |
| DrDoS_SSDP | SSDP |
| DrDoS_UDP | DrDoS_UDP |
| UDP | UDP |
| UDP-lag | UDP-Lag |
| UDPLag | UDP-Lag |
| Syn | SYN |
| Portmap | Portmap |
| TFTP | TFTP |
| WebDDoS | WebDDoS |

This mapping is provisional.

The equivalence of attack variants must be verified against dataset documentation and available evidence.

## 7.2 DrDoS_UDP versus UDP

This is an important unresolved taxonomy issue.

The presence of a DrDoS prefix does not automatically prove that the corresponding traffic belongs to a distinct reflection mechanism.

Investigate:

- Official CICDDoS2019 documentation.
- Original dataset research paper.
- Attack-generation methodology.
- Capture descriptions.
- Available protocol and traffic evidence.
- Whether DrDoS_UDP and UDP represent the same intended attack category.

Until verification is complete, preserve them separately.

Possible outcomes:

- Merge both into a canonical UDP category if justified.
- Retain both as distinct attack types if justified.
- Revise their family assignments based on verified mechanisms.

Do not automatically place DrDoS_UDP into reflection solely because of its prefix.

## 7.3 Candidate reflection attacks

- DNS
- LDAP
- MSSQL
- NetBIOS
- NTP
- SNMP
- SSDP
- Portmap
- TFTP

DrDoS_UDP remains unresolved.

The assignments of all reflection candidates, including Portmap and TFTP, must be checked against the dataset's actual attack methodology.

## 7.4 Candidate direct UDP attacks

- UDP
- UDP-Lag

## 7.5 Candidate TCP flooding attack

- SYN

## 7.6 WebDDoS treatment

WebDDoS contains only 439 observations.

Proposed treatment:

- Retain as ATTACK for binary detection.
- Exclude from the primary closed-set fine-grained classification benchmark if independent class coverage is insufficient.
- Document the exclusion explicitly.
- Optionally use it for an exploratory unknown-attack experiment.
- Preserve all original rows.

Do not claim unknown-attack recognition unless an explicit rejection method is implemented and evaluated.

A standard closed-set classifier will otherwise assign an unknown attack to one of its known categories.

Depending on the UDP decision, the primary hierarchy may contain 12 or 13 attack types, excluding WebDDoS.

---

# 8. Research novelty and contributions

## 8.1 Primary candidate novelty: Behavior-driven reflection hierarchy

Rather than manually assigning reflection attacks to predefined groups, construct subfamilies using empirical network traffic behavior.

The methodology combines:

- Domain knowledge for main attack families.
- Class-level traffic distribution analysis.
- Inter-class behavioral similarity.
- Out-of-fold confusion analysis.
- Hierarchical agglomerative clustering.
- Validation-based hierarchy selection.

The objective is to construct reflection subfamilies that support effective classification rather than merely grouping attacks by protocol names.

This is the central research contribution.

## 8.2 Asymmetric hierarchical classification

Different attack branches use different classification depths.

Simple branches exit early.

More complex reflection branches receive additional specialized classification.

Evaluate whether this improves the accuracy–computational-cost trade-off.

Asymmetric depth is a core architectural component, but do not claim that early-exit or hierarchical classification itself is a new invention.

## 8.3 Optional contribution: Stage-specific feature selection

Different classification stages may benefit from different feature subsets.

Potential feature subsets:

- Binary detection features.
- Mechanism classification features.
- Reflection subfamily features.
- Specialist attack classification features.

Compare stage-specific feature selection against a shared global feature set.

This enhancement is optional and must not delay completion of the primary model.

## 8.4 Optional contribution: Confidence-aware routing

Conventional hard-routing hierarchies suffer from error propagation.

If a family prediction is incorrect, the correct attack type may become unreachable.

Investigate calibrated confidence-aware routing:

- High confidence: activate one branch.
- Low confidence: activate a limited number of candidate branches.
- Combine conditional probabilities across hierarchical paths.
- Select the final attack type using calibrated path probabilities.

For reflection attacks:

P(type | x) = P(attack | x) × P(family | attack, x) × P(subfamily | family, attack, x) × P(type | subfamily, family, attack, x)

Shorter branches omit unnecessary conditional terms.

Use validation-only calibration and routing threshold selection.

Temperature scaling is a candidate calibration method.

Confidence-aware routing may reuse trained models and therefore may not require retraining the entire hierarchy.

This enhancement is optional.

## 8.5 Practical research contribution

Evaluate the complete real-time system using:

- End-to-end detection delay.
- Inference latency.
- Throughput.
- Number of activated classifiers.
- CPU and memory utilization.
- Feature extraction overhead.
- Sequence buffering overhead.

## 8.6 Research originality restriction

The originality of the proposed methodology has not yet been established through a complete literature review.

Do not claim:

- First-ever hierarchical DDoS detection model.
- First-ever behavior-driven IDS.
- First-ever CNN-BiLSTM intrusion detection model.
- Guaranteed superiority over existing methods.

Conduct a focused literature review before finalizing novelty claims.

Investigate prior work involving:

- Hierarchical intrusion detection.
- Behavior-driven attack grouping.
- Data-driven attack taxonomies.
- CNN-BiLSTM DDoS classification.
- Conditional computation and early exits.
- Confidence-aware hierarchical classification.
- Real-time flow-based DDoS detection.

Record verified references in important_paper.md or an appropriate literature review document.

Do not fabricate paper titles, citations, DOI values or experimental findings.

---

# 9. Behavior-driven reflection subfamily construction

This process is performed offline.

Clustering must not be executed for every incoming network flow during live inference.

## Step 1 — Obtain reflection training samples

Use only approved hierarchical training partitions.

Use representative class-balanced samples so that TFTP or other majority classes do not dominate the analysis.

Do not access held-out test features for clustering.

## Step 2 — Class-level behavioral profiling

Investigate features such as:

- Flow duration.
- Packet rate.
- Byte rate.
- Forward/backward packet counts.
- Forward/backward byte counts.
- Packet-length distributions.
- Inter-arrival time distributions.
- Active and idle behavior.
- Directional asymmetry.
- Protocol and TCP flag characteristics where appropriate.

Represent each attack class using robust statistics such as:

- Median.
- Interquartile range.
- Selected quantiles.
- Variability measures.
- Standardized class representations.

Avoid relying solely on class means because traffic features can be highly skewed.

## Step 3 — Inter-class similarity analysis

Candidate techniques:

- Standardized Euclidean distance.
- Cosine distance.
- Wasserstein distribution distance.
- Symmetrized out-of-fold confusion similarity.

Do not implement every technique unnecessarily.

Begin with a simple reproducible representation and add complexity only when justified.

## Step 4 — Baseline confusion analysis

Use a suitable ML baseline, preferably the strongest validated tree-based model.

Generate out-of-fold predictions within the training partition.

Use group-aware folds where feasible.

Investigate frequently confused attack pairs.

Do not use test confusion matrices to construct or modify the hierarchy.

## Step 5 — Hierarchical agglomerative clustering

Construct candidate reflection subfamilies.

Generate:

- Inter-class similarity matrix.
- Distance heatmap.
- Hierarchical clustering dendrogram.
- Candidate group memberships.

Choose a linkage method compatible with the selected distance representation.

Investigate two, three and four subfamilies.

## Step 6 — Candidate hierarchy screening

Use relatively inexpensive ML experiments to screen candidate groupings before training multiple CNN-BiLSTM hierarchies.

Evaluate:

- Subfamily separability.
- Specialist classification performance.
- End-to-end validation macro F1.
- Per-class recall.
- Routing errors.
- Group stability.
- Estimated inference cost.

The objective is not simply to maximize clustering silhouette score.

A good clustering solution does not automatically produce a good classification hierarchy.

## Step 7 — Manual service-based comparison

Use a manually defined service-based hierarchy as a comparison baseline.

Candidate manual groups:

- Infrastructure services: DNS, NTP.
- Discovery and management: SSDP, SNMP, Portmap.
- Enterprise services: LDAP, MSSQL, NetBIOS.
- File transfer: TFTP.

These groups are illustrative and must be revised if the verified taxonomy requires changes.

## Step 8 — Select and freeze the hierarchy

Select the final behavior-driven grouping using validation results and computational feasibility.

Freeze the hierarchy before final test evaluation.

Save:

- Canonical label mapping.
- Mechanism mapping.
- Subfamily mapping.
- Similarity configuration.
- Clustering configuration.
- Validation results.
- Random seeds.
- Selection rationale.

---

# 10. Revised experimental scope

The earlier plan contained 31 primary experimental configurations.

That scope is too expensive for the available project timeline and dataset size.

The revised plan contains:

- 14 core experimental configurations.
- 2 optional enhanced configurations.
- 16 maximum primary configurations.

These counts refer to experimental systems/configurations, not individual classifier fits or total HPC jobs.

Hierarchical systems contain multiple classifiers.

Hyperparameter tuning, pilot experiments, additional evaluation protocols and repeated seeds may require additional fits.

Do not train all configurations simultaneously.

Use compatible trained components across experiments where scientifically valid.

## Group A — Traditional machine learning baselines

Three algorithms, each evaluated for binary and flat multiclass classification.

| ID | Model | Task |
|---|---|---|
| ML1 | Logistic Regression | Binary |
| ML2 | Random Forest | Binary |
| ML3 | XGBoost | Binary |
| ML4 | Logistic Regression | Flat multiclass |
| ML5 | Random Forest | Flat multiclass |
| ML6 | XGBoost | Flat multiclass |

Total: 6 configurations.

These algorithms represent:

- Linear statistical classification.
- Bagging-based ensemble learning.
- Gradient boosting.

Do not add Decision Tree, Extra Trees, LightGBM, KNN or SVM unless there is a specific research justification and sufficient time.

Also report a trivial majority-class baseline without training another model.

## Group B — Flat deep learning baselines

| ID | Model | Task |
|---|---|---|
| DL1 | BiLSTM | Binary |
| DL2 | CNN-BiLSTM | Binary |
| DL3 | BiLSTM | Flat multiclass |
| DL4 | CNN-BiLSTM | Flat multiclass |

Total: 4 configurations.

CNN-BiLSTM is the main flat deep learning comparison.

Do not train standalone CNN, LSTM or MLP models as mandatory experiments.

## Group C — Hierarchical comparison systems

| ID | Architecture |
|---|---|
| H1 | Mechanism-based hierarchical ML |
| H2 | Mechanism-based hierarchical CNN-BiLSTM |
| H3 | Service-based asymmetric hierarchical CNN-BiLSTM |

Total: 3 configurations.

For H1, select the strongest appropriate traditional ML algorithm using validation performance and computational cost.

H2 uses the mechanism hierarchy without additional reflection subfamilies.

H3 introduces manually defined reflection subfamilies.

## Group D — Proposed model

| ID | Architecture |
|---|---|
| P1 | Behavior-driven asymmetric hierarchical CNN-BiLSTM |
| P2 | P1 with stage-specific feature selection |
| P3 | P2 with confidence-aware routing |

P1 is mandatory.

P2 and P3 are optional.

If P2 is skipped but confidence-aware routing is feasible, confidence routing may instead be evaluated directly on P1. Document the changed experiment definition.

## 10.1 Final experiment count

| Group | Core | Optional |
|---|---:|---:|
| Traditional ML | 6 | 0 |
| Flat deep learning | 4 | 0 |
| Hierarchical comparisons | 3 | 0 |
| Proposed architecture | 1 | 2 |
| Total | 14 | 2 |

## 10.2 Fair comparison requirements

All directly compared models must use:

- The same approved evaluation partitions.
- Consistent label definitions.
- Equivalent eligible training information.
- Comparable sampling budgets.
- Consistent evaluation metrics.
- Clearly documented preprocessing.

Attack-only flat multiclass models and full hierarchical systems must not be compared using incompatible denominators.

Report both:

1. Attack-only fine-grained classification performance.
2. End-to-end performance including benign traffic and routing errors.

For fair end-to-end comparisons, pair flat attack-type classifiers with an appropriate common binary detector where applicable.

Keep attack-only evaluation and end-to-end evaluation clearly separated.

Do not train or select models using test-set performance.

---

# 11. Computationally efficient training strategy

The complete dataset contains more than 70 million rows.

Do not train every model on the complete dataset.

Use progressive experimentation.

| Stage | Candidate training budget |
|---|---:|
| Pipeline smoke test | 10,000–50,000 observations |
| Pilot experiments | 100,000–200,000 observations |
| Main ML experiments | 500,000–1,000,000 observations |
| Main DL experiments | 500,000–1,000,000 target observations |
| Optional final refinement | Up to 2,000,000 if justified |

These are proposed starting budgets, not finalized sample counts.

For temporal models, distinguish:

- Number of unique source observations.
- Number of target observations.
- Number of generated windows.
- Sequence length.
- Effective training workload.

Overlapping windows can significantly increase computational cost.

## 11.1 Sampling requirements

- Assign partitions before sampling.
- Sample training data only.
- Preserve sufficient minority-class observations.
- Avoid majority classes dominating training.
- Use reproducible random seeds.
- Maintain class and capture coverage.
- Sample coherent temporal blocks/windows for deep learning.
- Do not randomly select unrelated rows and interpret them as a temporal sequence.

Validation and testing should retain their natural prevalence.

If a reduced evaluation subset is required for computational reasons, define it reproducibly before model comparison and disclose the limitation.

## 11.2 Training optimization

- Benchmark pilot training time.
- Measure peak memory usage.
- Use chunked loading.
- Use float32 where appropriate.
- Avoid unnecessary dataset copies.
- Cache approved reusable preprocessing artifacts.
- Use early stopping.
- Limit hyperparameter searches.
- Reuse compatible hierarchy components.
- Submit sequential or small batches of HPC jobs.
- Use GPU acceleration only after environment compatibility is verified.

Do not sacrifice methodological correctness solely to reduce training time.

---

# 12. Dataset splitting and leakage prevention

This is a critical unresolved research decision.

The existing binary split is valid as an audited assignment plan but cannot directly support full hierarchical classification.

## Protocol A — Binary temporal generalization

Preserve the existing chronological split.

Training:

- November 3 before 2018-11-03 15:55:00, using the current parser's UTC interpretation.
- 20,356,746 rows.
- 50,358 BENIGN.
- 20,306,388 ATTACK.

Validation:

- November 3 at or after the cutoff.
- 7,779 rows.
- 6,607 BENIGN.
- 1,172 ATTACK.
- All validation attack observations are SYN.

Testing:

- December 1 collection.
- 50,063,112 rows.
- 56,863 BENIGN.
- 50,006,249 ATTACK.

The late November validation partition is not representative of all attack mechanisms.

Investigate grouped internal validation within the existing November training partition for broader model selection.

Preserve the existing late-period validation as a separate false-alarm/SYN check.

Source timestamps have no explicit timezone offset.

Do not claim the timestamps are genuinely UTC without verification.

## Protocol B — Hierarchical classification

A separate supervised hierarchical classification protocol is required because several attack categories are absent from November training data.

Candidate target proportions:

- Training: 70%.
- Validation: 15%.
- Testing: 15%.

These proportions are targets, not fixed requirements.

Investigate capture-aware and temporal-block splitting rather than random row-level splitting.

Requirements:

- Every retained supervised class must have adequate training coverage.
- Validation must support model and hierarchy selection.
- Testing must be independent.
- Correlated flows and overlapping windows must not cross partitions.
- Duplicate or near-duplicate event leakage must be investigated.
- Partition boundaries must be documented.
- Actual class counts must be audited.

If independent capture-level coverage is unavailable for a class, report the limitation and investigate defensible temporal-block alternatives.

Do not describe within-capture temporal testing as independent cross-capture generalization.

## 12.1 Critical December restriction

The current authoritative specification prohibits accessing December 1 test data for development.

This restriction remains active.

Do not silently use December data for:

- Feature selection.
- Imputation.
- Scaling.
- Hierarchy construction.
- Clustering.
- Hyperparameter tuning.
- Model training.

Before implementing Protocol B, present the user with the conflict and obtain explicit approval for a revised protocol.

If December data is later used for a separate hierarchical development protocol, clearly state that December is no longer globally unseen by the entire research project.

Protocol A models and decisions must remain isolated from Protocol B development information if we retain Protocol A as a temporal generalization experiment.

If that isolation cannot be maintained, revise the evaluation claims accordingly.

## 12.2 General leakage safeguards

- Split before fitting preprocessing.
- Split before constructing overlapping temporal windows.
- Fit imputers and scalers on training data only.
- Fit feature selectors on training data only.
- Learn attack subfamilies from training data only.
- Select hyperparameters using validation only.
- Fit calibration using approved development data only.
- Never tune using final test performance.
- Freeze final models and configurations before final evaluation.

---

# 13. Data cleaning and preprocessing

Phase 3 EDA and the focused quality audit are complete and accepted. Protocol A binary cleaning rules below were approved by the owner on 2026-12-02. They do not apply automatically to Protocol B.

Candidate processing steps:

1. Strip whitespace from column names.
2. Validate expected schema.
3. Preserve original labels and metadata.
4. Derive binary and canonical targets separately.
5. Convert eligible numeric features safely.
6. Identify invalid numeric values.
7. Handle positive and negative infinity.
8. Handle missing values.
9. Investigate constant and near-constant features.
10. Investigate duplicate feature columns.
11. Investigate highly correlated features.
12. Remove leakage-prone model inputs.
13. Construct approved engineered features.
14. Fit training-only preprocessing artifacts.
15. Apply identical transformations to validation and test observations.

## 13.1 Candidate excluded model inputs

- Flow ID.
- Source IP.
- Destination IP.
- Absolute Timestamp.
- Label and derived target columns.
- Index-like export columns.
- Other verified leakage-prone or redundant fields.

Metadata required for partitioning, sequence construction or auditing may be retained separately.

Do not remove metadata before completing the relevant audits.

## 13.2 Ports and protocol

Source port, destination port and protocol fields require investigation.

They may be useful networking features but may also enable dataset-specific shortcut learning.

Investigate their operational availability and generalization impact.

Do not automatically include or exclude them without justification.

## 13.3 Missing and infinite values

Approved Protocol A baseline, to be applied by the partition-aware pipeline:

- Convert undefined/nonfinite rate values to NaN; retain affected rows and valid zero durations.
- Convert negative `Bwd Header Length` values to NaN.
- Fit median imputation using only the internal training-fit partition; transform validation with the fitted artifact.
- Consider dropping unusable features if supported by EDA.
- Verify that the final model inputs contain no NaN or infinite values.

Do not replace every missing or infinite value with zero without investigation.

## 13.4 Approved Protocol A binary policy and reusable pipeline

The owner approved the Protocol A binary cleaning rules on 2026-12-02. Apply them only through the approved partition-aware pipeline; do not modify source CSVs. Exclude the 12 verified constants, `SimillarHTTP` and any derived missingness indicator, `Fwd Header Length`, exact duplicate `Fwd Header Length.1`, and `min_seg_size_forward`. This leaves 66 candidate inputs before feature selection. Retain finite rate observations; map undefined/nonfinite rates to NaN; retain affected rows and valid zero durations; fit the initial median imputer on the relevant training-fit partition only. Mask negative `Bwd Header Length` values to NaN and fit its imputer on that same fit partition. Preserve initial-window -1 as a distinct value. Exclude identifiers, raw IPs, absolute timestamps, index columns and targets from model inputs; keep them in a metadata sidecar. Ports and protocol remain provisional. No outlier clipping or row deletion solely for undefined rates.

The implementation is protocol/configuration driven rather than tied to a single November split. Implemented modules/configuration:

- `configs/data/protocol_a_binary.json` and an inactive `configs/data/protocol_b_hierarchical.template.json`.
- `src/ddos_detection_v2/data/` modules for schema, labels, partitions, chunk reading, cleaning, preprocessing, artifacts, quality and source iteration.
- `scripts/prepare_dataset.py` with candidate split planning, gated fit, bounded November-only transform preview and synthetic verification commands.
- `tests/data_pipeline/` synthetic CSV and unit coverage.
- An HPC wrapper is not created; any PBS smoke job requires separate approval.

Read chunks, normalize only column-name whitespace through an explicit source-to-canonical schema map, preserve raw label strings, construct binary targets from the label column, and separate features from metadata. Apply explicit feature allowlist/exclusion, stable feature order, invalid-value rules and configured scaler. Establish all partitions before fitting. Fit imputers and optional scalers only on inner training-fit data; serialize configuration, feature order, imputation values, scaler state, schema fingerprint, split definition, seeds, software versions and checksums under versioned project-owned artifact directories. Reuse the same engine for Protocol B with a separate config and separately fitted artifacts.

The prototype is implemented and 25 synthetic tests pass. The single-cutoff 85% candidate is not acceptable: its closest 5-minute boundary is 2018-11-03 11:35, yielding 91.38% fit and 8.62% validation, with validation containing only BENIGN and Syn. A grouped temporal-block alternative with rolling-origin folds and an embargo is proposed in `reports/dataset/phase5/preprocessing_prototype_checkpoint.md`. No split is frozen, no real-row preprocessing artifact was fitted, and no full cleaned dataset was created. A source-data smoke run requires a frozen split and separate approval; Protocol B remains inactive.

---

# 14. Feature engineering and feature selection

## 14.1 Candidate domain-based features

Investigate:

- Forward/backward packet ratio.
- Forward/backward byte ratio.
- Average bytes per packet.
- Directional traffic asymmetry.
- Packet-length variability.
- Inter-arrival time variability.
- Burstiness.
- Active/idle ratio.
- TCP flag ratios.
- Rolling temporal statistics.

Check whether equivalent features already exist in CICDDoS2019 before creating redundant versions.

Use numerically safe denominators.

Every deployed feature must be computable using information available at inference time.

## 14.2 Core feature strategy

Begin with a shared eligible feature representation.

Investigate global feature selection using a practical method such as:

- Random Forest importance.
- Mutual information.
- Correlation-based redundancy removal.

Do not perform an exhaustive comparison of feature selection techniques unless justified.

## 14.3 Optional stage-specific feature selection

If time permits, investigate independently selected feature subsets for different hierarchical stages.

Compare against the shared global feature representation.

This is an optional enhancement and not a prerequisite for the core proposed model.

---

# 15. Class imbalance handling

The dataset is extremely attack-heavy.

An always-attack classifier would achieve approximately 99.84% overall accuracy while failing to recognize benign traffic.

Therefore, accuracy must not be the primary research metric.

Candidate training-only imbalance strategies:

- Class-weighted loss.
- Balanced batch sampling.
- Majority-class undersampling.
- Minority-class preservation.
- Representative per-class sampling.

Do not blindly apply SMOTE to network flows or temporal sequences.

Do not artificially balance the primary validation or test datasets.

Report the natural class distribution and any training sampling changes.

---

# 16. Genuine temporal sequence construction

This is mandatory for defensible CNN-BiLSTM research.

Do not reshape a single flow containing F features into F time steps and claim genuine temporal learning.

The input must contain chronologically ordered flow observations.

Expected tensor structure:

`[batch_size, sequence_length, number_of_features]`

Candidate sequence lengths:

- 8.
- 16.
- 32.

Start with 16 only if the sequence audit supports it.

## 16.1 Sequence construction requirements

Investigate a meaningful operational grouping strategy, such as monitored destination or network context, subject to dataset availability and deployment feasibility.

Do not use the true attack label to determine sequence membership.

Do not use attack filenames as inference-time grouping information.

Order observations according to when their features would actually become available.

CICFlowMeter features may describe completed flows rather than information available at flow start.

Investigate timestamp semantics, flow duration, completion time and feature availability before claiming real-time causal behavior.

Each target prediction must use only observations available at that prediction time.

Requirements:

- No future observations.
- No cross-partition windows.
- No cross-capture windows unless explicitly justified.
- No leakage through overlapping windows.
- No label-based sequence grouping.
- Consistent training and deployment sequence semantics.
- Defined handling of short sequences and cold starts.
- Defined handling of timestamp ties and out-of-order arrivals.

Specialist training windows should be constructed from the underlying causal traffic stream and selected by their target label. Do not construct unrealistic sequences by concatenating only same-class attack rows.

## 16.2 BiLSTM interpretation

BiLSTM may process both directions within an already observed historical window.

It must not access future network observations beyond the prediction time.

If genuine causal temporal sequences cannot be established from the available dataset, stop and report the limitation rather than implementing artificial temporal learning.

---

# 17. Proposed CNN-BiLSTM neural architecture

Candidate architecture:

```
Causal Temporal Input
        |
        v
1D Temporal Convolution
        |
        v
Normalization + ReLU
        |
        v
Second Temporal Convolution
        |
        v
Bidirectional LSTM
        |
        v
Temporal Pooling
        |
        v
Dense Layer + Dropout
        |
        v
Classification Head
```

CNN operations must be applied over the temporal observation axis, not treated as arbitrary feature-axis time steps.

The classification head depends on the stage:

- Binary.
- Mechanism.
- Reflection subfamily.
- Specific attack type.

## 17.1 Candidate starting hyperparameters

| Parameter | Candidate value |
|---|---|
| Sequence length | 16 |
| Alternative lengths | 8, 32 |
| CNN channels | 64, 128 |
| CNN kernel size | 3 |
| BiLSTM hidden size | 64 |
| BiLSTM layers | 1–2 |
| Dense units | 64 |
| Dropout | 0.3 |
| Optimizer | AdamW |
| Initial learning rate | 0.001 |
| Batch size | 256 or 512 |
| Maximum epochs | 50 |
| Early stopping patience | 5–10 |
| Loss | Weighted cross-entropy |

These are candidate starting values.

Do not treat them as final or launch an exhaustive hyperparameter grid.

Use pilot experiments to establish suitable memory and training-time budgets.

---

# 18. Evaluation methodology

## 18.1 Primary classification metrics

For binary detection:

- Macro F1.
- Attack recall.
- Benign recall.
- False-positive rate.
- False-negative rate.
- Balanced accuracy.
- Precision.
- ROC-AUC.
- PR-AUC.

For multiclass classification:

- Macro F1.
- Weighted F1.
- Balanced accuracy.
- Per-class precision.
- Per-class recall.
- Per-class F1.
- Confusion matrix.

For hierarchical systems:

- End-to-end macro F1.
- End-to-end per-class recall.
- Family classification performance.
- Reflection subfamily performance.
- Specialist performance.
- Routing errors.
- Error propagation.
- Number of activated classifiers.

Accuracy may be reported but must not be the primary metric.

## 18.2 Conditional versus end-to-end performance

Report specialist performance when supplied with the correct branch separately from actual routed performance.

Do not present oracle-routed specialist results as end-to-end system performance.

The actual hierarchical evaluation must propagate upstream prediction errors.

## 18.3 Computational metrics

- Training time.
- Model size.
- Mean inference latency.
- Median inference latency.
- P95 latency.
- P99 latency.
- Flows processed per second.
- Peak RAM.
- CPU utilization.
- GPU utilization where applicable.
- Feature extraction overhead.
- Sequence construction overhead.
- End-to-end detection delay.

Benchmark comparable models using consistent hardware and measurement conditions.

## 18.4 Reproducibility

Record:

- Dataset partition version.
- Label mapping version.
- Feature configuration.
- Sampling configuration.
- Random seeds.
- Model hyperparameters.
- Library versions.
- Hardware.
- Training time.
- Evaluation results.
- Git commit or equivalent code version.

Repeat the most important comparisons across multiple random seeds where computationally feasible.

Do not treat millions of correlated flows as independent statistical replicates.

---

# 19. Essential research comparisons

The following comparisons are more important than training additional unrelated models.

| Comparison | Research purpose |
|---|---|
| LR vs RF vs XGBoost | Establish traditional ML performance |
| BiLSTM vs CNN-BiLSTM | Evaluate hybrid temporal feature learning |
| Flat ML vs hierarchical ML | Evaluate hierarchy benefits |
| Flat CNN-BiLSTM vs H2 | Evaluate mechanism-based hierarchy |
| H2 vs H3 | Evaluate additional reflection specialization |
| H3 vs P1 | Evaluate behavior-driven versus manual grouping |
| P1 vs P2 | Optional feature specialization ablation |
| P2 vs P3 | Optional confidence-routing ablation |

For the manual-versus-learned hierarchy comparison, keep the model family, training budget and evaluation protocol as consistent as possible.

Where feasible, compare matched subfamily counts or report the effect of differing counts.

Do not claim that the grouping method alone caused an improvement if other architectural factors changed simultaneously.

## 19.1 Research questions

RQ1: Does hierarchical classification improve fine-grained DDoS classification compared with flat models?

RQ2: Do behavior-driven reflection subfamilies outperform manually defined subfamilies?

RQ3: Does asymmetric classification depth provide a useful accuracy–efficiency trade-off?

RQ4: Does CNN-BiLSTM provide useful temporal learning compared with traditional ML and BiLSTM?

RQ5: Can the proposed system operate under realistic real-time processing constraints?

Optional:

RQ6: Does stage-specific feature selection improve specialist classification?

RQ7: Does confidence-aware routing reduce hierarchical error propagation?

Report negative results honestly.

Do not selectively report only results favoring the proposed model.

---

# 20. Real-time deployment architecture

The final research system should include:

```
Authorized Network Traffic / PCAP Replay
                  |
                  v
Packet Capture and Flow Aggregation
                  |
                  v
Compatible Flow Feature Extraction
                  |
                  v
Saved Preprocessing Pipeline
                  |
                  v
Causal Temporal Sequence Buffer
                  |
                  v
Hierarchical Inference Engine
                  |
                  v
Attack Prediction and Confidence
                  |
                  v
Alerting, Event Storage and Dashboard
```

Candidate technologies:

| Component | Technology |
|---|---|
| Packet capture | Scapy or libpcap |
| Flow extraction | CICFlowMeter-compatible implementation |
| ML inference | Scikit-learn / XGBoost |
| DL inference | PyTorch |
| Backend | FastAPI |
| Live updates | WebSockets |
| Dashboard | Streamlit |
| Event storage | SQLite |

The exact deployment stack is not yet finalized.

## 20.1 Offline/live feature parity

Verify:

- Feature names.
- Feature order.
- Feature units.
- Flow direction semantics.
- Timeout behavior.
- Feature calculation formulas.
- Missing value handling.
- Scaling.
- Sequence construction.
- Model input shapes.

Do not claim real-time compatibility merely because model inference is fast.

Measure the delay introduced by waiting for flow completion and temporal buffering.

Begin with controlled PCAP replay.

Use authorized live network monitoring only.

Automatic mitigation is optional and should not delay the research project.

Any mitigation testing must occur in an authorized isolated environment.

---

# 21. Revised development roadmap

Keep existing phase numbering where practical and document any necessary changes.

## Phase 0 — HPC inspection

Completed.

## Phase 1 — Dataset discovery and profiling

Completed.

## Phase 2 — Binary split design and audit

Completed.

## Phase 3 — Training-only EDA

Complete and owner-accepted. Protocol A binary cleaning methodology is approved; its implementation is the next gated task.

## Phase 4 — Taxonomy and hierarchical split design

- Verify raw label aliases.
- Resolve DrDoS_UDP versus UDP.
- Verify mechanism family assignments.
- Decide WebDDoS treatment.
- Protocol B split and any December access remain pending explicit approval.
- Propose hierarchical partition methodology.
- Audit class coverage.
- Obtain user approval.

## Phase 5 — Cleaning and preprocessing

- Implement approved cleaning rules.
- Build chunked data loaders.
- Implement partition assignment.
- Fit training-only preprocessing.
- Validate data integrity.
- Produce preprocessing reports.

## Phase 6 — Feature engineering and selection

- Investigate domain-based features.
- Remove verified leakage-prone inputs.
- Select a shared feature representation.
- Save reproducible feature configuration.

## Phase 7 — ML pilot and baseline experiments

- Run small pipeline verification.
- Benchmark training cost.
- Train Logistic Regression.
- Train Random Forest.
- Train XGBoost.
- Evaluate binary and flat multiclass tasks.
- Select the strongest suitable ML baseline.

## Phase 8 — Behavior-driven hierarchy construction

- Analyze reflection training distributions.
- Compute class similarity.
- Generate out-of-fold confusion analysis.
- Construct candidate subfamilies.
- Screen candidate groupings using ML.
- Select and freeze the hierarchy.

## Phase 9 — Temporal sequence construction

- Verify causal ordering.
- Implement sequence grouping.
- Audit temporal leakage.
- Verify operational feature availability.
- Benchmark candidate window lengths.

## Phase 10 — Flat deep learning baselines

- Verify GPU environment.
- Train BiLSTM.
- Train CNN-BiLSTM.
- Evaluate binary and multiclass configurations.

## Phase 11 — Hierarchical model implementation

- H1: Mechanism-based hierarchical ML.
- H2: Mechanism-based hierarchical CNN-BiLSTM.
- H3: Service-based asymmetric CNN-BiLSTM.
- P1: Behavior-driven asymmetric CNN-BiLSTM.

Reuse compatible components where appropriate.

## Phase 12 — Optional enhancements

Only if the core architecture is complete and sufficient time remains:

- P2: Stage-specific feature selection.
- P3: Confidence-aware routing.

## Phase 13 — Final evaluation

- Freeze models.
- Freeze preprocessing.
- Freeze hierarchy.
- Evaluate held-out test data.
- Generate final comparison tables.
- Perform ablation studies.
- Analyze errors.
- Document limitations.

## Phase 14 — Real-time deployment

- Implement compatible flow extraction.
- Implement inference engine.
- Implement sequence buffer.
- Implement alerts and dashboard.
- Evaluate latency and throughput.
- Conduct controlled replay and authorized live testing.

## Phase 15 — Research paper and documentation

- Related work.
- Research gap.
- Methodology.
- Dataset and preprocessing.
- Proposed architecture.
- Experimental setup.
- Results.
- Ablation studies.
- Real-time evaluation.
- Limitations.
- Conclusion.

---

# 22. Project documentation and context preservation

Maintain the existing repository documentation.

Do not create unnecessary duplicate documents.

Recommended authoritative documentation structure:

- Master blueprint: approved architecture and methodology.
- Decision.md: finalized and provisional decisions.
- PROJECT_STATUS.md: completed work, current phase and next action.
- EXPERIMENT_PLAN.md: model configurations, metrics and comparison methodology.
- RESEARCH_LOG.md: experiments, failures, results and reasoning.
- important_paper.md: verified literature references.
- flow.md: architecture and development flow.
- hpc/README.md: HPC instructions.

Adapt these to the existing repository structure.

Record decisions using clear statuses:

- VERIFIED
- APPROVED
- PROPOSED
- PENDING
- REJECTED
- SUPERSEDED

For every significant decision, record:

- Decision.
- Status.
- Rationale.
- Supporting evidence.
- Dependencies.
- Date or version.
- Implementation impact.

Update PROJECT_STATUS.md after each completed development phase.

This documentation must remain the authoritative reference so that future Codex conversations do not lose project context.

Do not overwrite historical findings.

---

# 23. Target repository organization

Extend the existing repository incrementally.

Candidate organization:

```
ddos_detection_v2/
├── configs/
├── docs/
├── scripts/
├── src/
│   ├── data/
│   ├── features/
│   ├── hierarchy/
│   ├── models/
│   ├── training/
│   ├── evaluation/
│   └── inference/
├── hpc/
│   ├── jobs/
│   └── README.md
├── artifacts/
│   ├── preprocessors/
│   ├── feature_sets/
│   ├── hierarchies/
│   └── models/
├── reports/
│   ├── dataset/
│   ├── hierarchy/
│   ├── experiments/
│   └── figures/
├── deployment/
├── tests/
├── Decision.md
├── flow.md
├── important_paper.md
└── README.md
```

Do not create all directories and placeholder modules immediately.

Only create files required by the currently approved development phase.

Preserve the existing profiling and audit scripts.

---

# 24. Current status: Protocol A binary folds approved; causal freeze check pending

Phase 3 and the focused audit are complete. Protocol A binary cleaning is approved and the reusable partition-aware preprocessing prototype is implemented. The owner has approved the exact `coverage_priority_3fold` intervals and binary score/threshold policy. The completed-flow prediction contract and a small synthetic availability/boundary validator are now documented; 12 targeted synthetic checks pass. The three approved fold manifests remain non-frozen: the current row pipeline routes by `Timestamp` only, historical timestamp/export semantics are unconfirmed, and nonzero flow crossings at individual boundaries mean conservative containment would change effective support. The existing `PartitionPlan` causal gate therefore remains closed pending owner review of separate Phase 5 row-boundary and Phase 9 sequence gates. No source-data fit, transform, feature selection or model training is authorized at this checkpoint. December remains locked and Protocol B inactive. See `reports/dataset/phase5/causal_review_20261203/causal_gate_review.md`.

## Implemented preprocessing architecture

The reusable pipeline uses `configs/data/protocol_a_binary.json`; the Protocol B template is inactive. Modules are under `src/ddos_detection_v2/data/`, the CLI is `scripts/prepare_dataset.py`, and synthetic checks are in `tests/data_pipeline/`. The reader processes chunks, strictly validates the normalized 88-column schema, preserves raw labels, derives binary targets from the label field, separates metadata, applies the 66-feature order and approved cleaning, and supports `none`, standard and robust scaling. CLI fit requires an approved frozen split manifest; transform-preview is capped at 5,000 November rows and does not refit.

### Internal validation design status

The existing outer Protocol A split remains unchanged. The earlier single-cutoff 11:35 candidate is rejected because it leaves only BENIGN and Syn in its validation tail. Current proposal: `coverage_priority_3fold`, with Fold 1 as a low-data/unseen-attack stress evaluation and Folds 2–3 as primary binary model-selection folds. The actual boundary audit found zero complete-gap duration crossings under both Timestamp interpretations, but timestamp provenance is unresolved and Flow ID recurrence remains screening evidence. See `reports/dataset/phase5/split_freeze_readiness_20261203.md` for exact boundaries, distributions, limitations and owner gates. The existing outer November validation tail remains a separate Syn-focused diagnostic, not the tuning set. December remains sealed.

### Fitting and artifact lifecycle

Partition assignment precedes all fitting. Fit the median imputer and any selected scaler on inner-fit rows only; apply unchanged parameters to internal validation. Keep feature order, source schema fingerprint, label mapping version, partition definitions, imputation values, scaler parameters, package versions, random seeds, checksums and quality report together under `artifacts/preprocessing/protocol_a/<config-version>/<run-id>/`. Preserve aligned raw metadata in a sidecar, never in model input tensors. Use versioned, immutable artifacts; Protocol B must have a separate config and separately fitted artifacts.

### Verification and HPC plan

Twenty-nine synthetic tests passed locally. The actual boundary audit later completed; see the dated evidence update. The operator also reports the 29-test suite and compatibility checker passed on HPC using Python 3.11.11/pandas 1.5.3/NumPy 1.26.4/SQLite 3.45.3; this was not independently re-executed by Codex. No source-data fit, full transform, or training run has occurred. Any future bounded November-only smoke run remains gated on a frozen, reviewed manifest and explicit scope approval; use one CPU/no GPU and 20,000-row chunks on a PBS compute node, with project-owned outputs only.

### Protocol B reuse

The same code path will accept a future Protocol B configuration that supplies its own capture/time block assignments, multiclass label mapping, feature policy, scaler/imputer settings and artifact directory. Data/split/config and fitted artifacts remain separate from Protocol A. No Protocol B config may be activated until taxonomy, split, class coverage, December test role and owner approval are resolved.

### Remaining decisions before dataset-level fitting

- Owner review: approve/revise the proposed Phase 5 row-boundary, Phase 9 sequence, and deployment-availability gate separation; separately authorize any November-only support audit needed for conservative containment.
- After that gate decision, establish row-level timestamp/availability handling and re-audit support before considering frozen manifests. Keep Phase 9 implementation and real-data sequence validation mandatory.
- Choose model-experiment scaling profile; `none` is used for verification only.
- Decide whether to approve a small November-only PBS smoke fit after the manifest is frozen.
- Confirm a project-owned artifact/scratch path and retention approach before any full transformed output.
- Protocol B taxonomy, partition design and holdout role remain separate future approvals.

## 28. Rolling-origin candidates and permanent research visualization workflow

The user approved three rolling-origin folds as the initial target, using whole five-minute blocks, chronological fit-before-validation ordering, non-overlapping validation intervals, at least one embargo block, BENIGN and ATTACK support in each fit/validation, and raw attack coverage maximized over the validation union. Up to four folds are allowed only when aggregate evidence shows a meaningful coverage gain; the present three-fold coverage candidate already includes all seven November raw attack labels in the union, so no fourth fold is proposed.

Candidate intervals and full exact counts are in `reports/dataset/phase5/rolling_origin_candidates_20261202/fold_candidates.json` and `fold_summary.csv`. Selected candidate (exact intervals later owner-approved for Protocol A binary by D040; manifests remain non-frozen):

- Fold 1: fit `[09:15,09:55)`, embargo `[09:55,10:00)`, validation `[10:00,10:30)`. Fit: 5,167 (3,867 BENIGN / 1,300 ATTACK); embargo: 642; validation: 5,764,656 (6,725 / 5,757,931). Validation-only attack labels: LDAP and NetBIOS.
- Fold 2: fit `[09:15,10:35)`, embargo `[10:35,10:40)`, validation `[10:40,11:00)`. Fit: 6,473,835 (12,053 / 6,461,782); embargo: 2,989,932; validation: 5,092,330 (3,288 / 5,089,042). Validation-only attack: UDP.
- Fold 3: fit `[09:15,11:00)`, embargo `[11:00,11:05)`, validation `[11:05,11:40)`. Fit: 14,556,097 (16,841 / 14,539,256); embargo: 875,240; validation: 4,890,238 (5,008 / 4,885,230). Validation-only attacks: Syn and UDPLag.

Validation intervals do not overlap; their union has 15,747,224 unique rows (77.356% of the 20,356,746 original November training partition) and covers seven of seven raw attack labels before any proposed conservative containment. Fold 1 is intentionally low data: its 5,167 fit rows are just 0.025% of the original partition. It has both binary classes but should be interpreted as a low-data transfer stress check, not a representative full-scale training run. The larger-initial-fit alternative trains on 1,734,559 rows in Fold 1 (8.521%) but omits Portmap from validation and has only 96 NetBIOS validation rows. The coverage intervals were audited on 2026-12-03 and owner-approved by D040; the manifests are not frozen because the completed-flow boundary/availability gate remains unresolved. These counts predate conservative containment. The previous 11:35 single cutoff remains rejected.

Five minutes is the accepted, measured-duration-supported embargo, not an independence guarantee. The audit script and PBS wrapper completed as job `50192.mgmt01`; see the actual audit report and interpretation. It scanned the seven November files once, checked duration intervals under both Timestamp conventions, and reported bounded Flow ID recurrence. Recurrence remains a screening signal, not duplicate-event proof. Source timezone and historical timestamp event semantics remain unresolved; conservative containment changes effective support and has not been audited.

The user also made paper-ready visualization and numerical logging permanent requirements. Follow `VISUALIZATION_PLAN.md` and root `AGENTS.md`: save numerical data and provenance with figures, use Matplotlib Agg, 300-DPI PNG and PDF/SVG where appropriate, version run directories, maintain `reports/figures/FIGURE_INDEX.csv`, and never fabricate results or overwrite final figures. `scripts/generate_research_figures.py --data-only --run-id 20261202_001` exported 13 report-derived numerical CSVs plus provenance under `reports/figures/data/20261202_001/`, without reading source CSVs. They include temporal/fold coverage, class and raw-label counts, data-quality summaries, the 82-to-66 reduction, and constant/duplicate evidence. At this 2026-12-02 checkpoint the default local environment lacked Matplotlib. The boundary figures were later rendered under run `20261203_boundary_002`, as recorded in the dated status below. December aggregate metrics used in retrospective figures are descriptive only and were not used for fold selection.

Historical checkpoint superseded by operator-provided HPC verification: Python 3.11.11, pandas 1.5.3, NumPy 1.26.4, SQLite 3.45.3; 29 synthetic tests passed and the checker explicitly reported success. Codex did not independently rerun the check. Protocol B remains inactive. The boundary audit has completed, but source-data fit/transform, full cleaned dataset, feature selection and model training have not occurred. Refer to `VISUALIZATION_PLAN.md` for phase-specific figure requirements.

---

# 25. Non-negotiable project guardrails

1. Original dataset files must remain read-only.
2. Never modify or delete source CSVs.
3. Never infer labels from filenames.
4. Preserve raw labels.
5. Never use test data for development without an explicitly approved revised protocol.
6. Never fabricate experimental results.
7. Never claim a job completed without evidence.
8. Never confuse proposed decisions with approved decisions.
9. Never train models before the data pipeline is verified.
10. Never construct artificial feature-axis temporal sequences.
11. Never allow overlapping windows across partitions.
12. Never silently change the research architecture.
13. Never train all models on the full dataset by default.
14. Never implement the entire project at once.
15. Never report accuracy alone as evidence of model quality.
16. Never claim research originality without literature verification.
17. Never use oracle routing as actual hierarchical performance.
18. Never perform computationally intensive training on the HPC login node.
19. Always preserve reproducibility.
20. Always document limitations and failed experiments.

---

# 26. Final scope and priorities

## Core mandatory research scope

- Verified dataset preparation.
- Leakage-controlled evaluation protocols.
- Three traditional ML algorithms.
- Two flat temporal DL architectures.
- Mechanism-based hierarchy.
- Manual service-based asymmetric comparison.
- Behavior-driven reflection hierarchy.
- Proposed BAH-CNN-BiLSTM.
- End-to-end evaluation.
- Real-time detection and alerting.
- Research paper.

## Optional enhancements

- Stage-specific feature selection.
- Confidence-aware routing.
- Unknown-attack rejection.
- External dataset validation.
- Automatic mitigation.
- Additional model architectures.

Optional enhancements must not prevent completion of the core research.

---

# 27. Historical initial-response checklist (superseded)

The original first-response checklist above described the project before the HPC EDA completed. It is retained as historical context only. Phase 3 was completed and accepted on 2026-12-02; Protocol A cleaning was approved and the reusable pipeline prototype has since been implemented. Follow the current status and decisions in `PROJECT_STATUS.md`, `Decision.md` (D033), and `EXPERIMENT_PLAN.md` rather than treating the old “EDA currently processing” text as current.

The active guardrails remain: do not train models prematurely; preserve original dataset files; do not access December sources; keep Protocol B pending approval; and do not silently replace the existing Protocol A outer split.

Do not implement the hierarchical split until its methodology is approved.

Do not automatically finalize the taxonomy or reflection subfamilies.

The immediate goal is context synchronization, documentation alignment and preparation for evidence-based EDA review.

Proceed phase by phase.

Our objective is a computationally feasible, scientifically defensible, reproducible DDoS detection research project, not simply a large collection of trained models.

# END OF REVISED MASTER PROJECT BLUEPRINT

## 2026-12-02 fold-role approval and next gates (historical checkpoint; superseded by the 2026-12-03 updates below)

The project owner approved the `coverage_priority_3fold` role assignment for continued review: Fold 1 is a low-data/unseen-attack stress check; Folds 2 and 3 are the primary model-selection folds. Report results for all three individually, exclude Fold 1 from the primary aggregate, and do not add a fourth fold. Exact time boundaries remain provisional until boundary evidence and a frozen manifest are reviewed. Before training, record the chosen metric, decision threshold and the aggregation rule; the current proposal is an equal arithmetic mean of the same metric on Folds 2 and 3 only. Metric and threshold are still open.

The local boundary-audit implementation was hardened and checked on synthetic-only data. A seven-file fixture confirms detection of a >120-second flow spanning a complete five-minute gap under each timestamp convention, detection of a repeated Flow ID around a boundary, and single counting of gap events. Pandas timestamp resolution is normalized to nanoseconds, and UTC boundary conversion uses integer arithmetic. At this 2026-12-02 checkpoint, the actual November data audit had not run. It completed on 2026-12-03; the operator later reported successful compatibility verification, as recorded below.

Permanent report-derived visualization requirements are implemented. The current reviewed bundle is `reports/figures/phase*/20261202_005/` with 15 plots in PNG/PDF/SVG and the numeric inputs/provenance in `reports/figures/data/20261202_005/`. Rendering used an isolated local plotting environment; no raw source CSV or December source file was opened. The figures are exploratory candidate evidence.

The deterministic pilot sampling plan is only a proposal: fit preprocessing statistics on the full fold fit partition; then select at most 50,000 model rows, using all 5,167 Fold 1 fit rows. Proposed quotas protect up to 10,000 BENIGN rows and at least 500 examples per present raw attack label. Allocate remaining slots iteratively in proportion to the square root of remaining stratum counts, cap at available counts, and redistribute unused slots; resolve integer remainders by sorted raw-label name. Use a stable hash of seed, relative file path, and source row number to select rows, and save the selected row keys. Exact quotas/allocation, primary metric and threshold remain decisions to freeze before a real fit. Full Fold 2 and Fold 3 validation must retain natural prevalence and be scored in chunks.

Historical 2026-12-02 checkpoint: no HPC compatibility check or actual dataset boundary audit had been performed at that time. The boundary audit completed on 2026-12-03; see the dated result section below. Real-data preprocessing and model training remain unperformed; no December source access or Protocol B processing occurred.

## 2026-12-03 actual boundary-audit evidence

The HPC audit for provisional candidate `coverage_priority_3fold` completed successfully as PBS job `50192.mgmt01`. It scanned 20,364,525 rows from the seven November 3 capture CSVs, reading only Flow ID, Timestamp, Flow Duration and Label in a single pass. Runtime was 78.196 seconds on Python 3.11.11/pandas 1.5.3/SQLite 3.45.3. It reported no parse failures, missing/nonfinite/negative durations, source modifications, or December access. The maximum observed duration was 119,997,515 µs. All five proposed gaps had zero duration intervals spanning both edges under each of the two timestamp conventions.

This is evidence for the measured gap-duration condition, not evidence of statistical independence and not split approval. Boundary-local crossings and bounded hashed Flow ID recurrence remain screening evidence; recurrence is not proof of duplicate events/leakage. Timestamp timezone/semantics are unconfirmed. Exact intervals remain provisional and the manifest remains unfrozen. See `reports/dataset/phase5/boundary_audit_20261203T093921Z_50192.mgmt01/boundary_audit_interpretation.md`. The operator reports the separate synthetic HPC compatibility probe passed; see `reports/dataset/phase5/hpc_compatibility_20261203_operator_verified.md` for evidence provenance. No data fit/transform or model training has occurred.

## 2026-12-03 split-freeze readiness and operator HPC verification

The operator reports the synthetic compatibility checker succeeded in the HPC environment (Python 3.11.11, pandas 1.5.3, NumPy 1.26.4, SQLite 3.45.3; 29 synthetic tests passed). This is not an independent Codex rerun and does not establish full-data resource adequacy, GPU/model compatibility, or authorize a source-data fit.

At the time of this readiness review, the `coverage_priority_3fold` proposal in `configs/splits/protocol_a_inner_coverage_priority_3fold_v1.proposed.json` remained `proposed_unfrozen`, and its binary macro-F1/threshold policy awaited owner approval. This historical state was superseded by D040 on 2026-12-03. Validation attack mixtures differ substantially by fold, and Flow ID recurrence remains screening evidence. The current owner-approved candidates and remaining causal gate are recorded below and in `reports/dataset/phase5/split_freeze_gate_report_20261203.md`.

## 2026-12-03 owner approval and causal freeze gate

The owner accepted the exact `coverage_priority_3fold` intervals and binary macro-F1/Fold 2–Fold 3 aggregation, threshold and diagnostics for Protocol A binary detection only. Fold 1 remains a separately reported stress check. The five-minute gaps are accepted based on measured duration evidence, not as statistical independence or Flow ID disjointness. The outer November diagnostic and locked December holdout remain unchanged; no approval extends to hierarchical/multiclass work or Protocol B.

Three standalone consumer-shaped manifests are under `configs/splits/approved_candidates/`. They record owner approval but remain `owner_approved_pending_causal_sequence_review`. Code inspection confirms row routing follows the half-open time intervals, preprocessing statistics are fitted only from `inner_fit`, and artifact persistence binds each artifact to its own fold manifest ID. The current `PartitionPlan` enforces the owner/review flags and rejects these candidates until `approved_frozen`. The 2026-12-03 causal review adds a completed-flow contract and synthetic-only validator but does not resolve the row-level boundary issue or Phase 9 sequence gate.

**Unresolved freeze blocker:** although completed-flow inference is now the planning contract, the exact dataset timestamp event and feature-export availability are unconfirmed. Existing row routing uses `Timestamp` only, and the aggregate audit records nonzero flow crossings at individual boundaries. Conservative containment is not implemented, would alter effective support, and has not been audited. Therefore `causal_sequence_boundary_reviewed` stays false; the proposed separation of scalar row preprocessing and Phase 9 sequence gates awaits owner review. Do not change manifests to `approved_frozen` or run preprocessing fit. See `reports/dataset/phase5/causal_review_20261203/causal_gate_review.md`.

## 2026-12-04 Phase 5 gate separation and audit preparation

The owner approved separating (1) Phase 5 completed-flow row-boundary preprocessing, (2) Phase 9 sequence implementation/validation, and (3) deployment feature-availability/timing. The existing `causal_sequence_boundary_reviewed` flag no longer represents scalar Protocol A row-wise readiness. The new `completed_flow_row_boundary_reviewed` flag is required by the Protocol A fit gate; it remains false until the read-only November support audit is run, reviewed, and explicitly activated by the owner. The Phase 9 and deployment flags remain separately false. Candidate status is `owner_approved_pending_row_boundary_audit`; no manifest is frozen.

Prepared `scripts/audit_completed_flow_support.py`, its synthetic tests, a one-CPU PBS wrapper, aggregate schema, plotting utility, and operator runbook. The audit reads only Timestamp, Flow Duration, and Label from the seven November 3 CSVs; routes timestamps first; then requires both `[Timestamp, Timestamp + Flow Duration]` and `[Timestamp - Flow Duration, Timestamp]` to fit the assigned half-open model interval. Boundary crossings receive one primary reason, while per-scenario failures are explicitly nonexclusive. No real data scan, fit, transform, feature selection, training, or job submission occurred during preparation. See D042 and `reports/dataset/phase5/completed_flow_support_runbook.md`.

## 2026-12-04 final pre-submission implementation corrections

The audit is now vectorized per chunk and its output schema distinguishes model support, outer diagnostic support, and not-applicable containment. Synthetic regression checks enforce vector/scalar parity, unique support keys, support conservation, normalized headers, and the separate outer diagnostic. Completion reports include data-quality counts, source stat stability, explicit row/class/raw-label conservation, and a gate-review-only status. The HPC compatibility probe must pass on the target Python 3.11/pandas 1.5.3 environment before PBS submission. The archive and exact checksum/upload steps are documented in the runbook. No measured figures are rendered before actual results; permanent visualization indexing and PNG/PDF/SVG requirements remain in effect.

### 2026-12-04 completed-flow support audit result

HPC job `completed_flow_support_50289.mgmt01` completed with exit status 0 in 187 seconds wrapper wall time (184.56 seconds audit runtime), using one CPU; reported memory was 136,840 KB RSS and 477,592 KB virtual against an 8 GB request. The aggregate audit covered exactly seven November files and 20,364,525 rows (20,356,746 development rows plus 7,779 outer diagnostic rows), with stable file size/mtime, zero timestamp/date/duration/unknown-label quality counts, and passing row/class/raw-label conservation. Completed-flow containment excluded 33/688/726 fit+validation rows for folds 1/2/3; both classes and all previously present raw labels remained. See `reports/dataset/phase5/completed_flow_support_50289.mgmt01/AUDIT_INTERPRETATION.md`.

These findings support binary fold support suitability only. They do not approve a manifest or gate. The current preprocessing loader still lacks the audit's two-scenario containment rule, so no real-data fit may begin until that rule is implemented in shared partition routing, synthetically verified for exact boundaries/zero duration/chunk invariance and reviewed by the owner. Timestamp semantics and Flow ID recurrence remain limitations; this evidence does not claim independence or Flow ID disjointness. No December source was read. Figures are deferred because the active Windows Python environment lacks plotting dependencies and package downloads were unreachable; no measured values were fabricated.

## 2026-12-04 completed-flow containment implementation checkpoint

The preceding paragraph records the implementation status before this follow-up and is superseded by this dated checkpoint. Shared timestamp parsing, timestamp-first exact interval routing, two-scenario completed-flow containment, aggregate eligibility/conservation accounting, fit-only artifact safeguards, and guarded validation/opt-in outer transformation are now implemented in `src/ddos_detection_v2/data/`. Artifacts bind to the containment policy version/hash and exact fold interval fingerprint. No feature-cleaning rule or 66-feature candidate set changed.

Local synthetic verification passes 63 tests, and the expanded compatibility checker passes on local Python 3.14.6/pandas 3.1.2/NumPy 2.5.5. Actual HPC compatibility with Python 3.11/pandas 1.5.3/NumPy 1.26.4 remains a prerequisite before any source-data fit. No real source CSV, December source, real fit/transform, feature selection, training or HPC job was used. All approval flags remain unchanged and candidate manifests remain unfrozen.

Five corrected audit-report figures are indexed under run `20261204_support_audit_002`; numerical inputs and provenance are retained. Run `20261204_support_audit_001` remains preserved and is marked superseded. Timestamp timezone/export semantics and recurring Flow ID interpretation remain limitations. Phase 9 sequence and deployment feature-availability gates remain separate. See `reports/dataset/phase5/containment_implementation_checkpoint_20261204.md` for the exact review and operator checklist.

## 2026-12-04 owner approval and Phase 5 binary split freeze

The owner explicitly approved the existing `coverage_priority_3fold` intervals, audited two-scenario completed-flow containment, activation of the Phase 5 `completed_flow_row_boundary_reviewed` gate, and freezing three standalone Protocol A binary fold manifests. Versioned `approved_frozen` manifests are in `configs/splits/approved_frozen/`; original candidate files remain unchanged. The freeze is limited to binary tabular preprocessing/evaluation and retains Fold 1 as a separately reported stress evaluation, Folds 2–3 for primary model selection, the approved mean of their binary macro-F1 values, threshold/calibration rules, November outer diagnostic, and locked December holdout.

Phase 9 temporal-sequence implementation and deployment feature-availability gates remain false and independent. Protocol B remains inactive. Operator-provided HPC synthetic verification for commit `e0895e2` is recorded separately; the latest revision must pass a refreshed HPC synthetic check before source-data fit.

The first Fold 2 job was prepared at this historical checkpoint but not yet submitted. It used all 66 approved features, fit-only median imputation, standard population scaling, a reference-count fail-closed check and a 5,000 eligible-row validation preview. The subsequent 2026-12-05 run and review supersede that status; see the dated result section below.

## 2026-12-05 Fold 2 preprocessing result

The first real-data Protocol A binary Fold 2 preprocessing fit completed successfully and was reviewed under D046. The downloaded report/artifact/preview checksums passed; `load_artifact` verified fitted-state integrity; frozen configuration, manifest, interval and containment fingerprints agreed; the independent support reference matched exactly; and the 5,000 × 66 inner-validation preview was finite and left the fitted artifact unchanged. The artifact used all 66 approved candidates, fit-only approximate reservoir medians and standard population scaling. No source dataset was read locally for this review, no feature was selected or clipped, and no model was trained.

The formal acceptance report is `reports/dataset/phase5/FOLD2_PREPROCESSING_RESULTS_20261205.md`. Nine evidence-based figures and aggregate numerical outputs are under `reports/figures/phase5_preprocessing/20261205_fold2_results_001/` and `reports/figures/data/20261205_fold2_results_001/`. Fold-specific rate medians and bounded-preview extreme values are marked for Phase 6 investigation; they do not alter the approved 66-feature baseline. Fold 1 and Fold 3 real-data fits remain unrun and require owner approval. Fold 1 remains stress-only; Folds 2/3 remain primary. December, Protocol B, Phase 9 sequence approval and training remain locked/pending.

**Historical status notes above are retained as dated records; statements that no fit had run describe their original checkpoint and are superseded by this 2026-12-05 result.**

## 2026-12-05 Fold 1/Fold 3 preprocessing preparation

Following the owner's acceptance of Fold 2, independent support references and PBS wrappers for Fold 1 and Fold 3 have been prepared. Both references match the saved completed-flow support audit and their frozen manifest IDs/interval fingerprints. The existing shared implementation is unchanged. Local synthetic checks include saved-audit reconciliation, wrong-fold reference rejection, small-population exact medians, zero-variance handling, all-missing rejection, and cross-fold artifact isolation. See `reports/dataset/phase5/fold1_fold3_preprocessing_preparation_20261205.md`.

No real-data fit or PBS submission has been authorized/executed in this preparation step. Upload and validate the versioned transfer package on target HPC, then wait for explicit execution approval. Proposed order is Fold 3 first, followed by result review and approval before the Fold 1 stress evaluation. Fold 1 must report separately and remains excluded from the primary Fold 2/Fold 3 macro-F1 aggregate. The 66-feature config, frozen intervals, containment rule, and all Phase 6 diagnostic concerns from Fold 2 remain unchanged.

## 2026-12-05 Fold 3 preprocessing acceptance (D048)

Fold 3's independent Protocol A binary fit and bounded validation preview passed scientific artifact acceptance. The archive SHA256 and all six component checksums matched; `load_artifact` accepted the fitted state; the frozen manifest, interval, config, schema and containment fingerprints matched; and the independent support reference and conservation checks passed. Fit support is 14,555,464 eligible rows; the finite preview is 5,000 × 66 and did not mutate its artifact. All 66 approved features and 16 exclusions remain unchanged. The artifact uses independent fit-only approximate reservoir medians and standard scaling.

The report is `reports/dataset/phase5/FOLD3_PREPROCESSING_RESULTS_20261205.md`; sanitized summaries are under `reports/dataset/phase5/fold3_results_20261205_001/`. Nine measured figures are indexed under `20261205_fold3_results_002`; five preliminary Fold 2/Fold 3 comparisons are indexed under `20261205_fold2_fold3_comparison_001`. Syn and UDPLag are absent from Fold 3 fit and present in validation, a future binary generalization condition but not a model result. Scheduler clock offset and `Stageout_status = 1` remain unexplained; exit status and downloaded output integrity passed.

Fold 1 preprocessing remains pending as the separately reported low-data/unseen-attack stress fit. Verify the latest target-HPC compatibility, compilation, PBS shell syntax and storage preflight evidence, then obtain explicit submission approval. Phase 5 remains open. No model has been trained; Protocol B, December source access, Phase 9 sequence implementation and deployment availability remain gated.

## 2026-12-05 Phase 5 preprocessing closure (D049)

All three frozen Protocol A binary folds have independently accepted preprocessing artifacts and bounded validation previews. Fold 1 exact-median/zero-variance behavior was verified from the downloaded checksummed bundle and actual artifact loader; its unseen LDAP/NetBIOS composition remains a stress-test condition, not an achieved model result. Fold 2 and Fold 3 retain independent approximate median and standard-scaler artifacts for primary selection. The common 66-feature baseline, frozen intervals, containment policy and fit-only transformations are unchanged. The normalized Fold 3 missing-cell rate prose was corrected; underlying counts, comparison computation and fitted artifacts were not changed. Phase 5 is closed only for split/row eligibility/preprocessing readiness; no transformed population, feature selection, training, scoring, Protocol B, December access, sequence or deployment work is implied. Full results, numerical provenance, limitations and Phase 6 handover are in the final report.

## 2026-12-05 Phase 6.1 approval and Phase 6.2 completion (D050)

Phase 6.1 methodology is approved for Protocol A binary. Phase 6.2 semantic/availability audit is complete using project documents, saved aggregates, configuration/code and public documentation only. The exact 66-feature baseline and 16 exclusions remain unchanged. See `reports/dataset/phase6/PHASE6_FEATURE_SEMANTICS_AUDIT.md` and its exact-order 66-row inventory. The audit differentiates current public CICFlowMeter behavior from unverified historical CICFlowMeter-V3 semantics and distinguishes earliest plausible dataset observation from model/deployment availability.

Minimal semantic screening, Spearman investigation (`abs(rho) >= 0.95` is an investigation cue only), fit-only balanced MI, and post-freeze descriptive cross-fold ranking stability are approved in principle. No final subset, new feature, model-based selector or expanded experiment budget is approved. Prior Phase 5 validation preview exposure must be disclosed; no further validation-guided tuning is allowed.

The Phase 6.3 contract and synthetic-only implementation status are updated under D051 below. No source-data statistical calculation, fit/transform, feature engineering/selection, model training, December access, Protocol B activation, sequence construction, or HPC job is authorized by synthetic implementation approval. Preserve the Fold 2-only shared-schema decision and sequential Fold 3 release gate.

## 2026-12-06 Phase 6.3 synthetic-only implementation (D051)

The owner accepted the corrected statistical contract and authorized the synthetic-only collector. The implementation reuses the prepared-row cleaner/pipeline, preserves the frozen 66-feature baseline, adds bounded deterministic samples and aggregate-only statistics, and has no source-path reader. Its CLI rejects real dataset-root mode. Twenty-two synthetic tests and compileall passed. The generated 20,000-row local synthetic benchmark measured 76.641 seconds, 261 rows/s and 237.6 MiB peak RSS on Python 3.14.6/pandas 3.1.2/NumPy 2.5.5; this is neither real-data evidence nor target-HPC compatibility evidence. See `reports/dataset/phase6/collector_implementation_checkpoint_20261206.md` and the corrected contract.

Before real November execution, transfer and run the prepared synthetic compatibility probe in the existing HPC environment and review its version/test results; obtain separate explicit execution authorization. Fold 1/Fold 2 are first. Fold 3 remains unavailable until the Fold 2 decision and evidence fingerprint are owner-locked and a matching workflow token plus separate authorization is supplied. No December source access, feature selection, training, dependency installation, or manifest/config/artifact changes occurred under D051.

## 2026-12-07 Phase 6.3 hardening and HPC preparation (D052)

Vectorized the average-midrank implementation while retaining exact pairwise-complete Spearman semantics, and added a scalar parity reference. Expanded synthetic benchmarks to 20k and 100k generated Fold 2 scenarios with four attack labels, sparse missingness, port/protocol categories, MI, full report output and independent stage timing. The 100k benchmark saturated each of four attack-label MI states at 16,830; peak local Windows RSS was 876.8 MiB. Results and limits are in `reports/dataset/phase6/collector_hardening_checkpoint_20261207.md`; no result predicts real/HPC performance.

The project artifact loader now supplies MI medians only after verification of file/state/schema/config/fold/interval/containment identity. Strict primary-fold completeness checks, two-seed rank Spearman/top-10 Jaccard, explicit sample composition/fractions, full four-rate intersection rows, total/finite cell counts and counter semantics are recorded. Semantic inventory units were corrected for packet byte totals and byte-volume features while retaining historical-exporter uncertainty.

The Phase 5 data-pipeline tests and Phase 6 synthetic tests passed locally; exact test totals appear in the checkpoint. The compatibility probe now covers both suites. A versioned minimal archive, runbook and preparation-only PBS gate are prepared but were not uploaded or run. The source-enabled production row adapter remains absent; the PBS wrapper must not be submitted. Real November/December reads, fit/transforms, selection, training and HPC jobs remain unauthorized. Fold 3 stays sequentially gated; December stays locked.

## 2026-12-07 Phase 6.3 source adapter integration (D053)

Integrated a one-pass, chunked Fold 1/Fold 2 source adapter using the shared Phase 5 reader, timestamp parser, frozen partition plans, completed-flow containment and approved feature cleaning. Each fold retains independent statistical state; cleaning is reused only when a row is eligible for inner-fit statistics in at least one fold. Fold 2 MI uses medians from the integrity-checked existing Fold 2 Phase 5 artifact. The adapter checks the exact seven-file November allowlist and file size/mtime stability, then reconciles assigned/eligible/excluded binary and raw-label support against the independent frozen audit references. Fold populations overlap and are reported separately from unique source traversal.

All new integration coverage is synthetic. The real-data runner stays disabled and the PBS wrapper remains preparation-only. The owner reports successful target-HPC checks for archive v2 and separate passing suites; the combined compatibility wrapper failed then. This adapter revision is not yet HPC-verified, no source audit or benchmark was run, and separate owner authorization remains required before any November read. The full status and current transfer package are in `reports/dataset/phase6/phase6_3_production_adapter_checkpoint_20261207.md` and the runbook.

## 2026-12-08 Phase 6.3 final HPC benchmark and audit preparation (D054)

The owner reports that v3 passed on target HPC: Python 3.11.11/pandas 1.5.3/NumPy 1.26.4; Phase 5=84, Phase 6=43, combined=127/127 in 2.453 seconds with exit 0; compilation, PBS syntax, and the disabled-runner assertion passed. These are owner-reported v3 results only. V4 adds an isolated synthetic benchmark for the single-fold collector and multi-fold source adapter at 20k/100k rows, a dedicated workq one-CPU/8-GiB/30-minute PBS job, versioned JSON/CSV metrics, fail-closed runner authorization/environment/Lustre headroom checks, and a separate eight-hour real-audit wrapper. Local synthetic smoke verification passed; v4 has not run on HPC and neither PBS job was submitted. The real-data code gate stays false. See the 2026-12-08 checkpoint and runbook. No real CSV or fitted artifact, December source, Fold 3 statistics, feature selection, or model training was accessed.

## Phase 6.3 transfer correction — 2026-12-09

The owner reports v4 failed compatibility discovery on HPC because its archive omitted the Phase 5 audit module, Fold 1 preprocessing PBS wrapper and inactive Protocol B template referenced by tests. Discovery was 64 vs 84 Phase 5 tests, with two `_FailedTest` nodes; combined results were 112 tests, four errors, exit 1. Owner-reported v4 synthetic smoke passed in both collector and adapter modes (measurements and limitations are preserved in the dated checkpoint). D055 authorizes only packaging and discovery-check hardening. V5 includes complete Python script/PBS/config/test closures and explicitly referenced aggregate fixtures. The package builder and compatibility probe require Phase 5=84, Phase 6=48, and no discovery failures. V5 must be target-HPC verified; no job was submitted in this correction. Processing, frozen manifests, gates, and methodology are unchanged.

## Phase 6.3 synthetic benchmark acceptance and real-audit preparation — 2026-12-09

The owner reports v5 target-HPC compatibility passed on the pinned Python 3.11.11/pandas 1.5.3/NumPy 1.26.4 environment (Phase 5=84, Phase 6=48, 132 total), compile/PBS/disabled-runner checks and both bounded smoke paths. The final synthetic benchmark evidence for Job 51193 was independently checksum- and content-verified locally. Four workloads passed in the HPC target environment. The accepted interpretation and six synthetic-only research figures are in `reports/dataset/phase6/PHASE6_SYNTHETIC_BENCHMARK_RESULTS_20261209.md`; sanitized values/provenance are under `reports/figures/data/20261209_phase6_3_synthetic_benchmark_51193_001/` and figures under the matching Phase 6 figure run.

D056 accepts the v5 compatibility result as owner-reported evidence and accepts the full synthetic performance benchmark and verified evidence transfer for engineering preparation. This does not complete the real Phase 6.3 statistical audit. The reviewed Phase 5 support references reconcile exactly to the frozen Protocol A Fold 1/Fold 2 inner partitions and the seven-file November count (20,364,525 rows). The existing Fold 1/Fold 2 artifacts are locally present and pass project integrity/identity checks. The v6 preparation archive/runbook preserve the code gate as false.

Approved preparation resources: workq; one CPU; 8 GiB; eight-hour walltime; no GPU; 20,000-row chunks; `/home/soft/anaconda3/envs/pandas1.5.3/bin/python`; Python 3.11.11/pandas 1.5.3/NumPy 1.26.4. This is a bounded engineering choice, not a guarantee for real CIC-DDoS inputs. `Stageout_status=1` remains unexplained despite scheduler exit 0, the application completion marker, and verified transfer. Scheduler/application event timestamps also differ by about 11 minutes; elapsed counters both report 175 seconds.

The real audit remains blocked on a run-specific owner authorization, a separately reviewed code change that enables the runner, target-side read-only confirmation of the Fold 2 artifact path/hash and adequate storage headroom, and a new archive tied to the activated code. The local authorization draft is not approval and is excluded from Git and transfer archives. No real-data preflight, source CSV, December file, feature selection, model, or HPC job was accessed or executed in this phase.

## 2026-12-22 execution approval principle

D065 makes explicit, run-specific release and output approval the operational pattern for Phase 6.4. Where appropriate, use the same principle in future phases after approval of their scope. Keep exact input and release identities, atomic output claims and direct logs. Timestamps remain provenance unless a later phase explicitly calls for a temporal control. Scientific gates, split discipline and phase permissions remain separate.
