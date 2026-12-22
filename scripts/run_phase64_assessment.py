#!/usr/bin/env python3
"""Run only a generated Phase 6.4 fixture, or assert that real execution is closed."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from datetime import timedelta
import json
from pathlib import Path
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ddos_detection_v2.data.containment import CONTAINMENT_POLICY_SHA256, fingerprint_intervals
from ddos_detection_v2.data.phase64_assessment import collect_source, load_contract, write_json
from ddos_detection_v2.data.phase64_release import (
    CRITICAL_PATHS, FOLD_ID, SOURCE_FILES, authorization_binding, authorize, check_release,
)
from ddos_detection_v2.data.phase64_runtime import FIXTURE_MARKER, register_generated_fixture

ATTACK_LABELS = ("LDAP", "MSSQL", "NetBIOS", "Portmap")


def generate_fixture(root: Path, rows: int) -> dict:
    """Write fixture and compute its support reference from predetermined cases."""
    if not 7 <= rows <= 260_000:
        raise ValueError("synthetic fixture requires 7 to 260000 rows")
    root = root.resolve()
    if not root.is_relative_to(Path(tempfile.gettempdir()).resolve()):
        raise ValueError("generated fixture must be under the temporary directory")
    config, plan, _, _, _ = load_contract()
    source = root / "CSV-03-11" / "03-11"
    source.mkdir(parents=True)
    write_json(root / ".phase64_synthetic_fixture.json", FIXTURE_MARKER)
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
                row = {name: str(((i * 131 + j * 977) % 100_003) / 100)
                       for j, name in enumerate(headers)}
                row.update({"Timestamp": timestamp.isoformat(), "Flow Duration": str(duration), "Label": label})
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
    register_generated_fixture(root, [source / name for name in SOURCE_FILES])
    return {"reference_id": "phase64_generated_fixture", "fold_id": FOLD_ID, "partitions": partitions}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--assert-real-disabled", action="store_true")
    group.add_argument("--real-data", action="store_true")
    group.add_argument("--synthetic", action="store_true")
    group.add_argument("--draft-authorization", action="store_true")
    group.add_argument("--validate-authorization", action="store_true")
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--rows", type=int, default=20_000)
    parser.add_argument("--chunk-size", type=int, default=20_000)
    parser.add_argument("--dataset-root", type=Path)
    parser.add_argument("--authorization-file", type=Path)
    parser.add_argument("--release-archive", type=Path)
    parser.add_argument("--reviewed-commit")
    parser.add_argument("--release-receipt", type=Path)
    args = parser.parse_args(argv)
    authorization_mode = args.real_data or args.draft_authorization or args.validate_authorization
    if bool(args.release_receipt) != args.draft_authorization:
        parser.error("--release-receipt is required only with --draft-authorization")
    context_given = any(value is not None for value in (
        args.dataset_root, args.authorization_file, args.release_archive, args.reviewed_commit))
    if not authorization_mode and context_given:
        parser.error("synthetic and gate-assert modes do not accept dataset or authorization parameters")
    if authorization_mode or args.assert_real_disabled:
        from ddos_detection_v2.data.phase64_release import REAL_DATA_EXECUTION_ENABLED
        if not REAL_DATA_EXECUTION_ENABLED:
            print("Phase 6.4 real-data gate CLOSED")
            return 3 if authorization_mode else 0
        if args.assert_real_disabled:
            raise RuntimeError("Phase 6.4 real-data gate is open")
        _, plan, _, _, _ = load_contract()
        context = dict(authorization_file=args.authorization_file, code_root=ROOT, archive_path=args.release_archive,
                       commit=args.reviewed_commit, dataset_root=args.dataset_root, output_dir=args.output_dir,
                       chunk_size=args.chunk_size, interval_sha=fingerprint_intervals(plan),
                       containment_sha=CONTAINMENT_POLICY_SHA256)
        if args.draft_authorization:
            binding = authorization_binding(**context)
            receipt = json.loads(args.release_receipt.read_bytes())
            identity = check_release(ROOT, args.release_archive, args.reviewed_commit, {
                "release_id": receipt["release_id"], "reviewed_commit_sha": receipt["source_commit_sha"],
                "release_archive_sha256": receipt["archive_sha256"],
                "release_manifest_sha256": receipt["manifest_sha256"],
                "release_file_index_sha256": receipt["checksum_file_sha256"],
            })
            print(json.dumps({
                **binding, "owner_approved": False, "authorization_id": "", "reviewed_by": "",
                "decision_reference": "", "reviewed_at_utc": "",
                "release_archive_sha256": identity["archive_sha256"],
                "release_manifest_sha256": identity["manifest_sha256"],
                "release_file_index_sha256": identity["checksum_file_sha256"],
                **{key: identity[key] for key in CRITICAL_PATHS},
            }, indent=2))
            return 0
        _, approval = authorize(**context)
        if args.validate_authorization:
            print(f"PHASE64_AUTHORIZATION_VALID={approval['authorization_id']}")
            return 0
        collect_source(args.dataset_root, args.output_dir, chunk_size=args.chunk_size,
                       authorization_file=args.authorization_file, archive_path=args.release_archive,
                       commit=args.reviewed_commit, approved_record_sha256=approval["record_sha256"])
        return 0
    if args.output_dir is None:
        parser.error("--output-dir is required in synthetic mode")
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="phase64-generated-") as temp:
        fixture = Path(temp) / "source"
        expected = generate_fixture(fixture, args.rows)
        generation = time.perf_counter() - started
        metrics = collect_source(fixture, args.output_dir, synthetic_fixture=True, chunk_size=args.chunk_size,
                                 synthetic_reference=expected)
    print(f"Synthetic rows={args.rows} fixture_seconds={generation:.3f} "
          f"elapsed_seconds={time.perf_counter() - started:.3f} "
          f"collector_seconds={metrics['elapsed_before_provenance_seconds']:.3f} "
          f"peak_rss_bytes={metrics['peak_rss_bytes']} "
          f"peak_working_set_bytes={metrics['peak_working_set_bytes']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
