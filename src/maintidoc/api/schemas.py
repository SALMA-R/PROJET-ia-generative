"""Entrées et sorties publiques validées."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from maintidoc.ingestion.models import DocumentMetadata


class DocumentInfo(DocumentMetadata):
    document_id: str


class IngestResponse(BaseModel):
    document_id: str
    passages: int
    warnings: list[str]


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=3, max_length=2000)


class Source(BaseModel):
    number: int
    document_id: str
    passage_id: str
    document: str
    version: str
    page: int
    quote: str
    url: str


class Answer(BaseModel):
    status: Literal["answered", "no_source", "clarification", "unverified"]
    answer: str
    sources: list[Source] = Field(default_factory=list)
    mode: Literal["generative", "extractive", "none"] = "none"


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    services: dict[str, str]
    profile: str = "academic"
    embedding_model: str = "BAAI/bge-m3"
    collection: str = "maintidoc_text_v1"
