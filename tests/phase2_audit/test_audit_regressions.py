"""Régressions découvertes par audit ; fixtures synthétiques, aucun modèle."""

import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from maintidoc.evaluation.ranking import RankingBenchmark
from maintidoc.multimodal.extraction_models import (
    ExtractionManifest,
    ExtractionOptions,
    PreparedVisual,
)
from maintidoc.multimodal.schemas import AssetMetadata, VisualAsset
from maintidoc.multimodal.vlm_models import VLMProposal, VLMVerdict


def prepared():
    return PreparedVisual(
        asset=VisualAsset(
            asset_id=str(uuid4()),
            sha256="b" * 64,
            kind="embedded_image",
            metadata=AssetMetadata(
                name="SYNTHETIC.pdf",
                version="test",
                equipment_family="test",
                allowed_groups=["test"],
                synthetic=True,
            ),
            document_id="document",
            page=1,
            extraction_version="audit-fixture",
        ),
        figure_id="p001-v001",
        method="embedded_image",
        source_pdf_sha256="c" * 64,
        prepared_sha256="b" * 64,
        prepared_path="assets/prepared.png",
        width=64,
        height=64,
        rotation=0,
        semantic_status="unclassified_visual",
    )


class VisualIntegrityTests(unittest.TestCase):
    def test_rejects_conflicting_asset_hash_and_unsafe_path(self):
        value = prepared().model_dump()
        for changes in ({"prepared_sha256": "a" * 64}, {"prepared_path": "../outside.png"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                PreparedVisual.model_validate({**value, **changes})

    def test_manifest_binds_document_page_and_source_hash(self):
        item = prepared()
        manifest = ExtractionManifest(
            run_id="a" * 64,
            document_id="document",
            source_pdf_sha256="c" * 64,
            options=ExtractionOptions(),
            pages=1,
            assets=[item],
            warnings=[],
        )
        for field, value in (("document_id", "another"), ("page", 2)):
            raw = manifest.model_dump()
            raw["assets"][0]["asset"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                ExtractionManifest.model_validate(raw)
        raw = manifest.model_dump()
        raw["assets"][0]["source_pdf_sha256"] = "e" * 64
        with self.assertRaises(ValueError):
            ExtractionManifest.model_validate(raw)


class StrictVLMTests(unittest.TestCase):
    def test_model_truth_flags_must_be_json_booleans(self):
        for value in ("true", "yes", 1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                VLMVerdict(supported=value, used_source_ids=["source"])
            with self.subTest(readable=value), self.assertRaises(ValueError):
                VLMProposal(status="clarification", image_readable=value, answer="Clarifier.")


class BaselineTests(unittest.TestCase):
    def test_provided_baseline_must_preserve_frozen_retrieval_order(self):
        from maintidoc.evaluation import ranking

        # La nouvelle validation est aussi utilisée par le script d'évaluation.
        function = getattr(ranking, "evaluate_comparison", None)
        self.assertIsNotNone(function, "Une baseline importée doit être contrôlée.")

        def passage(key):
            return {
                "passage_id": key,
                "text": f"SYNTHETIC passage {key}",
                "document_id": key,
                "document_group": key,
                "document": "SYNTHETIC.pdf",
                "version": "test",
                "page": 1,
                "equipment_family": "test",
                "allowed_groups": ["test"],
                "source_sha256": "a" * 64,
            }

        benchmark = RankingBenchmark.model_validate(
            {
                "pool_origin": "retrieval",
                "synthetic": True,
                "corpus": {k: passage(k) for k in ("a", "b")},
                "queries": [
                    {
                        "query_id": "q",
                        "question": "Question ?",
                        "query_groups": ["test"],
                        "retrieved_ids": ["a", "b"],
                        "judgments": {"a": 0, "b": 3},
                    }
                ],
            }
        )
        runs = {name: {"q": ["b", "a"]} for name in ("without_reranker", "original", "adapted")}
        with self.assertRaises(ValueError):
            function(benchmark, runs)

    def test_large_partition_is_rejected_before_whole_file_read(self):
        import json
        from unittest.mock import patch

        from maintidoc.training.triplets import load_dataset

        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)
            (path / "manifest.json").write_text(
                json.dumps({"schema_version": 1, "splits": {"train": {"sha256": "a" * 64}}}),
                encoding="utf-8",
            )
            original_stat = Path.stat

            def stat(target, *args, **kwargs):
                if target.name == "train.jsonl":
                    from types import SimpleNamespace

                    return SimpleNamespace(st_size=31 * 1024 * 1024)
                return original_stat(target, *args, **kwargs)

            with (
                patch.object(Path, "stat", stat),
                patch.object(Path, "read_bytes", side_effect=AssertionError("Full read")),
            ):
                with self.assertRaises(ValueError):
                    load_dataset(path)


if __name__ == "__main__":
    unittest.main()
