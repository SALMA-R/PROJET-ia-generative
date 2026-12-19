"""Mesure Linux simulée : garde conteneur et erreur explicite, sans modèle."""

from pathlib import Path

import pytest

from maintidoc.core.errors import Unavailable
from maintidoc.core.resources import available_memory_gib


def test_linux_available_ram_is_capped_by_container(monkeypatch):
    values = {
        "/proc/meminfo": "MemAvailable: 4194304 kB",
        "/sys/fs/cgroup/memory.max": str(4 * 1024**3),
        "/sys/fs/cgroup/memory.current": str(3 * 1024**3),
    }
    monkeypatch.setattr("maintidoc.core.resources.sys.platform", "linux")
    monkeypatch.setattr(Path, "read_text", lambda path, *a, **kw: values[path.as_posix()])
    monkeypatch.setattr(Path, "exists", lambda path: path.as_posix() in values)
    assert available_memory_gib() == 1.0


def test_linux_unknown_ram_fails_closed(monkeypatch):
    monkeypatch.setattr("maintidoc.core.resources.sys.platform", "linux")
    monkeypatch.setattr(Path, "read_text", lambda *a, **kw: "Other: 0")
    with pytest.raises(Unavailable):
        available_memory_gib()
