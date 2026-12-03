"""Protocol A source-to-prepared-row streaming pipeline."""

from __future__ import annotations

import csv
import hashlib
import json
import math
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from .chunk_reader import iter_csv_chunks
from .cleaning import CleaningCounts, clean_numeric_feature
from .labels import BinaryLabelMapper
from .partitions import PartitionPlan, parse_timestamp
from .preprocessing import PreparedRow
from .schema import normalize_headers


class PipelineInputError(ValueError):
    pass


def source_files(dataset_root: str | Path, config: dict[str, Any]) -> list[Path]:
    root = Path(dataset_root).expanduser().resolve(strict=True)
    pattern = config["source"]["relative_glob"]
    paths = sorted(root.glob(pattern))
    if not paths:
        raise PipelineInputError(f"no files found for approved source pattern {pattern!r}")
    for path in paths:
        resolved = path.resolve(strict=True)
        try:
            resolved.relative_to(root)
        except ValueError as exc:
            raise PipelineInputError(f"source path escapes dataset root: {path}") from exc
        if not resolved.is_file():
            raise PipelineInputError(f"not a regular source file: {path}")
    # The Protocol A config is deliberately restricted to the November group.
    if any("CSV-01-12" in str(p).replace("\\", "/") for p in paths):
        raise PipelineInputError("Protocol A source glob must not include the December group")
    return paths


def schema_fingerprint(paths: list[Path]) -> str:
    schemas: dict[str, list[str]] = {}
    for path in paths:
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            try:
                raw = next(csv.reader(stream))
            except StopIteration as exc:
                raise PipelineInputError(f"empty source CSV: {path}") from exc
        normalized, _ = normalize_headers(raw)
        schemas[path.name] = normalized
    raw_json = json.dumps(schemas, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw_json).hexdigest()


def iter_prepared_rows(
    dataset_root: str | Path, config: dict[str, Any], plan: PartitionPlan,
    *, chunk_size: int = 20_000, limit_rows: int | None = None,
    only_paths: list[str | Path] | None = None,
) -> Iterator[PreparedRow]:
    if plan.protocol_id != config["protocol_id"]:
        raise PipelineInputError("split manifest protocol does not match config")
    if plan.outer_cutoff_utc != parse_timestamp(config["outer_split"]["train_validation_cutoff_utc"]):
        raise PipelineInputError("split manifest would alter the existing outer Protocol A boundary")
    mapper = BinaryLabelMapper(config["labels"]["benign_raw_label"], set(config["labels"]["known_attack_labels"]))
    paths = source_files(dataset_root, config)
    if only_paths is not None:
        allowed = {p.resolve() for p in paths}
        selected = [Path(p).expanduser().resolve(strict=True) for p in only_paths]
        if any(p not in allowed for p in selected):
            raise PipelineInputError("requested input is outside the approved Protocol A source glob")
        paths = selected
    expected = sorted(set(config["feature_allowlist"]) | set(config["excluded_features"]) | set(config["metadata_columns"]))
    seen = 0
    for path in paths:
        source_rel = path.relative_to(Path(dataset_root).expanduser().resolve()).as_posix()
        line_number = 1
        for chunk in iter_csv_chunks(path, chunk_size, expected_schema=expected):
            for raw_row in chunk:
                line_number += 1
                try:
                    timestamp = parse_timestamp(raw_row[config["source"]["timestamp_column"]], config["source"]["timestamp_naive_timezone"])
                except (ValueError, KeyError) as exc:
                    raise PipelineInputError(f"{source_rel}:{line_number}: invalid timestamp: {exc}") from exc
                if timestamp.date().isoformat() != config["source"]["expected_timestamp_date"]:
                    raise PipelineInputError(f"{source_rel}:{line_number}: timestamp date outside Protocol A group")
                try:
                    label = mapper.map(raw_row[config["labels"]["column"]])
                except (KeyError, ValueError) as exc:
                    raise PipelineInputError(f"{source_rel}:{line_number}: {exc}") from exc
                counts = CleaningCounts()
                features: dict[str, float | None] = {}
                duration_value = clean_numeric_feature("Flow Duration", raw_row.get("Flow Duration"), counts)
                for name in config["feature_allowlist"]:
                    if name == "Flow Duration":
                        features[name] = duration_value
                    else:
                        features[name] = clean_numeric_feature(name, raw_row.get(name), counts, flow_duration=duration_value)
                part = plan.assign(timestamp)
                metadata = {
                    "source_relative_path": source_rel,
                    "source_row_number": line_number,
                    "raw_label": label.raw_label,
                    "timestamp_raw": raw_row[config["source"]["timestamp_column"]],
                    "flow_id": raw_row.get("Flow ID", ""),
                    "source_ip": raw_row.get("Source IP", ""),
                    "destination_ip": raw_row.get("Destination IP", ""),
                    "target": label.target,
                    "partition": part,
                }
                # Metadata is currently carried on the iterator row only when requested by transform callers.
                row = PreparedRow(features, label.raw_label, label.target, part, {
                    "missing": dict(counts.missing), "nonnumeric": dict(counts.nonnumeric),
                    "nonfinite": dict(counts.nonfinite), "negative_masked": dict(counts.negative_masked),
                }, metadata)
                yield row
                seen += 1
                if limit_rows is not None and seen >= limit_rows:
                    return
