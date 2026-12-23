"""Run-bound Production B acquisition. No source is opened without two approvals."""
from dataclasses import dataclass
from datetime import datetime
import os
from pathlib import Path
import platform
import re
import stat
import subprocess
import time

import numpy as np
import pandas as pd

from .containment import CONTAINMENT_POLICY_SHA256, fingerprint_intervals
from .phase64_runtime import enforce_memory_limit, peak_memory
from .phase66_acquisition import (
    CHUNK_SIZE, FOLD_HASHES, RESOURCES, SOURCE_ALLOWLIST, _BoundRows, check_storage, load_frozen_scope,
)
from .phase66_b_candidate import MODELS, PROFILES, _fit_shared, _load_member_bundle, _publish_member_bundle
from .phase66_representation import CONFIG_SHA256, DECISION_SHA256, SCHEMA_SHA256, _json_bytes, _strict_json, load_contract, sha256
from .release_identity import verify_project_import_origins, verify_release_archive

RELEASE = "phase66_b_production_activation_v1"
OPERATION = "production_representation_b_shared_fit"
SOURCE_ROWS = 20_364_525
PRODUCER = {"python": "3.11.11", "numpy": "1.26.4", "pandas": "1.5.3"}
ACCEPTANCE_PATH = "reports/dataset/phase6/PHASE6_6_B_ACQUISITION_TARGET_ACCEPTANCE_v1.json"
CANDIDATE_ARCHIVE_SHA = "8cbd0c84e11f67dc3feb4f022f62b0009de59a1b3eea12509e05b28e23a26de0"
REQUIRED = {ACCEPTANCE_PATH, "scripts/run_phase66_b_activation.py", "hpc/jobs/phase66_b_activation_v1.pbs",
            "src/ddos_detection_v2/data/phase66_b_activation.py"}
REAL_BUNDLE_SCOPE = "real_november_fold_inner_fit"


def require(condition, message):
    if not condition:
        raise PermissionError(message)


def digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def verify_release(root, release):
    require(set(release) == {"release_id", "source_commit_sha", "archive_sha256", "manifest_sha256", "file_index_sha256",
                             "archive_path", "extracted_tree"}
            and release["release_id"] == RELEASE and release["extracted_tree"] == str(root.resolve()), "activation release differs")
    archive = canonical(release["archive_path"])
    require(archive.name == f"{RELEASE}.zip" and not archive.is_relative_to(root), "invalid activation archive location")
    verify_release_archive(
        code_root=root, archive_path=archive,
        authorization={"release_id": RELEASE, "reviewed_commit_sha": release["source_commit_sha"],
                       "release_archive_sha256": release["archive_sha256"], "release_manifest_sha256": release["manifest_sha256"],
                       "release_file_index_sha256": release["file_index_sha256"]},
        expected_release_id=RELEASE, approved_release_id=RELEASE, expected_commit_sha=release["source_commit_sha"],
        required_paths=REQUIRED, approved_input_paths={}, strict_inventory=True)
    verify_project_import_origins(root / "src")
    accepted = _strict_json((root / ACCEPTANCE_PATH).read_bytes())
    require(accepted["target_accepted"] is True and accepted["real_execution_authorized"] is False
            and accepted["release"]["archive_sha256"] == CANDIDATE_ARCHIVE_SHA, "verified target evidence is required")


def read_private(path):
    require(not path.is_symlink() and path.is_file(), "missing explicit private approval")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        metadata = os.fstat(stream.fileno())
        require(stat.S_ISREG(metadata.st_mode) and metadata.st_size <= 65536, "invalid approval file")
        if os.name == "posix":
            require(metadata.st_uid == os.geteuid() and metadata.st_mode & 0o077 == 0, "approval must be owner-only")
        raw = stream.read(65537)
    require(len(raw) <= 65536, "approval size changed")
    return raw


def canonical(value):
    path = Path(value)
    require(path.is_absolute() and str(path.resolve()) == value, "noncanonical absolute context path")
    require(not any(p.casefold() in {"csv-01-12", "csv-03-11"} for p in path.parts), "capture group cannot be bound as a root")
    return path


