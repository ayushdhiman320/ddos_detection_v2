#!/usr/bin/env python3
"""Focused, single-pass, read-only quality audit of the binary training partition.

Only CSV-03-11/03-11 files are enumerated. Rows at/after the November 3 cutoff
are timestamp-routed to validation and excluded from all feature statistics.
December files are never opened. No source rows or transformed datasets are
written. Reports contain aggregates only; SimillarHTTP tokens are never emitted.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd


EXPECTED_ROWS = 20_356_746
EXPECTED_BENIGN = 50_358
EXPECTED_ATTACK = 20_306_388
DEFAULT_CUTOFF = "2018-11-03T15:55:00+00:00"
MISSING_TOKENS = {"", "na", "n/a", "nan", "null", "none"}
OBSERVED_LABELS = {
    "BENIGN", "DrDoS_DNS", "DrDoS_LDAP", "DrDoS_MSSQL", "DrDoS_NetBIOS",
    "DrDoS_NTP", "DrDoS_SNMP", "DrDoS_SSDP", "DrDoS_UDP", "LDAP", "MSSQL",
    "NetBIOS", "Portmap", "Syn", "TFTP", "UDP", "UDP-lag", "UDPLag", "WebDDoS",
}
CONSTANT_CANDIDATES = [
    " Bwd PSH Flags", " Fwd URG Flags", " Bwd URG Flags", "FIN Flag Count",
    " PSH Flag Count", " ECE Flag Count", "Fwd Avg Bytes/Bulk",
    " Fwd Avg Packets/Bulk", " Fwd Avg Bulk Rate", " Bwd Avg Bytes/Bulk",
    " Bwd Avg Packets/Bulk", "Bwd Avg Bulk Rate", "SimillarHTTP",
]
NEGATIVE_FEATURES = [
    " Fwd Header Length", " Bwd Header Length", " Fwd Header Length.1",
    "Init_Win_bytes_forward", " Init_Win_bytes_backward", " min_seg_size_forward",
]


def normalize_name(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value).strip().casefold())


def find_column(columns: Sequence[str], normalized_name: str) -> Optional[str]:
    matches = [column for column in columns if normalize_name(column) == normalized_name]
    if len(matches) > 1:
        raise ValueError(f"ambiguous column after normalization: {normalized_name}: {matches}")
    return matches[0] if matches else None


def missing_mask(raw: pd.Series) -> Tuple[pd.Series, pd.Series]:
    text = raw.astype("string").str.strip()
    lower = text.str.lower()
    missing = text.isna() | lower.isin(MISSING_TOKENS)
    explicit_nan = lower.eq("nan")
    return missing, explicit_nan


def numeric_values(raw: pd.Series) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return numeric array, missing mask, explicit-NaN token mask, nonnumeric mask."""
    text = raw.astype("string").str.strip()
    missing, explicit_nan = missing_mask(raw)
    parsed = pd.to_numeric(text.mask(missing), errors="coerce")
    values = parsed.to_numpy(dtype=np.float64, na_value=np.nan)
    nonnumeric = (~missing.to_numpy()) & np.isnan(values)
    return values, missing.to_numpy(), explicit_nan.to_numpy(), nonnumeric


def new_numeric_stat() -> Dict[str, Any]:
    return {
        "rows": 0, "missing_count": 0, "explicit_nan_token_count": 0,
        "nonnumeric_count": 0, "numeric_count": 0, "finite_count": 0,
        "positive_infinity_count": 0, "negative_infinity_count": 0,
        "negative_finite_count": 0, "exact_minus_one_count": 0,
        "below_minus_one_count": 0, "extreme_negative_le_minus_1e6_count": 0,
        "zero_finite_count": 0, "minimum": None, "minimum_count": 0,
        "maximum": None, "mean": None, "_m2": 0.0,
    }


def update_numeric_stat(stat: Dict[str, Any], raw: pd.Series) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    values, missing, explicit_nan, nonnumeric = numeric_values(raw)
    stat["rows"] += int(values.size)
    stat["missing_count"] += int(missing.sum())
    stat["explicit_nan_token_count"] += int(explicit_nan.sum())
    stat["nonnumeric_count"] += int(nonnumeric.sum())
    numeric = ~np.isnan(values)
    stat["numeric_count"] += int(numeric.sum())
    stat["positive_infinity_count"] += int(np.isposinf(values).sum())
    stat["negative_infinity_count"] += int(np.isneginf(values).sum())
    finite = values[np.isfinite(values)]
    if finite.size:
        stat["finite_count"] += int(finite.size)
        stat["negative_finite_count"] += int((finite < 0).sum())
        stat["exact_minus_one_count"] += int((finite == -1).sum())
        stat["below_minus_one_count"] += int((finite < -1).sum())
        stat["extreme_negative_le_minus_1e6_count"] += int((finite <= -1e6).sum())
        stat["zero_finite_count"] += int((finite == 0).sum())
        chunk_min = float(finite.min())
        if stat["minimum"] is None or chunk_min < stat["minimum"]:
            stat["minimum"] = chunk_min
            stat["minimum_count"] = int((finite == chunk_min).sum())
        elif chunk_min == stat["minimum"]:
            stat["minimum_count"] += int((finite == chunk_min).sum())
        chunk_max = float(finite.max())
        stat["maximum"] = chunk_max if stat["maximum"] is None else max(stat["maximum"], chunk_max)
        count = int(finite.size)
        chunk_mean = float(finite.mean())
        centered = finite - chunk_mean
        chunk_m2 = float(np.dot(centered, centered))
        old_count = stat["finite_count"] - count
        if old_count == 0:
            stat["mean"], stat["_m2"] = chunk_mean, chunk_m2
        else:
            old_mean = stat["mean"]
            delta = chunk_mean - old_mean
            total = old_count + count
            stat["mean"] = old_mean + delta * count / total
            stat["_m2"] += chunk_m2 + delta * delta * old_count * count / total
    return values, missing, explicit_nan, nonnumeric


