# Fold 1 and Fold 3 preprocessing preparation

**Status:** preparation and synthetic verification only. No source CSV was read, no preprocessing was fit, and no HPC job was submitted. Fold 2 acceptance is approved under D046; the user authorized preparation of the remaining two folds but reserved real-data execution for a later approval.

## Fixed execution contract

Both jobs reuse the successful Fold 2 runner and existing shared implementation without methodological changes: the frozen fold-specific manifest, current completed-flow containment, unchanged ordered 66-feature Protocol A binary allowlist and 16 exclusions, inner-fit-only imputation/scaling, `standard` scaling, median policy and seed from the approved config, chunk size 20,000, and at most 5,000 eligible inner-validation rows transformed with the saved artifact. Each job independently fits its own artifact; neither reads nor reuses Fold 2 fitted medians/scales. The source allowlist remains exactly the seven November 3 CSVs. No December, Protocol B, feature-selection, training, or full-cleaned-dataset path is enabled.

Each PBS wrapper retains `workq`, one CPU, 8 GiB RAM, an eight-hour walltime ceiling and no GPU request. It has no unsupported PBS `-d` directive and preserves explicit `cd "$PROJECT"`. It uses the verified Python 3.11.11 / pandas 1.5.3 / NumPy 1.26.4 path, strict `df -k --output=avail` and Lustre quota probes, the fail-closed storage parser with 1 GiB minimum headroom, unique PBS-job-based artifact/report/log paths, support-reference comparison, source stability checks, checksums, preview checks and explicit exit/runtime logging.

## Independent support references and reconciliation

The new references are derived exclusively from saved `support_before_after.csv` and `exclusion_by_boundary.csv` from reviewed audit `completed_flow_support_50289.mgmt01`; no new dataset scan was run. The tests compare references back to those tables and their frozen manifests.

| Fold / partition | Assigned | Excluded | Eligible | BENIGN | ATTACK | Eligible raw attack labels |
|---|---|---:|---:|---:|---:|---|
| Fold 1 fit (stress) | 5,167 | 23 | 5,144 | 3,846 | 1,298 | Portmap 1,298 |
| Fold 1 validation | 5,764,656 | 10 | 5,764,646 | 6,717 | 5,757,929 | LDAP 1,914,811; NetBIOS 3,657,497; Portmap 185,621 |
| Fold 3 fit (primary) | 14,556,097 | 633 | 14,555,464 | 16,830 | 14,538,634 | LDAP 1,915,122; MSSQL 5,787,453; NetBIOS 3,657,497; Portmap 186,960; UDP 2,991,602 |
| Fold 3 validation | 4,890,238 | 93 | 4,890,145 | 4,922 | 4,885,223 | Syn 4,882,800; UDP 550; UDPLag 1,873 |

The support matches the user's supplied table exactly. The binary class sums equal eligible rows for all four partitions.

| Fold / partition | Excluded binary rows | Excluded raw attacks | Primary unique exclusion reasons |
|---|---|---|---|
| Fold 1 fit | BENIGN 21; ATTACK 2 | Portmap 2 | `flow_start_scenario_completion_at_or_after_exclusive_end`: 23 |
| Fold 1 validation | BENIGN 8; ATTACK 2 | LDAP 1; Portmap 1 | `flow_completion_scenario_start_before_inclusive_start`: 1; `flow_start_scenario_completion_at_or_after_exclusive_end`: 9 |
| Fold 3 fit | BENIGN 11; ATTACK 622 | UDP 622 | `flow_start_scenario_completion_at_or_after_exclusive_end`: 633 |
| Fold 3 validation | BENIGN 86; ATTACK 7 | Syn 6; UDP 1 | `flow_completion_scenario_start_before_inclusive_start`: 35; `flow_start_scenario_completion_at_or_after_exclusive_end`: 58 |

All counts reconcile to the same saved completed-flow support audit. Its global quality summary reports zero invalid durations and zero unknown labels. Reasons above are unique primary exclusions; scenario-specific failures are nonexclusive in the source report and are not summed here.

| Fold | Frozen manifest ID | Interval fingerprint | Manifest | Support reference |
|---|---|---|---|---|
| Fold 1 | `protocol_a_binary_coverage_priority_3fold_fold_1_frozen_v1_20261204` | `d0c95549aef2550b6c9d905da0d879c867f5a0f88d7faaf124be2e10dd30b40f` | `configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_1_v1_20261204.approved_frozen.json` | `configs/splits/protocol_a_binary_fold1_audit_reference_v1.json` |
| Fold 3 | `protocol_a_binary_coverage_priority_3fold_fold_3_frozen_v1_20261204` | `343179fc13b7cd9180c03c23e37f6d0f902a52402db10e32c3533ba9404b7a17` | `configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_3_v1_20261204.approved_frozen.json` | `configs/splits/protocol_a_binary_fold3_audit_reference_v1.json` |

Fold-specific PBS job names are `ddos_v2_prep_f1` and `ddos_v2_prep_f3`. Artifact paths are under `artifacts/preprocessing/protocol_a/fold-1/fold1_preprocessing_<PBS_JOBID>/` and `.../fold-3/fold3_preprocessing_<PBS_JOBID>/`; report and log names are independently fold-prefixed. Exclusive artifact creation and preflight path checks prevent collision with Fold 2 or with previous runs.

