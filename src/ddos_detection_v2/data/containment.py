"""Shared Protocol A completed-flow eligibility rules.

Times are compared as signed UTC nanoseconds. Flow Duration is interpreted as
microseconds, parsed to binary64 as in the existing aggregate audit, then rounded
to the nearest nanosecond using ties-to-even (the pandas Timedelta convention).
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

CONTAINMENT_POLICY_VERSION = "protocol-a-completed-flow-v1"
CONTAINMENT_POLICY = {
    "version": CONTAINMENT_POLICY_VERSION,
    "timestamp_parser": "pandas.to_datetime(errors='coerce', utc=True); UTC nanoseconds",
    "duration_source_unit": "microseconds",
    "duration_numeric_conversion": "binary64; nearest nanosecond, ties-to-even",
    "eligible": "timestamp assigned first; known Protocol A raw label; finite nonnegative duration; T-D >= interval_start; T+D < interval_end",
    "interval_semantics": "assigned half-open interval [start,end); disjoint fit intervals never merged",
    "zero_duration": "retained if timestamp routing and interval containment pass",
    "prohibited_assignments": ["embargo", "excluded", "invalid_timestamp", "unknown_label"],
    "outer_policy": "no December policy; November diagnostic only when explicitly requested with the source-day end",
}
CONTAINMENT_POLICY_SHA256 = hashlib.sha256(
    json.dumps(CONTAINMENT_POLICY, sort_keys=True, separators=(",", ":")).encode("utf-8")
).hexdigest()

_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
_NS_PER_SECOND = 1_000_000_000
_NS_PER_MICROSECOND = 1_000


def datetime_to_utc_ns(value: Any) -> int:
    """Convert an aware datetime or pandas Timestamp to UTC nanoseconds."""
    if getattr(value, "tzinfo", None) is None:
        raise ValueError("timestamp must be timezone-aware")
    # pandas.Timestamp preserves source timestamp precision and follows the audit parser.
    if value.__class__.__module__.startswith("pandas") and hasattr(value, "value"):
        return int(value.tz_convert("UTC").value)
    utc = value.astimezone(timezone.utc)
    delta = utc - _EPOCH
    return ((delta.days * 86_400 + delta.seconds) * _NS_PER_SECOND
            + delta.microseconds * _NS_PER_MICROSECOND)


def duration_microseconds_to_ns(value: Any) -> int | None:
    """Parse the audit's numeric microsecond duration to nanoseconds; None is invalid."""
    if value is None or isinstance(value, bool):
        return None
    try:
        # Match the existing pandas audit's numeric conversion, including CSV strings.
        numeric = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(numeric) or numeric < 0:
        return None
    scaled = numeric * _NS_PER_MICROSECOND
    if not math.isfinite(scaled) or scaled >= float(2**63):
        return None
    return int(round(scaled))


@dataclass(frozen=True)
class FlowContainment:
    eligible: bool
    start_scenario_contained: bool
    completion_scenario_contained: bool
    primary_boundary: str
    primary_reason: str


def evaluate_completed_flow_ns(
    timestamp_ns: int,
    duration_us: Any,
    interval_start_ns: int,
    interval_end_ns: int,
) -> FlowContainment:
    """Apply both approved interpretations to one exact assigned interval."""
    duration_ns = duration_microseconds_to_ns(duration_us)
    if duration_ns is None:
        return FlowContainment(False, False, False, "invalid_duration", "duration_nonfinite_or_negative_or_non_numeric")
    start_ok = timestamp_ns >= interval_start_ns and timestamp_ns + duration_ns < interval_end_ns
    completion_ok = timestamp_ns - duration_ns >= interval_start_ns and timestamp_ns < interval_end_ns
    if start_ok and completion_ok:
        return FlowContainment(True, True, True, "", "")
    if not start_ok and not completion_ok:
        return FlowContainment(False, False, False, "partition_start_and_end", "both_timestamp_scenarios_cross_boundary")
    if not start_ok:
        return FlowContainment(False, False, True, "partition_end", "flow_start_scenario_completion_at_or_after_exclusive_end")
    return FlowContainment(False, True, False, "partition_start", "flow_completion_scenario_start_before_inclusive_start")


def fingerprint_intervals(plan: Any) -> str:
    payload = {
        "protocol_id": plan.protocol_id,
        "manifest_id": plan.manifest_id,
        "fold_id": plan.fold_id,
        "outer_cutoff_utc": plan.outer_cutoff_utc.isoformat(),
        "fit": [[a.isoformat(), b.isoformat()] for a, b in plan.inner_fit_intervals],
        "embargo": [[a.isoformat(), b.isoformat()] for a, b in plan.embargo_intervals],
        "validation": [[a.isoformat(), b.isoformat()] for a, b in plan.inner_validation_intervals],
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()