def finalize_numeric_stat(stat: Dict[str, Any]) -> Dict[str, Any]:
    result = dict(stat)
    count = result["finite_count"]
    result["std_population"] = math.sqrt(result["_m2"] / count) if count else None
    del result["_m2"]
    return result


def add_to_counter(counter: Dict[str, int], key: str, count: int) -> None:
    if count:
        counter[key] = counter.get(key, 0) + int(count)


def protocol_key(value: float) -> str:
    if not np.isfinite(value):
        return "<missing-or-nonnumeric>"
    return str(int(value)) if value.is_integer() else str(value)


def packets_bucket(values: np.ndarray) -> np.ndarray:
    return np.select([~np.isfinite(values), values == 0, values > 0, values < 0],
                     ["unavailable", "zero", "positive", "negative"], default="other")


def update_reconstruction(
    result: Dict[str, Any], target: np.ndarray, numerator_a: np.ndarray,
    numerator_b: Optional[np.ndarray], duration: np.ndarray,
    rtol: float, atol: float,
) -> None:
    numerator = numerator_a if numerator_b is None else numerator_a + numerator_b
    eligible_inputs = np.isfinite(numerator) & np.isfinite(duration) & (duration > 0)
    computed = np.full(duration.shape, np.nan, dtype=np.float64)
    with np.errstate(over="ignore", divide="ignore", invalid="ignore"):
        computed[eligible_inputs] = numerator[eligible_inputs] * 1_000_000.0 / duration[eligible_inputs]
    eligible = eligible_inputs & np.isfinite(computed) & np.isfinite(target)
    if not eligible.any():
        result["rows_compared"] = result.get("rows_compared", 0)
        result["rows_reconstructable_inputs"] = result.get("rows_reconstructable_inputs", 0) + int(eligible_inputs.sum())
        return
    observed = target[eligible]
    expected = computed[eligible]
    abs_diff = np.abs(observed - expected)
    close = np.isclose(observed, expected, rtol=rtol, atol=atol)
    rel_base = np.abs(observed)
    relative = abs_diff[rel_base > 0] / rel_base[rel_base > 0]
    result["rows_reconstructable_inputs"] = result.get("rows_reconstructable_inputs", 0) + int(eligible_inputs.sum())
    result["rows_compared"] = result.get("rows_compared", 0) + int(eligible.sum())
    result["within_tolerance_count"] = result.get("within_tolerance_count", 0) + int(close.sum())
    result["outside_tolerance_count"] = result.get("outside_tolerance_count", 0) + int((~close).sum())
    result["maximum_absolute_difference"] = max(result.get("maximum_absolute_difference", 0.0), float(abs_diff.max()))
    if relative.size:
        result["maximum_relative_difference_for_nonzero_observed"] = max(
            result.get("maximum_relative_difference_for_nonzero_observed", 0.0), float(relative.max())
        )


def parse_timestamp_chunk(chunk: pd.DataFrame, timestamp_column: str, cutoff: pd.Timestamp) -> Tuple[np.ndarray, int, int]:
    raw_time = chunk[timestamp_column].astype("string").str.strip()
    missing_time = raw_time.isna() | raw_time.str.lower().isin(MISSING_TOKENS)
    present = raw_time[~missing_time]
    numeric_looking = present.str.fullmatch(r"[+-]?\d+(?:\.\d+)?", na=False)
    candidates = present[~numeric_looking]
    parsed = pd.to_datetime(candidates, errors="coerce", utc=True, infer_datetime_format=True)
    aligned = pd.Series(pd.NaT, index=chunk.index, dtype="datetime64[ns, UTC]")
    aligned.loc[parsed.index] = parsed
    valid = aligned.notna()
    date_mismatch = valid & aligned.dt.strftime("%Y-%m-%d").ne("2018-11-03")
    train = valid & ~date_mismatch & (aligned < cutoff)
    invalid_count = int((~valid).sum())
    mismatch_count = int(date_mismatch.sum())
    return train.to_numpy(), invalid_count, mismatch_count


