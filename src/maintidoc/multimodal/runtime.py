"""Options serveur des canaux visuels ; aucune activation implicite de modèle."""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

from maintidoc.multimodal.clip_encoder import ClipOptions


class MultimodalOptions(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MAINTIDOC_MM_", env_file=".env", extra="ignore")
    clip_enabled: bool = False
    clip_device: Literal["cpu", "cuda"] = "cpu"
    reranker_device: Literal["cpu", "cuda"] = "cpu"
    reranker_enabled: bool = False
    reranker_cache: Path = Path("models/mmarco-minilm-reranker")
    reranker_adapted: bool = False

    def clip_options(self):
        return ClipOptions(enabled=self.clip_enabled, device=self.clip_device)
