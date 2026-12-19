"""Préflight et adaptateur hors ligne ; imports PyTorch réservés au worker explicite."""

import importlib.util
import json
import math
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from typing import Literal

import httpx
from pydantic import Field

from maintidoc.core.errors import Unavailable
from maintidoc.core.resources import available_memory_gib, require_model_memory
from maintidoc.core.worker import run_worker
from maintidoc.multimodal.schemas import Contract
from maintidoc.training.triplets import load_dataset

MODEL = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
REVISION = "1427fd652930e4ba29e8149678df786c240d8825"


def file_sha256(path: Path):
    digest = sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class TrainingOptions(Contract):
    cache: Path = Path("models/mmarco-minilm-reranker")
    device: Literal["cpu", "cuda"] = "cpu"
    epochs: int = Field(default=3, ge=1, le=3)
    max_length: int = Field(default=256, ge=64, le=256)
    accumulation_steps: int = Field(default=8, ge=1, le=16)
    learning_rate: float = Field(default=2e-5, gt=0, le=1e-3)
    seed: int = 42
    threads: int = Field(default=2, ge=1, le=4)
    minimum_free_gib: float = Field(default=6.0, ge=6.0)
    timeout_seconds: int = Field(default=7200, ge=60, le=43200)
    mlflow_uri: str = "sqlite:///artifacts/mlflow-reranker.db"


def verify_cache(path: Path, *, adapted=False) -> dict:
    try:
        manifest = json.loads((path / "cache-manifest.json").read_text("utf-8"))
        if manifest["model_id"] != MODEL or manifest["revision"] != REVISION:
            raise ValueError("Modèle/révision différente.")
        if manifest["kind"] != ("adapted" if adapted else "original"):
            raise ValueError("Type de checkpoint incompatible.")
        files = manifest["files"]
        actual = {p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file()}
        if set(files) != actual - {"cache-manifest.json"}:
            raise ValueError("Inventaire incomplet.")
        if "config.json" not in files or not any(n.endswith(".safetensors") for n in files):
            raise ValueError("Poids ou configuration absents.")
        for name, expected in files.items():
            target = (path / name).resolve()
            if not target.is_relative_to(path.resolve()) or target.suffix in (".bin", ".py"):
                raise ValueError("Cache non autorisé.")
            digest = sha256()
            with target.open("rb") as handle:
                for block in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(block)
            if digest.hexdigest() != expected:
                raise ValueError("Fichier de cache altéré.")
        return manifest
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise Unavailable(
            "Cache reranker absent, incompatible ou non vérifié ; aucun téléchargement."
        ) from exc


def require_idle_models():
    try:
        with httpx.Client(timeout=3, trust_env=False) as client:
            response = client.get("http://127.0.0.1:11434/api/ps")
            response.raise_for_status()
            if response.json().get("models"):
                raise Unavailable("Décharger Ollama avant le reranker.")
    except (httpx.HTTPError, ValueError) as exc:
        raise Unavailable("Impossible de vérifier le déchargement Ollama.") from exc


def training_plan(dataset: Path, options: TrainingOptions) -> dict:
    errors, manifest = [], None
    try:
        manifest, _ = load_dataset(dataset, for_training=True)
    except (OSError, ValueError, KeyError) as exc:
        errors.append(str(exc))
    if not (options.cache / "cache-manifest.json").is_file():
        errors.append("Cache reranker local non préparé.")
    for module in ("mlflow", "sqlalchemy", "alembic"):
        if importlib.util.find_spec(module) is None:
            errors.append(f"{module} absent ; aucune installation automatique.")
    free = available_memory_gib()
    if free is None or free < options.minimum_free_gib:
        errors.append("Budget RAM non satisfait ou impossible à vérifier.")
    return {
        "mode": "dry_run_no_model_no_training",
        "model": MODEL,
        "revision": REVISION,
        "options": options.model_dump(mode="json"),
        "dataset": manifest,
        "available_ram_gib": free,
        "blockers": errors,
        "cache_integrity_checked": False,
        "note": "Le lancement réel revérifie données, cache, RAM et absence d'autres modèles.",
    }


def train(dataset: Path, output: Path, options: TrainingOptions, *, execute=False):
    if not execute:
        return training_plan(dataset, options)
    load_dataset(dataset, for_training=True)
    if output.exists():
        raise ValueError("Le dossier de sortie existe : choisir un nouveau run.")
    if not output.resolve().is_relative_to(Path.cwd().resolve()):
        raise ValueError("La sortie doit rester dans le projet.")
    if not options.mlflow_uri.startswith("sqlite:///artifacts/") or ".." in options.mlflow_uri:
        raise ValueError("Suivi MLflow local sous artifacts requis.")
    if any(importlib.util.find_spec(name) is None for name in ("mlflow", "sqlalchemy", "alembic")):
        raise Unavailable("Installer les dépendances minimales du reranker avant entraînement.")
    require_model_memory(options.minimum_free_gib)
    verify_cache(options.cache)
    if options.device == "cpu":
        require_idle_models()
    return run_worker(
        "maintidoc.training.reranker_worker",
        {
            "action": "train",
            "dataset": str(dataset.resolve()),
            "output": str(output.resolve()),
            "cache": str(options.cache.resolve()),
            "options": options.model_dump(mode="json"),
        },
        SimpleNamespace(
            model_min_free_gib=options.minimum_free_gib,
            memory_stop_gib=1.5,
            cpu_threads=options.threads,
        ),
        "reranker-training",
        options.timeout_seconds,
    )


class OfflineReranker:
    """Compatible TextReranker ; un worker CPU par appel, jamais chargé à l'import."""

    def __init__(self, cache: Path, *, adapted=False, enabled=False, device="cpu"):
        if device not in {"cpu", "cuda"}:
            raise ValueError("Device attendu : cpu ou cuda.")
        self.cache, self.adapted, self.enabled = cache, adapted, enabled
        self.device = device

    def score(self, question, authorized_texts):
        if not self.enabled:
            raise Unavailable("Reranker réel désactivé.")
        if not authorized_texts:
            return []
        if not 1 <= len(authorized_texts) <= 50:
            raise ValueError("Au plus 50 passages par requête de reranking.")
        if not 3 <= len(question.strip()) <= 2000 or any(
            not t.strip() or len(t) > 10000 for t in authorized_texts
        ):
            raise ValueError("Question ou passage vide/trop long.")
        require_model_memory(4.0)
        verify_cache(self.cache, adapted=self.adapted)
        if self.device == "cpu":
            require_idle_models()
        response = run_worker(
            "maintidoc.training.reranker_worker",
            {
                "action": "score",
                "options": {"device": self.device},
                "cache": str(self.cache.resolve()),
                "question": question,
                "passages": list(authorized_texts),
            },
            SimpleNamespace(model_min_free_gib=4.0, memory_stop_gib=1.5, cpu_threads=2),
            "reranker",
            180,
        )
        scores = response["scores"]
        if len(scores) != len(authorized_texts) or any(
            not math.isfinite(score) for score in scores
        ):
            raise ValueError("Scores du reranker invalides.")
        return scores

    def unload(self):
        """Le sous-processus est terminé avant le retour de score()."""
