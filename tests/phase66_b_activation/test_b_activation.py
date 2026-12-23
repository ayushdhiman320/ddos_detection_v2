"""Exercise production-specific checks with generated data and in-memory approval mocks."""
from dataclasses import replace
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from run_phase66_b_candidate import ROWS, fixture
from ddos_detection_v2.data import phase66_b_activation as activation
from ddos_detection_v2.data.phase66_acquisition import _fit_bound_generated, load_frozen_scope
from ddos_detection_v2.data.phase66_b_candidate import MODELS, CandidateReplay, fit_shared_generated
from ddos_detection_v2.data.phase66_representation import _artifact_binding, _json_bytes, _strict_json, load_contract, sha256

PBS = """
    queue = workq
    Resource_List.select = 1:ncpus=1:mem=8gb
    Resource_List.walltime = 08:00:00
    Resource_List.ncpus = 1
"""


class ActivationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="b-activation-test-")
        self.addCleanup(tmp.cleanup)
        self.parent = Path(tmp.name).resolve()
        self.project = self.parent / "project"
        (self.project / "artifacts/phase66_b").mkdir(parents=True)
        self.contract = load_contract(ROOT)
        self.release = {"release_id": activation.RELEASE, "source_commit_sha": "1" * 40,
                        "archive_sha256": "2" * 64, "manifest_sha256": "3" * 64, "file_index_sha256": "4" * 64,
                        "extracted_tree": str(ROOT), "archive_path": str(self.parent / "candidate.zip")}

    def synthetic_context(self, source, fold):
        run = f"generated_fixture_fold_{fold}"
        return activation.Context(self.release, fold, run, str(source), str(self.project),
                                  str(self.project / "artifacts/phase66_b" / run), str(self.parent),
                                  str(self.parent / "freeze-in-memory.json"), "0" * 64, str(self.parent / "run-in-memory.json"),
                                  "0" * 64, activation.source_metadata(source))

    def synthetic_approvals(self, context):
        # These values are never written or used with real input. Release, PBS and quota have separate checks.
        witness = {"reviewed_by": "generated test", "reviewed_at_utc": "2000-01-01T00:00:00Z", "decision_reference": "fixture"}
        freeze, _, _, _ = activation.bindings(ROOT, context)
        freeze_raw = _json_bytes({**freeze, **witness})
        context = replace(context, freeze_sha256=sha256(freeze_raw))
        _, run, _, _ = activation.bindings(ROOT, context)
        run_raw = _json_bytes({**run, **witness})
        context = replace(context, approval_sha256=sha256(run_raw))
        return context, {Path(context.freeze_path): freeze_raw, Path(context.approval_path): run_raw}

    def test_all_folds_production_path_and_independent_fit_parity(self):
        for fold in (1, 2, 3):
            with self.subTest(fold=fold):
                plan, _ = load_frozen_scope(ROOT, fold)
                with fixture(self.contract, plan) as (source, support):
                    with (patch.object(activation, "verify_release", return_value=None),
                          patch.object(activation, "load_frozen_scope", return_value=(plan, support)),
                          patch.object(activation, "SOURCE_ROWS", ROWS), patch.object(activation, "check_execution") as check):
                        context, approvals = self.synthetic_approvals(self.synthetic_context(source, fold))
                        with patch.object(activation, "read_private", side_effect=approvals.__getitem__) as approvals_read:
                            activation.cli_preflight(ROOT, context)
                            bundle = activation.acquire_authorized(ROOT, context)
                            out = Path(context.output_dir)
                            execution = _strict_json((out / "execution.json").read_bytes())
                            self.assertTrue((out / "bundle/COMPLETE").is_file())
                            self.assertEqual(execution["source_passes"], 2)
                            check.assert_called_once_with(context)
                            for code, model in MODELS.items():
                                loaded, _ = activation.load_authorized(ROOT, context, code, expected_bundle_sha256=bundle,
                                                                        expected_inventory_sha256=execution["inventory_sha256"])
                                candidate = _strict_json((out / "bundle" / code / "preprocessing_b.json").read_bytes())
                                reference_replay = CandidateReplay(source, self.contract, plan, support, 127)
                                reference = _fit_bound_generated(self.contract, plan, model, reference_replay)
                                expected = {**reference, **_artifact_binding(self.contract, plan, model,
                                                                              reference_replay.inventory, production=True)}
                                self.assertEqual(_json_bytes(candidate), _json_bytes(expected))
                                self.assertEqual(loaded.to_dict(), reference["fit_state"])
                            self.assertGreaterEqual(approvals_read.call_count, 16)
                            with self.assertRaisesRegex(PermissionError, "invalid model"):
                                activation.load_authorized(ROOT, context, "DL1", expected_bundle_sha256=bundle,
                                                           expected_inventory_sha256=execution["inventory_sha256"])
                            with self.assertRaisesRegex(PermissionError, "approval binding differs"):
                                activation.load_authorized(ROOT, replace(context, fold=(fold % 3) + 1), "ML1",
                                                           expected_bundle_sha256=bundle, expected_inventory_sha256=execution["inventory_sha256"])
                            path = out / "bundle/ML1/preprocessing_b.json"
                            original = path.read_bytes()
                            path.write_bytes(original + b" ")
                            with self.assertRaisesRegex(ValueError, "checksum differs"):
                                activation.load_authorized(ROOT, context, "ML1", expected_bundle_sha256=bundle,
                                                           expected_inventory_sha256=execution["inventory_sha256"])
                            path.write_bytes(original)
                            (out / "bundle/COMPLETE").unlink()
                            with self.assertRaisesRegex(ValueError, "incomplete"):
                                activation.load_authorized(ROOT, context, "ML1", expected_bundle_sha256=bundle,
                                                           expected_inventory_sha256=execution["inventory_sha256"])

    def test_missing_approval_blocks_all_three_boundaries(self):
        plan, _ = load_frozen_scope(ROOT, 1)
        with fixture(self.contract, plan) as (source, _):
            context = self.synthetic_context(source, 1)
            with (patch.object(activation, "verify_release"), patch.object(activation, "check_execution") as env,
                  patch.object(activation, "source_metadata") as source_probe):
                for gate in (activation.cli_preflight, activation.acquire_authorized):
                    with self.assertRaisesRegex(PermissionError, "missing explicit private approval"):
                        gate(ROOT, context)
                with self.assertRaises(PermissionError):
                    activation.load_authorized(ROOT, context, "ML1", expected_bundle_sha256="0" * 64,
                                               expected_inventory_sha256="0" * 64)
                env.assert_not_called()
                source_probe.assert_not_called()
                self.assertFalse(Path(context.output_dir).exists())

    def test_quota_failure_leaves_no_output_and_changed_approval_never_opens_source(self):
        plan, _ = load_frozen_scope(ROOT, 1)
        with fixture(self.contract, plan) as (source, support):
            context = self.synthetic_context(source, 1)
            with (patch.object(activation, "verify_release"), patch.object(activation, "load_frozen_scope", return_value=(plan, support)),
                  patch.object(activation, "source_metadata") as source_probe,
                  patch.object(activation, "check_execution", side_effect=OSError("quota refused")) as check):
                context, approvals = self.synthetic_approvals(context)
                with patch.object(activation, "read_private", side_effect=approvals.__getitem__):
                    with self.assertRaisesRegex(OSError, "quota refused"):
                        activation.acquire_authorized(ROOT, context)
                self.assertFalse(Path(context.output_dir).exists())
                check.side_effect = None
                freeze, run = Path(context.freeze_path), Path(context.approval_path)
                with patch.object(activation, "read_private", side_effect=[approvals[freeze], approvals[run], b"changed"]):
                    with self.assertRaisesRegex(PermissionError, "approval digest differs"):
                        activation.acquire_authorized(ROOT, context)
                source_probe.assert_not_called()
                self.assertFalse((Path(context.output_dir) / "bundle").exists())

    def test_source_scope_and_incompatible_state(self):
        plan, _ = load_frozen_scope(ROOT, 1)
        with fixture(self.contract, plan) as (source, support):
            context = self.synthetic_context(source, 1)
            with self.assertRaisesRegex(PermissionError, "capture group"):
                activation.bindings(ROOT, replace(context, dataset_root=str(source / "CSV-01-12")))
            replay = CandidateReplay(source, self.contract, plan, support, 73)
            original = _fit_bound_generated(self.contract, plan, "Logistic Regression", replay)
            with self.assertRaisesRegex(ValueError, "artifact representation"):
                activation._publish_member_bundle(self.parent / "refused", {"source_inventory_sha256": replay.inventory},
                                                  dict.fromkeys(MODELS, original), self.contract, plan, support, production=True)
            replay = CandidateReplay(source, self.contract, plan, support, 73)
            generated = fit_shared_generated(self.contract, plan, replay)
            isolated = self.parent / "generated_bundle"
            binding = {"source_inventory_sha256": replay.inventory, "source_rows": ROWS}
            bundle_sha = activation._publish_member_bundle(isolated, binding, generated, self.contract, plan, support)
            with self.assertRaisesRegex(ValueError, "artifact representation"):
                activation._load_member_bundle(isolated, expected_digest=bundle_sha, binding=binding, contract=self.contract,
                                               plan=plan, support=support, production=True)
            dec = source / "CSV-01-12"
            dec.mkdir()
            (dec / "poison.csv").write_bytes(b"\xff")
            self.assertEqual(activation.source_metadata(source), context.source_metadata_sha256)
            (source / "CSV-03-11/03-11/unapproved.csv").write_bytes(b"\xff")
            with self.assertRaisesRegex(PermissionError, "inventory differs"):
                activation.source_metadata(source)

    def test_pbs_resources_fail_closed(self):
        activation.check_pbs_status(PBS)
        for text in ("", PBS.replace("1:ncpus", "2:ncpus"), PBS.replace("8gb", "4gb"),
                     PBS.replace("8gb", "8gb:ngpus=1"), PBS.replace("08:00:00", "12:00:00"),
                     PBS.replace("workq", "gpu")):
            with self.assertRaises(PermissionError):
                activation.check_pbs_status(text)
