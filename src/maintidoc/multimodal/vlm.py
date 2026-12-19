"""VLM locaux à activation explicite ; aucun import lourd dans le processus API."""

import json
import threading
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from typing import Literal

import httpx
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from maintidoc.core.errors import Unavailable
from maintidoc.core.resources import require_model_memory
from maintidoc.core.worker import run_worker
from maintidoc.multimodal.vlm_models import AnalysisInput, VLMProposal, VLMVerdict

TARGETS = {
    "academic": (
        "Qwen/Qwen2.5-VL-7B-Instruct",
        "cc594898137f460bfe9f0759e9844b3ce807cfb5",
        "models/qwen2.5-vl-7b",
        40.0,
    ),
    "light": (
        "HuggingFaceTB/SmolVLM-500M-Instruct",
        "753c1752602b5e739af7a7fa6947a635051897a3",
        "models/smolvlm-500m",
        5.0,
    ),
}
_LOCK = threading.RLock()


class VLMOptions(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MAINTIDOC_VLM_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    enabled: bool = False
    device: Literal["cpu", "cuda"] = "cpu"
    profile: Literal["academic", "light"] = "academic"
    threads: int = Field(default=2, ge=1, le=4)
    max_new_tokens: int = Field(default=512, ge=64, le=512)
    max_input_tokens: int = Field(default=2048, ge=512, le=4096)
    timeout_seconds: int = Field(default=180, ge=30, le=600)
    ollama_url: str = "http://127.0.0.1:11434"


def verify_vlm_cache(directory: Path, model: str, revision: str) -> None:
    try:
        manifest = json.loads((directory / "cache-manifest.json").read_text("utf-8"))
        files = manifest["files"]
        if manifest["model_id"] != model or manifest["revision"] != revision:
            raise ValueError("Cache d'une autre révision.")
        if "config.json" not in files or not any(p.endswith(".safetensors") for p in files):
            raise ValueError("Cache incomplet.")
        actual = {p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file()}
        if actual - {"cache-manifest.json"} != set(files):
            raise ValueError("Inventaire du cache incohérent.")
        for name, expected in files.items():
            path = (directory / name).resolve()
            if not path.is_relative_to(directory.resolve()) or path.suffix in (".py", ".bin"):
                raise ValueError("Cache non autorisé.")
            digest = sha256()
            with path.open("rb") as handle:
                for block in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(block)
            if digest.hexdigest() != expected:
                raise ValueError("Poids ou configuration altérés.")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise Unavailable(
            "Cache VLM absent, incomplet ou non vérifié ; aucun téléchargement."
        ) from exc


class LocalVisionLanguageModel:
    def __init__(self, options: VLMOptions | None = None):
        self.options = options or VLMOptions()
        self.model_id, self.revision, cache, self.minimum_free_gib = TARGETS[self.options.profile]
        self.cache = Path(cache)
        if self.options.device == "cuda":
            self.minimum_free_gib = 8.0 if self.options.profile == "academic" else 6.0

    @property
    def execution_mode(self):
        return "local" if self.options.enabled else "disabled"

    def ensure_available(self) -> None:
        if not self.options.enabled:
            raise Unavailable("Analyse VLM désactivée ; aucun modèle téléchargé ou chargé.")
        require_model_memory(self.minimum_free_gib)
        verify_vlm_cache(self.cache, self.model_id, self.revision)
        if self.options.device == "cuda":
            # Environnement GPU isolé : RAM ici, VRAM vérifiée dans le worker avant les poids.
            return
        try:
            with httpx.Client(timeout=3, trust_env=False) as client:
                response = client.get(self.options.ollama_url + "/api/ps")
                response.raise_for_status()
                if response.json().get("models"):
                    raise Unavailable("Décharger Ollama avant d'utiliser le VLM.")
        except (httpx.HTTPError, ValueError) as exc:
            raise Unavailable("Impossible de vérifier le déchargement Ollama.") from exc

    def _call(self, request: AnalysisInput, proposal: VLMProposal | None = None):
        with _LOCK:
            self.ensure_available()
            response = run_worker(
                "maintidoc.multimodal.vlm_worker",
                {
                    "cache": str(self.cache.resolve()),
                    "profile": self.options.profile,
                    "device": self.options.device,
                    "input": request.model_dump(),
                    "proposal": proposal.model_dump() if proposal else None,
                    "output_schema": (VLMVerdict if proposal else VLMProposal).model_json_schema(),
                    "threads": self.options.threads,
                    "max_input_tokens": self.options.max_input_tokens,
                    "max_new_tokens": self.options.max_new_tokens,
                },
                SimpleNamespace(
                    model_min_free_gib=self.minimum_free_gib,
                    memory_stop_gib=1.0,
                    cpu_threads=self.options.threads,
                ),
                "vlm",
                self.options.timeout_seconds,
            )
            return response["text"]

    def propose(self, request: AnalysisInput) -> VLMProposal:
        return VLMProposal.model_validate_json(self._call(request))

    def verify(self, request: AnalysisInput, proposal: VLMProposal) -> VLMVerdict:
        return VLMVerdict.model_validate_json(self._call(request, proposal))

    def unload(self) -> None:
        """Chaque appel utilise un worker temporaire, terminé avant le retour."""
