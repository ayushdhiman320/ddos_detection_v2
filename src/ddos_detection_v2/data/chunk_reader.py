"""Standard-library, bounded-memory CSV chunk reader."""

from __future__ import annotations

import csv
from collections.abc import Iterator, Sequence
from pathlib import Path

from .schema import normalize_headers, validate_schema


def iter_csv_chunks(
    path: str | Path, chunk_size: int = 20_000, *, expected_schema: Sequence[str] | None = None,
) -> Iterator[list[dict[str, str]]]:
    if chunk_size < 1:
        raise ValueError("chunk_size must be positive")
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        try:
            raw_headers = next(reader)
        except StopIteration:
            return
        headers, _ = normalize_headers(raw_headers)
        if expected_schema is not None:
            validate_schema(headers, expected_schema)
        batch: list[dict[str, str]] = []
        for raw_row in reader:
            if len(raw_row) != len(headers):
                raise ValueError(
                    f"{path}: CSV row {reader.line_num} has {len(raw_row)} fields; expected {len(headers)}"
                )
            batch.append(dict(zip(headers, raw_row)))
            if len(batch) >= chunk_size:
                yield batch
                batch = []
        if batch:
            yield batch
