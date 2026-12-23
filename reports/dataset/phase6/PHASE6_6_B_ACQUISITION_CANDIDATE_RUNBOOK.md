# Representation B acquisition candidate v1

This is the owner-approved preparation of a production contract and a closed acquisition candidate. Only the built-in, in-process registered synthetic fixtures are runnable. The CLI, source adapter and loader each refuse production use before touching inputs. The PBS wrapper will run only when `B_ACQ_MODE=synthetic` is set explicitly. No job submission or authorization record is part of this checkpoint.

## Design and evidence

- The candidate pins the accepted review manifest, the exact three fold manifests and support references, all seven November filenames, D068 and the containment identity. The fixed 59-column estimator schema, 66-column baseline and 16 exclusions are preserved. The candidate has no input root argument for real rows.
- Each candidate fold reuses the existing bounded two-pass fit with ML1's population standardization. Pass one collects both deterministic positive-duration samples. Pass two projects the 59 features and computes fit-only medians and standardization. ML2 and ML3 get separate envelopes with identity scaling and the same fitted median state. Their bindings name their own model. Any failed comparison against independent model-specific fitting stops the run without an automatic fallback.
- The parity check compares complete canonical artifact bytes, including scales, membership digests, imputation and scaler metadata, cleaning counters, fit support and state hashes. The baseline-sized fixture checks all folds at the actual configured capacities. Tests lower capacities only in-memory to exercise the approximate reservoir branch. The independent references change chunk size to check chunk-invariant replay. Synthetic lack of divergence does not certify parity on production data. No parity rerun against full real independent states is part of the proposed production two-pass allocation.
- Each cohort consumes two verified shared fitting traversals. The local synthetic acceptance separately exercises six reference traversals per fold and a separate bounded generated validation probe after fitting. The local outputs are nine generated artifacts, three complete fold bundles and a generated producer/consumer receipt outside the ZIP. Bundle loads require the expected digest and context, exact members, model/fold/interval/support bindings, per-file sidecars and a matching final marker. The host operating system is not used to infer target verification.
- The candidate source configuration specifies a future run binding. A production release still needs a separately reviewed operational contract, explicit approval context, producer authorization gate and production loader integration. This ZIP cannot serve as an activation release. The current gates have no override switch.

The release receipt `PHASE6_6_B_ACQUISITION_CANDIDATE_RECEIPT_v1.json` records the exact source commit, ZIP, manifest and index hashes, local extraction tests and bridge results. The operator ZIP stays local under `hpc/transfers/phase66_b_acquisition_candidate_v1`. Run the builder from its exact source commit with the Python 3.11.11/pandas 1.5.3/NumPy 1.26.4 producer and pass the Python 3.10.20/pandas 2.3.3/NumPy 2.2.6 executable via `--consumer-python`. Use a new output destination.

## Target synthetic verification after owner approval

Prepare one CPU, 8 GiB memory, no GPU, up to eight hours, in `workq` if using the candidate PBS wrapper. The local release times only small fixtures. Use an already authorized compute allocation for the direct verification below. The submission of an additional job remains outside this checkpoint. The resource plan for future real fits adds independently verified filesystem and per-user Lustre headroom of at least 1 GiB and a Linux 7 GiB application RSS guard under the 8 GiB request.

From Windows PowerShell in the repository, use an existing authorized connection after approval.

```powershell
$tag = 'phase66_b_acquisition_candidate_v1'
$dir = Join-Path (Get-Location) "hpc\transfers\$tag"
$receipt = Get-Content 'reports/dataset/phase6/PHASE6_6_B_ACQUISITION_CANDIDATE_RECEIPT_v1.json' -Raw | ConvertFrom-Json
if ((Get-FileHash -Algorithm SHA256 (Join-Path $dir "$tag.zip")).Hash.ToLowerInvariant() -ne $receipt.archive_sha256) { throw 'ZIP digest mismatch' }
$target = Read-Host 'Existing authorized HPC SSH alias or user@host'
scp (Join-Path $dir "$tag.zip") "${target}:."
if ($LASTEXITCODE -ne 0) { throw 'SCP failed' }
```

In the authorized Linux compute shell, enter commit and hash values from the reviewed Git receipt, independent of the transferred ZIP. Keep the verified release tree and generated outputs separate.

