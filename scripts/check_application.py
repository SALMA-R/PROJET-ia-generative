"""État réel des ressources/services, aucune inférence et aucun téléchargement."""

import argparse
import importlib.metadata
import json
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import httpx

from maintidoc.core.resources import available_memory_gib


def observe():
    result = {
        "observed_at_utc": datetime.now(UTC).isoformat(),
        "ram_free_gib": available_memory_gib(),
        "disk_free_gib": shutil.disk_usage(".").free / 2**30,
        "models_loaded_by_check": False,
        "services": {},
        "packages": {},
    }
    for name in ["langgraph", "mcp", "psycopg", "minio", "SQLAlchemy", "mlflow-skinny"]:
        try:
            result["packages"][name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            result["packages"][name] = "missing"
    with httpx.Client(timeout=2, trust_env=False) as client:
        for name, url in {
            "qdrant": "http://127.0.0.1:6333/collections",
            "ollama_models": "http://127.0.0.1:11434/api/tags",
            "ollama_loaded": "http://127.0.0.1:11434/api/ps",
            "api_v1": "http://127.0.0.1:8000/health",
            "api_complete": "http://127.0.0.1:8003/maintenance/health",
            "streamlit": "http://127.0.0.1:8503/_stcore/health",
            "minio": "http://127.0.0.1:9000/minio/health/live",
        }.items():
            try:
                response = client.get(url)
                result["services"][name] = {"http_status": response.status_code}
                if name.startswith("ollama_") and response.status_code == 200:
                    result["services"][name]["data"] = response.json()
            except httpx.HTTPError:
                result["services"][name] = {"status": "unreachable"}
    try:
        docker = subprocess.run(
            ["docker", "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        result["services"]["docker"] = {
            "returncode": docker.returncode,
            "server_version": docker.stdout.strip(),
        }
    except (OSError, subprocess.TimeoutExpired):
        result["services"]["docker"] = {"status": "unavailable"}
    result["model_directories"] = [p.name for p in Path("models").iterdir() if p.is_dir()]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = observe()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
