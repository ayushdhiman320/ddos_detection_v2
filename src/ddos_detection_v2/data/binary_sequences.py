"""Synthetic-only causal sequence prototype for genuine completed-flow vectors."""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass

import numpy as np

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
    duration_us: int
    interval: tuple[int, int]
    values: tuple[float, ...]
    target: int
    raw_label: str

    @property
    def latest_completion(self):
        return self.timestamp_ns + self.duration_us * 1000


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


def build_generated_windows(rows, *, length=16):
    """Require common chronology under either timestamp interpretation."""
    if length not in LENGTHS:
        raise ValueError("use one of the predeclared sequence lengths")
    grouped = defaultdict(list)
    seen = set()
    for row in rows:
        if row.partition not in PARTITIONS:
            continue
        if (not row.fold or not row.capture or not row.monitored_group or type(row.ordinal) is not int
                or row.ordinal < 0 or type(row.timestamp_ns) is not int or type(row.duration_us) is not int
                or row.duration_us < 0 or len(row.values) != WIDTH or not np.isfinite(row.values).all()
                or row.target not in (0,1) or not row.raw_label or (row.raw_label == "BENIGN") != (row.target == 0)):
            raise ValueError("invalid completed-flow input")
        start, end = row.interval
        if not start <= row.timestamp_ns - row.duration_us * 1000 <= row.latest_completion < end:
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
            if any(a.timestamp_ns > b.timestamp_ns for a,b in zip(ready,list(ready)[1:])):
                continue
            yield Window((*ready,target))