def overlaps(a, b):
    return a.is_relative_to(b) or b.is_relative_to(a)


@dataclass(frozen=True)
class Context:
    release: dict
    fold: int
    run_id: str
    dataset_root: str
    project_root: str
    output_dir: str
    lustre_mount: str
    freeze_path: str
    freeze_sha256: str
    approval_path: str
    approval_sha256: str
    source_metadata_sha256: str


def bindings(root, context):
    require(type(context.fold) is int and context.fold in FOLD_HASHES
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}", context.run_id)
            and all(digest(v) for v in (context.freeze_sha256, context.approval_sha256, context.source_metadata_sha256)),
            "missing exact fold, run or approved digest")
    source, project, out, mount, freeze, approval = (canonical(value) for value in (
        context.dataset_root, context.project_root, context.output_dir, context.lustre_mount, context.freeze_path,
        context.approval_path))
    require(out.name == context.run_id and out.parent.is_dir() and out.is_relative_to(project / "artifacts" / "phase66_b")
            and out.is_relative_to(mount) and not overlaps(source, project) and not overlaps(root, out)
            and not overlaps(root, source) and not overlaps(Path(context.release["archive_path"]), out)
            and freeze != approval and freeze.suffix == approval.suffix == ".json"
            and all(not overlaps(p, rejected) for p in (freeze, approval) for rejected in (source, root, out)),
            "unsafe source, output or approval context")
    plan, reference = load_frozen_scope(root, context.fold)
    freeze_binding = {"schema": "phase66-b-operational-freeze-v1", "owner_approved": True,
                      "release": {key: value for key, value in context.release.items() if key not in {"archive_path", "extracted_tree"}},
                      "decision_sha256": DECISION_SHA256, "schema_sha256": SCHEMA_SHA256, "config_sha256": CONFIG_SHA256,
                      "containment_sha256": CONTAINMENT_POLICY_SHA256, "target_acceptance_sha256": sha256((root / ACCEPTANCE_PATH).read_bytes()),
                      "profiles": PROFILES, "source_passes_per_fold": 2, "d040_threshold": .5}
    manifest_sha, support_sha = FOLD_HASHES[context.fold]
    run_binding = {"schema": "phase66-b-run-approval-v1", "owner_approved": True, "operation": OPERATION,
                   "release": context.release, "run_id": context.run_id, "fold_id": plan.fold_id,
                   "freeze_sha256": context.freeze_sha256, "freeze_path": str(freeze), "approval_path": str(approval),
                   "dataset_root": str(source), "project_root": str(project), "output_dir": str(out), "lustre_mount": str(mount),
                   "source_metadata_sha256": context.source_metadata_sha256, "source_allowlist": list(SOURCE_ALLOWLIST),
                   "source_rows": SOURCE_ROWS, "manifest_sha256_lf": manifest_sha, "support_reference_sha256_lf": support_sha,
                   "expected_fit_support": reference["partitions"]["inner_fit"], "split_intervals_sha256": fingerprint_intervals(plan),
                   "decision_sha256": DECISION_SHA256, "schema_sha256": SCHEMA_SHA256, "config_sha256": CONFIG_SHA256,
                   "containment_sha256": CONTAINMENT_POLICY_SHA256, "resources": RESOURCES,
                   "chunk_size": CHUNK_SIZE, "profiles": PROFILES, "producer": PRODUCER, "source_passes": 2}
    return freeze_binding, run_binding, plan, reference


def check_record(raw, expected_sha, expected):
    require(sha256(raw) == expected_sha, "approval digest differs")
    doc = _strict_json(raw)
    extra = {"reviewed_by", "reviewed_at_utc", "decision_reference"}
    require(set(doc) == set(expected) | extra and all(isinstance(doc[k], str) and doc[k].strip() for k in extra)
            and all(_json_bytes(doc[k]) == _json_bytes(v) for k, v in expected.items()), "explicit owner approval binding differs")
    require(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z", doc["reviewed_at_utc"]),
            "approval review timestamp must be recorded in UTC")
    datetime.fromisoformat(doc["reviewed_at_utc"].replace("Z", "+00:00"))


