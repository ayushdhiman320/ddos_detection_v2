#!/usr/bin/env python3
"""Run only a generated Phase 6.4 fixture, or assert that real execution is closed."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from datetime import timedelta
from pathlib import Path
import sys
import tempfile
import time

from benchmark_phase6_3_synthetic import SOURCE_FILES, feature_row, peak_rss_bytes

from ddos_detection_v2.data.phase64_assessment import FOLD_ID, collect_source, load_contract, write_json

ATTACK_LABELS = ("LDAP", "MSSQL", "NetBIOS", "Portmap")


def generate_fixture(root: Path, rows: int) -> dict:
    """Write fixture and compute its support reference from predetermined cases."""
    if not 7 <= rows <= 200_000:
        raise ValueError("synthetic fixture requires 7 to 200000 rows")
    config, plan, _, _, _ = load_contract()
    source = root / "CSV-03-11" / "03-11"
    source.mkdir(parents=True)
    write_json(root / ".phase6_synthetic_fixture.json",
               {"schema": "phase6-synthetic-fixture-v1", "source_files": sorted(SOURCE_FILES)})
    headers = list(dict.fromkeys(config["metadata_columns"] + config["feature_allowlist"] + config["excluded_features"]))
    fit, fit_end = plan.inner_fit_intervals[0]
    val, val_end = plan.inner_validation_intervals[0]
    embargo, _ = plan.embargo_intervals[0]
    # Labels below identify expected routing from the constructed timestamps.
    cases = [
        (fit + timedelta(minutes=3), 10, "inner_fit", True),
        (fit + timedelta(minutes=4), 1000, "inner_fit", True),
        (fit, 0, "inner_fit", True),
        (fit_end - timedelta(microseconds=1), 1, "inner_fit", False),
        (val + timedelta(minutes=3), 10, "inner_validation", True),
        (embargo, 0, "embargo", False),
        (plan.outer_cutoff_utc + timedelta(minutes=2), 10, "outer_validation", False),
        (val_end, 0, "excluded", False),
    ]
    expected: dict[str, Counter] = {}
    i = 0
    for index, name in enumerate(SOURCE_FILES):
        with (source / name).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=headers)
            writer.writeheader()
            for _ in range(rows // 7 + int(index < rows % 7)):
                choice = (0, 1, 0, 1, 2, 3, 4, 5, 6, 7)[i % 10]
                timestamp, duration, part, eligible = cases[choice]
                # Cap fixture BENIGN count for the census guard even at the workload limit.
                label = "BENIGN" if (i // 10) % 20 == 0 else ATTACK_LABELS[(i // 7) % len(ATTACK_LABELS)]
                row = feature_row(i, headers, config, timestamp.isoformat(), duration, label)
                row.update({"Total Fwd Packets": str(i % 43), "Total Backward Packets": str(i % 37),
                            "Total Length of Bwd Packets": str((i % 37) * (i % 67)),
                            "Total Length of Fwd Packets": str((i % 43) * (i % 79))})
                if i % 97 == 0:
                    row["Bwd Packet Length Mean"] = "inf"
                if i % 109 == 0:
                    row["Flow IAT Mean"] = "0"
                if i % 131 == 0:
                    row["Total Fwd Packets"] = "1.5"
                writer.writerow(row)
                counts = expected.setdefault(part, Counter())
                counts["assigned"] += 1
                if eligible:
                    counts["eligible"] += 1
                    counts["BENIGN" if label == "BENIGN" else "ATTACK"] += 1
                    if label != "BENIGN":
                        counts[f"attack:{label}"] += 1
                i += 1
    partitions = {}
    for partition, counts in expected.items():
        partitions[partition] = {
            "assigned_rows": counts["assigned"], "eligible_rows": counts["eligible"],
            "excluded_rows": counts["assigned"] - counts["eligible"],
            "eligible_binary_class_rows": {key: counts[key] for key in ("BENIGN", "ATTACK") if counts[key]},
            "eligible_raw_attack_label_rows": {key[7:]: val for key, val in counts.items() if key.startswith("attack:")},
        }
    return {"reference_id": "phase64_generated_fixture", "fold_id": FOLD_ID, "partitions": partitions}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--assert-real-disabled", action="store_true")
    group.add_argument("--real-data", action="store_true")
    group.add_argument("--synthetic", action="store_true")
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--rows", type=int, default=20_000)
    parser.add_argument("--chunk-size", type=int, default=20_000)
    args = parser.parse_args(argv)
    if args.real_data or args.assert_real_disabled:
        try:
            collect_source(None, None)
        except PermissionError:
            print("Phase 6.4 real-data gate CLOSED")
            return 3 if args.real_data else 0
        raise RuntimeError("real-data guard did not refuse before path access")
    if args.output_dir is None:
        parser.error("--output-dir is required in synthetic mode")
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="phase64-generated-") as temp:
        fixture = Path(temp) / "source"
        expected = generate_fixture(fixture, args.rows)
        generation = time.perf_counter() - started
        metrics = collect_source(fixture, args.output_dir, synthetic_fixture=True, chunk_size=args.chunk_size,
                                 synthetic_reference=expected, peak_memory=peak_rss_bytes)
    print(f"Synthetic rows={args.rows} fixture_seconds={generation:.3f} "
          f"elapsed_seconds={time.perf_counter() - started:.3f} "
          f"collector_seconds={metrics['elapsed_before_provenance_seconds']:.3f} "
          f"peak_rss_bytes={metrics['peak_rss_bytes']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