def main() -> int:
    parser = argparse.ArgumentParser(description="Single-pass read-only quality audit of November binary training rows only.")
    parser.add_argument("--dataset-root", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--chunksize", type=int, default=20_000)
    parser.add_argument("--validation-start", default=DEFAULT_CUTOFF)
    args = parser.parse_args()
    root = args.dataset_root.expanduser().resolve()
    out = args.output_dir.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"dataset root is not a directory: {root}")
    if args.chunksize < 1:
        parser.error("--chunksize must be positive")
    try:
        cutoff = pd.Timestamp(args.validation_start)
        cutoff = cutoff.tz_localize("UTC") if cutoff.tzinfo is None else cutoff.tz_convert("UTC")
    except Exception as exc:
        parser.error(f"invalid --validation-start: {exc}")
    try:
        out.relative_to(root)
    except ValueError:
        pass
    else:
        parser.error("output directory must be outside dataset-root")

    files = sorted(p for p in root.glob("CSV-03-11/03-11/*.csv") if p.is_file())
    if not files:
        parser.error("no CSV files found in CSV-03-11/03-11")
    json_path, csv_path = out / "feature_quality_audit.json", out / "feature_quality_summary.csv"
    if json_path.exists() or csv_path.exists():
        parser.error("refusing to overwrite existing audit reports")

    required_names = {
        "timestamp": "timestamp", "label": "label", "protocol": "protocol",
        "duration": "flow duration", "bytes_rate": "flow bytes/s", "packets_rate": "flow packets/s",
        "fwd_bytes": "total length of fwd packets", "bwd_bytes": "total length of bwd packets",
        "fwd_packets": "total fwd packets", "bwd_packets": "total backward packets",
        "fwd_header": "fwd header length", "bwd_header": "bwd header length",
        "fwd_header_duplicate": "fwd header length.1", "fwd_window": "init_win_bytes_forward",
        "bwd_window": "init_win_bytes_backward", "min_segment": "min_seg_size_forward",
        "simillar_http": "simillarhttp",
    }
    const_normalized = {name: normalize_name(name) for name in CONSTANT_CANDIDATES}
    negative_normalized = {name: normalize_name(name) for name in NEGATIVE_FEATURES}
    started = time.monotonic()

    class_counts = Counter()
    raw_labels = Counter()
    file_summaries: List[Dict[str, Any]] = []
    missing_or_invalid_timestamps = 0
    date_mismatches = 0
    total_train_rows = 0
    unresolved_labels = 0
    rate_stats = {key: {cls: new_numeric_stat() for cls in ("BENIGN", "ATTACK")} for key in ("Flow Bytes/s", "Flow Packets/s")}
    negative_stats = {name: {cls: new_numeric_stat() for cls in ("BENIGN", "ATTACK")} for name in NEGATIVE_FEATURES}
    const_stats = {name: {cls: new_numeric_stat() for cls in ("BENIGN", "ATTACK")} for name in CONSTANT_CANDIDATES}
    rate_row_counts = {cls: Counter() for cls in ("BENIGN", "ATTACK")}
    duration_relation = {cls: Counter() for cls in ("BENIGN", "ATTACK")}
    reconstruction = {
        name: {cls: {"rows_reconstructable_inputs": 0, "rows_compared": 0, "within_tolerance_count": 0,
                     "outside_tolerance_count": 0, "maximum_absolute_difference": 0.0,
                     "maximum_relative_difference_for_nonzero_observed": 0.0}
              for cls in ("BENIGN", "ATTACK")}
        for name in ("Flow Bytes/s", "Flow Packets/s")
    }
    neg_context: Dict[str, Dict[str, Dict[str, Counter]]] = {
        name: {cls: {"protocol": Counter(), "fwd_packets": Counter(), "bwd_packets": Counter()} for cls in ("BENIGN", "ATTACK")}
        for name in NEGATIVE_FEATURES
    }
    duplicate_stats = {cls: Counter() for cls in ("BENIGN", "ATTACK")}
    duplicate_max_abs_diff = {cls: 0.0 for cls in ("BENIGN", "ATTACK")}
    duplicate_exact_raw_matches = Counter()
    http_categories = {cls: Counter() for cls in ("BENIGN", "ATTACK")}
    http_token_hashes = {cls: set() for cls in ("BENIGN", "ATTACK")}
    http_length_min = {cls: None for cls in ("BENIGN", "ATTACK")}
    http_length_max = {cls: 0 for cls in ("BENIGN", "ATTACK")}
    http_numeric_stat = {cls: new_numeric_stat() for cls in ("BENIGN", "ATTACK")}
    header_signatures: Dict[str, List[str]] = {}
    errors: List[Dict[str, str]] = []

    for file_i, path in enumerate(files, 1):
        rel = path.relative_to(root).as_posix()
        print(f"[{file_i}/{len(files)}] {rel}", flush=True)
        header = list(pd.read_csv(path, nrows=0, dtype=str, keep_default_na=False, na_filter=False,
                                  on_bad_lines="error", encoding_errors="replace").columns)
        resolved = {key: find_column(header, name) for key, name in required_names.items()}
        missing_required = [key for key, value in resolved.items() if value is None]
        if missing_required:
            errors.append({"relative_path": rel, "error": f"required columns missing: {missing_required}"})
            file_summaries.append({"relative_path": rel, "status": "error", "missing_required_columns": missing_required})
            continue
        const_cols = {name: find_column(header, norm) for name, norm in const_normalized.items()}
        neg_cols = {name: find_column(header, norm) for name, norm in negative_normalized.items()}
        optional_missing = [key for key, val in {**const_cols, **neg_cols}.items() if val is None]
        if optional_missing:
            errors.append({"relative_path": rel, "error": f"audit feature columns missing: {optional_missing}"})
            file_summaries.append({"relative_path": rel, "status": "error", "missing_audit_columns": optional_missing})
            continue
        header_signatures[rel] = header
        usecols = list(dict.fromkeys([*resolved.values(), *const_cols.values(), *neg_cols.values()]))
        scanned = train_rows = benign_rows = attack_rows = 0
        for chunk in pd.read_csv(path, usecols=usecols, chunksize=args.chunksize, dtype=str,
                                 keep_default_na=False, na_filter=False, on_bad_lines="error",
                                 encoding_errors="replace"):
            scanned += len(chunk)
            train_mask, invalid_ts, date_mismatch = parse_timestamp_chunk(chunk, resolved["timestamp"], cutoff)
            missing_or_invalid_timestamps += invalid_ts
            date_mismatches += date_mismatch
            if not train_mask.any():
                continue
            train = chunk.loc[train_mask]
            total_train_rows += len(train)
            train_rows += len(train)
            labels = train[resolved["label"]].astype("string").str.strip()
            missing_label, _ = missing_mask(labels)
            labels = labels.mask(missing_label, "<EMPTY>")
            raw_labels.update(labels.value_counts(dropna=False).to_dict())
            known = labels.isin(OBSERVED_LABELS)
            benign_mask = labels.eq("BENIGN") & known
            attack_mask = labels.ne("BENIGN") & known
            unresolved_labels += int((~known).sum())
            for cls, mask in (("BENIGN", benign_mask), ("ATTACK", attack_mask)):
                n = int(mask.sum())
                class_counts[cls] += n
                if cls == "BENIGN": benign_rows += n
                else: attack_rows += n
                if not n:
                    continue
                rows = train.loc[mask]
                cls_idx = rows.index
                duration, _, _, _ = numeric_values(rows[resolved["duration"]])
                protocol, _, _, _ = numeric_values(rows[resolved["protocol"]])
                fwd_packets, _, _, _ = numeric_values(rows[resolved["fwd_packets"]])
                bwd_packets, _, _, _ = numeric_values(rows[resolved["bwd_packets"]])
                rate_arrays = {}
                rate_missing = {}
                rate_nonnumeric = {}
                for feature, key in (("Flow Bytes/s", "bytes_rate"), ("Flow Packets/s", "packets_rate")):
                    rate_arrays[feature], rate_missing[feature], _, rate_nonnumeric[feature] = update_numeric_stat(rate_stats[feature][cls], rows[resolved[key]])

                bytes_inf = np.isinf(rate_arrays["Flow Bytes/s"])
                packets_inf = np.isinf(rate_arrays["Flow Packets/s"])
                bytes_pos = np.isposinf(rate_arrays["Flow Bytes/s"])
                bytes_neg = np.isneginf(rate_arrays["Flow Bytes/s"])
                packets_pos = np.isposinf(rate_arrays["Flow Packets/s"])
                packets_neg = np.isneginf(rate_arrays["Flow Packets/s"])
                b_missing = rate_missing["Flow Bytes/s"]
                p_missing = rate_missing["Flow Packets/s"]
                counters = rate_row_counts[cls]
                add_to_counter(counters, "rows_with_any_rate_infinity", int((bytes_inf | packets_inf).sum()))
                add_to_counter(counters, "rows_with_both_rates_infinite", int((bytes_inf & packets_inf).sum()))
                add_to_counter(counters, "rows_with_only_bytes_rate_infinite", int((bytes_inf & ~packets_inf).sum()))
                add_to_counter(counters, "rows_with_only_packets_rate_infinite", int((packets_inf & ~bytes_inf).sum()))
                add_to_counter(counters, "rows_with_any_rate_missing_or_nan", int((b_missing | p_missing).sum()))
                add_to_counter(counters, "rows_with_any_rate_nonnumeric", int((rate_nonnumeric["Flow Bytes/s"] | rate_nonnumeric["Flow Packets/s"]).sum()))
                for name, mask in (("bytes_positive_infinity_field_values", bytes_pos), ("bytes_negative_infinity_field_values", bytes_neg),
                                   ("packets_positive_infinity_field_values", packets_pos), ("packets_negative_infinity_field_values", packets_neg)):
                    add_to_counter(counters, name, int(mask.sum()))
                zero_duration = np.isfinite(duration) & (duration == 0)
                positive_duration = np.isfinite(duration) & (duration > 0)
                negative_duration = np.isfinite(duration) & (duration < 0)
                dr = duration_relation[cls]
                add_to_counter(dr, "zero_duration_rows", int(zero_duration.sum()))
                add_to_counter(dr, "positive_duration_rows", int(positive_duration.sum()))
                add_to_counter(dr, "negative_duration_rows", int(negative_duration.sum()))
                add_to_counter(dr, "missing_or_nonnumeric_duration_rows", int((~np.isfinite(duration)).sum()))
                any_inf = bytes_inf | packets_inf
                add_to_counter(dr, "rows_with_any_rate_infinity_and_zero_duration", int((any_inf & zero_duration).sum()))
                add_to_counter(dr, "rows_with_any_rate_infinity_and_nonzero_duration", int((any_inf & (positive_duration | negative_duration)).sum()))
                add_to_counter(dr, "rows_with_any_rate_infinity_and_positive_duration", int((any_inf & positive_duration).sum()))
                add_to_counter(dr, "rows_with_any_rate_missing_and_zero_duration", int(((b_missing | p_missing) & zero_duration).sum()))
                add_to_counter(dr, "rows_with_any_rate_missing_and_nonzero_duration", int(((b_missing | p_missing) & (positive_duration | negative_duration)).sum()))
                add_to_counter(dr, "rows_with_any_rate_missing_and_positive_duration", int(((b_missing | p_missing) & positive_duration).sum()))

                # CICFlowMeter's documented relation: rate = (count * 1e6) / duration_microseconds.
                total_bytes_a, _, _, _ = numeric_values(rows[resolved["fwd_bytes"]])
                total_bytes_b, _, _, _ = numeric_values(rows[resolved["bwd_bytes"]])
                total_fwd_pkts, _, _, _ = numeric_values(rows[resolved["fwd_packets"]])
                total_bwd_pkts, _, _, _ = numeric_values(rows[resolved["bwd_packets"]])
                update_reconstruction(reconstruction["Flow Bytes/s"][cls], rate_arrays["Flow Bytes/s"],
                                      total_bytes_a, total_bytes_b, duration, 1e-6, 1e-9)
                update_reconstruction(reconstruction["Flow Packets/s"][cls], rate_arrays["Flow Packets/s"],
                                      total_fwd_pkts, total_bwd_pkts, duration, 1e-6, 1e-9)

                fwd_packet_bucket = packets_bucket(fwd_packets)
                bwd_packet_bucket = packets_bucket(bwd_packets)
                for name, col in neg_cols.items():
                    arr, _, _, _ = update_numeric_stat(negative_stats[name][cls], rows[col])
                    finite_neg = np.isfinite(arr) & (arr < 0)
                    # min_seg_size_forward is also a forward-direction feature.
                    relevant = name in (" Fwd Header Length", " Fwd Header Length.1", "Init_Win_bytes_forward", " min_seg_size_forward")
                    packet_context = "fwd_packets" if relevant else "bwd_packets"
                    proto_context = neg_context[name][cls]["protocol"]
                    finite_protocol_neg = finite_neg & np.isfinite(protocol)
                    for proto in np.unique(protocol[finite_protocol_neg]):
                        add_to_counter(proto_context, protocol_key(float(proto)), int((finite_protocol_neg & (protocol == proto)).sum()))
                    add_to_counter(proto_context, "<missing-or-nonnumeric>", int((finite_neg & ~np.isfinite(protocol)).sum()))
                    buckets = fwd_packet_bucket if packet_context == "fwd_packets" else bwd_packet_bucket
                    bucket_context = neg_context[name][cls][packet_context]
                    for bucket, count in zip(*np.unique(buckets[finite_neg], return_counts=True)):
                        add_to_counter(bucket_context, str(bucket), int(count))

                # Verify all 13 previous numerical-constant candidates and raw data-quality variation.
                for name, col in const_cols.items():
                    update_numeric_stat(const_stats[name][cls], rows[col])

                # Compare paired header columns numerically and at raw-token level.
                raw_a = rows[resolved["fwd_header"]].astype("string").str.strip()
                raw_b = rows[resolved["fwd_header_duplicate"]].astype("string").str.strip()
                miss_a, _ = missing_mask(raw_a); miss_b, _ = missing_mask(raw_b)
                a, _, _, non_a = numeric_values(raw_a); b, _, _, non_b = numeric_values(raw_b)
                both_finite = np.isfinite(a) & np.isfinite(b)
                exact_num = both_finite & (a == b)
                mismatch = both_finite & (a != b)
                ds = duplicate_stats[cls]
                ds["compared_rows"] += len(rows)
                ds["raw_token_exact_matches"] += int(raw_a.eq(raw_b).sum())
                ds["both_numeric_finite_rows"] += int(both_finite.sum())
                ds["exact_numeric_matches"] += int(exact_num.sum())
                ds["numeric_mismatches"] += int(mismatch.sum())
                ds["missingness_mismatches"] += int((miss_a.to_numpy() != miss_b.to_numpy()).sum())
                ds["nonnumeric_or_nonfinite_comparison_rows"] += int((~both_finite).sum())
                if both_finite.any():
                    duplicate_max_abs_diff[cls] = max(duplicate_max_abs_diff[cls], float(np.abs(a[both_finite] - b[both_finite]).max()))

                # Aggregate-only SimillarHTTP categories; no raw strings or hashes are written.
                http_raw = rows[resolved["simillar_http"]].astype("string").str.strip()
                http_vals, http_missing, _, http_nonnum = update_numeric_stat(http_numeric_stat[cls], http_raw)
                cats = http_categories[cls]
                http_pos = np.isposinf(http_vals); http_neg = np.isneginf(http_vals)
                http_finite = np.isfinite(http_vals)
                http_nonnum_mask = http_nonnum
                add_to_counter(cats, "missing_or_nan_token", int(http_missing.sum()))
                add_to_counter(cats, "positive_infinity", int(http_pos.sum()))
                add_to_counter(cats, "negative_infinity", int(http_neg.sum()))
                add_to_counter(cats, "numeric_zero", int((http_finite & (http_vals == 0)).sum()))
                add_to_counter(cats, "numeric_nonzero", int((http_finite & (http_vals != 0)).sum()))
                if http_nonnum_mask.any():
                    nonnum_tokens = http_raw.to_numpy(dtype=object)[http_nonnum_mask]
                    url_like = np.fromiter((bool(re.search(r"(?i)(https?://|www\.)", token)) for token in nonnum_tokens), dtype=bool, count=len(nonnum_tokens))
                    add_to_counter(cats, "nonnumeric_url_like", int(url_like.sum()))
                    add_to_counter(cats, "nonnumeric_other", int((~url_like).sum()))
                    lengths = []
                    for token in nonnum_tokens:
                        http_token_hashes[cls].add(hashlib.sha256(token.encode("utf-8", errors="replace")).digest())
                        lengths.append(len(token))
                    http_length_min[cls] = min(lengths) if http_length_min[cls] is None else min(http_length_min[cls], min(lengths))
                    http_length_max[cls] = max(http_length_max[cls], max(lengths))
                cats["rows"] += len(rows)

        file_summaries.append({"relative_path": rel, "status": "ok", "rows_scanned": scanned,
                               "training_rows": train_rows, "training_benign_rows": benign_rows,
                               "training_attack_rows": attack_rows})

    # Finalize statistics and construct compact per-feature records for JSON and CSV.
    rate_out = {name: {cls: finalize_numeric_stat(stat) for cls, stat in by_class.items()} for name, by_class in rate_stats.items()}
    negative_out = {name: {cls: finalize_numeric_stat(stat) for cls, stat in by_class.items()} for name, by_class in negative_stats.items()}
    constant_out = {name: {cls: finalize_numeric_stat(stat) for cls, stat in by_class.items()} for name, by_class in const_stats.items()}
    constant_verification = {}
    for name, by_class in constant_out.items():
        b, a = by_class["BENIGN"], by_class["ATTACK"]
        both_each_constant = (b["finite_count"] > 0 and a["finite_count"] > 0 and b["minimum"] == b["maximum"] and a["minimum"] == a["maximum"])
        globally_constant = both_each_constant and b["minimum"] == a["minimum"]
        constant_verification[name] = {
            "benign": b, "attack": a,
            "numeric_constant_within_each_class": both_each_constant,
            "same_numeric_constant_across_classes": globally_constant,
            "missingness_varies_between_classes": b["missing_count"] != a["missing_count"],
            "nonnumeric_count_varies_between_classes": b["nonnumeric_count"] != a["nonnumeric_count"],
            "infinity_count_varies_between_classes": (b["positive_infinity_count"] + b["negative_infinity_count"]) != (a["positive_infinity_count"] + a["negative_infinity_count"]),
        }
    duplicate_out = {}
    for cls, c in duplicate_stats.items():
        duplicate_out[cls] = {**dict(c), "maximum_absolute_difference_on_finite_numeric_rows": duplicate_max_abs_diff[cls] if c["both_numeric_finite_rows"] else None}
    reconstruction_out = {}
    for feature, by_class in reconstruction.items():
        reconstruction_out[feature] = {}
        for cls, values in by_class.items():
            compared = values["rows_compared"]
            reconstruction_out[feature][cls] = {**values,
                "match_rate_within_tolerance": values["within_tolerance_count"] / compared if compared else None}
    http_out = {}
    for cls in ("BENIGN", "ATTACK"):
        s = finalize_numeric_stat(http_numeric_stat[cls])
        http_out[cls] = {
            "aggregate_token_categories": dict(http_categories[cls]),
            "distinct_nonnumeric_token_count_exact_hashed_in_memory_only": len(http_token_hashes[cls]),
            "raw_tokens_or_hashes_written": False,
            "nonnumeric_token_length_min": http_length_min[cls],
            "nonnumeric_token_length_max": http_length_max[cls],
            "numeric_statistics": s,
            "meaningful_numeric_variation": bool(s["finite_count"] and s["minimum"] != s["maximum"]),
        }
    csv_records = []
    for section, values in (("rate", rate_out), ("negative", negative_out), ("constant_candidate", constant_out)):
        for feature, by_class in values.items():
            for cls, stat in by_class.items():
                csv_records.append({"section": section, "feature": feature, "class": cls, **{
                    k: stat.get(k) for k in ("rows", "numeric_count", "finite_count", "missing_count", "nonnumeric_count",
                                             "positive_infinity_count", "negative_infinity_count", "negative_finite_count",
                                             "exact_minus_one_count", "below_minus_one_count", "extreme_negative_le_minus_1e6_count",
                                             "zero_finite_count", "minimum", "minimum_count", "maximum", "mean", "std_population")
                }})
    runtime = time.monotonic() - started
    observed = {"rows": total_train_rows, "benign_rows": class_counts["BENIGN"], "attack_rows": class_counts["ATTACK"], "unresolved_label_rows": unresolved_labels}
    recomputed_total_inf = sum(s["positive_infinity_count"] + s["negative_infinity_count"] for by in rate_out.values() for s in by.values())
    recomputed_attack_inf = sum(rate_out[n]["ATTACK"]["positive_infinity_count"] + rate_out[n]["ATTACK"]["negative_infinity_count"] for n in rate_out)
    recomputed_benign_inf = sum(rate_out[n]["BENIGN"]["positive_infinity_count"] + rate_out[n]["BENIGN"]["negative_infinity_count"] for n in rate_out)
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "runtime_seconds": runtime,
        "audit_configuration": {
            "dataset_root": str(root), "november_relative_glob": "CSV-03-11/03-11/*.csv",
            "partition_rule": "parsed date 2018-11-03 and timestamp earlier than validation cutoff",
            "validation_cutoff_inclusive": cutoff.isoformat(), "chunksize_rows": args.chunksize,
            "columns_read": "only timestamp, label, protocol, duration/rate/numerator fields, six negative features, 13 constant candidates, and SimillarHTTP",
            "reconstruction_tolerance": {"rtol": 1e-6, "atol": 1e-9},
            "extreme_negative_threshold": "value <= -1,000,000 (diagnostic threshold, not a validity rule)",
            "rate_formula": "bytes/s=(Total Length Fwd+Total Length Bwd)*1,000,000/Flow Duration_us; packets/s=(Total Fwd Packets+Total Backward Packets)*1,000,000/Flow Duration_us",
            "rate_formula_reference": "https://github.com/ahlashkari/CICFlowMeter/blob/master/src/main/java/cic/cs/unb/ca/jnetpcap/BasicFlow.java; flow duration is in microseconds and rates divide totals by duration/1,000,000",
        },
        "source_files_scanned": file_summaries,
        "expected_training_counts": {"rows": EXPECTED_ROWS, "BENIGN": EXPECTED_BENIGN, "ATTACK": EXPECTED_ATTACK},
        "observed_training_counts": observed,
        "counts_match_expected": {"rows": total_train_rows == EXPECTED_ROWS,
                                  "BENIGN": class_counts["BENIGN"] == EXPECTED_BENIGN,
                                  "ATTACK": class_counts["ATTACK"] == EXPECTED_ATTACK},
        "raw_label_counts_training": dict(sorted(raw_labels.items())),
        "missing_or_invalid_timestamps_in_november_files": missing_or_invalid_timestamps,
        "timestamp_date_mismatches_in_november_files": date_mismatches,
        "unresolved_labels_in_training": unresolved_labels,
        "rate_quality": {
            "per_feature_class_field_statistics": rate_out,
            "unique_affected_rows_by_class": {cls: dict(c) for cls, c in rate_row_counts.items()},
            "duration_relationship_by_class": {cls: dict(c) for cls, c in duration_relation.items()},
            "finite_rate_reconstruction": reconstruction_out,
            "prior_infinity_count_reconciliation": {
                "reported_attack_field_values_only": 1_613_624,
                "reported_benign_field_values": 1_158,
                "reported_all_class_field_values": 1_614_782,
                "calculation": "1,613,624 attack-class infinite rate field values + 1,158 benign-class infinite rate field values = 1,614,782 total infinite field values; these counts are not unique affected rows.",
                "audit_recomputed_field_value_total": recomputed_total_inf,
                "audit_recomputed_attack_field_value_total": recomputed_attack_inf,
                "audit_recomputed_benign_field_value_total": recomputed_benign_inf,
                "reconciles_with_phase3_eda": {"attack_only": recomputed_attack_inf == 1_613_624,
                                                "benign_only": recomputed_benign_inf == 1_158,
                                                "all_classes": recomputed_total_inf == 1_614_782},
            },
        },
        "negative_value_quality": {
            "per_feature_class_statistics": negative_out,
            "negative_observation_context": {name: {cls: {context: dict(counts) for context, counts in contexts.items()}
                                                       for cls, contexts in by_class.items()} for name, by_class in neg_context.items()},
            "exact_minus_one_count_is_reported_per_feature_class": True,
            "interpretation": "Counts and correlations are observed evidence; sentinel semantics, integer overflow, or extraction errors are not inferred as verified causes.",
            "upstream_initial_window_context": "The current upstream CICFlowMeter BasicFlow.java initializes initial-window fields to 0; the upstream issue tracker records an earlier -1 default later changed to 0. The exact extractor release/options used to produce these CSVs are not verified, so observed -1 values remain unexplained by version evidence alone.",
            "upstream_reference": "https://github.com/ahlashkari/CICFlowMeter/issues/21",
        },
        "duplicate_header_feature_comparison": {
            "left_column": "Fwd Header Length", "right_column": "Fwd Header Length.1",
            "class_conditional": duplicate_out,
            "total_compared_rows": sum(v["compared_rows"] for v in duplicate_out.values()),
            "total_exact_numeric_matches": sum(v["exact_numeric_matches"] for v in duplicate_out.values()),
            "total_numeric_mismatches": sum(v["numeric_mismatches"] for v in duplicate_out.values()),
            "total_missingness_mismatches": sum(v["missingness_mismatches"] for v in duplicate_out.values()),
            "upstream_context": "CICFlowMeter BasicFlow.java emits the forward header byte field twice in its extended output and comments that the second is duplicated; rowwise equality in these CSVs remains to be measured.",
        },
        "constant_feature_candidates": {
            "verified": constant_verification,
            "candidate_list": CONSTANT_CANDIDATES,
            "binary_recommendation": "Exclude only features verified uninformative for the binary task after reviewing this audit; do not automatically transfer the exclusion list to future hierarchical training.",
        },
        "simillar_http": {
            "class_conditional": http_out,
            "binary_input_recommendation": "Exclude SimillarHTTP and a derived missingness indicator from model inputs: numeric behavior is assessed separately and class-associated nonnumeric pattern has unresolved operational meaning. Retain raw field only for audit/traceability.",
            "privacy_note": "No raw SimillarHTTP values or per-token hashes are written; token hashes are used only in memory to count distinct nonnumeric values.",
        },
        "scope_guarantees": {
            "validation_tail_used_in_feature_statistics": False,
            "december_files_accessed": False,
            "source_files_modified": False,
            "cleaned_dataset_written": False,
            "feature_selection_performed": False,
            "model_trained": False,
        },
        "limitations": [
            "Only CSV-03-11/03-11 files are enumerated; December files are not opened.",
            "Validation-tail rows are parsed only to route by the approved cutoff and are not included in feature-quality or class-conditional statistics.",
            "The audit uses the existing observed-label allowlist; any unrecognized labels are counted unresolved and are not assigned to a class.",
            "The official CICFlowMeter v3 lineage is documented, but exact generating binary/version/options for every CSV are not independently verified by this audit.",
            "The <= -1,000,000 extreme-negative threshold is diagnostic only; it is not a data correction or definition of invalidity.",
            "SimillarHTTP unique token count is exact using in-memory SHA-256 digests, but raw values and hashes are intentionally not output.",
        ],
    }
    out.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        fields = list(csv_records[0]) if csv_records else ["section", "feature", "class"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader(); writer.writerows(csv_records)
    print(f"Wrote {json_path}", flush=True)
    print(f"Wrote {csv_path}", flush=True)
    print(f"Training rows={total_train_rows}; BENIGN={class_counts['BENIGN']}; ATTACK={class_counts['ATTACK']}; unresolved={unresolved_labels}", flush=True)
    print("Validation excluded from feature statistics; December files were not opened; source CSVs were not modified.", flush=True)
    expected_ok = (total_train_rows == EXPECTED_ROWS and class_counts["BENIGN"] == EXPECTED_BENIGN
                   and class_counts["ATTACK"] == EXPECTED_ATTACK and unresolved_labels == 0
                   and missing_or_invalid_timestamps == 0 and date_mismatches == 0 and not errors
                   and all(f.get("status") == "ok" for f in file_summaries)
                   and recomputed_attack_inf == 1_613_624 and recomputed_benign_inf == 1_158
                   and recomputed_total_inf == 1_614_782)
    return 0 if expected_ok else 2


if __name__ == "__main__":
    sys.exit(main())
