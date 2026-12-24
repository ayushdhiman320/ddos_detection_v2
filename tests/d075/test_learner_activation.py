"""Generated-only checks of the exact learner candidate."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from ddos_detection_v2.data.binary_batch import GeneratedBatchReplay, label_support
from ddos_detection_v2.data.learner_activation import _LearnerReplay, _fit_and_score, check_pbs, verify_result, SCOPE
from ddos_detection_v2.data.learner_approval import learner_binding
from ddos_detection_v2.data.phase66_acquisition import load_frozen_scope
from ddos_detection_v2.data.phase66_b_candidate import CandidateReplay, fit_shared_generated
from ddos_detection_v2.data.phase66_representation import _validate_artifact, load_contract, sha256, _json_bytes
from ddos_detection_v2.data.binary_ml import MODELS
from run_phase66_b_candidate import fixture
from plan_d075_learner_units import plan as plan_units
from test_parallel_interfaces import ROOT, unit


class ActivationTests(unittest.TestCase):
    def test_candidate_executes_all_three_presets_on_generated_replay(self):
        contract = load_contract(ROOT)
        plan, _ = load_frozen_scope(ROOT, 1)
        with fixture(contract, plan) as (source, support), TemporaryDirectory() as directory:
            fit = CandidateReplay(source, contract, plan, support, 73)
            artifacts = fit_shared_generated(contract, plan, fit)
            for model in MODELS:
                with self.subTest(model=model):
                    replay = GeneratedBatchReplay(source, contract, plan, support, 127)
                    state = _validate_artifact(artifacts[model], contract, plan, MODELS[model][0], fit.inventory)
                    binding = learner_binding(ROOT, **unit(model)["request"])
                    binding["fit_quotas"] = label_support(support, "inner_fit")
                    folder = Path(directory) / model
                    folder.mkdir()
                    checkpoint, report = _fit_and_score(replay, state, binding, folder,
                                                        expected_eligibility=state[0].eligibility_report)
                    self.assertEqual(report["metrics"]["evaluated_rows"], support["partitions"]["inner_validation"]["eligible_rows"])
                    self.assertEqual(report["metrics"]["threshold"], 0.5)
                    raw = _json_bytes({**report, "scope": SCOPE, "status": "complete", "model_id": model, "fold_id": 1,
                                       "run_id": "fixture", "source_passes": 2, "checkpoint": checkpoint.name,
                                       "learner_release": binding["learner_release"],
                                       "model_artifact_sha256": sha256(checkpoint.read_bytes())})
                    (folder / "result.json").write_bytes(raw)
                    (folder / "COMPLETE").write_text(sha256(raw) + "\n", encoding="ascii", newline="\n")
                    verify_result(folder, model=model, fold=1, run_id="fixture", expected_release=binding["learner_release"])
                    checkpoint.write_bytes(b"tampered")
                    with self.assertRaises(PermissionError):
                        verify_result(folder, model=model, fold=1, run_id="fixture", expected_release=binding["learner_release"])

    def test_candidate_rejects_source_before_inventory_and_checks_pbs(self):
        def reject():
            raise PermissionError("unapproved inputs")

        with patch("ddos_detection_v2.data.phase66_acquisition._inspect_inventory") as inspected:
            with self.assertRaisesRegex(PermissionError, "unapproved"):
                _LearnerReplay(None, None, None, None, reject, "fixture")
            inspected.assert_not_called()
        resources = {"cpus": 4, "ram_gib": 16, "walltime": "04:00:00"}
        status = "    queue = workq\n    Resource_List.select = 1:ncpus=4:mem=16gb\n    Resource_List.walltime = 04:00:00\n"
        check_pbs(status, resources)
        with self.assertRaises(PermissionError):
            check_pbs(status.replace(":mem=", ":ngpus=1:mem="), resources)
        with self.assertRaises(PermissionError):
            check_pbs(status.replace("16gb", "8gb"), resources)

    def test_all_nine_exact_unit_bindings_are_distinct_and_execution_is_bound(self):
        example = unit("ML1")["request"]
        inventory = {"learner_release": example["learner_release"], "source_root": "/fixture/data",
                     "result_root": "/fixture/results", "lustre_mount": "/fixture", "folds": {}}
        for fold in ("1", "2", "3"):
            inventory["folds"][fold] = {**{key: "8" * 64 for key in (
                "source_metadata_sha256", "bundle_sha256", "source_inventory_sha256", "acquisition_approval_sha256")},
                "models": {model: {"artifact_path": f"/fixture/artifacts/fold-{fold}/{model}.json",
                                   "artifact_sha256": "9" * 64} for model in MODELS}}
        requests = plan_units(inventory)
        self.assertEqual(len(requests), 9)
        self.assertEqual(len({request["output_dir"] for request, _ in requests.values()}), 9)
        self.assertEqual(requests["d075_pilot_ml3_fold3_001"][1]["cpus"], 4)
