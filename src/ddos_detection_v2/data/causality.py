"""Small, synthetic-verifiable guards for completed-flow temporal windows.

This module does not build production sequences or change PartitionPlan routing.
Callers must supply actual feature availability times and partition intervals.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Iterable, Literal


TimestampInterpretation = Literal["flow_start", "flow_completion"]


class CausalWindowError(ValueError):
    """Raised when a proposed completed-flow window violates its contract."""


@dataclass(frozen=True)
class TimeInterval:
    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        if self.start.tzinfo is None or self.end.tzinfo is None:
            raise CausalWindowError("interval timestamps must be timezone-aware")
        if self.start >= self.end:
            raise CausalWindowError("interval start must precede interval end")


@dataclass(frozen=True)
class CompletedFlowEvidence:
    """Timing and isolation metadata only; intentionally contains no labels/features."""

    record_key: str
    fold_id: str
    partition: str
    capture_context: str
    timestamp: datetime
    duration_us: int
    feature_available_at: datetime | None


def candidate_flow_interval(
    record: CompletedFlowEvidence,
    interpretation: TimestampInterpretation,
) -> tuple[datetime, datetime]:
    """Return candidate [start, completion] times under one explicit convention."""
    if record.timestamp.tzinfo is None:
        raise CausalWindowError("record timestamp must be timezone-aware")
    if isinstance(record.duration_us, bool) or not isinstance(record.duration_us, int) or record.duration_us < 0:
        raise CausalWindowError("flow duration must be a non-negative integer")
    delta = timedelta(microseconds=record.duration_us)
    if interpretation == "flow_start":
        return record.timestamp, record.timestamp + delta
    if interpretation == "flow_completion":
        return record.timestamp - delta, record.timestamp
    raise CausalWindowError(f"unsupported timestamp interpretation: {interpretation}")


def _overlaps_flow_and_embargo(
    flow_start: datetime,
    flow_completion: datetime,
    embargo: TimeInterval,
) -> bool:
    # Flow endpoints are observed instants; embargo intervals are half-open.
    return flow_start < embargo.end and flow_completion >= embargo.start


def validate_completed_flow_window(
    records: Iterable[CompletedFlowEvidence],
    *,
    current_record_key: str,
    inference_time: datetime,
    interpretation: TimestampInterpretation,
    partition_intervals: dict[tuple[str, str], TimeInterval],
    embargo_intervals: Iterable[TimeInterval] = (),
    max_records: int = 1,
) -> tuple[str, ...]:
    """Validate an already proposed window and return deterministic causal order.

    Records are ordered by candidate completion time, then record_key for reproducible
    serialization. A history flow must finish strictly before the current flow starts;
    ties at that boundary are not treated as historical context. The current completed
    flow is included as the final record in the window.
    """
    items = tuple(records)
    if not items:
        raise CausalWindowError("window is empty")
    if inference_time.tzinfo is None:
        raise CausalWindowError("inference_time must be timezone-aware")
    if max_records < 1:
        raise CausalWindowError("max_records must be positive")
    if len(items) > max_records:
        raise CausalWindowError("window exceeds configured maximum length")
    if len({item.record_key for item in items}) != len(items):
        raise CausalWindowError("duplicate record_key in window")
    current_matches = [item for item in items if item.record_key == current_record_key]
    if len(current_matches) != 1:
        raise CausalWindowError("current flow must appear exactly once")
    current = current_matches[0]
    scope = (current.fold_id, current.partition, current.capture_context)
    if not all((item.fold_id, item.partition, item.capture_context) == scope for item in items):
        raise CausalWindowError("window crosses fold, partition, or capture-context boundary")
    partition_interval = partition_intervals.get((current.fold_id, current.partition))
    if partition_interval is None:
        raise CausalWindowError("no interval defined for current fold/partition")

    available: dict[str, datetime] = {}
    event_times: dict[str, tuple[datetime, datetime]] = {}
    for item in items:
        if not item.record_key:
            raise CausalWindowError("record_key must be stable and non-empty")
        if item.feature_available_at is None:
            raise CausalWindowError(f"feature availability is unknown for {item.record_key}")
        if item.feature_available_at.tzinfo is None:
            raise CausalWindowError("feature availability time must be timezone-aware")
        if item.feature_available_at > inference_time:
            raise CausalWindowError(f"future/unavailable flow included: {item.record_key}")
        flow_start, completion = candidate_flow_interval(item, interpretation)
        if item.feature_available_at < completion:
            raise CausalWindowError(f"feature record precedes candidate flow completion: {item.record_key}")
        if any(_overlaps_flow_and_embargo(flow_start, completion, gap) for gap in embargo_intervals):
            raise CausalWindowError(f"flow overlaps an embargo interval: {item.record_key}")
        # Conservative containment keeps all packets contributing to a feature vector
        # within the one half-open fold/partition interval.
        if flow_start < partition_interval.start or completion >= partition_interval.end:
            raise CausalWindowError(f"flow crosses its partition boundary: {item.record_key}")
        available[item.record_key] = item.feature_available_at
        event_times[item.record_key] = (flow_start, completion)

    current_start = event_times[current_record_key][0]
    for item in items:
        if item.record_key == current_record_key:
            continue
        _, history_completion = event_times[item.record_key]
        if history_completion >= current_start:
            raise CausalWindowError(f"history flow is not strictly before current flow (tie or future): {item.record_key}")

    ordered = sorted(items, key=lambda item: (event_times[item.record_key][1], item.record_key))
    if not ordered or ordered[-1].record_key != current_record_key:
        raise CausalWindowError("current flow is not the final available record")
    return tuple(item.record_key for item in ordered)
