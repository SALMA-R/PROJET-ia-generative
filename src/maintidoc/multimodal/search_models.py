"""Identité d'espace vectoriel et résultats traçables, indépendants des modèles."""

from hashlib import sha256
from typing import Literal

from pydantic import Field

from maintidoc.multimodal.extraction_models import PreparedVisual
from maintidoc.multimodal.schemas import Contract


class VisualSpace(Contract):
    text_model: str = Field(min_length=1)
    image_model: str = Field(min_length=1)
    text_revision: str = Field(pattern=r"^[a-f0-9]{40}$")
    image_revision: str = Field(pattern=r"^[a-f0-9]{40}$")
    dimension: int = Field(default=512, ge=1, le=4096)
    preprocessing: str = "clip-b32-processor-v1"

    @property
    def fingerprint(self) -> str:
        return sha256(self.model_dump_json().encode()).hexdigest()

    @property
    def vector_name(self) -> str:
        return "visual_" + self.fingerprint


class VisualResult(Contract):
    prepared: PreparedVisual
    score: float = Field(allow_inf_nan=False)
    run_id: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")


class RetrievalEvidence(Contract):
    key: str
    modality: Literal["text", "image"]
    document_id: str
    document: str
    version: str
    page: int = Field(ge=1)
    equipment_family: str
    allowed_groups: tuple[str, ...] = Field(min_length=1)
    passage_id: str | None = None
    asset_id: str | None = None
    figure_id: str | None = None
    # Texte réellement extrait uniquement ; une image sans texte garde une chaîne vide.
    text: str = ""


class FusedResult(Contract):
    evidence: RetrievalEvidence
    rrf_score: float = Field(ge=0, allow_inf_nan=False)
    channel_ranks: dict[str, int]
    rerank_score: float | None = Field(default=None, allow_inf_nan=False)
