"""Contrats du VLM : propositions non fiables et réponse validée par le serveur."""

from typing import Literal, Protocol

from pydantic import Field

from maintidoc.multimodal.photos import PhotoRecord
from maintidoc.multimodal.schemas import (
    Clarification,
    Contract,
    MultimodalAnswer,
    Region,
    Uncertainty,
)


class ContextInput(Contract):
    source_id: str
    modality: Literal["text", "image"]
    text: str = Field(max_length=1200)
    image_png_b64: str | None = None


class AnalysisInput(Contract):
    question: str = Field(min_length=3, max_length=2000)
    photo_id: str
    photo_png_b64: str
    contexts: list[ContextInput] = Field(max_length=4)


class EvidenceDraft(Contract):
    source_id: str
    quote: str | None = Field(default=None, min_length=20, max_length=1200)


class ObservationDraft(Contract):
    description: str = Field(min_length=1, max_length=1000)
    region: Region | None = None
    certainty: Literal["low", "medium", "high"] = "low"


class VLMProposal(Contract):
    status: Literal["answer", "clarification", "insufficient_evidence"]
    image_readable: bool = Field(strict=True)
    answer: str = Field(min_length=1, max_length=2000)
    evidence: list[EvidenceDraft] = Field(default_factory=list, max_length=4)
    observations: list[ObservationDraft] = Field(default_factory=list, max_length=8)
    uncertainties: list[Uncertainty] = Field(default_factory=list, max_length=8)
    clarification: Clarification | None = None


class VLMVerdict(Contract):
    supported: bool = Field(strict=True)
    used_source_ids: list[str] = Field(default_factory=list, max_length=4)


class AnalysisVLM(Protocol):
    execution_mode: Literal["disabled", "simulated", "local"]
    model_id: str

    def ensure_available(self) -> None: ...

    def propose(self, request: AnalysisInput) -> VLMProposal: ...

    def verify(self, request: AnalysisInput, proposal: VLMProposal) -> VLMVerdict: ...

    def unload(self) -> None: ...


class ImageAnalysisResponse(Contract):
    photo_id: str
    execution_mode: Literal["disabled", "simulated", "local"]
    model_id: str
    structured_output_received: bool = False
    analysis: MultimodalAnswer


class PhotoReceipt(Contract):
    """Reçu public sans propriétaire, chemin disque ou octets originaux."""

    photo_id: str
    width: int
    height: int
    quality_flags: list[str]

    @classmethod
    def from_record(cls, record: PhotoRecord):
        return cls(**{key: getattr(record, key) for key in cls.model_fields})
