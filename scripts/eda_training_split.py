#!/usr/bin/env python3
"""Read-only, chunked exploratory profile of the binary training partition."""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set

import numpy as np
import pandas as pd


TIMESTAMP_COLUMNS = {"timestamp", "flow start time", "flow start timestamp"}
LABEL_COLUMNS = {"label"}
FLOW_ID_COLUMNS = {"flow id", "flowid"}
IP_IDENTIFIER_COLUMNS = {"source ip", "destination ip"}
MISSING_TOKENS = {"", "na", "n/a", "nan", "null", "none"}
OBSERVED_LABELS = {
    "BENIGN", "DrDoS_DNS", "DrDoS_LDAP", "DrDoS_MSSQL", "DrDoS_NetBIOS",
    "DrDoS_NTP", "DrDoS_SNMP", "DrDoS_SSDP", "DrDoS_UDP", "LDAP", "MSSQL",
    "NetBIOS", "Portmap", "Syn", "TFTP", "UDP", "UDP-lag", "UDPLag", "WebDDoS",
}
EXPECTED_TRAIN_ROWS = 20_356_746
EXPECTED_TRAIN_BENIGN = 50_358
EXPECTED_TRAIN_ATTACK = 20_306_388


def normalize_name(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value).strip().casefold())


def resolve_column(columns: Sequence[str], candidates: Set[str]) -> Optional[str]:
    normalized = {normalize_name(column): column for column in columns}
    for candidate in candidates:
        if candidate in normalized:
            return normalized[candidate]
    return None


def is_inside(child: Path, parent: Path) -> bool:
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        return False


def is_metadata_column(column: str) -> Optional[str]:
    normalized = normalize_name(column)
    if normalized in FLOW_ID_COLUMNS:
        return "flow identifier"
    if normalized in IP_IDENTIFIER_COLUMNS:
        return "endpoint identifier"
    if normalized in TIMESTAMP_COLUMNS:
        return "timestamp"
    if normalized in LABEL_COLUMNS:
        return "target label"
    if re.fullmatch(r"unnamed(?::\s*\d+)?", normalized):
        return "index-like column"
    return None


def new_stat() -> Dict[str, Any]:
    return {
        "rows": 0,
        "missing_count": 0,
        "numeric_count": 0,
        "non_numeric_count": 0,
        "infinite_count": 0,
        "finite_count": 0,
        "negative_finite_count": 0,
        "zero_finite_count": 0,
        "mean": None,
        "_m2": 0.0,
        "min": None,
        "max": None,
    }


def merge_numeric(stat: Dict[str, Any], raw: pd.Series) -> None:
    cleaned = raw.astype("string").str.strip()
    missing = cleaned.isna() | cleaned.str.lower().isin(MISSING_TOKENS)
    stat["rows"] += int(len(cleaned))
    stat["missing_count"] += int(missing.sum())
    numeric = pd.to_numeric(cleaned.mask(missing), errors="coerce")
    array = numeric.to_numpy(dtype=np.float64, na_value=np.nan)
    numeric_mask = ~np.isnan(array)
    stat["numeric_count"] += int(numeric_mask.sum())
    stat["non_numeric_count"] += int((~missing.to_numpy() & ~numeric_mask).sum())
    stat["infinite_count"] += int(np.isinf(array).sum())
    finite = array[np.isfinite(array)]
    if finite.size == 0:
        return

    stat["negative_finite_count"] += int((finite < 0).sum())
    stat["zero_finite_count"] += int((finite == 0).sum())
    count = int(finite.size)
    chunk_mean = float(finite.mean())
    centered = finite - chunk_mean
    chunk_m2 = float(np.dot(centered, centered))
    old_count = int(stat["finite_count"])
    new_count = old_count + count
    if old_count == 0:
        stat["mean"] = chunk_mean
        stat["_m2"] = chunk_m2
        stat["min"] = float(finite.min())
        stat["max"] = float(finite.max())
    else:
        old_mean = float(stat["mean"])
        delta = chunk_mean - old_mean
        stat["mean"] = old_mean + delta * count / new_count
        stat["_m2"] += chunk_m2 + delta * delta * old_count * count / new_count
        stat["min"] = min(float(stat["min"]), float(finite.min()))
        stat["max"] = max(float(stat["max"]), float(finite.max()))
    stat["finite_count"] = new_count


