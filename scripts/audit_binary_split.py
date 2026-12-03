#!/usr/bin/env python3
"""Read-only audit of the provisional binary date/time split assignments.

This script streams source CSVs and reports row/label counts for train,
validation, and test. It does not copy, transform, or modify source rows.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Sequence, Set

import pandas as pd


TIMESTAMP_COLUMNS = {"timestamp", "flow start time", "flow start timestamp"}
LABEL_COLUMNS = {"label"}
MISSING_TOKENS = {"", "na", "n/a", "nan", "null", "none"}
OBSERVED_LABELS = {
    "BENIGN", "DrDoS_DNS", "DrDoS_LDAP", "DrDoS_MSSQL", "DrDoS_NetBIOS",
    "DrDoS_NTP", "DrDoS_SNMP", "DrDoS_SSDP", "DrDoS_UDP", "LDAP", "MSSQL",
    "NetBIOS", "Portmap", "Syn", "TFTP", "UDP", "UDP-lag", "UDPLag", "WebDDoS",
}
DATE_GROUPS = {
    "CSV-03-11/03-11": ("2018-11-03", "train_validation"),
    "CSV-01-12/01-12": ("2018-12-01", "test"),
}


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


def counter_add(target: Counter, values: Counter) -> None:
    target.update(values)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit train/validation/test row assignments without writing split datasets."
    )
    parser.add_argument("--dataset-root", required=True, type=Path, help="Read-only root containing the two date groups")
    parser.add_argument("--output-dir", required=True, type=Path, help="Project-owned output directory outside dataset-root")
    parser.add_argument("--chunksize", type=int, default=50000, help="Rows per Pandas chunk (default: 50000)")
    parser.add_argument(
        "--validation-start", default="2018-11-03T15:55:00+00:00",
        help="Inclusive validation boundary in ISO-8601 form (default: 2018-11-03T15:55:00+00:00)",
    )
    args = parser.parse_args()

    root = args.dataset_root.expanduser().resolve()
    output_dir = args.output_dir.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"dataset root is not a directory: {root}")
    if args.chunksize < 1:
        parser.error("--chunksize must be positive")
    if is_inside(output_dir, root):
        parser.error("output directory must be outside dataset-root to protect source files")
    try:
        validation_start = pd.Timestamp(args.validation_start)
        if validation_start.tzinfo is None:
            validation_start = validation_start.tz_localize("UTC")
        else:
            validation_start = validation_start.tz_convert("UTC")
    except Exception as exc:
        parser.error(f"invalid --validation-start: {exc}")

    files = sorted(path for path in root.rglob("*.csv") if path.is_file())
    if not files:
        parser.error(f"no CSV files found under {root}")
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "binary_split_audit.json"
    csv_path = output_dir / "binary_split_counts.csv"
    if json_path.exists() or csv_path.exists():
        parser.error("refusing to overwrite binary_split_audit.json or binary_split_counts.csv")

    aggregate: Dict[str, Dict[str, Any]] = {
        name: {
            "assigned_rows": 0,
            "benign_rows": 0,
            "attack_rows": 0,
            "unresolved_label_rows": 0,
            "raw_label_counts": Counter(),
        }
        for name in ("train", "validation", "test")
    }
    file_reports = []
    unassigned_total = Counter()
    output_records = []
    errors = []

    for file_number, path in enumerate(files, start=1):
        relative = path.relative_to(root).as_posix()
        matching_group = next((key for key in DATE_GROUPS if relative.startswith(key + "/")), None)
        if matching_group is None:
            date_expected = None
            role = "unknown"
        else:
            date_expected, role = DATE_GROUPS[matching_group]

        print(f"[{file_number}/{len(files)}] auditing {relative}", flush=True)
        header = list(pd.read_csv(
            path, nrows=0, dtype=str, keep_default_na=False, na_filter=False,
            on_bad_lines="error", encoding_errors="replace",
        ).columns)
        timestamp_column = resolve_column(header, TIMESTAMP_COLUMNS)
        label_column = resolve_column(header, LABEL_COLUMNS)
        if timestamp_column is None or label_column is None:
            errors.append({"relative_path": relative, "error": "Required Timestamp or Label column not found."})
            file_reports.append({"relative_path": relative, "status": "error"})
            continue

        file_report: Dict[str, Any] = {
            "relative_path": relative,
            "status": "ok",
            "date_group": matching_group,
            "expected_timestamp_date": date_expected,
            "rows": 0,
            "timestamp_missing_rows": 0,
            "timestamp_parse_failures": 0,
            "timestamp_date_mismatch_rows": 0,
            "unknown_group_rows": 0,
            "unassigned_missing_or_invalid_timestamp_rows": 0,
            "unassigned_date_mismatch_rows": 0,
            "unresolved_label_rows": 0,
            "splits": {
                name: {"assigned_rows": 0, "benign_rows": 0, "attack_rows": 0,
                       "unresolved_label_rows": 0, "raw_label_counts": Counter()}
                for name in ("train", "validation", "test")
            },
        }

        reader = pd.read_csv(
            path,
            usecols=[timestamp_column, label_column],
            chunksize=args.chunksize,
            dtype=str,
            keep_default_na=False,
            na_filter=False,
            on_bad_lines="error",
            encoding_errors="replace",
        )
        for chunk in reader:
            file_report["rows"] += int(len(chunk))
            raw_time = chunk[timestamp_column].astype("string").str.strip()
            raw_label = chunk[label_column].astype("string").str.strip()
            missing_time = raw_time.isna() | raw_time.str.lower().isin(MISSING_TOKENS)
            missing_label = raw_label.isna() | raw_label.str.lower().isin(MISSING_TOKENS)
            present_time = raw_time[~missing_time]
            numeric_looking = present_time.str.fullmatch(r"[+-]?\d+(?:\.\d+)?", na=False)
            candidates = present_time[~numeric_looking]
            parsed = pd.to_datetime(candidates, errors="coerce", utc=True, infer_datetime_format=True)
            parsed_aligned = pd.Series(pd.NaT, index=chunk.index, dtype="datetime64[ns, UTC]")
            parsed_aligned.loc[parsed.index] = parsed
            valid_time = parsed_aligned.notna()
            parse_failure = ~missing_time & ~valid_time
            actual_date = parsed_aligned.dt.strftime("%Y-%m-%d")
            date_mismatch = valid_time & (actual_date != date_expected) if date_expected else pd.Series(True, index=chunk.index)

            file_report["timestamp_missing_rows"] += int(missing_time.sum())
            file_report["timestamp_parse_failures"] += int(parse_failure.sum())
            file_report["timestamp_date_mismatch_rows"] += int(date_mismatch.sum())
            missing_label = raw_label.isna() | raw_label.str.lower().isin(MISSING_TOKENS)
            labels = raw_label.mask(missing_label, "<EMPTY>")
            known_label = labels.isin(OBSERVED_LABELS)
            file_report["unresolved_label_rows"] += int((~known_label).sum())

            if role == "unknown":
                file_report["unknown_group_rows"] += int(len(chunk))
                unassigned_total["unknown_group_rows"] += int(len(chunk))
                continue

            date_valid = valid_time & ~date_mismatch
            unassigned_bad_time = ~valid_time
            file_report["unassigned_missing_or_invalid_timestamp_rows"] += int(unassigned_bad_time.sum())
            file_report["unassigned_date_mismatch_rows"] += int(date_mismatch.sum())
            unassigned_total["missing_or_invalid_timestamp_rows"] += int(unassigned_bad_time.sum())
            unassigned_total["date_mismatch_rows"] += int(date_mismatch.sum())

            if role == "test":
                split_masks = {"test": date_valid}
            else:
                split_masks = {
                    "train": date_valid & (parsed_aligned < validation_start),
                    "validation": date_valid & (parsed_aligned >= validation_start),
                }

            for split_name, mask in split_masks.items():
                if not bool(mask.any()):
                    continue
                split_labels = labels.loc[mask]
                label_counts = Counter(split_labels.astype(str).value_counts(dropna=False).to_dict())
                split_record = file_report["splits"][split_name]
                split_record["assigned_rows"] += int(mask.sum())
                split_record["raw_label_counts"].update(label_counts)
                known_benign = mask & labels.eq("BENIGN")
                known_attack = mask & known_label & ~labels.eq("BENIGN")
                unresolved = mask & ~known_label
                split_record["benign_rows"] += int(known_benign.sum())
                split_record["attack_rows"] += int(known_attack.sum())
                split_record["unresolved_label_rows"] += int(unresolved.sum())
                aggregate[split_name]["assigned_rows"] += int(mask.sum())
                aggregate[split_name]["benign_rows"] += int(known_benign.sum())
                aggregate[split_name]["attack_rows"] += int(known_attack.sum())
                aggregate[split_name]["unresolved_label_rows"] += int(unresolved.sum())
                aggregate[split_name]["raw_label_counts"].update(label_counts)

        for split_name, split_summary in file_report["splits"].items():
            split_summary["raw_label_counts"] = dict(sorted(split_summary["raw_label_counts"].items()))
            output_records.append({
                "scope": relative,
                "split": split_name,
                **{key: split_summary[key] for key in (
                    "assigned_rows", "benign_rows", "attack_rows", "unresolved_label_rows"
                )},
                "raw_label_counts_json": json.dumps(split_summary["raw_label_counts"], ensure_ascii=False, sort_keys=True),
            })
        file_reports.append(file_report)

    for split_name in aggregate:
        aggregate[split_name]["raw_label_counts"] = dict(sorted(aggregate[split_name]["raw_label_counts"].items()))

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_root": str(root),
        "files_discovered": len(files),
        "files_successfully_scanned": sum(1 for item in file_reports if item.get("status") == "ok"),
        "chunksize_rows": args.chunksize,
        "validation_start_utc_inclusive": validation_start.isoformat(),
        "split_rules": {
            "train": "CSV-03-11/03-11 rows with parsed timestamp date 2018-11-03 and timestamp < validation_start",
            "validation": "CSV-03-11/03-11 rows with parsed timestamp date 2018-11-03 and timestamp >= validation_start",
            "test": "CSV-01-12/01-12 rows with parsed timestamp date 2018-12-01",
            "unassigned": "unknown path group, missing/unparseable timestamp, or timestamp date mismatch",
        },
        "binary_mapping": "observed trimmed BENIGN -> BENIGN; known observed non-empty labels -> ATTACK; missing/unrecognized labels -> unresolved",
        "source_timestamp_timezone_note": "Source timestamps have no explicit offset; current profile parses naive values as UTC. Confirm timezone metadata before interpreting wall-clock time.",
        "source_files_modified": False,
        "split_datasets_written": False,
        "splits": aggregate,
        "unassigned_rows": dict(sorted(unassigned_total.items())),
        "files": file_reports,
        "errors": errors,
        "limitations": [
            "This is a count and assignment audit only; no row data or split datasets are written.",
            "The validation tail has different natural class prevalence from training; validation/test are not rebalanced.",
            "The timestamp timezone is not explicit in the source files.",
            "Flow ID semantics and endpoint feature leakage remain separate preprocessing decisions.",
        ],
    }
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        fields = ["scope", "split", "assigned_rows", "benign_rows", "attack_rows", "unresolved_label_rows", "raw_label_counts_json"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(output_records)

    print(f"Wrote {json_path}", flush=True)
    print(f"Wrote {csv_path}", flush=True)
    for name, values in aggregate.items():
        print(f"{name}: rows={values['assigned_rows']} benign={values['benign_rows']} attack={values['attack_rows']} unresolved_labels={values['unresolved_label_rows']}", flush=True)
    print(f"Unassigned rows: {sum(unassigned_total.values())}", flush=True)
    print("Source CSV files were not modified; split datasets were not written.", flush=True)
    return 0 if not errors and all(item.get("status") == "ok" for item in file_reports) else 2


if __name__ == "__main__":
    sys.exit(main())
