"""Synthetic acquisition safety and shared-state regression coverage."""
from dataclasses import replace
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from run_phase66_b_candidate import CHUNK, ROWS, fixture, validation_vectors
from ddos_detection_v2.data.phase66_acquisition import SOURCE_ALLOWLIST, _fit_bound_generated, load_frozen_scope
from ddos_detection_v2.data.phase66_b_candidate import (
    MODELS, RELEASE, CandidateReplay, bundle_binding, fit_shared_generated, load_generated_bundle,
    load_production_artifact, open_production_replay, publish_generated, verify_candidate_contract,
)
from ddos_detection_v2.data.phase66_representation import _json_bytes, load_contract
from ddos_detection_v2.data.pipeline import iter_prepared_rows

TEST_RELEASE = {"release_id": RELEASE, "source_commit_sha": "0" * 40, "archive_sha256": "1" * 64,
                "manifest_sha256": "2" * 64, "file_index_sha256": "3" * 64}


class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.contract = load_contract(ROOT)
        self.plan, _ = load_frozen_scope(ROOT, 2)

    def test_policy_and_real_boundaries(self):
        verify_candidate_contract(ROOT)

        class Unresolvable:
            def __fspath__(self):
                raise AssertionError("closed boundary tried to resolve a path")

        for boundary in (open_production_replay, load_production_artifact):
            with self.assertRaises(PermissionError):
                boundary(Unresolvable())
        cli = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/run_phase66_b_candidate.py"), "--real-data"],
                             capture_output=True, text=True)
        self.assertEqual(cli.returncode, 2)
        self.assertIn("disabled before input or output access", cli.stderr)

    def test_all_folds_approximate_median_parity(self):
        # Lower only the synthetic capacities to exercise the reservoir branch.
        proposal = {**self.contract.proposal, "imputation": {**self.contract.proposal["imputation"],
                    "reservoir_rows": 128, "max_exact_values_per_feature": 100}}
        contract = replace(self.contract, proposal=proposal)
        for fold in (1, 2, 3):
            with self.subTest(fold=fold):
                plan, _ = load_frozen_scope(ROOT, fold)
                with fixture(contract, plan) as (root, support):
                    replay = CandidateReplay(root, contract, plan, support, CHUNK)
                    docs = fit_shared_generated(contract, plan, replay)
                    self.assertEqual(replay.passes, 2)
                    for code, model in MODELS.items():
                        independent = CandidateReplay(root, contract, plan, support, 127)
                        self.assertEqual(_json_bytes(docs[code]), _json_bytes(_fit_bound_generated(contract, plan, model, independent)))
                    medians = docs["ML1"]["fit_state"]["imputation_methods"]
                    self.assertTrue(any(not m["exact"] for m in medians.values()))

    def test_source_isolation_and_no_heldout_feature_processing(self):
        with fixture(self.contract, self.plan) as (root, support):
            other = root / "CSV-01-12/01-12"
            other.mkdir(parents=True)
            (other / "unreadable.csv").write_bytes(b"\xff\xff")
            with patch("ddos_detection_v2.data.phase66_acquisition.iter_prepared_rows", wraps=iter_prepared_rows) as reader:
                replay = CandidateReplay(root, self.contract, self.plan, support, CHUNK)
                docs = fit_shared_generated(self.contract, self.plan, replay)
            self.assertEqual(reader.call_count, 2)
            for invocation in reader.call_args_list:
                self.assertEqual(invocation.kwargs["feature_partitions"], {"inner_fit"})
                self.assertEqual(invocation.kwargs["only_paths"], [root / name for name in SOURCE_ALLOWLIST])
            self.assertEqual(docs["ML1"]["fit_state"]["eligibility_report"]["total_rows"], ROWS)
            with self.assertRaisesRegex(ValueError, "new, generated"):
                fit_shared_generated(self.contract, self.plan, replay)
            unregistered = root / "unregistered"
            unregistered.mkdir()
            (unregistered / ".phase64_synthetic_fixture.json").write_bytes((root / ".phase64_synthetic_fixture.json").read_bytes())
            with self.assertRaisesRegex(ValueError, "generated in-process"):
                CandidateReplay(unregistered, self.contract, self.plan, support, CHUNK)

    def test_replay_refuses_changed_source(self):
        with fixture(self.contract, self.plan) as (root, support):
            replay = CandidateReplay(root, self.contract, self.plan, support, CHUNK)
            list(replay())
            with (root / SOURCE_ALLOWLIST[0]).open("ab") as stream:
                stream.write(b"\n")
            with self.assertRaisesRegex(ValueError, "unchanged"):
                list(replay())

    def test_support_failure(self):
        with fixture(self.contract, self.plan) as (root, support):
            support["partitions"]["inner_fit"]["eligible_rows"] += 1
            replay = CandidateReplay(root, self.contract, self.plan, support, CHUNK)
            with self.assertRaisesRegex(ValueError, "support reference mismatch"):
                fit_shared_generated(self.contract, self.plan, replay)

    def test_bundle_integrity_reload_and_incomplete_output(self):
        with fixture(self.contract, self.plan) as (root, support):
            replay = CandidateReplay(root, self.contract, self.plan, support, CHUNK)
            docs = fit_shared_generated(self.contract, self.plan, replay)
            binding = bundle_binding(2, self.plan, "generated_review", replay.inventory, TEST_RELEASE,
                                     rows=ROWS, chunk_size=CHUNK)
            directory = root / "output"
            digest = publish_generated(directory, binding, docs, self.contract, self.plan, support)
            args = {"expected_digest": digest, "binding": binding, "contract": self.contract,
                    "plan": self.plan, "support": support}
            states = load_generated_bundle(directory, **args)
            self.assertEqual(validation_vectors(root, self.contract, self.plan, states)["ML3"].shape, (8, 59))
            with self.assertRaisesRegex(ValueError, "binding|differs"):
                load_generated_bundle(directory, **{**args, "binding": {**binding, "run_id": "changed"}})
            with self.assertRaises(FileExistsError):
                publish_generated(directory, binding, docs, self.contract, self.plan, support)
            artifact = directory / "ML3/preprocessing_b.json"
            artifact.write_bytes((directory / "ML2/preprocessing_b.json").read_bytes())
            with self.assertRaisesRegex(ValueError, "checksum differs"):
                load_generated_bundle(directory, **args)
            (directory / "COMPLETE").unlink()
            with self.assertRaisesRegex(ValueError, "incomplete"):
                load_generated_bundle(directory, **args)


if __name__ == "__main__":
    unittest.main()
