"""Contrats préparatoires V2 ; aucun branchement aux endpoints V1."""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from maintidoc.ingestion.models import DocumentMetadata


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class AssetMetadata(DocumentMetadata):
    """Même politique de groupes que la V1, nom compatible PDF et photographie."""

    name: str = Field(min_length=1, max_length=160, pattern=r"^[^/\\\x00-\x1f]+$")


class Region(Contract):
    """Coordonnées normalisées dans la page/image orientée, origine en haut à gauche."""

    x0: float = Field(ge=0, le=1, allow_inf_nan=False)
    y0: float = Field(ge=0, le=1, allow_inf_nan=False)
    x1: float = Field(ge=0, le=1, allow_inf_nan=False)
    y1: float = Field(ge=0, le=1, allow_inf_nan=False)

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.x0 >= self.x1 or self.y0 >= self.y1:
            raise ValueError("La région doit avoir une aire positive.")
        return self


class VisualAsset(Contract):
    asset_id: str = Field(min_length=1, max_length=128)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    kind: Literal[
        "photograph", "figure", "diagram", "page_render", "embedded_image", "vector_candidate"
    ]
    metadata: AssetMetadata
    document_id: str | None = None
    page: int | None = Field(default=None, ge=1)
    region: Region | None = None
    extraction_version: str = Field(min_length=1)

    @model_validator(mode="after")
    def provenance(self) -> Self:
        if self.kind != "photograph" and (not self.document_id or self.page is None):
            raise ValueError("Un visuel documentaire exige un document et une page.")
        if (self.document_id is None) != (self.page is None):
            raise ValueError("Document et page doivent être fournis ensemble.")
        return self


class VisualSearchHit(Contract):
    asset: VisualAsset
    score: float = Field(allow_inf_nan=False)


class MultimodalCitation(Contract):
    """Référence construite par le serveur après contrôle ACL et provenance."""

    number: int = Field(ge=1)
    asset_id: str = Field(min_length=1)
    document_id: str | None = None
    document: str = Field(min_length=1)
    version: str = Field(min_length=1)
    page: int | None = Field(default=None, ge=1)
    modality: Literal["text", "image"]
    passage_id: str | None = None
    figure_id: str | None = None
    source_url: str | None = None
    pdf_url: str | None = None
    quote: str | None = Field(default=None, min_length=1, max_length=1200)
    region: Region | None = None

    @model_validator(mode="after")
    def evidence(self) -> Self:
        if (self.document_id is None) != (self.page is None):
            raise ValueError("Document et page doivent être fournis ensemble.")
        if self.modality == "text" and not (
            self.document_id and self.page and self.passage_id and self.quote
        ):
            raise ValueError("Une citation textuelle exige passage, citation et page.")
        if self.modality == "image" and self.quote is not None:
            raise ValueError("Une observation visuelle n'est pas une citation textuelle.")
        return self


class Uncertainty(Contract):
    reason: Literal[
        "blur",
        "occlusion",
        "illegible_text",
        "ambiguous_equipment",
        "conflicting_sources",
        "insufficient_evidence",
        "model_unavailable",
    ]
    explanation: str = Field(min_length=1, max_length=1000)
    asset_id: str | None = None


class Clarification(Contract):
    question: str = Field(min_length=3, max_length=1000)
    requested: Literal["equipment_reference", "sharper_image", "document", "view", "question"]


class VisualObservation(Contract):
    asset_id: str = Field(min_length=1)
    description: str = Field(min_length=1, max_length=2000)
    region: Region | None = None
    # Qualitatif : ce champ n'est pas une probabilité calibrée.
    certainty: Literal["low", "medium", "high"]


class MultimodalAnswer(Contract):
    status: Literal["answered", "no_source", "clarification", "unverified"]
    answer: str = Field(min_length=1, max_length=4000)
    citations: list[MultimodalCitation] = Field(default_factory=list, max_length=8)
    observations: list[VisualObservation] = Field(default_factory=list, max_length=20)
    uncertainties: list[Uncertainty] = Field(default_factory=list, max_length=20)
    clarification: Clarification | None = None

    @model_validator(mode="after")
    def consistent(self) -> Self:
        if self.status == "answered" and not self.citations:
            raise ValueError("Une réponse exige une preuve référencée.")
        if self.status != "answered" and self.citations:
            raise ValueError("Aucune citation publiée pour une réponse non vérifiée.")
        if (self.status == "clarification") != (self.clarification is not None):
            raise ValueError("Le statut clarification exige une question dédiée.")
        numbers = [citation.number for citation in self.citations]
        if numbers != list(range(1, len(numbers) + 1)):
            raise ValueError("Numéros de citations uniques et consécutifs requis.")
        return self