def check_authorizations(context, freeze, run):
    check_record(read_private(Path(context.freeze_path)), context.freeze_sha256, freeze)
    check_record(read_private(Path(context.approval_path)), context.approval_sha256, run)


def authorize(root, context):
    verify_release(root, context.release)
    freeze, run, plan, reference = bindings(root, context)
    check_authorizations(context, freeze, run)
    return freeze, run, plan, reference


def cli_preflight(root, context):
    authorize(root, context)
    require(not Path(context.output_dir).exists(), "run destination already exists")


def source_metadata(root):
    """Stat-only probe for exactly the seven November CSVs. No header is opened."""
    root = canonical(str(root))
    folder = root / "CSV-03-11/03-11"
    require(folder.resolve(strict=True) == folder, "noncanonical November directory")
    require({p.relative_to(root).as_posix() for p in folder.glob("*.csv")} == set(SOURCE_ALLOWLIST), "November file inventory differs")
    records = []
    for name in SOURCE_ALLOWLIST:
        path = root / name
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode) and path.resolve(strict=True) == path and info.st_size > 0,
                "source file is not a canonical nonempty regular file")
        records.append([name, info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns])
    return sha256(_json_bytes(records))


def check_pbs_status(text):
    entries = re.findall(r"^[ \t]+(queue|Resource_List\.(?:select|walltime|ncpus|ngpus))[ \t]*=[ \t]*(\S+)[ \t]*$", text, re.M)
    observed = dict(entries)
    select = observed.get("Resource_List.select", "").split(":")
    keys = {k: v for k, _, v in (term.partition("=") for term in select[1:])}
    require(len(observed) == len(entries) and select[0] == "1" and len(keys) == len(select) - 1 and keys.get("ncpus") == "1"
            and keys.get("mem", "").lower() in {"8gb", "8192mb", "8388608kb", "8589934592b"}
            and keys.get("ngpus", "0") == "0" and observed.get("Resource_List.ncpus", "1") == "1"
            and observed.get("Resource_List.ngpus", "0") == "0" and observed.get("queue") == RESOURCES["queue"]
            and observed.get("Resource_List.walltime") == RESOURCES["walltime"], "PBS resources do not match the approved envelope")


