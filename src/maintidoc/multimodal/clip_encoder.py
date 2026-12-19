"""Adaptateur CLIP désactivé par défaut ; calcul local isolé et sans téléchargement."""

import json
import math
import threading
from collections.abc import Sequence
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from typing import Literal

import httpx
from pydantic import Field

from maintidoc.core.errors import Unavailable
from maintidoc.core.worker import run_worker
from maintidoc.multimodal.schemas import Contract
from maintidoc.multimodal.search_models import VisualSpace

TEXT_MODEL = "sentence-transformers/clip-ViT-B-32-multilingual-v1"
IMAGE_MODEL = "sentence-transformers/clip-ViT-B-32"
_MODEL_LOCK = threading.Lock()


class ClipOptions(Contract):
    enabled: bool = False
    device: Literal["cpu", "cuda"] = "cpu"
    text_cache: Path = Path("models/clip-multilingual-text")
    image_cache: Path = Path("models/clip-b32-image")
    text_revision: str | None = Field(
        default="58edf8cada9e398793dca955574a48cbb7f18be2", pattern=r"^[a-f0-9]{40}$"
    )
    image_revision: str | None = Field(
        default="327ab6726d33c0e22f920c83f2ff9e4bd38ca37f", pattern=r"^[a-f0-9]{40}$"
    )
    minimum_free_gib: float = Field(default=4.0, ge=4.0)
    reserve_gib: float = Field(default=1.0, ge=1.0)
    threads: int = Field(default=2, ge=1, le=4)
    timeout_seconds: int = Field(default=180, ge=30, le=600)
    ollama_url: str = "http://127.0.0.1:11434"


def normalized_vectors(vectors, count: int, dimension: int) -> list[list[float]]:
    if len(vectors) != count:
        raise ValueError("Nombre de vecteurs incohérent.")
    result = []
    for vector in vectors:
        if len(vector) != dimension or any(not math.isfinite(v) for v in vector):
            raise ValueError("Dimension ou valeur vectorielle invalide.")
        norm = math.sqrt(sum(v * v for v in vector))
        if not math.isfinite(norm) or norm <= 0:
            raise ValueError("Vecteur nul ou norme invalide.")
        result.append([v / norm for v in vector])
    return result


def verify_cache(directory: Path, model_id: str, revision: str) -> None:
    """Manifeste produit après une acquisition autorisée ; aucune acquisition implicite."""
    try:
        manifest = json.loads((directory / "cache-manifest.json").read_text(encoding="utf-8"))
        files = manifest["files"]
        if manifest["model_id"] != model_id or manifest["revision"] != revision:
            raise ValueError("Identité de cache différente.")
        if "modules.json" not in files or not any(p.endswith(".safetensors") for p in files):
            raise ValueError("Cache incomplet.")
        actual = {p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file()}
        if actual - {"cache-manifest.json"} != set(files):
            raise ValueError("Inventaire du cache incohérent.")
        for relative, expected in files.items():
            path = (directory / relative).resolve()
            if not path.is_relative_to(directory.resolve()) or path.suffix in (".bin", ".py"):
                raise ValueError("Format de cache non autorisé.")
            digest = sha256()
            with path.open("rb") as handle:
                for block in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(block)
            if digest.hexdigest() != expected:
                raise ValueError("Empreinte du cache différente.")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise Unavailable(
            "Cache CLIP absent, incomplet ou non vérifié ; aucun téléchargement."
        ) from exc


class LocalClipEncoder:
    dimension = 512
    text_model_id = TEXT_MODEL
    image_model_id = IMAGE_MODEL

    def __init__(self, options: ClipOptions | None = None):
        self.options = options or ClipOptions()

    @property
    def space(self) -> VisualSpace:
        if not self.options.text_revision or not self.options.image_revision:
            raise Unavailable("Renseigner les deux révisions CLIP vérifiées avant activation.")
        return VisualSpace(
            text_model=TEXT_MODEL,
            image_model=IMAGE_MODEL,
            text_revision=self.options.text_revision,
            image_revision=self.options.image_revision,
        )

    def encode_text(self, texts: Sequence[str]) -> list[list[float]]:
        if any(not text.strip() or len(text) > 2000 for text in texts):
            raise ValueError("Texte vide ou trop long pour la recherche visuelle.")
        return self._encode("text", list(texts))

    def encode_images(self, paths: Sequence[Path]) -> list[list[float]]:
        return self._encode("image", [str(path.resolve()) for path in paths])

    def _encode(self, modality: str, inputs: list) -> list[list[float]]:
        if not self.options.enabled:
            raise Unavailable("CLIP désactivé ; aucun poids n'a été chargé.")
        if not inputs:
            return []
        space = self.space
        directory = self.options.text_cache if modality == "text" else self.options.image_cache
        model = TEXT_MODEL if modality == "text" else IMAGE_MODEL
        revision = space.text_revision if modality == "text" else space.image_revision
        with _MODEL_LOCK:
            verify_cache(directory, model, revision)
            if self.options.device == "cpu":
                try:
                    with httpx.Client(timeout=3, trust_env=False) as client:
                        response = client.get(self.options.ollama_url + "/api/ps")
                        response.raise_for_status()
                        if response.json().get("models"):
                            raise Unavailable("Décharger Ollama avant un encodage CLIP.")
                except (httpx.HTTPError, ValueError) as exc:
                    raise Unavailable("Impossible de vérifier le déchargement Ollama.") from exc
            settings = SimpleNamespace(
                model_min_free_gib=self.options.minimum_free_gib,
                memory_stop_gib=self.options.reserve_gib,
                cpu_threads=self.options.threads,
            )
            vectors = []
            # Un worker / une entrée : les deux tours ne cohabitent jamais en RAM.
            for item in inputs:
                response = run_worker(
                    "maintidoc.multimodal.clip_worker",
                    {
                        "modality": modality,
                        "device": self.options.device,
                        "cache": str(directory.resolve()),
                        "input": item,
                        "threads": self.options.threads,
                    },
                    settings,
                    "clip",
                    self.options.timeout_seconds,
                )
                vectors.extend(normalized_vectors(response["vectors"], 1, self.dimension))
            return vectors

    def unload(self) -> None:
        """Le worker est déjà terminé lorsque encode_* retourne, même en cas d'erreur."""
