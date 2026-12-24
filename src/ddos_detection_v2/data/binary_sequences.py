"""Synthetic-only causal sequence prototype for genuine completed-flow vectors."""
from __future__ import annotations

from collections import Counter, defaultdict, deque
from dataclasses import dataclass
import heapq
from itertools import pairwise

import numpy as np

from .containment import duration_microseconds_to_ns

WIDTH = 59
LENGTHS = (8, 16, 32)
PARTITIONS = {"inner_fit", "inner_validation"}


@dataclass(frozen=True)
class Flow:
    fold: str
    partition: str
    capture: str
    monitored_group: str
    ordinal: int
    timestamp_ns: int
    duration_us: float
    interval: tuple[int, int]
    values: tuple[float, ...]
    target: int
    raw_label: str

    @property
    def latest_completion(self):
        return self.timestamp_ns + self.duration_ns

    @property
    def duration_ns(self):
        return duration_microseconds_to_ns(self.duration_us)


@dataclass(frozen=True)
class Window:
    flows: tuple[Flow, ...]

    @property
    def anchor(self):
        return self.flows[-1]

    def tensor(self):
        return np.asarray([row.values for row in self.flows], dtype=np.float32)


def refuse_real_sequences():
    raise PermissionError("Phase 9 real sequence construction is closed")


def _validate_flow(row):
    if (not row.fold or not row.capture or not row.monitored_group or type(row.ordinal) is not int
            or row.ordinal < 0 or type(row.timestamp_ns) is not int or row.duration_ns is None
            or len(row.values) != WIDTH or not np.isfinite(row.values).all()
            or row.target not in (0, 1) or not row.raw_label or (row.raw_label == "BENIGN") != (row.target == 0)):
        raise ValueError("invalid completed-flow input")


def _contained(row):
    start, end = row.interval
    return start <= row.timestamp_ns - row.duration_ns <= row.latest_completion < end


def generated_flow_from_prepared(row, contract, plan, state, scale, *, capture, monitored_group, event_ordinal):
    """Bridge routed generated rows into Phase 9, keeping context out of the tensor."""
    from .phase66_representation import _transform_generated
    from .timestamps import parse_timestamp_values

    if row.partition not in PARTITIONS or state.scaler_kind != "standard":
        raise ValueError("temporal features require standard scaling and an eligible internal partition")
    stamp = parse_timestamp_values([row.metadata["timestamp_raw"]])
    if stamp.isna().any():
        raise ValueError("completed-flow timestamp is unavailable")
    interval = (row.metadata["interval_start_ns"], row.metadata["interval_end_ns"])
    values = _transform_generated(row, contract, plan, state, scale)
    flow = Flow(plan.fold_id, row.partition, capture, monitored_group, event_ordinal, int(stamp[0].value),
                row.values["Flow Duration"], interval, tuple(values), row.target, row.raw_label)
    _validate_flow(flow)
    if not _contained(flow):
        raise ValueError("prepared flow is outside its approved containment interval")
    return flow


def _stable_history(ready):
    return all(a.timestamp_ns <= b.timestamp_ns for a, b in pairwise(ready))


def build_generated_windows(rows, *, length=16):
    """Require common chronology under either timestamp interpretation."""
    if length not in LENGTHS:
        raise ValueError("use one of the predeclared sequence lengths")
    grouped = defaultdict(list)
    seen = set()
    for row in rows:
        if row.partition not in PARTITIONS:
            continue
        _validate_flow(row)
        if not _contained(row):
            continue
        key = (row.fold,row.partition,row.capture,row.monitored_group,row.interval)
        identity = (row.fold,row.capture,row.ordinal)
        if identity in seen:
            raise ValueError("duplicate completed-flow identity")
        seen.add(identity)
        grouped[key].append(row)
    for key in sorted(grouped):
        group = grouped[key]
        anchors = sorted(group,key=lambda row:(row.timestamp_ns,row.latest_completion,row.ordinal))
        completions = sorted(group,key=lambda row:(row.latest_completion,row.timestamp_ns,row.ordinal))
        ready = deque(maxlen=length-1)
        index = 0
        for target in anchors:
            # Strict inequality avoids relying on ordering between simultaneous exports.
            while index < len(completions) and completions[index].latest_completion < target.timestamp_ns:
                ready.append(completions[index])
                index += 1
            if len(ready) != length-1:
                continue
            # Histories for which the two interpretations reverse order are not asserted causal.
            if not _stable_history(ready):
                continue
            yield Window((*ready,target))


