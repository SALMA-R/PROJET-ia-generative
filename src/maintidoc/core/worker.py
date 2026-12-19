"""Exécution isolée avec arrêt sur réserve mémoire basse et délai borné."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

from maintidoc.core.errors import Unavailable
from maintidoc.core.execution import bounded_timeout, reserve_call
from maintidoc.core.resources import available_memory_gib, require_model_memory


def stop_worker(process):
    """Sous Windows, arrêter aussi l'enfant créé par le lanceur .venv."""
    if process.poll() is not None:
        return
    if sys.platform == "win32":
        subprocess.run(
            ["taskkill", "/PID", str(process.pid), "/T", "/F"],
            capture_output=True,
            timeout=10,
            check=False,
        )
    else:
        process.kill()
    process.communicate(timeout=10)


def run_worker(module: str, request: dict, settings, label: str, timeout: int):
    reserve_call("model")
    timeout = bounded_timeout(timeout)
    require_model_memory(settings.model_min_free_gib)
    env = dict(
        os.environ,
        HF_HUB_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
        PYTHONIOENCODING="utf-8",
        OMP_NUM_THREADS=str(settings.cpu_threads),
    )
    process = subprocess.Popen(
        [sys.executable, "-m", module],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        env=env,
    )
    start, minimum, first = time.monotonic(), available_memory_gib(), True
    try:
        while True:
            free = available_memory_gib()
            if free is not None:
                minimum = min(minimum, free) if minimum is not None else free
                if free < settings.memory_stop_gib:
                    raise Unavailable(f"{label} interrompu : réserve mémoire insuffisante.")
            if time.monotonic() - start > timeout:
                raise Unavailable(f"{label} interrompu : délai dépassé.")
            try:
                output, error = process.communicate(
                    json.dumps(request) if first else None, timeout=0.25
                )
                break
            except subprocess.TimeoutExpired:
                first = False
        if process.returncode != 0:
            Path("artifacts").mkdir(exist_ok=True)
            Path(f"artifacts/{label}-last-error.log").write_text(error, encoding="utf-8")
            raise Unavailable(f"Échec du processus {label} ; consulter le journal local.")
        return json.loads(output)
    finally:
        if process.poll() is None:
            stop_worker(process)
        Path("artifacts").mkdir(exist_ok=True)
        with Path("artifacts/memory-models.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps(
                    {
                        "stage": label,
                        "minimum_free_gib": minimum,
                        "seconds": time.monotonic() - start,
                    }
                )
                + "\n"
            )
