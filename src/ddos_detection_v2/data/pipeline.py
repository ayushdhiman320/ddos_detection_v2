"""Protocol A source-to-prepared-row streaming pipeline."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import time
from collections.abc import Iterator
from datetime import date, timedelta
from pathlib import Path
from typing import Any
from collections.abc import Callable

import pandas as pd

from .chunk_reader import iter_csv_chunks
from .cleaning import CleaningCounts, clean_numeric_feature
from .containment import (
    CONTAINMENT_POLICY_SHA256, CONTAINMENT_POLICY_VERSION, datetime_to_utc_ns, evaluate_completed_flow_ns,
    fingerprint_intervals,
)
from .eligibility import EligibilityAccumulator
from .labels import BinaryLabelMapper
from .partitions import PartitionPlan, parse_timestamp
from .preprocessing import PreparedRow
from .schema import normalize_headers
from .timestamps import parse_timestamp_values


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


def _route_source_row(raw_row: dict[str, str], timestamp: Any, *, config: dict[str, Any],
                      plan: PartitionPlan, mapper: BinaryLabelMapper, expected_date: date,
                      outer_end_ns: int, include_outer_diagnostic: bool = False
                      ) -> tuple[str, int, str, bool, str, tuple[int, int] | None, bool, int | None]:
    """Apply the shared timestamp, label, partition and completed-flow policies."""
    timestamp_raw = raw_row.get(config["source"]["timestamp_column"], "")
    timestamp_valid = not pd.isna(timestamp)
    timestamp_ns = int(timestamp.value) if timestamp_valid else None
    date_valid = timestamp_valid and timestamp.date() == expected_date
    try:
        label = mapper.map(raw_row[config["labels"]["column"]])
        raw_label, target = label.raw_label, label.target
    except (KeyError, ValueError):
        raw_label = raw_row.get(config["labels"]["column"], "") or ""
        target = -1
    if timestamp_valid:
        part, bounds = plan.assign_ns(timestamp_ns, outer_end_ns=outer_end_ns)
    else:
        part, bounds = "invalid_timestamp", None
    eligible, reason = False, "eligible"
    if not timestamp_valid:
        reason = "invalid_timestamp"
    elif not date_valid:
        reason = "unexpected_timestamp_date"
    elif target not in (0, 1):
        reason = "unknown_label"
    elif part == "embargo":
        reason = "embargo"
    elif part == "excluded":
        reason = "outside_assigned_interval"
    elif part == "outer_validation" and not include_outer_diagnostic:
        reason = "outer_diagnostic_not_requested"
    elif part not in {"inner_fit", "inner_validation", "outer_validation"} or bounds is None:
        reason = "partition_not_eligible"
    else:
        decision = evaluate_completed_flow_ns(timestamp_ns, raw_row.get("Flow Duration"), bounds[0], bounds[1])
        eligible = decision.eligible
        reason = "invalid_duration" if decision.primary_boundary == "invalid_duration" else (decision.primary_reason or "eligible")
    return raw_label, target, part, eligible, reason, bounds, timestamp_valid, timestamp_ns


def _clean_source_features(raw_row: dict[str, str], config: dict[str, Any]) -> tuple[dict[str, float | None], dict[str, dict[str, int]]]:
    counts = CleaningCounts()
    duration = clean_numeric_feature("Flow Duration", raw_row.get("Flow Duration"), counts)
    values: dict[str, float | None] = {}
    for name in config["feature_allowlist"]:
        values[name] = duration if name == "Flow Duration" else clean_numeric_feature(
            name, raw_row.get(name), counts, flow_duration=duration)
    counters = {"missing": dict(counts.missing), "missing_token": dict(counts.missing_token),
        "nonnumeric": dict(counts.nonnumeric), "nonfinite": dict(counts.nonfinite),
        "positive_infinity": dict(counts.positive_infinity), "negative_infinity": dict(counts.negative_infinity),
        "negative_masked": dict(counts.negative_masked), "zero_duration_undefined": dict(counts.zero_duration_undefined)}
    return values, counters


def iter_prepared_rows(
    dataset_root: str | Path, config: dict[str, Any], plan: PartitionPlan,
    *, chunk_size: int = 20_000, limit_rows: int | None = None,
    only_paths: list[str | Path] | None = None,
    include_outer_diagnostic: bool = False,
    eligibility_report: EligibilityAccumulator | None = None,
    progress_callback: Callable[[str, int, int, float], None] | None = None,
    feature_partitions: set[str] | None = None,
    timing_metrics: dict[str, float] | None = None,
) -> Iterator[PreparedRow]:
    if plan.protocol_id != config["protocol_id"]:
        raise PipelineInputError("split manifest protocol does not match config")
    if plan.outer_cutoff_utc != parse_timestamp(config["outer_split"]["train_validation_cutoff_utc"]):
        raise PipelineInputError("split manifest would alter the existing outer Protocol A boundary")
    mapper = BinaryLabelMapper(config["labels"]["benign_raw_label"], set(config["labels"]["known_attack_labels"]))
    split_intervals_sha256 = fingerprint_intervals(plan)
    expected_date = date.fromisoformat(config["source"]["expected_timestamp_date"])
    outer_end = pd.Timestamp((expected_date + timedelta(days=1)).isoformat(), tz="UTC")
    outer_end_ns = int(outer_end.value)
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
        file_started = time.monotonic()
        source_rel = path.relative_to(Path(dataset_root).expanduser().resolve()).as_posix()
        line_number = 1
        chunks_seen = 0
        rows_seen = 0
        for chunk in iter_csv_chunks(path, chunk_size, expected_schema=expected, timing_metrics=timing_metrics):
            chunks_seen += 1
            timestamp_started = time.perf_counter() if timing_metrics is not None else 0.0
            parsed_timestamps = parse_timestamp_values(
                raw_row.get(config["source"]["timestamp_column"], "") for raw_row in chunk
            )
            if timing_metrics is not None:
                timing_metrics["timestamp_parsing"] = timing_metrics.get("timestamp_parsing", 0.0) + time.perf_counter() - timestamp_started
            for raw_row, timestamp in zip(chunk, parsed_timestamps):
                line_number += 1
                routing_started = time.perf_counter() if timing_metrics is not None else 0.0
                timestamp_raw = raw_row.get(config["source"]["timestamp_column"], "")
                raw_label, target, part, eligible, reason, bounds, timestamp_valid, timestamp_ns = _route_source_row(
                    raw_row, timestamp, config=config, plan=plan, mapper=mapper,
                    expected_date=expected_date, outer_end_ns=outer_end_ns,
                    include_outer_diagnostic=include_outer_diagnostic)

                if timing_metrics is not None:
                    timing_metrics["label_partition_containment_routing"] = timing_metrics.get("label_partition_containment_routing", 0.0) + time.perf_counter() - routing_started

                features: dict[str, float | None] = {}
                counter_values: dict[str, dict[str, int]] = {}
                cleaning_started = time.perf_counter() if timing_metrics is not None else 0.0
                if eligible and (feature_partitions is None or part in feature_partitions):
                    features, counter_values = _clean_source_features(raw_row, config)
                if timing_metrics is not None:
                    timing_metrics["feature_cleaning"] = timing_metrics.get("feature_cleaning", 0.0) + time.perf_counter() - cleaning_started
                metadata = {
                    "source_relative_path": source_rel,
                    "source_row_number": line_number,
                    "fold_id": plan.fold_id,
                    "split_manifest_id": plan.manifest_id,
                    "split_intervals_sha256": split_intervals_sha256,
                    "assigned_partition": part,
                    "interval_start_ns": bounds[0] if bounds else None,
                    "interval_end_ns": bounds[1] if bounds else None,
                    "eligibility_policy_version": CONTAINMENT_POLICY_VERSION,
                    "eligibility_policy_sha256": CONTAINMENT_POLICY_SHA256,
                    "eligible": eligible,
                    "exclusion_reason": reason,
                    "raw_label": raw_label,
                    "timestamp_raw": timestamp_raw,
                    "flow_id": raw_row.get("Flow ID", ""),
                    "source_ip": raw_row.get("Source IP", ""),
                    "destination_ip": raw_row.get("Destination IP", ""),
                    "target": target,
                    "partition": part,
                }
                row = PreparedRow(features, raw_label, target, part, counter_values, metadata, eligible, reason, CONTAINMENT_POLICY_VERSION)
                if eligibility_report is not None:
                    eligibility_report.record(row)
                yield row
                seen += 1
                rows_seen += 1
                if limit_rows is not None and seen >= limit_rows:
                    return
            if progress_callback is not None and (chunks_seen % 25 == 0):
                progress_callback(source_rel, chunks_seen, rows_seen, time.monotonic() - file_started)
        if progress_callback is not None:
            progress_callback(source_rel, chunks_seen, rows_seen, time.monotonic() - file_started)


def iter_prepared_rows_multi_fold(
    dataset_root: str | Path, config: dict[str, Any], plans: list[PartitionPlan],
    *, chunk_size: int = 20_000, limit_rows: int | None = None,
    only_paths: list[str | Path] | None = None,
    progress_callback: Callable[[str, int, int, float], None] | None = None,
    timing_metrics: dict[str, float] | None = None,
) -> Iterator[dict[str, PreparedRow]]:
    """Read each approved source record once and route it independently to folds.

    Feature cleaning runs once only when at least one selected fold assigns the row
    to an eligible inner-fit population. The resulting values are handed only to
    those folds; validation and other rows retain empty feature mappings.
    """
    if not plans or any(plan.protocol_id != config["protocol_id"] for plan in plans):
        raise PipelineInputError("multi-fold plans must match the active protocol")
    fold_ids = [plan.fold_id for plan in plans]
    if len(set(fold_ids)) != len(fold_ids) or any(not fold_id for fold_id in fold_ids):
        raise PipelineInputError("multi-fold plans require distinct, nonempty fold IDs")
    expected_cutoff = parse_timestamp(config["outer_split"]["train_validation_cutoff_utc"])
    if any(plan.outer_cutoff_utc != expected_cutoff for plan in plans):
        raise PipelineInputError("a multi-fold manifest would alter the existing outer Protocol A boundary")
    manifest_ids = {plan.fold_id: plan.manifest_id for plan in plans}
    interval_fingerprints = {plan.fold_id: fingerprint_intervals(plan) for plan in plans}
    expected_date = date.fromisoformat(config["source"]["expected_timestamp_date"])
    outer_end_ns = int(pd.Timestamp((expected_date + timedelta(days=1)).isoformat(), tz="UTC").value)
    mapper = BinaryLabelMapper(config["labels"]["benign_raw_label"], set(config["labels"]["known_attack_labels"]))
    paths = source_files(dataset_root, config)
    if only_paths is not None:
        allowed = {path.resolve() for path in paths}
        selected = [Path(path).expanduser().resolve(strict=True) for path in only_paths]
        if any(path not in allowed for path in selected):
            raise PipelineInputError("requested input is outside the approved Protocol A source glob")
        paths = selected
    expected_schema = sorted(set(config["feature_allowlist"]) | set(config["excluded_features"]) | set(config["metadata_columns"]))
    source_records = 0
    for path in paths:
        file_started = time.monotonic()
        source_rel = path.relative_to(Path(dataset_root).expanduser().resolve()).as_posix()
        line_number, chunks_seen, rows_seen = 1, 0, 0
        for chunk in iter_csv_chunks(path, chunk_size, expected_schema=expected_schema, timing_metrics=timing_metrics):
            chunks_seen += 1
            timestamp_started = time.perf_counter() if timing_metrics is not None else 0.0
            timestamps = parse_timestamp_values(row.get(config["source"]["timestamp_column"], "") for row in chunk)
            if timing_metrics is not None:
                timing_metrics["timestamp_parsing"] = timing_metrics.get("timestamp_parsing", 0.0) + time.perf_counter() - timestamp_started
            for raw_row, timestamp in zip(chunk, timestamps):
                line_number += 1
                source_records += 1
                rows_seen += 1
                routed = {}
                routing_started = time.perf_counter() if timing_metrics is not None else 0.0
                for plan in plans:
                    routed[plan.fold_id] = _route_source_row(
                        raw_row, timestamp, config=config, plan=plan, mapper=mapper,
                        expected_date=expected_date, outer_end_ns=outer_end_ns)
                if timing_metrics is not None:
                    timing_metrics["label_partition_containment_routing"] = timing_metrics.get("label_partition_containment_routing", 0.0) + time.perf_counter() - routing_started
                needs_features = any(result[3] and result[2] == "inner_fit" for result in routed.values())
                cleaning_started = time.perf_counter() if timing_metrics is not None else 0.0
                shared_values, shared_cleaning = _clean_source_features(raw_row, config) if needs_features else ({}, {})
                if timing_metrics is not None:
                    timing_metrics["feature_cleaning"] = timing_metrics.get("feature_cleaning", 0.0) + time.perf_counter() - cleaning_started
                rows_by_fold: dict[str, PreparedRow] = {}
                for plan in plans:
                    raw_label, target, part, eligible, reason, bounds, _valid, _ns = routed[plan.fold_id]
                    fit_values = eligible and part == "inner_fit"
                    metadata = {
                        "source_relative_path": source_rel,
                        "source_row_number": line_number,
                        "fold_id": plan.fold_id,
                        "split_manifest_id": manifest_ids[plan.fold_id],
                        "split_intervals_sha256": interval_fingerprints[plan.fold_id],
                        "assigned_partition": part,
                        "interval_start_ns": bounds[0] if bounds else None,
                        "interval_end_ns": bounds[1] if bounds else None,
                        "eligibility_policy_version": CONTAINMENT_POLICY_VERSION,
                        "eligibility_policy_sha256": CONTAINMENT_POLICY_SHA256,
                        "eligible": eligible,
                        "exclusion_reason": reason,
                        "raw_label": raw_label,
                        "timestamp_raw": raw_row.get(config["source"]["timestamp_column"], ""),
                        "flow_id": raw_row.get("Flow ID", ""),
                        "source_ip": raw_row.get("Source IP", ""),
                        "destination_ip": raw_row.get("Destination IP", ""),
                        "target": target,
                        "partition": part,
                    }
                    rows_by_fold[plan.fold_id] = PreparedRow(
                        dict(shared_values) if fit_values else {}, raw_label, target, part,
                        {key: dict(value) for key, value in shared_cleaning.items()} if fit_values else {},
                        metadata, eligible, reason, CONTAINMENT_POLICY_VERSION)
                yield rows_by_fold
                if limit_rows is not None and source_records >= limit_rows:
                    return
            if progress_callback is not None and chunks_seen % 25 == 0:
                progress_callback(source_rel, chunks_seen, rows_seen, time.monotonic() - file_started)
        if progress_callback is not None:
            progress_callback(source_rel, chunks_seen, rows_seen, time.monotonic() - file_started)