class GeneratedSequenceReplay:
    """Bounded replay of one ordered capture/fold/partition/interval segment.

    The upstream producer must establish canonical timestamp order and stable
    source ordinals before replay. File order alone does not establish this.
    """
    def __init__(self, segment, *, length, max_groups, max_pending):
        fold, partition, capture, interval = segment
        if (not fold or partition not in PARTITIONS or not capture or interval[0] >= interval[1]
                or length not in LENGTHS or max_groups < 1 or max_pending < 1):
            raise ValueError("invalid Phase 9 replay segment or limits")
        self.segment = segment
        self.length = length
        self.max_groups = max_groups
        self.max_pending = max_pending
        self.counts = Counter()
        self.label_inputs = Counter()
        self.label_windows = Counter()
        self.used = False
        self.complete = False

    def windows(self, rows):
        if self.used:
            raise ValueError("sequence replay segment has already been consumed")
        self.used = True
        ready_by_group = {}
        pending = []
        previous = None
        same_time = set()
        for row in rows:
            _validate_flow(row)
            if (row.fold, row.partition, row.capture, row.interval) != self.segment:
                raise ValueError("sequence input crossed its bound segment")
            arrival = (row.timestamp_ns, row.latest_completion, row.ordinal)
            if previous is not None and arrival <= previous:
                raise ValueError("sequence input has duplicate or out-of-order arrivals")
            if previous is None or row.timestamp_ns != previous[0]:
                same_time.clear()
            previous = arrival
            if row.ordinal in same_time or len(same_time) >= self.max_pending:
                raise ValueError("duplicate or excessive simultaneous source observations")
            same_time.add(row.ordinal)
            self.counts["rows"] += 1
            self.label_inputs[row.raw_label] += 1
            if not _contained(row):
                self.counts["boundary_excluded"] += 1
                continue
            group = row.monitored_group
            if group not in ready_by_group:
                if len(ready_by_group) >= self.max_groups:
                    raise ValueError("sequence group capacity exceeded")
                ready_by_group[group] = deque(maxlen=self.length - 1)
            while pending and pending[0][0] < row.timestamp_ns:
                past = heapq.heappop(pending)[-1]
                ready_by_group[past.monitored_group].append(past)
            if len(pending) >= self.max_pending:
                raise ValueError("sequence pending capacity exceeded")
            heapq.heappush(pending, (row.latest_completion, row.timestamp_ns, row.ordinal, row))
            history = ready_by_group[group]
            if len(history) != self.length - 1:
                self.counts["cold_start"] += 1
            elif not _stable_history(history):
                self.counts["ambiguous_order"] += 1
            else:
                self.counts["emitted"] += 1
                self.label_windows[row.raw_label] += 1
                yield Window((*history, row))
        self.complete = True

    def report(self):
        counts = {k: self.counts[k] for k in ("rows", "boundary_excluded", "cold_start", "ambiguous_order", "emitted")}
        if (not self.complete or counts["rows"] != sum(n for k, n in counts.items() if k != "rows")
                or counts["emitted"] != sum(self.label_windows.values())):
            raise ValueError("incomplete sequence replay or inconsistent coverage")
        if sum(self.label_inputs.values()) != counts["rows"]:
            raise ValueError("raw input support does not conserve the sequence denominator")
        return {**counts, "raw_input_support": dict(sorted(self.label_inputs.items())),
                "raw_anchor_support": dict(sorted(self.label_windows.items()))}


def verify_sequence_coverage(report, *, expected_raw_input):
    """Reconcile the pre-window cohort and expose labels lost by windowing."""
    observed, anchors = report["raw_input_support"], report["raw_anchor_support"]
    if (observed != expected_raw_input or report["rows"] != sum(observed.values())
            or report["emitted"] != sum(anchors.values())
            or any(not isinstance(label, str) or not label or type(n) is not int or n <= 0 for label, n in observed.items())
            or any(type(n) is not int or n <= 0 or n > observed.get(label, 0) for label, n in anchors.items())):
        raise ValueError("sequence coverage differs from the declared input cohort")
    return {"eligible_temporal_inputs": report["rows"], "emitted_windows": report["emitted"],
            "labels_without_windows": sorted(set(observed) - anchors.keys()),
            "raw_window_fraction": {label: anchors.get(label, 0) / n for label, n in sorted(observed.items()) if n}}


def reconcile_generated_fold_coverage(segments, *, fold, expected):
    """Reconcile fit and validation denominators independently before any temporal score."""
    expected = dict(expected)
    if set(expected) != PARTITIONS:
        raise ValueError("both frozen internal partitions must be represented")
    seen = set()
    inputs = {partition: Counter() for partition in PARTITIONS}
    anchors = {partition: Counter() for partition in PARTITIONS}
    for replay in segments:
        segment = replay.segment
        segment_fold, partition, _, _ = segment
        if segment_fold != fold or partition not in PARTITIONS or segment in seen:
            raise ValueError("duplicate or foreign temporal replay segment")
        seen.add(segment)
        report = replay.report()
        inputs[partition].update(report["raw_input_support"])
        anchors[partition].update(report["raw_anchor_support"])
    if {segment[1] for segment in seen} != PARTITIONS:
        raise ValueError("missing temporal replay partition")
    return {
        partition: verify_sequence_coverage({"raw_input_support": dict(inputs[partition]),
                                             "raw_anchor_support": dict(anchors[partition]),
                                             "rows": sum(inputs[partition].values()), "emitted": sum(anchors[partition].values())},
                                            expected_raw_input=expected[partition])
        for partition in sorted(PARTITIONS)
    }


def generated_window_batches(windows, *, segment, length, batch_size):
    """Feed completed-flow windows into the exact DL1/DL2 tensor boundary."""
    if length not in LENGTHS or not 1 <= batch_size <= 1024:
        raise ValueError("invalid temporal batch limits")
    pending = []
    for window in windows:
        if len(window.flows) != length:
            raise ValueError("invalid sequence length at batch boundary")
        anchor = window.anchor
        for row in window.flows:
            _validate_flow(row)
        if (any((row.fold, row.partition, row.capture, row.interval) != segment
                or row.monitored_group != anchor.monitored_group or not _contained(row) for row in window.flows)
                or any(row.latest_completion >= anchor.timestamp_ns for row in window.flows[:-1])
                or not _stable_history(window.flows)):
            raise ValueError("window does not meet its batch segment or causality contract")
        pending.append(window)
        if len(pending) == batch_size:
            yield _pack(pending)
            pending.clear()
    if pending:
        yield _pack(pending)


def _pack(windows):
    values = np.stack([window.tensor() for window in windows])
    if not np.isfinite(values).all():
        raise ValueError("nonfinite float32 temporal input")
    return values, np.asarray([window.anchor.target for window in windows]), [window.anchor.raw_label for window in windows]