def finalize_stat(stat: Dict[str, Any], samples: List[np.ndarray]) -> Dict[str, Any]:
    result = dict(stat)
    count = result["finite_count"]
    result["std_population"] = math.sqrt(result["_m2"] / count) if count else None
    result.pop("_m2", None)
    sample = np.concatenate(samples) if samples else np.empty(0, dtype=np.float64)
    result["distribution_sample_count"] = int(sample.size)
    if sample.size:
        q = np.quantile(sample, [0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99])
        result["sample_quantiles"] = {
            "p01": float(q[0]), "p05": float(q[1]), "p25": float(q[2]),
            "p50": float(q[3]), "p75": float(q[4]), "p95": float(q[5]), "p99": float(q[6]),
        }
    else:
        result["sample_quantiles"] = None
    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only EDA of November 3 training rows only; validation and test are not read."
    )
    parser.add_argument("--dataset-root", required=True, type=Path, help="Read-only root containing the two date groups")
    parser.add_argument("--output-dir", required=True, type=Path, help="Project-owned output directory outside dataset-root")
    parser.add_argument("--chunksize", type=int, default=10000, help="Rows per Pandas chunk (default: 10000)")
    parser.add_argument("--validation-start", default="2018-11-03T15:55:00+00:00", help="Inclusive validation cutoff")
    parser.add_argument("--sample-rate-attack", type=float, default=0.0005, help="Row sample rate for approximate attack quantiles")
    parser.add_argument("--sample-rate-benign", type=float, default=0.20, help="Row sample rate for approximate benign quantiles")
    parser.add_argument("--seed", type=int, default=20261128, help="Deterministic distribution-sample seed")
    args = parser.parse_args()

    root = args.dataset_root.expanduser().resolve()
    output_dir = args.output_dir.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"dataset root is not a directory: {root}")
    if args.chunksize < 1:
        parser.error("--chunksize must be positive")
    if not (0 < args.sample_rate_attack <= 1 and 0 < args.sample_rate_benign <= 1):
        parser.error("sample rates must be greater than 0 and at most 1")
    try:
        cutoff = pd.Timestamp(args.validation_start)
        if cutoff.tzinfo is None:
            cutoff = cutoff.tz_localize("UTC")
        else:
            cutoff = cutoff.tz_convert("UTC")
    except Exception as exc:
        parser.error(f"invalid --validation-start: {exc}")
    if is_inside(output_dir, root):
        parser.error("output directory must be outside dataset-root to protect source files")

    files = sorted(
        path for path in root.rglob("*.csv")
        if path.is_file() and path.relative_to(root).as_posix().startswith("CSV-03-11/03-11/")
    )
    if not files:
        parser.error(f"no November 3 CSV files found under {root}")
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "training_eda.json"
    csv_path = output_dir / "training_feature_summary.csv"
    if json_path.exists() or csv_path.exists():
        parser.error("refusing to overwrite training_eda.json or training_feature_summary.csv")

    file_summaries = []
    feature_stats: Dict[str, Dict[str, Dict[str, Any]]] = {}
    quantile_samples: Dict[str, Dict[str, List[np.ndarray]]] = {}
    raw_label_counts: Counter = Counter()
    total_train_rows = 0
    train_benign_rows = 0
    train_attack_rows = 0
    missing_or_invalid_timestamp_rows = 0
    date_mismatch_rows = 0
    unresolved_label_rows = 0
    feature_columns: List[str] = []
    errors = []
    rng = np.random.default_rng(args.seed)

    for file_number, path in enumerate(files, start=1):
        relative = path.relative_to(root).as_posix()
        print(f"[{file_number}/{len(files)}] EDA on training rows in {relative}", flush=True)
        header = list(pd.read_csv(
            path, nrows=0, dtype=str, keep_default_na=False, na_filter=False,
            on_bad_lines="error", encoding_errors="replace",
        ).columns)
        timestamp_column = resolve_column(header, TIMESTAMP_COLUMNS)
        label_column = resolve_column(header, LABEL_COLUMNS)
        if timestamp_column is None or label_column is None:
            message = "Timestamp or Label column missing"
            errors.append({"relative_path": relative, "error": message})
            file_summaries.append({"relative_path": relative, "status": "error", "error": message})
            continue
        if not feature_columns:
            feature_columns = [column for column in header if is_metadata_column(column) is None]
            for column in feature_columns:
                feature_stats[column] = {"BENIGN": new_stat(), "ATTACK": new_stat()}
                quantile_samples[column] = {"BENIGN": [], "ATTACK": []}

        file_rows = 0
        file_train_rows = 0
        file_benign_rows = 0
        file_attack_rows = 0
        file_unassigned_bad_time = 0
        file_date_mismatch = 0
        file_unresolved_labels = 0

        reader = pd.read_csv(
            path, chunksize=args.chunksize, dtype=str, keep_default_na=False,
            na_filter=False, on_bad_lines="error", encoding_errors="replace",
        )
        for chunk in reader:
            file_rows += int(len(chunk))
            raw_time = chunk[timestamp_column].astype("string").str.strip()
            missing_time = raw_time.isna() | raw_time.str.lower().isin(MISSING_TOKENS)
            present_time = raw_time[~missing_time]
            numeric_looking = present_time.str.fullmatch(r"[+-]?\d+(?:\.\d+)?", na=False)
            candidates = present_time[~numeric_looking]
            parsed = pd.to_datetime(candidates, errors="coerce", utc=True, infer_datetime_format=True)
            parsed_aligned = pd.Series(pd.NaT, index=chunk.index, dtype="datetime64[ns, UTC]")
            parsed_aligned.loc[parsed.index] = parsed
            valid_time = parsed_aligned.notna()
            actual_date = parsed_aligned.dt.strftime("%Y-%m-%d")
            date_mismatch = valid_time & actual_date.ne("2018-11-03")
            valid_train_time = valid_time & ~date_mismatch & (parsed_aligned < cutoff)
            file_unassigned_bad_time += int((~valid_time).sum())
            file_date_mismatch += int(date_mismatch.sum())
            file_train_rows += int(valid_train_time.sum())
            if not bool(valid_train_time.any()):
                continue

            train = chunk.loc[valid_train_time]
            raw_label = train[label_column].astype("string").str.strip()
            missing_label = raw_label.isna() | raw_label.str.lower().isin(MISSING_TOKENS)
            labels = raw_label.mask(missing_label, "<EMPTY>")
            known = labels.isin(OBSERVED_LABELS)
            benign_mask = labels.eq("BENIGN") & known
            attack_mask = labels.ne("BENIGN") & known
            unresolved_mask = ~known
            file_benign_rows += int(benign_mask.sum())
            file_attack_rows += int(attack_mask.sum())
            file_unresolved_labels += int(unresolved_mask.sum())
            train_benign_rows += int(benign_mask.sum())
            train_attack_rows += int(attack_mask.sum())
            unresolved_label_rows += int(unresolved_mask.sum())
            total_train_rows += int(valid_train_time.sum())
            raw_label_counts.update(labels.value_counts(dropna=False).to_dict())

            # Stratified random row samples are used only for approximate quantiles.
            random_values = rng.random(len(train))
            benign_sample = benign_mask.to_numpy() & (random_values < args.sample_rate_benign)
            attack_sample = attack_mask.to_numpy() & (random_values < args.sample_rate_attack)
            for column in feature_columns:
                raw = train[column]
                for class_name, class_mask, sample_mask in (
                    ("BENIGN", benign_mask, benign_sample), ("ATTACK", attack_mask, attack_sample)
                ):
                    class_values = raw.loc[class_mask.index[class_mask.to_numpy()]]
                    merge_numeric(feature_stats[column][class_name], class_values)
                    if bool(sample_mask.any()):
                        sampled_raw = raw.iloc[np.flatnonzero(sample_mask)]
                        cleaned = sampled_raw.astype("string").str.strip()
                        missing = cleaned.isna() | cleaned.str.lower().isin(MISSING_TOKENS)
                        numeric = pd.to_numeric(cleaned.mask(missing), errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
                        finite = numeric[np.isfinite(numeric)]
                        if finite.size:
                            quantile_samples[column][class_name].append(finite)

        file_summaries.append({
            "relative_path": relative,
            "status": "ok",
            "rows_scanned": file_rows,
            "train_rows": file_train_rows,
            "train_benign_rows": file_benign_rows,
            "train_attack_rows": file_attack_rows,
            "unresolved_label_rows_in_train": file_unresolved_labels,
            "missing_or_invalid_timestamp_rows": file_unassigned_bad_time,
            "timestamp_date_mismatch_rows": file_date_mismatch,
        })
        missing_or_invalid_timestamp_rows += file_unassigned_bad_time
        date_mismatch_rows += file_date_mismatch

    finalized_features: Dict[str, Any] = {}
    csv_rows = []
    for column in feature_columns:
        finalized_features[column] = {}
        for class_name in ("BENIGN", "ATTACK"):
            result = finalize_stat(feature_stats[column][class_name], quantile_samples[column][class_name])
            finalized_features[column][class_name] = result
            csv_rows.append({
                "feature": column,
                "class": class_name,
                "rows": result["rows"],
                "missing_count": result["missing_count"],
                "numeric_count": result["numeric_count"],
                "non_numeric_count": result["non_numeric_count"],
                "infinite_count": result["infinite_count"],
                "finite_count": result["finite_count"],
                "negative_finite_count": result["negative_finite_count"],
                "zero_finite_count": result["zero_finite_count"],
                "mean": result["mean"],
                "std_population": result["std_population"],
                "min": result["min"],
                "max": result["max"],
                "distribution_sample_count": result["distribution_sample_count"],
                "sample_quantiles_json": json.dumps(result["sample_quantiles"], ensure_ascii=False),
            })

    metadata_columns = {column: is_metadata_column(column) for column in header}
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_root": str(root),
        "files_discovered_for_nov03_group": len(files),
        "files_successfully_scanned": sum(1 for item in file_summaries if item.get("status") == "ok"),
        "chunksize_rows": args.chunksize,
        "training_partition_rule": "CSV-03-11/03-11 rows with timestamp date 2018-11-03 and timestamp < cutoff",
        "training_cutoff_utc_inclusive_for_validation": cutoff.isoformat(),
        "training_rows": total_train_rows,
        "training_benign_rows": train_benign_rows,
        "training_attack_rows": train_attack_rows,
        "training_unresolved_label_rows": unresolved_label_rows,
        "expected_from_split_audit": {
            "rows": EXPECTED_TRAIN_ROWS,
            "benign_rows": EXPECTED_TRAIN_BENIGN,
            "attack_rows": EXPECTED_TRAIN_ATTACK,
        },
        "counts_match_split_audit": {
            "rows": total_train_rows == EXPECTED_TRAIN_ROWS,
            "benign_rows": train_benign_rows == EXPECTED_TRAIN_BENIGN,
            "attack_rows": train_attack_rows == EXPECTED_TRAIN_ATTACK,
        },
        "missing_or_invalid_timestamp_rows_in_scanned_files": missing_or_invalid_timestamp_rows,
        "timestamp_date_mismatch_rows_in_scanned_files": date_mismatch_rows,
        "raw_label_counts_in_training": dict(sorted(raw_label_counts.items())),
        "analysis_sample": {
            "seed": args.seed,
            "attack_row_probability": args.sample_rate_attack,
            "benign_row_probability": args.sample_rate_benign,
            "purpose": "Approximate class-conditional quantiles only; exact counts, means, extrema, missingness and infinite counts stream across all training rows.",
        },
        "metadata_columns_excluded_from_candidate_feature_stats": metadata_columns,
        "feature_statistics": finalized_features,
        "files": file_summaries,
        "validation_rows_used_in_feature_statistics": False,
        "test_rows_read": False,
        "source_files_modified": False,
        "cleaned_or_transformed_dataset_written": False,
        "limitations": [
            "Source timestamps have no explicit offset; the parser interprets naive timestamps as UTC.",
            "This is a numerical quality/distribution profile, not a final feature allowlist or cleaning pipeline.",
            "The distribution quantiles are estimated from deterministic-seed stratified row samples; other displayed numeric summaries use all training rows.",
            "The known metadata exclusion list removes Flow ID, source/destination IP, timestamp, Label, and Unnamed index columns from feature statistics; ports and protocol remain candidates for review.",
            "Validation and test rows are not read, preserving them for model selection and final evaluation respectively.",
        ],
    }
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        fields = list(csv_rows[0].keys()) if csv_rows else [
            "feature", "class", "rows", "missing_count", "numeric_count", "non_numeric_count",
            "infinite_count", "finite_count", "negative_finite_count", "zero_finite_count",
            "mean", "std_population", "min", "max", "distribution_sample_count", "sample_quantiles_json",
        ]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(csv_rows)

    print(f"Wrote {json_path}", flush=True)
    print(f"Wrote {csv_path}", flush=True)
    print(f"Training rows: {total_train_rows}; BENIGN={train_benign_rows}; ATTACK={train_attack_rows}; unresolved labels={unresolved_label_rows}", flush=True)
    print("Validation rows were excluded from feature statistics; December 1 test files were not opened. Source CSVs were not modified.", flush=True)
    counts_ok = total_train_rows == EXPECTED_TRAIN_ROWS and train_benign_rows == EXPECTED_TRAIN_BENIGN and train_attack_rows == EXPECTED_TRAIN_ATTACK
    return 0 if (
        counts_ok and unresolved_label_rows == 0 and missing_or_invalid_timestamp_rows == 0
        and date_mismatch_rows == 0 and not errors
        and all(item.get("status") == "ok" for item in file_summaries)
    ) else 2


if __name__ == "__main__":
    sys.exit(main())
