"""Métadonnées d'extraction, sans vecteurs ni dépendance à un modèle."""

from pathlib import PurePosixPath
from typing import Literal, Self

from pydantic import Field, field_validator, model_validator

from maintidoc.multimodal.schemas import Contract, Region, VisualAsset


class ExtractionOptions(Contract):
    max_pdf_bytes: int = Field(default=20 * 1024 * 1024, ge=1, le=20 * 1024 * 1024)
    max_pages: int = Field(default=100, ge=1, le=100)
    max_assets: int = Field(default=200, ge=1, le=200)
    max_native_pixels: int = Field(default=16_000_000, ge=1, le=16_000_000)
    max_render_pixels: int = Field(default=1_000_000, ge=4096, le=1_000_000)
    max_side: int = Field(default=1024, ge=64, le=2048)
    max_drawings_per_page: int = Field(default=2000, ge=1, le=2000)
    page_previews: bool = False
    minimum_free_gib: float = Field(default=1.5, ge=1.5)


class TextAssociation(Contract):
    text_block_id: str
    text: str
    region: Region
    method: Literal["unique_caption_geometry", "nearby_geometry"]
    passage_ids: list[str] = Field(default_factory=list)


class PreparedVisual(Contract):
    asset: VisualAsset
    figure_id: str
    method: Literal["embedded_image", "inline_render", "vector_render", "page_preview"]
    # Source PDF immuable pour chaque dérivé ; original image extrait si disponible.
    source_pdf_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    original_path: str | None = None
    original_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    prepared_path: str
    prepared_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    width: int = Field(ge=1)
    height: int = Field(ge=1)
    rotation: int
    caption: TextAssociation | None = None
    nearby_text: list[TextAssociation] = Field(default_factory=list)
    semantic_status: Literal["unclassified_visual", "page_preview"]

    @field_validator("prepared_path", "original_path")
    @classmethod
    def relative_artifact_path(cls, value):
        if value is not None and (
            not value.strip()
            or "\\" in value
            or ":" in value
            or "\x00" in value
            or PurePosixPath(value).is_absolute()
            or ".." in PurePosixPath(value).parts
        ):
            raise ValueError("Chemin relatif interne requis pour un artefact.")
        return value

    @model_validator(mode="after")
    def coherent(self) -> Self:
        if self.asset.sha256 != self.prepared_sha256:
            raise ValueError("Empreintes du visuel et du dérivé incohérentes.")
        if not self.asset.document_id or self.asset.page is None:
            raise ValueError("Un visuel PDF exige document et page.")
        if (self.original_path is None) != (self.original_sha256 is None):
            raise ValueError("Chemin et empreinte de l'original doivent être fournis ensemble.")
        if (self.method == "page_preview") != (self.semantic_status == "page_preview"):
            raise ValueError("Statut d'aperçu incohérent avec la méthode.")
        return self

    def qdrant_payload(self) -> dict:
        """Payload prêt à valider ; aucun vecteur fictif ni écriture Qdrant."""
        return {
            "schema_version": 2,
            "asset_id": self.asset.asset_id,
            "figure_id": self.figure_id,
            "document_id": self.asset.document_id,
            "metadata": self.asset.metadata.model_dump(),
            "allowed_groups": self.asset.metadata.allowed_groups,
            "page": self.asset.page,
            "region": self.asset.region.model_dump() if self.asset.region else None,
            "source_pdf_sha256": self.source_pdf_sha256,
            "prepared_sha256": self.prepared_sha256,
            "method": self.method,
            "semantic_status": self.semantic_status,
            "caption": self.caption.model_dump() if self.caption else None,
            "nearby_text": [item.model_dump() for item in self.nearby_text],
            "extraction_version": self.asset.extraction_version,
            "embedding_status": "pending",
            "retrieval_eligible": self.method != "page_preview",
        }


class ExtractionManifest(Contract):
    schema_version: Literal[2] = 2
    run_id: str = Field(pattern=r"^[a-f0-9]{64}$")
    document_id: str
    source_pdf_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    source_pdf_path: Literal["source.pdf"] = "source.pdf"
    options: ExtractionOptions
    pages: int = Field(ge=1, le=100)
    assets: list[PreparedVisual] = Field(max_length=200)
    warnings: list[str]

    @model_validator(mode="after")
    def coherent(self) -> Self:
        if self.pages > self.options.max_pages or len(self.assets) > self.options.max_assets:
            raise ValueError("Le manifeste dépasse ses limites d'extraction.")
        ids = [item.asset.asset_id for item in self.assets]
        if len(set(ids)) != len(ids):
            raise ValueError("Identifiant de visuel dupliqué.")
        metadata = self.assets[0].asset.metadata if self.assets else None
        for item in self.assets:
            if (
                item.asset.document_id != self.document_id
                or item.source_pdf_sha256 != self.source_pdf_sha256
                or item.asset.page > self.pages
                or item.asset.metadata != metadata
            ):
                raise ValueError(
                    "Document, page, empreinte ou droits incohérents dans le manifeste."
                )
        return self