## Fold 1 small-population handling

Fold 1 has 5,144 eligible fit rows, below the existing 25,000-value exact-median cutoff. For every feature with at least one valid fit observation, the current algorithm therefore stores all valid observations and returns an exact median. Standard scaling records zero-variance features and uses scale 1 for a zero-variance feature. The shared implementation raises a clear error for any feature with no valid inner-fit observations, or if a valid feature has no sample value in its reservoir; it does not invent a fallback or drop the feature. The prepared PBS job leaves this behavior unchanged, so an all-missing feature is an explicit run blocker. Synthetic tests cover reference-to-audit parity, wrong-fold rejection, PBS fold/resource/path separation, cross-fold artifact isolation, exact medians for a 5,144-row synthetic fit, zero-variance scaling and fail-closed all-missing behavior. Fold 1's role remains the separate low-data/unseen-attack stress evaluation, not primary model selection.

## Transfer package

Versioned archive: `hpc/transfer/phase5_preprocessing_fold1_fold3_v1_20261205.tar.gz`

SHA256 sidecar: `hpc/transfer/phase5_preprocessing_fold1_fold3_v1_20261205.tar.gz.sha256`

The archive contains the shared preprocessing modules and scripts, frozen manifests, all fold support references, both new PBS wrappers, synthetic tests, compatibility fixture dependencies, and this operator note. The inactive Protocol B template is included only because an existing synthetic config test asserts that the template is present; it is not activated or used by either job. The archive does not contain a dataset, fitted artifact, preview rows, model, Python environment or HPC log.

### Upload from Windows PowerShell

```powershell
$Hpc = 'richa.kumari@10.16.1.50'
$Project = '/home/richa.kumari/ayushminor/ddos_detection_v2'
$Archive = 'E:\ddos_detection_v2\hpc\transfer\phase5_preprocessing_fold1_fold3_v1_20261205.tar.gz'
ssh $Hpc "mkdir -p $Project/transfer"
scp $Archive "${Hpc}:$Project/transfer/"
scp "${Archive}.sha256" "${Hpc}:$Project/transfer/"
Get-FileHash -Algorithm SHA256 $Archive
```

The PowerShell hash must match the archive digest printed by the HPC verification command below.

### HPC verification before any job submission

```bash
PROJECT=/home/richa.kumari/ayushminor/ddos_detection_v2
cd "$PROJECT/transfer"
sha256sum -c phase5_preprocessing_fold1_fold3_v1_20261205.tar.gz.sha256
tar -tzf phase5_preprocessing_fold1_fold3_v1_20261205.tar.gz
tar -xzf phase5_preprocessing_fold1_fold3_v1_20261205.tar.gz -C "$PROJECT"
cd "$PROJECT"
bash -n hpc/jobs/phase5_preprocessing_fit_fold1.pbs hpc/jobs/phase5_preprocessing_fit_fold3.pbs
PYTHON=/home/soft/anaconda3/envs/pandas1.5.3/bin/python
export PYTHONPATH="$PROJECT/src"
"$PYTHON" scripts/check_phase5_hpc_compatibility.py
"$PYTHON" -m compileall -q src scripts tests/data_pipeline
"$PYTHON" -m unittest discover -s tests/data_pipeline -v
DF_AVAILABLE_OUTPUT=$(df -k --output=avail "$PROJECT")
LFS_QUOTA_OUTPUT=$(lfs quota -u "$(id -un)" /home)
export DF_AVAILABLE_OUTPUT LFS_QUOTA_OUTPUT
"$PYTHON" scripts/check_storage_headroom.py --filesystem /home --minimum-gib 1
sha256sum configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_1_v1_20261204.approved_frozen.json configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_3_v1_20261204.approved_frozen.json configs/splits/protocol_a_binary_fold1_audit_reference_v1.json configs/splits/protocol_a_binary_fold3_audit_reference_v1.json
```

The two PBS scripts repeat the environment, quota and free-space preflight themselves and stop before reading CSVs if those checks cannot be interpreted or the available headroom is below 1 GiB. Check `bash -n`, the compatibility result, complete test suite and storage parser output. These checks do not read any dataset CSV. The target HPC run must report compatibility under its stated Python/pandas/NumPy versions before submission.

## Proposed operator order (not executed)

1. After the user approves real-data execution, submit **Fold 3 first** with `qsub hpc/jobs/phase5_preprocessing_fit_fold3.pbs` and monitor with `qstat -ans | grep ddos_v2_prep_f3`.
2. Review Fold 3 exit status, support-reference parity, source stability, checksums, artifact validation and preview invariants. Resolve any operational problem before the next fit.
3. Only after reviewing Fold 3's operational result, seek/obtain the user's approval for the Fold 1 stress fit. Submit `qsub hpc/jobs/phase5_preprocessing_fit_fold1.pbs` and monitor with `qstat -ans | grep ddos_v2_prep_f1`.
4. Review Fold 1's independent exact medians, missing-feature failure state, zero-variance handling, support parity, checksums and bounded preview. Do not proceed to training until the results and later project gates are reviewed.

No qsub command was run during preparation. Fold 3 remains a primary selection fold; Fold 1 remains stress-only. Timestamp timezone/semantics and recurring Flow ID interpretation remain limitations.