def check_execution(context):
    require(os.name == "posix" and platform.system() == "Linux"
            and {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__} == PRODUCER,
            "unexpected producer environment")
    job = os.environ.get("PBS_JOBID", "")
    nodefile = os.environ.get("PBS_NODEFILE", "")
    require(re.fullmatch(r"[0-9]+(?:\.[A-Za-z0-9_.-]+)?", job) and nodefile
            and len(Path(nodefile).read_text().split()) == 1 and os.environ.get("CUDA_VISIBLE_DEVICES") == "",
            "expected one CPU-only PBS slot")
    check_pbs_status(subprocess.check_output(["qstat", "-f", job], text=True, timeout=30))
    require(all(os.environ.get(name) == "1" for name in
                ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")),
            "expected one preprocessing thread per library")
    enforce_memory_limit()
    parent = str(Path(context.output_dir).parent)
    require(Path(parent).stat().st_dev == Path(context.lustre_mount).stat().st_dev, "output is outside the approved quota filesystem")
    principal = subprocess.check_output(["id", "-un"], text=True, timeout=30).strip()
    require(bool(principal), "missing Lustre quota principal")
    df = subprocess.check_output(["df", "-k", "--output=avail", parent], text=True, timeout=30)
    quota = subprocess.check_output(["lfs", "quota", "-u", principal, context.lustre_mount], text=True, timeout=30)
    check_storage(Path(parent), quota_probe=(df, quota, context.lustre_mount))


class ApprovedReplay(_BoundRows):
    def __init__(self, source, contract, plan, support, before_source):
        self.before_source = before_source
        before_source()
        super().__init__(source, contract, plan, support, CHUNK_SIZE)

    def __call__(self):
        self.before_source()
        for count, row in enumerate(super().__call__(), 1):
            if count % 200_000 == 0:
                print(f"B_ACQUISITION_PASS={self.passes + 1} routed_rows={count}", flush=True)
            yield row
        self.before_source()
        require(self.report["total_rows"] == SOURCE_ROWS, "source row conservation differs")


def artifact_binding(run, approval_sha, inventory):
    require(digest(inventory), "missing replay inventory digest")
    return {"schema": "phase66-production-b-bundle-v1", "scope": REAL_BUNDLE_SCOPE,
            "run_id": run["run_id"], "fold_id": run["fold_id"], "release": run["release"],
            "manifest_sha256_lf": run["manifest_sha256_lf"], "support_reference_sha256_lf": run["support_reference_sha256_lf"],
            "decision_sha256": DECISION_SHA256, "schema_sha256": SCHEMA_SHA256, "containment_sha256": CONTAINMENT_POLICY_SHA256,
            "split_intervals_sha256": run["split_intervals_sha256"], "profiles": PROFILES,
            "freeze_sha256": run["freeze_sha256"], "approval_sha256": approval_sha,
            "source_metadata_sha256": run["source_metadata_sha256"], "source_inventory_sha256": inventory,
            "source_rows": run["source_rows"], "source_passes": 2, "producer": PRODUCER,
            "resources": run["resources"], "chunk_size": run["chunk_size"], "config_sha256": CONFIG_SHA256}


def acquire_authorized(root, context):
    """Independent adapter gate. CLI preflight is insufficient to enter this function."""
    freeze, run, plan, reference = authorize(root, context)
    check_execution(context)
    out = Path(context.output_dir)
    out.mkdir(mode=0o700, exist_ok=False)
    source = Path(context.dataset_root)
    started = time.monotonic()

    def before_source():
        check_authorizations(context, freeze, run)
        require(source_metadata(source) == context.source_metadata_sha256, "approved source metadata changed")

    contract = load_contract(root)
    replay = ApprovedReplay(source, contract, plan, reference, before_source)
    documents = _fit_shared(contract, plan, replay, production=True)
    binding = artifact_binding(run, context.approval_sha256, replay.inventory)
    pending = out / ".bundle.pending"
    bundle_sha = _publish_member_bundle(pending, binding, documents, contract, plan, reference, production=True)
    _load_member_bundle(pending, expected_digest=bundle_sha, binding=binding, contract=contract,
                        plan=plan, support=reference, production=True)
    enforce_memory_limit()
    before_source()
    peak, memory_method = peak_memory()
    with (out / "execution.json").open("xb") as stream:
        stream.write(_json_bytes({"run_id": context.run_id, "bundle_sha256": bundle_sha,
                                 "source_passes": replay.passes, "inventory_sha256": replay.inventory,
                                 "elapsed_seconds": time.monotonic() - started, "peak_memory_bytes": peak, "memory_method": memory_method}))
    check_authorizations(context, freeze, run)
    pending.rename(out / "bundle")
    return bundle_sha


def load_authorized(root, context, model, *, expected_bundle_sha256, expected_inventory_sha256):
    """Independent loader gate and exact completed bundle check without opening source files."""
    require(model in MODELS and digest(expected_bundle_sha256) and digest(expected_inventory_sha256), "invalid model or bundle identity")
    freeze, run, plan, reference = authorize(root, context)
    folder = Path(context.output_dir)
    require(folder.resolve(strict=True) == folder and (folder / "bundle").is_dir(), "no complete approved output")
    execution = folder / "execution.json"
    require(not execution.is_symlink() and execution.is_file() and execution.stat().st_size <= 65536,
            "missing completed execution receipt")
    record = _strict_json(execution.read_bytes())
    require((record["run_id"], record["bundle_sha256"], record["inventory_sha256"], record["source_passes"])
            == (context.run_id, expected_bundle_sha256, expected_inventory_sha256, 2), "published execution provenance differs")
    binding = artifact_binding(run, context.approval_sha256, expected_inventory_sha256)
    states = _load_member_bundle(folder / "bundle", expected_digest=expected_bundle_sha256, binding=binding,
                                 contract=load_contract(root), plan=plan, support=reference, production=True)
    check_authorizations(context, freeze, run)
    return states[model]
