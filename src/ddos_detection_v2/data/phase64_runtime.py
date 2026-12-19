"""Synthetic fixture metadata and bounded process-memory probes."""
from __future__ import annotations

import ctypes
import json
import os
from pathlib import Path
import sys
import tempfile

from .phase64_release import SOURCE_FILES

RSS_LIMIT_BYTES = 7 * 1024**3
FIXTURE_MARKER = {"schema": "phase64-generated-fixture-v1", "source_files": list(SOURCE_FILES)}
_GENERATED_FIXTURES: dict[Path, dict] = {}


def require_fixture_root(dataset_root) -> Path:
    root = Path(dataset_root).resolve(strict=True)
    if not root.is_relative_to(Path(tempfile.gettempdir()).resolve(strict=True)):
        raise ValueError("synthetic fixtures must be under the temporary directory")
    marker = root / ".phase64_synthetic_fixture.json"
    if marker.is_symlink() or not marker.is_file() or json.loads(marker.read_bytes()) != FIXTURE_MARKER:
        raise ValueError("missing or invalid Phase 6.4 fixture marker")
    recorded = _GENERATED_FIXTURES.get(root)
    paths = [root / "CSV-03-11/03-11" / name for name in SOURCE_FILES]
    if recorded is None or snapshot(paths, root) != recorded:
        raise ValueError("synthetic fixtures must be generated in-process and unchanged")
    return root


def register_generated_fixture(root: Path, paths: list[Path]) -> None:
    """Bind the built-in fixture writer's output to the current process."""
    resolved = root.resolve(strict=True)
    if not resolved.is_relative_to(Path(tempfile.gettempdir()).resolve(strict=True)):
        raise ValueError("fixture writer output must stay in the temporary directory")
    _GENERATED_FIXTURES[resolved] = snapshot(paths, resolved)


def snapshot(paths: list[Path], root: Path) -> dict:
    observed = {}
    for path in paths:
        if path != path.resolve():
            raise ValueError("source inventory contains a symlink")
        info = path.stat()
        observed[path.relative_to(root).as_posix()] = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
    return observed


def current_rss_bytes() -> int | None:
    if not sys.platform.startswith("linux"):
        return None
    fields = Path("/proc/self/statm").read_text(encoding="ascii").split()
    if len(fields) < 2:
        raise RuntimeError("could not read current process RSS")
    return int(fields[1]) * os.sysconf("SC_PAGE_SIZE")


def enforce_memory_limit() -> int | None:
    rss = current_rss_bytes()
    if rss is not None and rss >= RSS_LIMIT_BYTES:
        raise MemoryError("current Linux RSS reached the 7 GiB assessment guard")
    return rss


def peak_memory() -> tuple[int | None, str]:
    if os.name == "nt":
        class Counters(ctypes.Structure):
            _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
                        *[(name, ctypes.c_size_t) for name in (
                            "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                            "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                            "PagefileUsage", "PeakPagefileUsage")]]
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        kernel = ctypes.WinDLL("Kernel32.dll", use_last_error=True)
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        psapi = ctypes.WinDLL("Psapi.dll", use_last_error=True)
        psapi.GetProcessMemoryInfo.argtypes = (ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong)
        psapi.GetProcessMemoryInfo.restype = ctypes.c_int
        if psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), ctypes.sizeof(counters)):
            return counters.PeakWorkingSetSize, "Windows peak working set"
        return None, "unavailable"
    import resource
    multiplier = 1 if sys.platform == "darwin" else 1024
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * multiplier, "resource.ru_maxrss peak RSS"
