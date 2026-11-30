"""Contrats documentaires partagés entre ingestion, index et API."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DocumentMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=160, pattern=r"^[^/\\\x00-\x1f]+\.pdf$")
    version: str = Field(min_length=1, max_length=40)
    equipment_family: str = Field(min_length=1, max_length=80)
    allowed_groups: list[str] = Field(min_length=1, max_length=20)
    synthetic: bool = False

    @field_validator("allowed_groups")
    @classmethod
    def groups(cls, values: list[str]) -> list[str]:
        if any(
            not v or len(v) > 64 or not v.replace("_", "").replace("-", "").isalnum()
            for v in values
        ):
            raise ValueError("Groupes invalides")
        return sorted(set(values))


class PageText(BaseModel):
    page: int = Field(ge=1)
    text: str
    extraction: Literal["text", "ocr"] = "text"


class Chunk(BaseModel):
    passage_id: str
    document_id: str
    content_sha256: str
    metadata: DocumentMetadata
    page: int = Field(ge=1)
    start: int = Field(ge=0)
    end: int = Field(ge=0)
    text: str
    extraction: Literal["text", "ocr"]
    embedding_model: str = "BAAI/bge-m3"
    embedding_revision: str = ""
    profile: str = "academic"
    schema_version: int = 1


class SearchHit(BaseModel):
    chunk: Chunk
    score: float
