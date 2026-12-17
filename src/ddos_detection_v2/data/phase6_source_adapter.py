"""One-pass Protocol A Fold 1/Fold 2 source adapter for Phase 6.3.

Both the command-line runner and this source adapter reload and validate the
private run authorization. Synthetic fixtures use a separate temporary-root
marker path and cannot opt into the real dataset execution context.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import tempfile
from pathlib import Path
from typing import Any, Callable

from .config import load_config
from .phase6_authorization import authorize_real_audit_from_file
from .phase6_statistics import (Phase6AuditCollector, Phase6AuditError,
    load_verified_phase5_medians, preflight_phase5_artifact_identity)
from .partitions import PartitionPlan, validate_fold_collection
from .pipeline import PipelineInputError, iter_prepared_rows_multi_fold, schema_fingerprint, source_files

PROJECT_ROOT = Path(__file__).resolve().parents[3]
FOLD_IDS = ("coverage_priority_3fold-fold-1", "coverage_priority_3fold-fold-2")
SOURCE_DIRECTORY = "CSV-03-11/03-11"
EXPECTED_NOVEMBER_SOURCE_ROWS = 20_364_525
EXPECTED_INNER_FIT_ROWS = {FOLD_IDS[0]: 5_144, FOLD_IDS[1]: 6_473_810}
# Reviewed Phase 5 report whose assigned/eligible/excluded raw-label rows enrich
# the frozen JSON support references (which otherwise omit some exclusion splits).
SUPPORT_REPORT_SHA256 = "6fc6c7bfd7b1a767acb40cc16311cdef0a0cf1e78457015294baa0e2183882d3"


class Phase6SourceAdapterError(RuntimeError):
    """Source inventory, stability, or aggregate acceptance failed."""


def _read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise Phase6SourceAdapterError(f"expected a JSON object at {path}")
    return value


def _load_plans(project_root: Path) -> dict[str, PartitionPlan]:
    directory = project_root / "configs/splits/approved_frozen"
    plans = {}
    manifests = []
    for fold_number, fold_id in ((1, FOLD_IDS[0]), (2, FOLD_IDS[1])):
        matches = list(directory.glob(f"protocol_a_binary_coverage_priority_3fold_fold_{fold_number}_*.approved_frozen.json"))
        if len(matches) != 1:
            raise Phase6SourceAdapterError(f"expected one frozen manifest for Fold {fold_number}")
        manifest = _read_json(matches[0])
        manifests.append(manifest)
        plan = PartitionPlan.from_dict(manifest)
        if plan.fold_id != fold_id or manifest.get("decision_id") != "D040":
            raise Phase6SourceAdapterError(f"Fold {fold_number} manifest identity changed")
        plans[fold_id] = plan
    if any(plan.protocol_id != "protocol_a_binary" for plan in plans.values()):
        raise Phase6SourceAdapterError("source adapter accepts Protocol A binary only")
    try:
        validate_fold_collection(manifests)
    except ValueError as exc:
        raise Phase6SourceAdapterError(f"frozen Fold 1/Fold 2 plans failed collection validation: {exc}") from exc
    return plans


def _load_references(project_root: Path) -> dict[str, dict[str, Any]]:
    directory = project_root / "configs/splits"
    references = {}
    for fold_number, fold_id in ((1, FOLD_IDS[0]), (2, FOLD_IDS[1])):
        path = directory / f"protocol_a_binary_fold{fold_number}_audit_reference_v1.json"
        reference = _read_json(path)
        if reference.get("fold_id") != fold_id or not reference.get("reference_id"):
            raise Phase6SourceAdapterError(f"Fold {fold_number} support reference identity changed")
        references[fold_id] = reference
    source_lists = [set(value.get("source_files", [])) for value in references.values()]
    if not source_lists[0] or source_lists[0] != source_lists[1] or len(source_lists[0]) != 7:
        raise Phase6SourceAdapterError("independent fold references do not agree on the seven-file source allowlist")
    report_name = references[FOLD_IDS[0]].get("source_report")
    if not isinstance(report_name, str) or Path(report_name).is_absolute() or ".." in Path(report_name).parts:
        raise Phase6SourceAdapterError("support reference source-report path is unsafe")
    report_path = project_root / report_name
    raw_report = report_path.read_bytes()
    report_sha256 = hashlib.sha256(raw_report).hexdigest()
    if report_sha256 != SUPPORT_REPORT_SHA256:
        raise Phase6SourceAdapterError("independent support report checksum differs from the reviewed Phase 5 source")
    by_fold_partition: dict[tuple[str, str], dict[str, dict[str, int]]] = {}
    with report_path.open("r", encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row.get("fold_id") not in FOLD_IDS or row.get("population_role") != "model_fit_validation":
                continue
            fold_id, partition = row["fold_id"], row["partition"]
            if partition not in {"inner_fit", "inner_validation"}:
                continue
            key = (fold_id, partition)
            supports = by_fold_partition.setdefault(key, {"binary_before": {}, "binary_after": {},
                "raw_before": {}, "raw_after": {}})
            if row["support_type"] == "binary":
                target_before, target_after = supports["binary_before"], supports["binary_after"]
            elif row["support_type"] == "raw_attack":
                target_before, target_after = supports["raw_before"], supports["raw_after"]
            else:
                raise Phase6SourceAdapterError("support-before-after report contains an unknown support type")
            label = row["label"]
            if label in target_before:
                raise Phase6SourceAdapterError(f"duplicate independent support row: {key} {row['support_type']} {label}")
            target_before[label], target_after[label] = int(row["before_rows"]), int(row["after_rows"])
    for fold_id, reference in references.items():
        for partition, expected in reference["partitions"].items():
            measured = by_fold_partition.get((fold_id, partition))
            if not measured or not {"BENIGN", "ATTACK"}.issubset(measured["binary_before"]):
                raise Phase6SourceAdapterError(f"independent support report is incomplete for {fold_id}/{partition}")
            binary_before, binary_after = measured["binary_before"], measured["binary_after"]
            raw_before, raw_after = measured["raw_before"], measured["raw_after"]
            excluded_binary = {name: binary_before[name] - binary_after[name] for name in binary_before}
            excluded_raw = {name: raw_before[name] - raw_after[name] for name in raw_before}
            if any(value < 0 for value in (*excluded_binary.values(), *excluded_raw.values())):
                raise Phase6SourceAdapterError("independent support report has after counts greater than before counts")
            assigned_raw = {"BENIGN": binary_before["BENIGN"], **raw_before}
            eligible_raw = {"BENIGN": binary_after["BENIGN"], **raw_after}
            excluded_raw_full = {"BENIGN": excluded_binary["BENIGN"], **excluded_raw}
            expected_checks = {
                "assigned_rows": sum(binary_before.values()),
                "eligible_rows": sum(binary_after.values()),
                "excluded_rows": sum(excluded_binary.values()),
                "eligible_binary_class_rows": binary_after,
                "eligible_raw_attack_label_rows": {name: count for name, count in raw_after.items() if count > 0},
            }
            for key, actual in expected_checks.items():
                if expected.get(key) != actual:
                    raise Phase6SourceAdapterError(f"JSON/CSV support references disagree for {fold_id}/{partition}.{key}")
            expected.update({
                "assigned_binary_class_rows": binary_before,
                "assigned_raw_label_rows": assigned_raw,
                "eligible_raw_label_rows": eligible_raw,
                "excluded_binary_class_rows": excluded_binary,
                "excluded_raw_label_rows": excluded_raw_full,
            })
        reference["source_report_sha256"] = report_sha256
    return references


def _approved_source_paths(dataset_root: Path, config: dict[str, Any],
                           references: dict[str, dict[str, Any]]) -> list[Path]:
    paths = source_files(dataset_root, config)
    expected_names = set(references[FOLD_IDS[0]]["source_files"])
    expected_relative = {f"{SOURCE_DIRECTORY}/{name}" for name in expected_names}
    observed_relative = {path.relative_to(dataset_root.resolve()).as_posix() for path in paths}
    if observed_relative != expected_relative:
        raise Phase6SourceAdapterError(
            f"source inventory differs from the frozen seven-file allowlist; expected {sorted(expected_relative)}, observed {sorted(observed_relative)}")
    if any(path.parent.relative_to(dataset_root.resolve()).as_posix() != SOURCE_DIRECTORY for path in paths):
        raise Phase6SourceAdapterError("a source CSV is outside the approved November capture directory")
    return paths


def _snapshot(paths: list[Path], root: Path) -> dict[str, dict[str, int]]:
    result = {}
    for path in paths:
        stat = path.stat()
        result[path.relative_to(root).as_posix()] = {"size_bytes": stat.st_size, "mtime_ns": stat.st_mtime_ns}
    return dict(sorted(result.items()))


def _require_synthetic_fixture_root(dataset_root: str | Path) -> Path:
    """Permit only marked generated fixtures rooted inside the OS temp area."""
    root = Path(dataset_root).resolve(strict=True)
    temp_root = Path(tempfile.gettempdir()).resolve(strict=True)
    try:
        root.relative_to(temp_root)
    except ValueError as exc:
        raise Phase6SourceAdapterError("synthetic mode is restricted to generated fixtures under the temporary directory") from exc
    marker = root / ".phase6_synthetic_fixture.json"
    try:
        payload = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Phase6SourceAdapterError("synthetic source root lacks its fixture marker") from exc
    expected = {"schema": "phase6-synthetic-fixture-v1",
                "source_files": sorted(["LDAP.csv", "MSSQL.csv", "NetBIOS.csv", "Portmap.csv", "Syn.csv", "UDP.csv", "UDPLag.csv"])}
    if payload != expected:
        raise Phase6SourceAdapterError("synthetic source fixture marker is invalid")
    return root


def _collect_fold_pair(dataset_root: Path, config: dict[str, Any], plans: dict[str, PartitionPlan],
                       references: dict[str, dict[str, Any]], *, chunk_size: int,
                       medians: dict[str, float] | None = None, artifact_identity: dict[str, Any] | None = None,
                       fold2_artifact_path: str | Path | None = None,
                       initial_snapshot: dict[str, dict[str, int]] | None = None,
                       source_schema_sha256: str = "",
                       synthetic_fixture: bool = False,
                       authorization_file: str | Path | None = None,
                       release_archive_path: str | Path | None = None,
                       release_id: str | None = None,
                       reviewed_commit_sha: str | None = None,
                       project_root: str | Path = PROJECT_ROOT,
                       output_dir: str | Path | None = None,
                       progress_callback: Callable[[str, int, int, float], None] | None = None,
                       pipeline_timing_metrics: dict[str, float] | None = None,
                       collector_timing_metrics: dict[str, float] | None = None
                       ) -> tuple[dict[str, dict[str, Any]], int]:
    if synthetic_fixture:
        dataset_root = _require_synthetic_fixture_root(dataset_root)
    else:
        if not all((authorization_file, release_archive_path, release_id, reviewed_commit_sha,
                    output_dir, fold2_artifact_path)):
            raise Phase6SourceAdapterError("source collection requires a private authorization file and exact release context")
        authorize_real_audit_from_file(authorization_file=authorization_file, dataset_root=dataset_root,
            artifact_path=fold2_artifact_path,
            output_dir=output_dir, release_archive_path=release_archive_path, code_root=project_root,
            expected_release_id=release_id, expected_commit_sha=reviewed_commit_sha)
    if set(plans) != set(FOLD_IDS) or set(references) != set(FOLD_IDS):
        raise Phase6SourceAdapterError("the source adapter requires exactly frozen Fold 1 and Fold 2")
    for fold_id in FOLD_IDS:
        plan, reference = plans[fold_id], references[fold_id]
        if reference.get("manifest_id") not in (None, plan.manifest_id):
            raise Phase6SourceAdapterError(f"support reference manifest ID mismatch for {fold_id}")
        reference_intervals = reference.get("split_intervals_sha256")
        if reference_intervals is not None:
            from .containment import fingerprint_intervals
            if reference_intervals != fingerprint_intervals(plan):
                raise Phase6SourceAdapterError(f"support reference interval fingerprint mismatch for {fold_id}")
    paths = _approved_source_paths(dataset_root, config, references)
    before = initial_snapshot or _snapshot(paths, dataset_root.resolve())
    if _snapshot(paths, dataset_root.resolve()) != before:
        raise Phase6SourceAdapterError("source file size/mtime changed before row traversal began")
    collectors = {
        fold_id: Phase6AuditCollector(plan=plans[fold_id], feature_order=config["feature_allowlist"],
            config=config, synthetic_only=synthetic_fixture, profile_metrics=collector_timing_metrics)
        for fold_id in FOLD_IDS
    }
    traversed = 0
    source_stream_started = __import__("time").perf_counter()
    try:
        for rows_by_fold in iter_prepared_rows_multi_fold(
                dataset_root, config, [plans[fold_id] for fold_id in FOLD_IDS],
                chunk_size=chunk_size, progress_callback=progress_callback,
                timing_metrics=pipeline_timing_metrics):
            traversed += 1
            for fold_id in FOLD_IDS:
                row = rows_by_fold[fold_id]
                if synthetic_fixture:
                    row = type(row)(row.values, row.raw_label, row.target, row.partition,
                        row.cleaning_counts, {**row.metadata, "synthetic_fixture": True},
                        row.eligible, row.exclusion_reason, row.eligibility_policy_version)
                collectors[fold_id].observe(row)
    except (PipelineInputError, OSError, ValueError) as exc:
        raise Phase6SourceAdapterError(f"source traversal failed closed: {exc}") from exc
    source_stream_wall_seconds = __import__("time").perf_counter() - source_stream_started
    if collector_timing_metrics is not None:
        collector_timing_metrics["source_stream_wall_seconds"] = source_stream_wall_seconds
    after = _snapshot(paths, dataset_root.resolve())
    if before != after:
        raise Phase6SourceAdapterError("source file size/mtime changed during the streaming audit")
    if traversed == 0:
        raise Phase6SourceAdapterError("no source data rows were traversed")

    reports = {}
    finalization_started = __import__("time").perf_counter()
    for fold_id in FOLD_IDS:
        is_fold2 = fold_id == FOLD_IDS[1]
        report = collectors[fold_id].finalize(
            medians=medians if is_fold2 else None,
            preprocessing_artifact_identity=artifact_identity if is_fold2 else None,
            support_reference=references[fold_id],
            require_complete_primary_audit=(not synthetic_fixture and is_fold2))
        if report["support_reference_check"].get("matched") is not True:
            raise Phase6SourceAdapterError(f"support reconciliation failed for {fold_id}")
        reports[fold_id] = report
    if collector_timing_metrics is not None:
        collector_timing_metrics["statistical_finalization_wall_seconds"] = (
            collector_timing_metrics.get("statistical_finalization_wall_seconds", 0.0)
            + __import__("time").perf_counter() - finalization_started)
    # A source record is traversed once. Fold populations are overlapping views
    # and deliberately remain separate; their counts must not be summed as unique rows.
    traversal = {"unique_source_records_traversed_once": traversed,
        "per_fold_population_rows": {fold_id: reports[fold_id]["all_rows"] for fold_id in FOLD_IDS},
        "fold_populations_are_overlapping": True,
        "do_not_sum_fold_rows_as_unique_source_records": True,
        "source_file_count": len(paths)}
    for report in reports.values():
        report["source_traversal"] = traversal
        report["source_file_snapshots"] = before
        report["source_schema_fingerprint_sha256"] = source_schema_sha256
        report["source_stability"] = "stable_before_after"
        report["production_audit_complete"] = not synthetic_fixture
    return reports, traversed


def write_fold12_aggregate_reports(reports: dict[str, dict[str, Any]], output_dir: str | Path,
                                   release_identity: dict[str, Any] | None = None) -> Path:
    """Write both accepted fold reports beneath one new aggregate-only run directory."""
    if set(reports) != set(FOLD_IDS) or any(report.get("production_audit_complete") is not True for report in reports.values()):
        raise Phase6SourceAdapterError("both fold reports must pass production support/stability gates before writing")
    target = Path(output_dir)
    if not re.fullmatch(r"phase6_audit_fold12_[A-Za-z0-9_-]+_\d{3}", target.name):
        raise Phase6SourceAdapterError("audit output must use a versioned immutable phase6_audit_fold12 run ID")
    target.mkdir(parents=True, exist_ok=False)
    from .phase6_statistics import write_aggregate_reports
    for index, fold_id in enumerate(FOLD_IDS, start=1):
        subdir = target / f"phase6_audit_fold{index}_001"
        write_aggregate_reports(reports[fold_id], subdir)
    traversal = reports[FOLD_IDS[0]]["source_traversal"]
    (target / "run_provenance.json").write_text(json.dumps({
        "run_id": target.name, "status": "production_aggregate_audit_complete",
        "source_stability": "stable_before_after", "source_traversal": traversal,
        "folds": {fold_id: {"manifest_id": reports[fold_id]["manifest_id"],
                    "support_reference": reports[fold_id]["support_reference_check"]}
                  for fold_id in FOLD_IDS},
        "private_row_samples_written": False,
        "December_source_accessed": False,
        "execution_release_identity": dict(release_identity) if release_identity is not None else None,
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return target


def run_protocol_a_fold12_source_audit(*, dataset_root: str | Path, output_dir: str | Path,
                                      fold2_artifact_path: str | Path, chunk_size: int = 20_000,
                                      project_root: str | Path = PROJECT_ROOT,
                                      authorization_file: str | Path | None = None,
                                      release_archive_path: str | Path | None = None,
                                      release_id: str | None = None,
                                      reviewed_commit_sha: str | None = None,
                                      synthetic_fixture: bool = False,
                                      progress_callback: Callable[[str, int, int, float], None] | None = None
                                      ) -> Path:
    """One-pass adapter; real execution reloads authorization at each source boundary."""
    if synthetic_fixture:
        source = _require_synthetic_fixture_root(dataset_root)
        authorization = None
        release_identity = None
    else:
        if not all((authorization_file, release_archive_path, release_id, reviewed_commit_sha)):
            raise Phase6SourceAdapterError("real source access requires a private authorization file and exact release context")
        authorization, release_identity = authorize_real_audit_from_file(
            authorization_file=authorization_file, dataset_root=dataset_root,
            artifact_path=fold2_artifact_path, output_dir=output_dir,
            release_archive_path=release_archive_path, code_root=project_root,
            expected_release_id=release_id, expected_commit_sha=reviewed_commit_sha)
        source = Path(dataset_root).resolve(strict=True)
    project = Path(project_root).resolve(strict=True)
    output = Path(output_dir).expanduser().resolve()
    if output == source or source in output.parents or output in source.parents:
        raise Phase6SourceAdapterError("report output and original dataset roots must be disjoint")
    config = load_config(project / "configs/data/protocol_a_binary.json")
    plans, references = _load_plans(project), _load_references(project)
    if not synthetic_fixture:
        authorization, release_identity = authorize_real_audit_from_file(
            authorization_file=authorization_file, dataset_root=source,
            artifact_path=fold2_artifact_path, output_dir=output,
            release_archive_path=release_archive_path, code_root=project,
            expected_release_id=release_id, expected_commit_sha=reviewed_commit_sha)
    preflight_identity = preflight_phase5_artifact_identity(
        fold2_artifact_path, plan=plans[FOLD_IDS[1]],
        feature_order=config["feature_allowlist"], config=config)
    expected_artifact_sha256 = None if synthetic_fixture else authorization["fold2_artifact_sha256"]
    if expected_artifact_sha256 is not None and preflight_identity["artifact_file_sha256"] != expected_artifact_sha256:
        raise Phase6SourceAdapterError("Fold 2 artifact changed or differs from the run authorization")
    medians, identity = load_verified_phase5_medians(
        fold2_artifact_path, plan=plans[FOLD_IDS[1]], feature_order=config["feature_allowlist"],
        config=config, expected_schema_fingerprint_sha256=preflight_identity["schema_fingerprint_sha256"])
    if expected_artifact_sha256 is not None and identity["artifact_file_sha256"] != expected_artifact_sha256:
        raise Phase6SourceAdapterError("Fold 2 artifact changed during read-only identity verification")
    if not synthetic_fixture:
        authorization, release_identity = authorize_real_audit_from_file(
            authorization_file=authorization_file, dataset_root=source,
            artifact_path=fold2_artifact_path, output_dir=output,
            release_archive_path=release_archive_path, code_root=project,
            expected_release_id=release_id, expected_commit_sha=reviewed_commit_sha)
    paths = _approved_source_paths(source, config, references)
    initial_snapshot = _snapshot(paths, source)
    schema_sha = schema_fingerprint(paths)
    if preflight_identity["schema_fingerprint_sha256"] != schema_sha:
        raise Phase6SourceAdapterError("Fold 2 Phase 5 artifact schema fingerprint differs from current source headers")
    reports, _ = _collect_fold_pair(source, config, plans, references, chunk_size=chunk_size,
        medians=medians, artifact_identity=identity, initial_snapshot=initial_snapshot,
        fold2_artifact_path=fold2_artifact_path,
        source_schema_sha256=schema_sha, progress_callback=progress_callback,
        synthetic_fixture=synthetic_fixture, authorization_file=authorization_file,
        release_archive_path=release_archive_path, release_id=release_id,
        reviewed_commit_sha=reviewed_commit_sha, project_root=project, output_dir=output)
    if not synthetic_fixture:
        expected_support = authorization["expected_support"]
        expected_source_rows = expected_support["november_source_rows"]
        expected_fit_rows = {FOLD_IDS[0]: expected_support["fold1_fit_eligible_rows"],
                             FOLD_IDS[1]: expected_support["fold2_fit_eligible_rows"]}
        traversed = reports[FOLD_IDS[0]]["source_traversal"]["unique_source_records_traversed_once"]
        if traversed != expected_source_rows:
            raise Phase6SourceAdapterError(f"November source row count differs from the accepted support: {traversed}")
        for fold_id, expected_fit in expected_fit_rows.items():
            if reports[fold_id].get("fit_rows") != expected_fit:
                raise Phase6SourceAdapterError(f"eligible fit support differs from the accepted count for {fold_id}")
    return write_fold12_aggregate_reports(reports, output, release_identity=release_identity)
