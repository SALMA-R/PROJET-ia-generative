"""Contrats du corpus de reranking ; aucun entraînement au chargement."""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class RankingExample(BaseModel):
    """Une paire question/candidat annotée ; plusieurs lignes par question."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    query_id: str = Field(min_length=1)
    query: str = Field(min_length=3, max_length=2000)
    candidate_id: str = Field(min_length=1)
    candidate_text: str = Field(min_length=1, max_length=10000)
    # Tous les documents dont dépendent la question ET le candidat.
    source_document_ids: list[str] = Field(min_length=1)
    leakage_group: str = Field(min_length=1)
    equipment_family: str = Field(min_length=1)
    allowed_groups: list[str] = Field(min_length=1)
    modality: Literal["text", "caption", "ocr"]
    relevance: int = Field(ge=0, le=3, strict=True)
    split: Literal["train", "validation", "test"]
    annotator: str = Field(min_length=1)
    synthetic: bool

    @model_validator(mode="after")
    def nonempty_identifiers(self) -> Self:
        if any(not item.strip() for item in self.source_document_ids + self.allowed_groups):
            raise ValueError("Les identifiants et groupes ne peuvent pas être vides.")
        return self


def validate_splits(records: list[RankingExample]) -> None:
    """Refuse les fuites connues et les doublons ; ne certifie pas les annotations."""
    owners: dict[tuple[str, str], str] = {}
    pairs: set[tuple[str, str]] = set()
    for row in records:
        pair = (row.query_id, row.candidate_id)
        if pair in pairs:
            raise ValueError("Paire question/candidat dupliquée.")
        pairs.add(pair)
        keys = [("query", row.query_id), ("group", row.leakage_group)]
        keys.extend(("document", value) for value in row.source_document_ids)
        for key in keys:
            if key in owners and owners[key] != row.split:
                raise ValueError(f"Fuite entre partitions : {key[0]} {key[1]}.")
            owners[key] = row.split
