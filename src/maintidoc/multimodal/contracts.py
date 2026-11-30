"""Interfaces futures : pas d'import Transformers, de modèle ou de connexion réseau."""

from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

from maintidoc.multimodal.schemas import VisualAsset, VisualObservation
from maintidoc.multimodal.search_models import VisualResult, VisualSpace


class CrossModalEncoder(Protocol):
    @property
    def space(self) -> VisualSpace: ...

    dimension: int
    text_model_id: str
    image_model_id: str

    def encode_text(self, texts: Sequence[str]) -> list[list[float]]: ...

    def encode_images(self, paths: Sequence[Path]) -> list[list[float]]: ...

    def unload(self) -> None: ...


class VisionLanguageModel(Protocol):
    def describe(self, asset: VisualAsset, local_path: Path) -> list[VisualObservation]: ...

    def unload(self) -> None: ...


class TextReranker(Protocol):
    """Classe des textes/légendes ; ne reçoit jamais directement les pixels."""

    def score(self, question: str, authorized_texts: Sequence[str]) -> list[float]: ...

    def unload(self) -> None: ...


class VisualSearch(Protocol):
    def search(
        self, vector: Sequence[float], *, server_groups: Sequence[str], limit: int
    ) -> list[VisualResult]: ...
