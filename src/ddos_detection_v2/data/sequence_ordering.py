"""Disk-bounded ordering of generated Phase 9 candidates before causal replay."""
from contextlib import contextmanager
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

import numpy as np

from .binary_sequences import (
    Flow, GeneratedSequenceReplay, PARTITIONS, WIDTH, _validate_flow,
    reconcile_generated_fold_coverage, verify_sequence_coverage,
)


@contextmanager
def order_generated_segments(rows, *, expected_segments, max_rows, max_spool_bytes):
    """Order one fold in a private temporary store. No real source entry point."""
    segments = tuple(expected_segments)
    indexes = {scope: i for i, scope in enumerate(segments)}
    folds = {scope[0] for scope in segments}
    if (not segments or len(indexes) != len(segments) or len(folds) != 1 or type(max_rows) is not int or max_rows < 1
            or type(max_spool_bytes) is not int or max_spool_bytes < 64 * 1024
            or any(not fold or partition not in PARTITIONS or not capture or interval[0] >= interval[1]
                   for fold, partition, capture, interval in segments)):
        raise ValueError("invalid generated sequence inventory or spool limits")
    by_capture = {}
    for _, partition, capture, interval in segments:
        by_capture.setdefault(capture, []).append((interval, partition))
    for intervals in by_capture.values():
        intervals.sort()
        if any(right[0][0] < left[0][1] for left, right in zip(intervals, intervals[1:])):
            raise ValueError("sequence inventory has overlapping intervals for one capture")

    with TemporaryDirectory(prefix="d075-generated-seq-") as folder:
        db = sqlite3.connect(Path(folder) / "order.sqlite")
        try:
            # The database is disposable. Indexes account against the same page limit.
            db.execute("PRAGMA journal_mode=OFF")
            db.execute("PRAGMA temp_store=FILE")
            db.execute("PRAGMA cache_size=-8192")
            page_size = db.execute("PRAGMA page_size").fetchone()[0]
            db.execute(f"PRAGMA max_page_count={max_spool_bytes // page_size}")
            db.execute("""CREATE TABLE flows (
                segment INTEGER, capture TEXT, ordinal INTEGER, stamp INTEGER, completion INTEGER,
                duration REAL, monitored TEXT, features BLOB, target INTEGER, raw_label TEXT,
                PRIMARY KEY (segment, stamp, completion, ordinal), UNIQUE (capture, ordinal)
            ) WITHOUT ROWID""")
            try:
                for number, row in enumerate(rows, 1):
                    if number > max_rows:
                        raise ValueError("generated sequence row capacity exceeded")
                    _validate_flow(row)
                    scope = (row.fold, row.partition, row.capture, row.interval)
                    if scope not in indexes:
                        raise ValueError("flow is outside the declared sequence inventory")
                    values = np.asarray(row.values, dtype="<f8").tobytes()
                    db.execute("INSERT INTO flows VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                               (indexes[scope], row.capture, row.ordinal, row.timestamp_ns, row.latest_completion,
                                row.duration_us, row.monitored_group, values, row.target, row.raw_label))
                db.commit()
            except sqlite3.IntegrityError as exc:
                raise ValueError("duplicate event ordinal within the capture") from exc
            except sqlite3.OperationalError as exc:
                if getattr(exc, "sqlite_errorcode", None) == 13 or "full" in str(exc).lower():
                    raise ValueError("generated sequence spool capacity exceeded") from exc
                raise

            def read(scope):
                if scope not in indexes:
                    raise ValueError("unknown ordered segment")
                fold, partition, capture, interval = scope
                for ordinal, stamp, duration, group, blob, target, label in db.execute(
                    """SELECT ordinal, stamp, duration, monitored, features, target, raw_label
                       FROM flows WHERE segment = ? ORDER BY stamp, completion, ordinal""", (indexes[scope],)
                ):
                    yield Flow(fold, partition, capture, group, ordinal, stamp, duration, interval,
                               tuple(np.frombuffer(blob, dtype="<f8", count=WIDTH)), target, label)

            yield read
        finally:
            db.close()


def assess_generated_ordered_fold(rows, *, expected_segments, fold, length, max_groups, max_pending,
                                  max_rows, max_spool_bytes, expected_partitions=None):
    """Run the complete ordering and coverage path on generated inputs, without retaining windows."""
    if {scope[0] for scope in expected_segments} != {fold} or {scope[1] for scope in expected_segments} != PARTITIONS:
        raise ValueError("declare both internal partitions of exactly one fold")
    summaries = {partition: [] for partition in PARTITIONS}
    completed = []
    with order_generated_segments(rows, expected_segments=expected_segments, max_rows=max_rows,
                                  max_spool_bytes=max_spool_bytes) as read:
        for segment, expected_raw in expected_segments.items():
            replay = GeneratedSequenceReplay(segment, length=length, max_groups=max_groups, max_pending=max_pending)
            for _ in replay.windows(read(segment)):
                pass
            report = replay.report()
            coverage = verify_sequence_coverage(report, expected_raw_input=expected_raw)
            completed.append(replay)
            summaries[segment[1]].append({"capture": segment[2], "interval_ns": list(segment[3]),
                                          "coverage": coverage, "raw_input_support": report["raw_input_support"],
                                          "raw_anchor_support": report["raw_anchor_support"],
                                          "boundary_excluded": report["boundary_excluded"],
                                          "cold_start": report["cold_start"], "ambiguous_order": report["ambiguous_order"]})
    partition_totals = (reconcile_generated_fold_coverage(completed, fold=fold, expected=expected_partitions)
                        if expected_partitions is not None else None)
    return {"scope": "generated_phase9_assessment_only", "fold_id": fold, "sequence_length": length,
            "partition_coverage": summaries, "independently_reconciled_partition_coverage": partition_totals,
            "real_sequences_enabled": False}
