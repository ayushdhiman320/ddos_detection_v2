"""Pure helpers for the Protocol A conservative completed-flow support audit."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Iterable


@dataclass(frozen=True)
class Interval:
    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        if self.start.tzinfo is None or self.end.tzinfo is None:
            raise ValueError("audit intervals must be timezone-aware")
        if self.start >= self.end:
            raise ValueError("audit interval must be non-empty")


@dataclass(frozen=True)
class RoutingIntervals:
    fit: tuple[Interval, ...]
    embargo: tuple[Interval, ...]
    validation: tuple[Interval, ...]
    outer_cutoff: datetime
    outer_end: datetime


@dataclass(frozen=True)
class ContainmentResult:
    eligible: bool
    start_scenario_contained: bool
    completion_scenario_contained: bool
    primary_boundary: str
    primary_reason: str


def assign_timestamp(timestamp: datetime, intervals: RoutingIntervals) -> tuple[str, Interval | None]:
    """Match PartitionPlan.assign priority and half-open interval semantics."""
    if timestamp.tzinfo is None:
        raise ValueError("row timestamp must be timezone-aware")
    for interval in intervals.embargo:
        if interval.start <= timestamp < interval.end:
            return "embargo", interval
    if timestamp >= intervals.outer_cutoff:
        return "outer_validation", Interval(intervals.outer_cutoff, intervals.outer_end)
    for interval in intervals.validation:
        if interval.start <= timestamp < interval.end:
            return "inner_validation", interval
    for interval in intervals.fit:
        if interval.start <= timestamp < interval.end:
            return "inner_fit", interval
    return "excluded", None


def evaluate_two_scenario_containment(
    timestamp: datetime,
    duration_us: int | float,
    partition: Interval,
) -> ContainmentResult:
    """Require [t,t+d] and [t-d,t] each to fit inside [partition.start,end).

    Flow endpoints are treated as observed instants; completion exactly at the
    exclusive partition end is excluded. Duration zero is allowed at the inclusive
    start and remains assigned by the timestamp router at exact partition edges.
    """
    if timestamp.tzinfo is None:
        raise ValueError("row timestamp must be timezone-aware")
    if isinstance(duration_us, bool) or not isinstance(duration_us, (int, float)):
        return ContainmentResult(False, False, False, "invalid_duration", "duration_not_numeric")
    if not math.isfinite(float(duration_us)) or duration_us < 0:
        return ContainmentResult(False, False, False, "invalid_duration", "duration_nonfinite_or_negative")
    try:
        delta = timedelta(microseconds=float(duration_us))
        start_scenario_end = timestamp + delta
        completion_scenario_start = timestamp - delta
    except (OverflowError, ValueError):
        return ContainmentResult(False, False, False, "invalid_duration", "duration_out_of_datetime_range")

    start_ok = partition.start <= timestamp and start_scenario_end < partition.end
    completion_ok = completion_scenario_start >= partition.start and timestamp < partition.end
    eligible = start_ok and completion_ok
    if eligible:
        return ContainmentResult(True, True, True, "", "")
    fails_start_scenario = not start_ok
    fails_completion_scenario = not completion_ok
    if fails_start_scenario and fails_completion_scenario:
        boundary, reason = "partition_start_and_end", "both_timestamp_scenarios_cross_boundary"
    elif fails_start_scenario:
        boundary = "partition_end"
        reason = "flow_start_scenario_completion_at_or_after_exclusive_end"
    else:
        boundary = "partition_start"
        reason = "flow_completion_scenario_start_before_inclusive_start"
    return ContainmentResult(False, start_ok, completion_ok, boundary, reason)


def count_dispositions_once(dispositions: Iterable[str]) -> dict[str, int]:
    """Return exclusive per-row disposition counts and assert exact conservation."""
    counts: dict[str, int] = {}
    total = 0
    for disposition in dispositions:
        counts[disposition] = counts.get(disposition, 0) + 1
        total += 1
    if sum(counts.values()) != total:
        raise AssertionError("exclusive disposition counts do not conserve rows")
    return counts
