"""Garde mémoire avant chargement, sans importer PyTorch."""

import ctypes
import sys
from pathlib import Path

from maintidoc.core.errors import Unavailable


def available_memory_gib() -> float | None:
    if sys.platform == "linux":
        try:
            values = dict(
                line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines()
            )
            available = int(values["MemAvailable"].split()[0]) * 1024
            limit_path, usage_path = (
                Path("/sys/fs/cgroup/memory.max"),
                Path("/sys/fs/cgroup/memory.current"),
            )
            if limit_path.exists() and usage_path.exists():
                limit = limit_path.read_text().strip()
                if limit != "max":
                    available = min(available, max(0, int(limit) - int(usage_path.read_text())))
            return available / 1024**3
        except (OSError, ValueError, KeyError):
            raise Unavailable("Impossible de vérifier la RAM Linux ; chargement bloqué.") from None
    if sys.platform != "win32":
        return None

    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (name, ctypes.c_ulonglong)
            for name in (
                "physical",
                "available",
                "page",
                "available_page",
                "virtual",
                "available_virtual",
                "extended",
            )
        ]

    status = Status()
    status.length = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise Unavailable("Impossible de vérifier la mémoire disponible avant chargement.")
    return status.available / 1024**3


def require_model_memory(minimum: float):
    available = available_memory_gib()
    if available is not None and available < minimum:
        raise Unavailable(
            f"RAM insuffisante : {available:.2f} Gio libres, {minimum:.1f} Gio requis "
            "avant chargement. Fermer les applications inutilisées puis réessayer."
        )
