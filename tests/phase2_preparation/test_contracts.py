"""Tests de préparation sans réseau, service, modèle ni conftest V1."""

import unittest

from pydantic import ValidationError

from maintidoc.multimodal.schemas import (
    AssetMetadata,
    Clarification,
    MultimodalAnswer,
    MultimodalCitation,
    Region,
    VisualAsset,
)
from maintidoc.training.schemas import RankingExample, validate_splits


def example(**changes):
    return RankingExample.model_validate(
        {
            "query_id": "q1",
            "query": "Question fictive ?",
            "candidate_id": "p1",
            "candidate_text": "Passage fictif pour tester le contrat.",
            "source_document_ids": ["doc1"],
            "leakage_group": "family1",
            "equipment_family": "pompes",
            "allowed_groups": ["pompes"],
            "modality": "text",
            "relevance": 3,
            "split": "train",
            "annotator": "fixture",
            "synthetic": True,
            **changes,
        }
    )


class ContractsTest(unittest.TestCase):
    def test_region(self):
        Region(x0=0, y0=0, x1=1, y1=1)
        for bounds in (
            dict(x0=0.8, y0=0, x1=0.2, y1=1),
            dict(x0=0, y0=0, x1=float("nan"), y1=1),
        ):
            with self.assertRaises(ValidationError):
                Region(**bounds)

    def test_asset_provenance_and_photo(self):
        metadata = AssetMetadata(
            name="photo.jpg", version="1", equipment_family="pompes", allowed_groups=["pompes"]
        )
        fields = dict(asset_id="a1", sha256="a" * 64, metadata=metadata, extraction_version="1")
        VisualAsset(**fields, kind="photograph")
        with self.assertRaises(ValidationError):
            VisualAsset(**fields, kind="figure")
        VisualAsset(**fields, kind="figure", document_id="doc1", page=1)

    def test_citation(self):
        fields = dict(number=1, asset_id="a1", document="manuel.pdf", version="1")
        with self.assertRaises(ValidationError):
            MultimodalCitation(**fields, modality="text")
        citation = MultimodalCitation(
            **fields,
            modality="text",
            document_id="doc1",
            page=1,
            passage_id="p1",
            quote="Preuve fictive",
        )
        MultimodalAnswer(status="answered", answer="Réponse fictive", citations=[citation])
        with self.assertRaises(ValidationError):
            MultimodalCitation(**fields, modality="image", quote="Description générée")

    def test_answer_abstention(self):
        with self.assertRaises(ValidationError):
            MultimodalAnswer(status="answered", answer="Sans preuve")
        with self.assertRaises(ValidationError):
            MultimodalAnswer(status="clarification", answer="Image floue")
        MultimodalAnswer(
            status="clarification",
            answer="Image floue",
            clarification=Clarification(
                question="Pouvez-vous préciser ?", requested="sharper_image"
            ),
        )

    def test_unknown_field(self):
        with self.assertRaises(ValidationError):
            Clarification(
                question="Quelle référence ?", requested="equipment_reference", admin=True
            )

    def test_valid_splits(self):
        validate_splits(
            [
                example(),
                example(
                    query_id="q2",
                    candidate_id="p2",
                    source_document_ids=["doc2"],
                    leakage_group="family2",
                    split="validation",
                ),
            ]
        )

    def test_leakage_and_duplicates(self):
        for changes in (
            {"source_document_ids": ["doc1"], "leakage_group": "family2"},
            {"source_document_ids": ["doc2"], "leakage_group": "family1"},
            {"source_document_ids": ["doc2"], "leakage_group": "family2", "query_id": "q1"},
        ):
            with self.assertRaises(ValueError):
                validate_splits(
                    [
                        example(),
                        example(
                            **{
                                "query_id": "q2",
                                "candidate_id": "p2",
                                "split": "test",
                                **changes,
                            }
                        ),
                    ]
                )
        with self.assertRaises(ValueError):
            validate_splits([example(), example()])

    def test_grade(self):
        for grade in (-1, 4, True):
            with self.assertRaises(ValidationError):
                example(relevance=grade)


if __name__ == "__main__":
    unittest.main()
