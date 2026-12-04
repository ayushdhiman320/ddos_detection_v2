"""Pure helpers for the Protocol A conservative completed-flow support audit."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

from .containment import datetime_to_utc_ns, evaluate_completed_flow_ns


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
    result = evaluate_completed_flow_ns(
        datetime_to_utc_ns(timestamp), duration_us,
        datetime_to_utc_ns(partition.start), datetime_to_utc_ns(partition.end),
    )
    return ContainmentResult(
        result.eligible, result.start_scenario_contained,
        result.completion_scenario_contained, result.primary_boundary,
        result.primary_reason,
    )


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
