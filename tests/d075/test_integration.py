"""Regression checks for the changed D075 paths using generated inputs only."""
from contextlib import closing
from dataclasses import replace
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from run_d075_integration import run_batch
from run_phase66_b_candidate import fixture
from ddos_detection_v2.data.binary_batch import bounded_fit_sample, read_generated_batch, run_production_batch, summarize_generated_batches
from ddos_detection_v2.data.binary_ml import sample_fit_indices
from ddos_detection_v2.data.binary_sequences import (Flow, GeneratedSequenceReplay, build_generated_windows,
                                                    generated_flow_from_prepared, generated_window_batches, refuse_real_sequences)
from ddos_detection_v2.data.phase66_acquisition import SOURCE_ALLOWLIST, _fit_bound_generated, load_frozen_scope
from ddos_detection_v2.data.phase66_b_candidate import CandidateReplay
from ddos_detection_v2.data.phase66_representation import _strict_json, _validate_artifact, load_contract
from ddos_detection_v2.data.pipeline import iter_prepared_rows
from ddos_detection_v2.data.preprocessing import PreparedRow
from ddos_detection_v2.data.protocol_b_review import GeneratedCaptureBlock, refuse_protocol_b, review_generated_blocks, taxonomy_review


def flows():
    return [Flow("fold-2", "inner_validation", "generated-capture", str(i % 2), i, 1000 + i * 2000,
                 0.5 if i % 5 == 0 else 0, (0, 100_000), (i / 45,) * 59,
                 (i // 2) % 2, "Syn" if (i // 2) % 2 else "BENIGN") for i in range(40)]


SEGMENT = ("fold-2", "inner_validation", "generated-capture", (0, 100_000))


class BatchTests(unittest.TestCase):
    def test_bounded_selection_matches_existing_fixture_order_and_quotas(self):
        fit = [PreparedRow({}, "BENIGN" if i % 3 else "Syn", int(i % 3 == 0), "inner_fit",
                           metadata={"source_relative_path": "generated.csv", "source_row_number": i + 2}, eligible=True)
               for i in range(40)]
        args = {"cap": 17, "seed": 20261202, "benign_min": 5, "attack_min": 4}
        reference, quotas = sample_fit_indices([(r.partition, r.raw_label, f"generated.csv:{i + 2}")
                                                for i, r in enumerate(fit)], **args)
        selected, bounded_quotas, digest = bounded_fit_sample(iter(fit), {"BENIGN": 26, "Syn": 14}, **args)
        self.assertEqual(selected, [fit[i] for i in reference])
        self.assertEqual(quotas, bounded_quotas)
        self.assertEqual(len(digest), 64)
        with self.assertRaisesRegex(ValueError, "duplicate or out-of-order"):
            bounded_fit_sample(iter([fit[0], *fit]), {"BENIGN": 26, "Syn": 14}, **args)
        with self.assertRaisesRegex(ValueError, "cohort"):
            bounded_fit_sample(iter(fit[:-1]), {"BENIGN": 26, "Syn": 14}, **args)

    def test_three_folds_complete_with_matched_cohorts_and_exact_validation(self):
        with TemporaryDirectory() as base:
            outputs = []
            for fold in (1, 2, 3):
                with self.subTest(fold=fold):
                    out = Path(base) / str(fold)
                    expected = run_batch(out, fold)
                    self.assertEqual(read_generated_batch(out, fold=fold), expected)
                    self.assertEqual(expected["fit_sample_rows"], 100)
                    self.assertEqual(expected["validation_rows"], 120)
                    self.assertEqual(expected["fit_passes"], 1)
                    self.assertEqual(expected["validation_passes"], 1)
                    results = [_strict_json((out / code / "result.json").read_bytes()) for code in expected["model_ids"]]
                    self.assertEqual(len({item["sample_membership_sha256"] for item in results}), 1)
                    self.assertEqual(len({item["preprocessing_artifact_sha256"] for item in results}), 3)
                    self.assertTrue(all(r["metrics"]["evaluated_rows"] == 120 and r["metrics"]["threshold"] == .5 for r in results))
                    with self.assertRaisesRegex(ValueError, "wrong generated batch context"):
                        read_generated_batch(out, fold=fold % 3 + 1)
                    outputs.append((out, fold))
            summary = summarize_generated_batches(outputs)
            for model in summary.values():
                a, b = (model["primary_folds"][key]["macro_f1"] for key in ("2", "3"))
                self.assertEqual(model["primary_macro_f1_mean"], (a + b) / 2)
                self.assertIsNotNone(model["fold1_stress"])
            for out, fold in outputs:
                path = out / "ML2/result.json"
                path.write_bytes(path.read_bytes() + b" ")
                with self.assertRaisesRegex(ValueError, "member digest"):
                    read_generated_batch(out, fold=fold)
                (out / "COMPLETE").unlink()
                with self.assertRaisesRegex(ValueError, "incomplete"):
                    read_generated_batch(out, fold=fold)

    def test_real_gates_do_not_open_input(self):
        class Unreadable:
            def __fspath__(self):
                raise AssertionError("opened external input")

        from ddos_detection_v2.data.binary_dl import refuse_real_temporal_training
        for gate in (run_production_batch, refuse_real_temporal_training, refuse_protocol_b):
            with self.assertRaises(PermissionError):
                gate(Unreadable())
        with self.assertRaises(PermissionError):
            refuse_real_sequences()


class TemporalTests(unittest.TestCase):
    def test_bounded_replay_matches_existing_builder_with_cohort_conservation(self):
        source = flows()
        source.append(replace(source[-1], ordinal=99, timestamp_ns=99_999, duration_us=1))
        replay = GeneratedSequenceReplay(SEGMENT, length=8, max_groups=2, max_pending=16)
        new = {w.anchor.ordinal: w for w in replay.windows(iter(source))}
        old = {w.anchor.ordinal: w for w in build_generated_windows(source, length=8)}
        self.assertEqual(new, old)
        report = replay.report()
        self.assertEqual(report["boundary_excluded"], 1)
        self.assertEqual(report["emitted"], 26)
        self.assertEqual(sum(report[k] for k in ("boundary_excluded", "cold_start", "ambiguous_order", "emitted")), report["rows"])
        reordered = [replace(row, monitored_group="one", timestamp_ns=row.timestamp_ns + 15_000,
                             duration_us=10 if i == 0 else 0) for i, row in enumerate(source[:10])]
        replay = GeneratedSequenceReplay(SEGMENT, length=8, max_groups=1, max_pending=16)
        self.assertEqual(list(replay.windows(reordered)), list(build_generated_windows(reordered, length=8)))
        self.assertGreater(replay.report()["ambiguous_order"], 0)

    def test_sequence_limits_and_partition_checks_fail_closed(self):
        source = flows()
        with self.assertRaisesRegex(ValueError, "group capacity"):
            list(GeneratedSequenceReplay(SEGMENT, length=8, max_groups=1, max_pending=4).windows(source))
        with self.assertRaisesRegex(ValueError, "out-of-order"):
            list(GeneratedSequenceReplay(SEGMENT, length=8, max_groups=2, max_pending=4).windows(source[::-1]))
        with self.assertRaisesRegex(ValueError, "bound segment"):
            list(GeneratedSequenceReplay(SEGMENT, length=8, max_groups=2, max_pending=4).windows(
                [*source[:10], replace(source[10], partition="inner_fit")]))
        with self.assertRaisesRegex(ValueError, "pending capacity"):
            list(GeneratedSequenceReplay(SEGMENT, length=8, max_groups=2, max_pending=1).windows(
                [replace(r, duration_us=5) for r in source[25:30]]))

    def test_prepared_row_bridge_to_original_duration_and_exact_b_artifact(self):
        contract = load_contract(ROOT)
        plan, _ = load_frozen_scope(ROOT, 2)
        with fixture(contract, plan) as (source, support):
            replay = CandidateReplay(source, contract, plan, support, 73)
            doc = _fit_bound_generated(contract, plan, "BiLSTM", replay)
            state, scale = _validate_artifact(doc, contract, plan, "BiLSTM", replay.inventory)
            rows = iter_prepared_rows(source, contract.baseline, plan, chunk_size=127,
                                      only_paths=[source / name for name in SOURCE_ALLOWLIST], feature_partitions={"inner_validation"})
            with closing(rows):
                row = next(row for row in rows if row.partition == "inner_validation" and row.eligible
                           and row.values["Flow Duration"] > 0)
            flow = generated_flow_from_prepared(row, contract, plan, state, scale, capture="generated",
                                                monitored_group="synthetic destination", event_ordinal=2)
            self.assertEqual(flow.duration_us, row.values["Flow Duration"])
            self.assertEqual(len(flow.values), 59)
            self.assertEqual(flow.partition, "inner_validation")
            self.assertEqual(flow.monitored_group, "synthetic destination")

    def test_existing_dl_models_receive_the_same_genuine_window_view(self):
        import torch
        from ddos_detection_v2.data.binary_dl import BinaryTemporal, DLConfig, evaluate_temporal_batches, require_device

        torch.set_num_threads(1)
        source = flows()
        windows = list(GeneratedSequenceReplay(SEGMENT, length=8, max_groups=2, max_pending=12).windows(source))
        for model_id in ("DL1", "DL2"):
            torch.manual_seed(20261202)
            model = BinaryTemporal(DLConfig(model_id, length=8))
            batches = generated_window_batches(windows, segment=SEGMENT, length=8, batch_size=7)
            summary = evaluate_temporal_batches(model, batches, require_device("cpu"))
            self.assertEqual(summary["evaluated_rows"], 26)
            self.assertEqual(summary["threshold"], .5)
        with patch.object(torch.cuda, "is_available", return_value=True), patch.object(torch.cuda, "device_count", return_value=8):
            with self.assertRaises(ValueError):
                require_device("cuda")
        self.assertTrue(np.isfinite(windows[0].tensor()).all())


class TaxonomyTests(unittest.TestCase):
    def test_existing_aggregate_and_inactive_generated_block_checks(self):
        inventory = taxonomy_review()
        self.assertEqual(len(inventory["raw_labels"]), 19)
        self.assertTrue(all(v["approved_mapping"] is None for v in inventory["raw_labels"].values()))
        self.assertIn("DrDoS_UDP", inventory["absent_in_november_group"])
        self.assertNotIn("UDP", inventory["absent_in_november_group"])
        sample = [GeneratedCaptureBlock("a", "generated", 0, 2, "fit", {"BENIGN": 5, "Syn": 3}),
                  GeneratedCaptureBlock("b", "generated", 2, 4, "validation", {"Syn": 2}),
                  GeneratedCaptureBlock("c", "other-generated", 2, 4, "test", {"BENIGN": 1, "unknown": 1})]
        review = review_generated_blocks(sample, expected_labels=["BENIGN", "Syn"])
        self.assertEqual(review["missing_supervised_labels"]["validation"], ["BENIGN"])
        self.assertEqual(review["unmapped_raw_labels"], ["unknown"])
        self.assertFalse(review["protocol_b_active"])
        with self.assertRaisesRegex(ValueError, "overlapping"):
            review_generated_blocks([sample[0], replace(sample[1], start=1), sample[2]], expected_labels=["BENIGN", "Syn"])
