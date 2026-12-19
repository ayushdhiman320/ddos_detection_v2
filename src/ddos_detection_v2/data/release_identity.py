"""Fail-closed identity checks for extracted Phase 6 audit releases.

The authorization record binds the release ZIP digest. The ZIP contains this
manifest and every file digest; verification compares the complete ZIP member
set to the manifest and the extracted tree before project code is imported.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import stat
import sys
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any, Iterable

MANIFEST_NAME = "phase6_release_manifest.json"
CHECKSUM_INDEX_NAME = "phase6_release.sha256"
MANIFEST_SCHEMA_VERSION = 1
EXPECTED_RELEASE_ID = "phase6_3_real_audit_activation_v8_20261217"

REQUIRED_RELEASE_PATHS = {
    "scripts/run_phase6_real_audit.py",
    "hpc/jobs/phase6_3_fold12_real_audit.pbs",
    "configs/data/protocol_a_binary.json",
    "configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_1_v1_20261204.approved_frozen.json",
    "configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_2_v1_20261204.approved_frozen.json",
    "configs/splits/protocol_a_binary_fold1_audit_reference_v1.json",
    "configs/splits/protocol_a_binary_fold2_audit_reference_v1.json",
    "reports/dataset/phase5/completed_flow_support_schema_v1.json",
    "reports/dataset/phase5/completed_flow_support_50289.mgmt01/support_before_after.csv",
    "reports/dataset/phase5/completed_flow_support_50289.mgmt01/exclusion_by_boundary.csv",
}


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def create_release_checksum_file(manifest: dict[str, Any]) -> bytes:
    entries = manifest.get("files")
    if not isinstance(entries, list):
        raise ValueError("release manifest has no file entries")
    return "".join(f"{entry['sha256']}  {entry['path']}\n" for entry in entries).encode("ascii")


def create_release_manifest(root: Path, relative_paths: Iterable[str], *,
                            source_commit_sha: str, release_id: str,
                            approved_release_id: str = EXPECTED_RELEASE_ID) -> dict[str, Any]:
    """Build deterministic manifest content; the manifest never hashes itself."""
    if not re.fullmatch(r"[0-9a-f]{40}", source_commit_sha):
        raise ValueError("source commit SHA must be a lowercase 40-character Git SHA")
    if release_id != approved_release_id or not re.fullmatch(r"[a-zA-Z0-9_-]+", release_id):
        raise ValueError("release ID differs from the reviewed release name")
    entries = []
    for relative in sorted(set(relative_paths)):
        path = _safe_relative_path(relative)
        file_path = root.joinpath(*path.parts)
        if not file_path.is_file():
            raise ValueError(f"release source file is missing: {relative}")
        entries.append({"path": path.as_posix(), "sha256": _sha256(file_path.read_bytes())})
    if not entries:
        raise ValueError("release manifest cannot be empty")
    manifest = {"schema_version": MANIFEST_SCHEMA_VERSION, "release_id": release_id,
                "source_commit_sha": source_commit_sha, "files": entries}
    manifest["checksum_file_sha256"] = _sha256(create_release_checksum_file(manifest))
    return manifest


def _safe_relative_path(value: Any) -> PurePosixPath:
    if not isinstance(value, str) or not value or "\\" in value:
        raise ValueError("release manifest contains an invalid relative path")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise ValueError(f"unsafe release manifest path: {value!r}")
    if path.as_posix() != value:
        raise ValueError(f"noncanonical release manifest path: {value!r}")
    return path


def _required_inventory(paths: set[str], required: set[str]) -> None:
    missing = required - paths
    if missing:
        raise ValueError(f"release manifest is missing required execution files: {sorted(missing)}")
    for prefix, suffix in (("src/ddos_detection_v2/", ".py"), ("scripts/", ".py"), ("hpc/jobs/", ".pbs")):
        if not any(path.startswith(prefix) and path.endswith(suffix) for path in paths):
            raise ValueError(f"release manifest has no {prefix} execution closure")


def ensure_project_import_root(source_root: Path) -> None:
    """Put the verified source tree first and reject cached imports from elsewhere."""
    source = source_root.resolve(strict=True)
    package = source / "ddos_detection_v2"
    if not package.is_dir():
        raise ValueError("verified release has no ddos_detection_v2 source package")
    for name, module in tuple(sys.modules.items()):
        if name != "ddos_detection_v2" and not name.startswith("ddos_detection_v2."):
            continue
        origin = getattr(module, "__file__", None)
        if origin is None:
            continue
        try:
            Path(origin).resolve(strict=True).relative_to(source)
        except (OSError, ValueError) as exc:
            raise ValueError(f"project module {name} was imported outside the verified release") from exc
    source_text = str(source)
    sys.path[:] = [entry for entry in sys.path if not entry or Path(entry).resolve() != source]
    sys.path.insert(0, source_text)


def verify_project_import_origins(source_root: Path) -> None:
    source = source_root.resolve(strict=True)
    for name, module in tuple(sys.modules.items()):
        if name != "ddos_detection_v2" and not name.startswith("ddos_detection_v2."):
            continue
        origin = getattr(module, "__file__", None)
        if origin is None:
            raise ValueError(f"project module {name} has no verifiable file origin")
        try:
            Path(origin).resolve(strict=True).relative_to(source)
        except (OSError, ValueError) as exc:
            raise ValueError(f"project module {name} was imported outside the verified release") from exc


def verify_release_archive(*, code_root: Path, archive_path: Path, authorization: dict[str, Any],
                           expected_release_id: str, expected_commit_sha: str,
                           approved_release_id: str = EXPECTED_RELEASE_ID,
                           required_paths: set[str] | None = None,
                           approved_input_paths: dict[str, str] | None = None,
                           strict_inventory: bool = False) -> dict[str, str]:
    """Verify authorization, ZIP, manifest, critical inventory and extraction parity."""
    root = code_root.resolve(strict=True)
    archive = archive_path.resolve(strict=True)
    if expected_release_id != approved_release_id or not re.fullmatch(r"[a-zA-Z0-9_-]+", expected_release_id):
        raise ValueError("requested release ID differs from the reviewed release name")
    if not root.is_dir() or not archive.is_file():
        raise ValueError("release root or archive is missing")
    archive_bytes = archive.read_bytes()
    archive_sha = _sha256(archive_bytes)
    if authorization.get("release_archive_sha256") != archive_sha:
        raise ValueError("authorization release archive checksum does not match")
    if not re.fullmatch(r"[0-9a-f]{40}", expected_commit_sha):
        raise ValueError("expected reviewed commit SHA is invalid")
    if authorization.get("reviewed_commit_sha") != expected_commit_sha:
        raise ValueError("authorization reviewed commit does not match the submitted release identity")
    if authorization.get("release_id") != expected_release_id:
        raise ValueError("authorization release ID does not match the submitted release identity")
    if root.name != expected_release_id:
        raise ValueError("extracted code directory does not match the expected release ID")

    manifest_member = f"{expected_release_id}/{MANIFEST_NAME}"
    try:
        with zipfile.ZipFile(io.BytesIO(archive_bytes), "r") as zf:
            if zf.testzip() is not None:
                raise ValueError("release archive has a corrupt ZIP member")
            members = zf.namelist()
            if len(members) != len(set(members)):
                raise ValueError("release archive has duplicate members")
            expected_prefix = f"{expected_release_id}/"
            relative_by_member: dict[str, str] = {}
            for member in members:
                if not member.startswith(expected_prefix):
                    raise ValueError("release archive contains a member outside its versioned root")
                info = zf.getinfo(member)
                if stat.S_ISLNK(info.external_attr >> 16):
                    raise ValueError("release archive contains a symbolic-link member")
                relative = member[len(expected_prefix):]
                relative_by_member[member] = _safe_relative_path(relative).as_posix()
            if manifest_member not in relative_by_member:
                raise ValueError("release archive is missing its identity manifest")
            manifest_bytes = zf.read(manifest_member)
            manifest = json.loads(manifest_bytes.decode("utf-8"))
            if not isinstance(manifest, dict) or manifest.get("schema_version") != MANIFEST_SCHEMA_VERSION:
                raise ValueError("release manifest schema version is invalid")
            if manifest.get("release_id") != expected_release_id:
                raise ValueError("release manifest ID does not match the requested release")
            if manifest.get("source_commit_sha") != expected_commit_sha:
                raise ValueError("release manifest commit does not match the requested reviewed commit")
            entries = manifest.get("files")
            if not isinstance(entries, list):
                raise ValueError("release manifest file inventory is invalid")
            declared: dict[str, str] = {}
            ordered: list[str] = []
            for entry in entries:
                if not isinstance(entry, dict):
                    raise ValueError("release manifest entry is invalid")
                relative = _safe_relative_path(entry.get("path")).as_posix()
                digest = entry.get("sha256")
                if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                    raise ValueError(f"release file hash is invalid: {relative}")
                if relative in declared:
                    raise ValueError(f"duplicate release manifest path: {relative}")
                declared[relative] = digest
                ordered.append(relative)
            if ordered != sorted(ordered):
                raise ValueError("release manifest entries are not sorted")
            checksum_bytes = create_release_checksum_file(manifest)
            checksum_sha = manifest.get("checksum_file_sha256")
            if not isinstance(checksum_sha, str) or not re.fullmatch(r"[0-9a-f]{64}", checksum_sha):
                raise ValueError("release checksum-index SHA256 is invalid")
            if _sha256(checksum_bytes) != checksum_sha:
                raise ValueError("release checksum index does not match the manifest")
            if authorization.get("release_manifest_sha256") != _sha256(manifest_bytes):
                raise ValueError("authorization release manifest checksum does not match")
            if authorization.get("release_file_index_sha256") != checksum_sha:
                raise ValueError("authorization release file-index checksum does not match")
            _required_inventory(set(declared), REQUIRED_RELEASE_PATHS if required_paths is None else required_paths)
            if set(relative_by_member.values()) != set(declared) | {MANIFEST_NAME, CHECKSUM_INDEX_NAME}:
                raise ValueError("archive members do not exactly match the declared release inventory")
            for relative, expected_digest in declared.items():
                member = f"{expected_release_id}/{relative}"
                payload = zf.read(member)
                if _sha256(payload) != expected_digest:
                    raise ValueError(f"archived execution file failed its manifest hash: {relative}")
                local_path = root.joinpath(*PurePosixPath(relative).parts)
                if not local_path.is_file():
                    raise ValueError(f"extracted release file is missing or not regular: {relative}")
                try:
                    local_path.resolve(strict=True).relative_to(root)
                except (OSError, ValueError) as exc:
                    raise ValueError(f"extracted release file escapes the release directory: {relative}") from exc
                if local_path.read_bytes() != payload:
                    raise ValueError(f"extracted release differs from the verified archive: {relative}")
            local_manifest = root / MANIFEST_NAME
            if not local_manifest.is_file():
                raise ValueError("extracted release manifest is missing or not regular")
            try:
                local_manifest.resolve(strict=True).relative_to(root)
            except (OSError, ValueError) as exc:
                raise ValueError("extracted release manifest escapes the release directory") from exc
            if local_manifest.read_bytes() != manifest_bytes:
                raise ValueError("extracted release manifest differs from the verified archive")
            member_index = f"{expected_release_id}/{CHECKSUM_INDEX_NAME}"
            if zf.read(member_index) != checksum_bytes:
                raise ValueError("release checksum-index member differs from its verified contents")
            local_index = root / CHECKSUM_INDEX_NAME
            if not local_index.is_file() or local_index.read_bytes() != checksum_bytes:
                raise ValueError("extracted release checksum index is missing or modified")
            try:
                local_index.resolve(strict=True).relative_to(root)
            except (OSError, ValueError) as exc:
                raise ValueError("extracted release checksum index escapes the release directory") from exc
    except zipfile.BadZipFile as exc:
        raise ValueError("release archive is not a valid ZIP file") from exc
    for prefix, suffix in (("src/ddos_detection_v2", ".py"), ("scripts", ".py"),
                           ("hpc/jobs", ".pbs"), ("configs/data", ".json"),
                           ("configs/splits", ".json")):
        base = root / prefix
        actual = {path.relative_to(root).as_posix() for path in base.rglob(f"*{suffix}")} if base.is_dir() else set()
        declared_paths = {path for path in declared if path.startswith(prefix + "/") and path.endswith(suffix)}
        if actual != declared_paths:
            raise ValueError(f"extracted {prefix} execution inventory has missing or substituted files")

    if strict_inventory:
        actual = set()
        for path in root.rglob("*"):
            if path.is_symlink():
                raise ValueError("extracted release contains a symbolic link")
            if path.is_file():
                actual.add(path.relative_to(root).as_posix())
        if actual != set(declared) | {MANIFEST_NAME, CHECKSUM_INDEX_NAME}:
            raise ValueError("extracted release tree differs from the exact inventory")

    critical_hashes = approved_input_paths if approved_input_paths is not None else {
        "feature_config_sha256": "configs/data/protocol_a_binary.json",
        "fold1_manifest_sha256": "configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_1_v1_20261204.approved_frozen.json",
        "fold2_manifest_sha256": "configs/splits/approved_frozen/protocol_a_binary_coverage_priority_3fold_fold_2_v1_20261204.approved_frozen.json",
        "fold1_support_reference_sha256": "configs/splits/protocol_a_binary_fold1_audit_reference_v1.json",
        "fold2_support_reference_sha256": "configs/splits/protocol_a_binary_fold2_audit_reference_v1.json",
        "support_report_sha256": "reports/dataset/phase5/completed_flow_support_50289.mgmt01/support_before_after.csv",
    }
    by_path = {entry["path"]: entry["sha256"] for entry in manifest["files"]}
    return {"release_id": expected_release_id, "source_commit_sha": expected_commit_sha,
            "archive_sha256": archive_sha, "manifest_sha256": _sha256(manifest_bytes),
            "checksum_file_sha256": checksum_sha,
            **{key: by_path[path] for key, path in critical_hashes.items()}}
