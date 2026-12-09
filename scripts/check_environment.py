"""Diagnostic explicite, sans démarrage de service ni téléchargement de modèle."""

import argparse
import ctypes
import importlib.metadata
import json
import platform
import shutil
import subprocess
import sys
import tomllib
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def command(args: list[str]) -> dict:
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=20)
        return {"ok": result.returncode == 0, "output": (result.stdout + result.stderr).strip()}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "error": str(exc)}


def memory() -> dict:
    if sys.platform != "win32":
        return {"status": "non mesurée sur cette plateforme"}

    class MemoryStatus(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (name, ctypes.c_ulonglong)
            for name in (
                "total_physical",
                "available_physical",
                "total_page",
                "available_page",
                "total_virtual",
                "available_virtual",
                "available_extended",
            )
        ]

    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return {"status": "mesure indisponible"}
    return {
        "total_gib": round(status.total_physical / 1024**3, 2),
        "available_gib": round(status.available_physical / 1024**3, 2),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--services", action="store_true", help="Tester aussi Docker et Ollama")
    args = parser.parse_args()
    report = {
        "python": platform.python_version(),
        "executable": sys.executable,
        "virtualenv": sys.prefix != sys.base_prefix,
        "python_supported": sys.version_info[:2] == (3, 13),
        "memory": memory(),
        "disk_free_gib": round(shutil.disk_usage(ROOT).free / 1024**3, 2),
        "professor_pdfs": [
            str(p.relative_to(ROOT))
            for p in (ROOT / "data/professor").rglob("*")
            if p.is_file() and p.suffix.lower() == ".pdf"
        ],
        "tools": {name: shutil.which(name) for name in ("py", "pip", "ollama", "docker")},
    }
    ok = report["virtualenv"] and report["python_supported"]
    try:
        with (ROOT / "pyproject.toml").open("rb") as handle:
            tomllib.load(handle)
        from maintidoc.core.settings import Settings

        Settings(_env_file=ROOT / ".env")
        report["configuration"] = "OK (sans affichage de secrets)"
        example_path = ROOT / ".env.example"
        if not example_path.is_file():
            raise FileNotFoundError(".env.example absent")
        Settings(_env_file=example_path)
        report["configuration_example"] = "OK (valeurs du fichier exemple acceptées)"
        report["maintidoc"] = importlib.metadata.version("maintidoc")
        report["pip_check"] = command([sys.executable, "-m", "pip", "check"])
        ok = ok and report["pip_check"]["ok"]
    except (ImportError, ValueError, OSError, importlib.metadata.PackageNotFoundError) as exc:
        report["configuration"] = type(exc).__name__
        ok = False

    if args.services:
        report["docker"] = command(["docker", "info", "--format", "{{json .ServerVersion}}"])
        try:
            # Diagnostic exclusivement local ; aucun proxy ni envoi de données.
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open("http://127.0.0.1:11434/api/version", timeout=5) as response:
                report["ollama"] = {"ok": True, "version": json.load(response)}
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            report["ollama"] = {"ok": False, "error": str(exc)}
        ok = ok and report["docker"]["ok"] and report["ollama"]["ok"]
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