```bash
set -euo pipefail
umask 077
tag=phase66_b_acquisition_candidate_v1
archive="$HOME/$tag.zip"
read -r -p 'Reviewed source commit: ' commit
read -r -p 'Reviewed archive SHA256: ' zip_sha
read -r -p 'Reviewed manifest SHA256: ' manifest_sha
read -r -p 'Reviewed file-index SHA256: ' index_sha
[[ "$commit" =~ ^[0-9a-f]{40}$ ]]
for digest in "$zip_sha" "$manifest_sha" "$index_sha"; do [[ "$digest" =~ ^[0-9a-f]{64}$ ]]; done
printf '%s  %s\n' "$zip_sha" "$archive" | sha256sum -c -
private=$(mktemp -d "$HOME/$tag.XXXXXX")
unzip -q "$archive" -d "$private"
cd "$private/$tag"
printf '%s  %s\n' "$manifest_sha" phase6_release_manifest.json "$index_sha" phase6_release.sha256 | sha256sum -c -
sha256sum -c phase6_release.sha256
read -r -p 'Existing pandas1.5.3 Python executable: ' producer
consumer="$HOME/.conda/envs/ddos_env/bin/python"
test -x "$producer"
test -x "$consumer"
unset PYTHONPYCACHEPREFIX
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src:$PWD/scripts"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
cli=scripts/run_phase66_b_candidate.py
release=(--archive "$archive" --commit "$commit" --archive-sha "$zip_sha" --manifest-sha "$manifest_sha" --index-sha "$index_sha")
bash -n hpc/jobs/phase66_b_acquisition_candidate.pbs
"$producer" -B "$cli" --verify-release "${release[@]}"
"$producer" -B "$cli" --assert-closed
if "$producer" -B "$cli" --real-data; then exit 1; fi
"$producer" -B -m unittest discover -s tests/phase66 -v 2>&1 | tee "$private/phase66_tests.log"
"$producer" -B -m unittest discover -s tests/phase66_candidate -v 2>&1 | tee "$private/candidate_tests.log"
grep -q '^Ran 22 tests ' "$private/phase66_tests.log"
grep -q '^Ran 6 tests ' "$private/candidate_tests.log"
if grep -qi skipped "$private/phase66_tests.log" "$private/candidate_tests.log"; then exit 1; fi
"$producer" -B "$cli" --produce "${release[@]}" --output "$private/generated" | tee "$private/producer.log"
receipt_sha=$(awk '/^B_CANDIDATE_PRODUCER=PASS receipt_sha256=/ {sub(/^.*=/, ""); print}' "$private/producer.log")
[[ "$receipt_sha" =~ ^[0-9a-f]{64}$ ]]
"$consumer" -B "$cli" --consume "${release[@]}" --generated-bundles "$private/generated" --receipt-sha "$receipt_sha" --output "$private/cross_environment.json"
"$producer" -B "$cli" --verify-release "${release[@]}"
printf 'Verification outputs: %s\n' "$private"
```

Target acceptance requires exact release bytes before and after, real-mode refusal, 28 passing tests with no skips, all nine byte-identical reference comparisons, two shared passes per fold, three completed bundles and all 72 finite 59-component validation vectors agreeing at `rtol=atol=1e-12` across the two environments. Keep the producer, consumer, exit and test evidence with the verified release. A failed parity result goes to owner review without another fitting plan being activated.

## Operational freeze acceptance checklist

1. **Research decisions verified.** Confirm the accepted Fold 3 disposition, immutable D068 59/66 feature orders and 16 exclusions, D040 threshold 0.5, completed-flow containment, frozen intervals, and the 14 core plus two optional portfolio. The December holdout, Protocol B, Phase 9 and deployment remain separately gated.
2. **Candidate target evidence accepted.** Check the exact extraction and before/after hashes, all three fold parity records, independent model-specific metadata, approximate-branch tests, closed gates and bridge receipts. Resolve all failures before considering any production release.
3. **Operational contract approved.** Review the distinct production artifact format and loader, including exact run/release/owner, producer stack, seven-file inventory, fold and support binding, per-model envelopes and completeness checks. Review how the closed adapter and CLI would enforce these independently in a later activation release. Pin an exact static diff and require target failure-case verification.
4. **Production guardrails verified.** Require construction of a new versioned release, content and import-origin verification, pre-source quota and resource checks, exclusive output claim, unchanged authorization, frozen support reconciliation on both passes, rejection of source changes, and atomic completion. Bind exact resources, paths, model profiles and all artifact digests. Reject synthetic fixtures, old A state, other-fold/model state and missing or incomplete artifacts at the production loader before model use.
5. **Explicit freeze decision recorded.** Owner approves the exact operational revision. This is distinct from creating each private run-specific authorization, production package acceptance, and PBS submission. No default activation, retry or expanded traversal is allowed.
6. **Later ML gate.** Independently verify all approved real preprocessing states. Separately approve sampling, seed, weights, presets, resources and the execution runner. GPU scheduling remains independent of ML1–ML3 and cannot waive Phase 9 or device isolation.

## 50,000-row pilot for later review

The previously prepared [bounded ML plan](PHASE6_6_D072_B_ACQUISITION_AND_ML_PLAN.md) remains the proposal. Keep one deterministic seed (20261202), one preset per model and no extra weighting in the first pilot. Select up to 50,000 eligible fit flows per fold with protected BENIGN and raw-label strata, largest-remainder allocation and bounded per-label heaps. Stream all eligible validation at natural prevalence and keep Fold 1 separate from the unweighted Fold 2/Fold 3 macro-F1 mean. Use the fixed 0.5 ATTACK threshold. Proposed ceilings remain one CPU/8 GiB/2 hours for ML1 and four CPUs/16 GiB/4 hours for ML2 and ML3, with no GPU and at most two independent CPU units concurrently. GPU binding remains a separate issue for DL. Sample policy, weights, presets, real artifact fitting and training require separate approvals.
