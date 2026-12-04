"""Strict parsers and guards for HPC filesystem and Lustre user quota output."""

from __future__ import annotations

from dataclasses import dataclass
import re


class StorageProbeError(ValueError):
    """Raised when a storage probe cannot be interpreted safely."""


@dataclass(frozen=True)
class LustreQuota:
    filesystem: str
    used_kib: int
    soft_kib: int | None
    hard_kib: int | None
    grace: str

    @property
    def headroom_kib(self) -> int | None:
        limits = [limit - self.used_kib for limit in (self.soft_kib, self.hard_kib) if limit is not None]
        return max(0, min(limits)) if limits else None


def parse_df_available_kib(output: str) -> int:
    """Parse the single-column output of GNU ``df -Pk --output=avail``."""
    lines = [line.split() for line in output.splitlines() if line.strip()]
    if len(lines) != 2 or len(lines[0]) != 1 or lines[0][0].lower() not in {"avail", "available"}:
        raise StorageProbeError(f"unrecognized df output; expected one Avail column and one value: {output!r}")
    if len(lines[1]) != 1 or not lines[1][0].isdigit():
        raise StorageProbeError(f"df available-space value is not an integer KiB count: {output!r}")
    return int(lines[1][0])


def _parse_kib_limit(value: str, field: str) -> int | None:
    if not value.isdigit():
        raise StorageProbeError(f"Lustre {field} value is not an integer KiB count: {value!r}")
    result = int(value)
    return result or None  # Lustre reports zero for an unlimited quota.


def _grace_state(value: str) -> str:
    token = value.strip().lower()
    if token in {"-", "none", "not-exceeded"}:
        return "clear"
    if token in {"expired", "0", "0s", "0m", "0h", "0d", "0w"}:
        return "expired"
    if re.fullmatch(r"[1-9][0-9]*(?:[smhdw])", token):
        return "active"
    raise StorageProbeError(f"unrecognized Lustre quota grace value {value!r}; refusing to infer quota state")


def parse_lustre_quota(output: str, expected_filesystem: str = "/home") -> LustreQuota:
    """Parse the validated non-human-readable ``lfs quota -u USER /home`` table.

    The header is checked by name and position; any unknown column layout, missing
    row, duplicate mount row, or nonnumeric value fails closed.
    """
    expected_header = ["filesystem", "kbytes", "quota", "limit", "grace", "files", "quota", "limit", "grace"]
    rows = [line.split() for line in output.splitlines() if line.strip()]
    headers = [i for i, row in enumerate(rows) if [cell.lower() for cell in row] == expected_header]
    if len(headers) != 1:
        raise StorageProbeError(
            "unrecognized lfs quota table header; expected the standard nine-column "
            f"Filesystem/kbytes/quota/limit/grace/files/quota/limit/grace layout. Probe output: {output!r}"
        )
    header_index = headers[0]
    matches = [row for row in rows[header_index + 1:] if row[0] == expected_filesystem]
    if len(matches) != 1 or len(matches[0]) != len(expected_header):
        raise StorageProbeError(
            f"expected exactly one {expected_filesystem} Lustre quota row with nine fields; "
            f"found {len(matches)}. Probe output: {output!r}"
        )
    row = matches[0]
    used = _parse_kib_limit(row[1], "used blocks")
    if used is None:
        used = 0
    soft = _parse_kib_limit(row[2], "soft block quota")
    hard = _parse_kib_limit(row[3], "hard block limit")
    if soft is not None and hard is not None and hard < soft:
        raise StorageProbeError(f"Lustre hard block limit {hard} KiB is below soft quota {soft} KiB")
    grace = row[4]
    grace_state = _grace_state(grace)
    if grace_state == "expired":
        raise StorageProbeError(f"Lustre soft-quota grace is explicitly expired (grace={grace!r})")
    if grace_state == "active" and (soft is None or used < soft):
        raise StorageProbeError(
            f"Lustre reports active soft-quota grace inconsistent with usage (used={used}, soft={soft}, grace={grace!r})"
        )
    return LustreQuota(expected_filesystem, used, soft, hard, grace)


def enforce_minimum_headroom(
    available_filesystem_kib: int,
    quota: LustreQuota,
    minimum_kib: int = 1_048_576,
) -> None:
    """Require minimum headroom under both filesystem availability and user quota."""
    if min(available_filesystem_kib, minimum_kib) < 0 or minimum_kib <= 0:
        raise StorageProbeError("storage headroom values must be positive or zero as appropriate")
    if available_filesystem_kib < minimum_kib:
        raise StorageProbeError(
            f"filesystem has only {available_filesystem_kib} KiB available; "
            f"minimum is {minimum_kib} KiB"
        )
    if quota.soft_kib is not None and quota.used_kib >= quota.soft_kib:
        state = "exceeded" if quota.used_kib > quota.soft_kib else "at the limit"
        raise StorageProbeError(
            f"Lustre soft quota is {state}: used={quota.used_kib} KiB, soft={quota.soft_kib} KiB, "
            f"grace={quota.grace!r}; refusing to start"
        )
    if quota.hard_kib is not None and quota.used_kib >= quota.hard_kib:
        raise StorageProbeError(
            f"Lustre hard quota is exhausted: used={quota.used_kib} KiB, hard={quota.hard_kib} KiB"
        )
    quota_headroom = quota.headroom_kib
    if quota_headroom is not None and quota_headroom < minimum_kib:
        raise StorageProbeError(
            f"per-user quota headroom is only {quota_headroom} KiB; minimum is {minimum_kib} KiB"
        )
