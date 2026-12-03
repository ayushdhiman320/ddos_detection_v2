from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone

from ddos_detection_v2.data.causality import (
    CausalWindowError,
    CompletedFlowEvidence,
    TimeInterval,
    candidate_flow_interval,
    validate_completed_flow_window,
)


UTC = timezone.utc


def t(hour: int, minute: int, second: int = 0) -> datetime:
    return datetime(2018, 11, 3, hour, minute, second, tzinfo=UTC)


def rec(key: str, ts: datetime, available: datetime | None, *, fold: str = "fold-1",
        part: str = "fit", context: str = "capture-A", duration_us: int = 10_000_000):
    return CompletedFlowEvidence(key, fold, part, context, ts, duration_us, available)


class CausalWindowTests(unittest.TestCase):
    def setUp(self):
        self.bounds = {("fold-1", "fit"): TimeInterval(t(9, 0), t(10, 0))}

    def test_both_timestamp_interpretations_derive_explicit_candidate_endpoints(self):
        start_record = rec("s", t(9, 10), t(9, 10, 11))
        self.assertEqual(candidate_flow_interval(start_record, "flow_start"),
                         (t(9, 10), t(9, 10) + timedelta(seconds=10)))
        completion_record = rec("c", t(9, 10, 10), t(9, 10, 11))
        self.assertEqual(candidate_flow_interval(completion_record, "flow_completion"),
                         (t(9, 10), t(9, 10, 10)))

    def test_valid_window_under_each_timestamp_interpretation(self):
        for interpretation in ("flow_start", "flow_completion"):
            with self.subTest(interpretation=interpretation):
                if interpretation == "flow_start":
                    old_ts, current_ts = t(9, 10), t(9, 11)
                else:
                    old_ts, current_ts = t(9, 10, 10), t(9, 11, 10)
                rows = [rec("old", old_ts, t(9, 10, 12)),
                        rec("current", current_ts, t(9, 11, 12))]
                ordered = validate_completed_flow_window(
                    rows, current_record_key="current", inference_time=t(9, 12),
                    interpretation=interpretation, partition_intervals=self.bounds,
                    max_records=4)
                self.assertEqual(ordered, ("old", "current"))

    def test_rejects_feature_record_unavailable_at_inference(self):
        rows = [rec("current", t(9, 10), t(9, 10, 11)),
                rec("future", t(9, 11), t(9, 20))]
        with self.assertRaisesRegex(CausalWindowError, "future/unavailable"):
            validate_completed_flow_window(
                rows, current_record_key="current", inference_time=t(9, 12),
                interpretation="flow_start", partition_intervals=self.bounds, max_records=4)

    def test_rejects_flow_crossing_individual_partition_boundary(self):
        cases = [("flow_start", t(9, 59, 55), t(10, 0, 6)),
                 ("flow_completion", t(10, 0, 6), t(10, 0, 7))]
        for interpretation, timestamp, available in cases:
            with self.subTest(interpretation=interpretation):
                crossing = rec("cross", timestamp, available, duration_us=11_000_000)
                with self.assertRaisesRegex(CausalWindowError, "partition boundary"):
                    validate_completed_flow_window(
                        [crossing], current_record_key="cross", inference_time=t(10, 1),
                        interpretation=interpretation, partition_intervals=self.bounds)

    def test_rejects_flow_intersecting_embargo(self):
        crossing = rec("gap", t(9, 59, 55), t(10, 0, 6), duration_us=11_000_000)
        embargo = (TimeInterval(t(10, 0), t(10, 5)),)
        with self.assertRaisesRegex(CausalWindowError, "embargo"):
            validate_completed_flow_window(
                [crossing], current_record_key="gap", inference_time=t(10, 1),
                interpretation="flow_start", partition_intervals=self.bounds,
                embargo_intervals=embargo)

    def test_timestamp_ties_have_deterministic_key_order(self):
        rows = [rec("tie-z", t(9, 9), t(9, 11, 12)),
                rec("tie-a", t(9, 9), t(9, 11, 12)),
                rec("current", t(9, 11), t(9, 11, 12))]
        ordered = validate_completed_flow_window(
            rows, current_record_key="current", inference_time=t(9, 12),
            interpretation="flow_start", partition_intervals=self.bounds, max_records=4)
        self.assertEqual(ordered, ("tie-a", "tie-z", "current"))

    def test_rejects_event_tie_at_current_flow_start(self):
        rows = [rec("history", t(9, 9, 50), t(9, 10, 1)),
                rec("current", t(9, 10), t(9, 10, 11))]
        with self.assertRaisesRegex(CausalWindowError, "strictly before current flow"):
            validate_completed_flow_window(
                rows, current_record_key="current", inference_time=t(9, 11),
                interpretation="flow_start", partition_intervals=self.bounds, max_records=4)

    def test_rejects_flow_event_after_current_even_if_exported_before_inference(self):
        rows = [rec("current", t(9, 10), t(9, 12)),
                rec("future-event", t(9, 10, 30), t(9, 11))]
        with self.assertRaisesRegex(CausalWindowError, "strictly before current flow"):
            validate_completed_flow_window(
                rows, current_record_key="current", inference_time=t(9, 12),
                interpretation="flow_start", partition_intervals=self.bounds, max_records=4)

    def test_rejects_missing_feature_availability(self):
        with self.assertRaisesRegex(CausalWindowError, "availability is unknown"):
            validate_completed_flow_window(
                [rec("current", t(9, 10), None)], current_record_key="current",
                inference_time=t(9, 11), interpretation="flow_start",
                partition_intervals=self.bounds)

    def test_rejects_cross_fold_or_capture_context_mixing(self):
        rows = [rec("current", t(9, 10), t(9, 10, 11)),
                rec("other", t(9, 9), t(9, 9, 11), fold="fold-2")]
        with self.assertRaisesRegex(CausalWindowError, "fold, partition, or capture-context"):
            validate_completed_flow_window(
                rows, current_record_key="current", inference_time=t(9, 11),
                interpretation="flow_start", partition_intervals=self.bounds, max_records=4)

    def test_rejects_capture_context_mixing(self):
        rows = [rec("current", t(9, 10), t(9, 10, 11)),
                rec("other", t(9, 9), t(9, 9, 11), context="capture-B")]
        with self.assertRaisesRegex(CausalWindowError, "capture-context"):
            validate_completed_flow_window(
                rows, current_record_key="current", inference_time=t(9, 11),
                interpretation="flow_start", partition_intervals=self.bounds, max_records=4)

    def test_rejects_label_like_duplicate_record_keys_and_invalid_duration(self):
        duplicate = rec("same", t(9, 10), t(9, 10, 11))
        with self.assertRaisesRegex(CausalWindowError, "duplicate record_key"):
            validate_completed_flow_window(
                [duplicate, duplicate], current_record_key="same", inference_time=t(9, 11),
                interpretation="flow_start", partition_intervals=self.bounds, max_records=4)
        with self.assertRaisesRegex(CausalWindowError, "non-negative integer"):
            candidate_flow_interval(rec("negative", t(9, 10), t(9, 11), duration_us=-1), "flow_start")
        with self.assertRaisesRegex(CausalWindowError, "non-negative integer"):
            candidate_flow_interval(rec("fractional", t(9, 10), t(9, 11), duration_us=1.5), "flow_start")


if __name__ == "__main__":
    unittest.main()
