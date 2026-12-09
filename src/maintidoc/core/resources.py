"""Garde mémoire avant chargement, sans importer PyTorch."""

import ctypes
import sys

from maintidoc.core.errors import Unavailable


def available_memory_gib() -> float | None:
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
