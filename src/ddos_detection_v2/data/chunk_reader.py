"""Standard-library, bounded-memory CSV chunk reader."""

from __future__ import annotations

import csv
import time
from collections.abc import Iterator, Sequence
from pathlib import Path

from .schema import normalize_headers, validate_schema


def iter_csv_chunks(
    path: str | Path, chunk_size: int = 20_000, *, expected_schema: Sequence[str] | None = None,
    timing_metrics: dict[str, float] | None = None,
) -> Iterator[list[dict[str, str]]]:
    if chunk_size < 1:
        raise ValueError("chunk_size must be positive")
    header_started = time.perf_counter() if timing_metrics is not None else 0.0
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        try:
            raw_headers = next(reader)
        except StopIteration:
            return
        if timing_metrics is not None:
            timing_metrics["csv_open_and_header_read"] = timing_metrics.get("csv_open_and_header_read", 0.0) + time.perf_counter() - header_started
        normalization_started = time.perf_counter() if timing_metrics is not None else 0.0
        headers, _ = normalize_headers(raw_headers)
        if timing_metrics is not None:
            timing_metrics["header_normalization"] = timing_metrics.get("header_normalization", 0.0) + time.perf_counter() - normalization_started
        if expected_schema is not None:
            validation_started = time.perf_counter() if timing_metrics is not None else 0.0
            validate_schema(headers, expected_schema)
            if timing_metrics is not None:
                timing_metrics["schema_validation"] = timing_metrics.get("schema_validation", 0.0) + time.perf_counter() - validation_started
        batch: list[dict[str, str]] = []
        rows_started = time.perf_counter() if timing_metrics is not None else 0.0
        for raw_row in reader:
            if len(raw_row) != len(headers):
                raise ValueError(
                    f"{path}: CSV row {reader.line_num} has {len(raw_row)} fields; expected {len(headers)}"
                )
            batch.append(dict(zip(headers, raw_row)))
            if len(batch) >= chunk_size:
                if timing_metrics is not None:
                    timing_metrics["csv_row_chunk_to_dict"] = timing_metrics.get("csv_row_chunk_to_dict", 0.0) + time.perf_counter() - rows_started
                yield batch
                batch = []
                rows_started = time.perf_counter() if timing_metrics is not None else 0.0
        if batch:
            if timing_metrics is not None:
                timing_metrics["csv_row_chunk_to_dict"] = timing_metrics.get("csv_row_chunk_to_dict", 0.0) + time.perf_counter() - rows_started
            yield batch
