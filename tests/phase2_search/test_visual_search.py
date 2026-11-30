"""Tests SIMULÉS : encodeur déterministe, Qdrant local en mémoire, aucun poids."""

import json
import math
import tempfile
import unittest
import warnings
from hashlib import sha256
from pathlib import Path
from unittest.mock import Mock, patch
from uuid import NAMESPACE_URL, uuid5

from qdrant_client import QdrantClient, models

from maintidoc.core.errors import Forbidden, Unavailable
from maintidoc.ingestion.models import Chunk, DocumentMetadata, SearchHit
from maintidoc.multimodal.clip_encoder import (
    ClipOptions,
    LocalClipEncoder,
    normalized_vectors,
    verify_cache,
)
from maintidoc.multimodal.extraction_models import (
    ExtractionManifest,
    ExtractionOptions,
    PreparedVisual,
    TextAssociation,
)
from maintidoc.multimodal.fusion import (
    reciprocal_rank_fusion,
    rerank_text_slots,
    search_multimodal,
    text_evidence,
    visual_evidence,
)
from maintidoc.multimodal.schemas import AssetMetadata, Region, VisualAsset
from maintidoc.multimodal.search_models import FusedResult, RetrievalEvidence, VisualSpace
from maintidoc.multimodal.visual_index import VisualIndex
from maintidoc.multimodal.visual_search import VisualSearchService
from maintidoc.security.auth import Principal

SPACE = VisualSpace(
    text_model="SIMULATED-text",
    image_model="SIMULATED-image",
    text_revision="a" * 40,
    image_revision="b" * 40,
    dimension=3,
    preprocessing="simulated-no-clip",
)


def prepared(name="pump", group="pompes", preview=False, caption=True):
    asset_id = str(uuid5(NAMESPACE_URL, f"SIMULATED:{name}:{group}:{preview}"))
    return PreparedVisual(
        asset=VisualAsset(
            asset_id=asset_id,
            sha256="c" * 64,
            kind="page_render" if preview else "embedded_image",
            metadata=AssetMetadata(
                name=f"{name}.pdf",
                version="test-1",
                equipment_family=group,
                allowed_groups=[group],
                synthetic=True,
            ),
            document_id=sha256(name.encode()).hexdigest(),
            page=1,
            region=Region(x0=0, y0=0, x1=1, y1=1),
            extraction_version="test",
        ),
        figure_id="p001-v001",
        method="page_preview" if preview else "embedded_image",
        source_pdf_sha256="d" * 64,
        prepared_path=f"assets/{asset_id}/prepared.png",
        prepared_sha256="c" * 64,
        width=10,
        height=10,
        rotation=0,
        caption=TextAssociation(
            text_block_id="t1",
            text=f"Figure 1 - {name}",
            region=Region(x0=0, y0=0, x1=1, y1=1),
            method="unique_caption_geometry",
        )
        if caption
        else None,
        semantic_status="page_preview" if preview else "unclassified_visual",
    )


class FakeEncoder:
    """Vecteurs arbitraires, sans signification sémantique ou qualité CLIP."""

    space, dimension = SPACE, 3
    text_model_id, image_model_id = SPACE.text_model, SPACE.image_model

    def __init__(self):
        self.calls, self.unloads = [], 0

    def encode_text(self, texts):
        self.calls.append(("text", list(texts)))
        return [[1.0, 0.0, 0.0] for _ in texts]

    def encode_images(self, paths):
        assert all(Path(path).exists() for path in paths)
        self.calls.append(("image", len(paths)))
        return [[1.0, 0.0, 0.0] for _ in paths]

    def unload(self):
        self.unloads += 1


def evidence(key, group="pompes", text="Passage de test"):
    return RetrievalEvidence(
        key=key,
        modality="text",
        document_id="doc",
        document="test.pdf",
        version="1",
        page=1,
        equipment_family=group,
        allowed_groups=(group,),
        text=text,
    )


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.client = QdrantClient(":memory:")
        self.addCleanup(self.client.close)
        self.owner = Principal(name="owner", groups=["pompes"], can_ingest=True)
        self.other = Principal(name="other", groups=["compresseurs"], can_ingest=True)
        self.reader = Principal(name="reader", groups=["pompes"])
        self.index = VisualIndex(self.client, SPACE, "maintidoc_visual_SIMULATED_test")
        self.encoder = FakeEncoder()
        self.service = VisualSearchService(self.encoder, self.index)
        warning = warnings.catch_warnings()
        warning.__enter__()
        warnings.filterwarnings("ignore", message="Payload indexes have no effect.*")
        self.addCleanup(warning.__exit__, None, None, None)

    def test_collection_idempotence_metadata_and_acl(self):
        item = prepared()
        self.index.upsert([item], [[1, 0, 0]], self.owner)
        self.index.upsert([item], [[1, 0, 0]], self.owner)
        self.index.upsert([prepared("compressor", "compresseurs")], [[1, 0, 0]], self.other)
        self.assertEqual(self.client.count(self.index.collection).count, 2)
        hits = self.service.search("Question de test", self.reader)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].prepared, item)
        self.assertEqual(self.encoder.unloads, 1)
        self.assertEqual(self.index.search([1, 0, 0], server_groups=[]), [])

    def test_server_filter_excludes_forbidden_top_hit(self):
        self.index.upsert([prepared()], [[0.8, 0.2, 0]], self.owner)
        self.index.upsert([prepared("secret", "compresseurs")], [[1, 0, 0]], self.other)
        hits = self.index.search([1, 0, 0], server_groups=["pompes"], limit=1)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].prepared.asset.metadata.allowed_groups, ["pompes"])

    def test_wrong_space_dimension_and_v1_untouched(self):
        self.client.create_collection(
            "maintidoc_text_v1",
            vectors_config=models.VectorParams(
                size=1024,
                distance=models.Distance.COSINE,
            ),
        )
        self.index.ensure()
        changed = SPACE.model_copy(update={"text_revision": "e" * 40})
        with self.assertRaises(Unavailable):
            VisualIndex(self.client, changed, self.index.collection).ensure()
        with self.assertRaises(Unavailable):
            VisualIndex(
                self.client, SPACE.model_copy(update={"dimension": 4}), self.index.collection
            ).ensure()
        with self.assertRaises(ValueError):
            VisualIndex(self.client, SPACE, "maintidoc_text_v1")
        self.assertEqual(
            self.client.get_collection("maintidoc_text_v1").config.params.vectors.size, 1024
        )
        self.assertEqual(self.client.count("maintidoc_text_v1").count, 0)

    def test_forbidden_ingestion_before_mutation_and_preview_rejected(self):
        for actor in (self.other, self.reader):
            with self.assertRaises(Forbidden):
                self.index.upsert([prepared()], [[1, 0, 0]], actor)
        self.assertFalse(self.client.collection_exists(self.index.collection))
        with self.assertRaises(ValueError):
            self.index.upsert([prepared(preview=True)], [[1, 0, 0]], self.owner)

    def test_vectors_invalid(self):
        for vector in ([0, 0, 0], [1, 2], [math.nan, 0, 0], [math.inf, 0, 0]):
            with self.assertRaises(ValueError):
                self.index.upsert([prepared()], [vector], self.owner)
        with self.assertRaises(ValueError):
            normalized_vectors([], 1, 3)
        self.assertEqual(normalized_vectors([[2, 0, 0]], 1, 3), [[1, 0, 0]])

    def test_empty_index_no_model_and_cleanup_on_error(self):
        self.assertEqual(self.service.search("Question de test", self.reader), [])
        self.assertEqual(self.encoder.calls, [])
        self.index.ensure()
        self.assertEqual(self.service.search("Question de test", self.reader), [])
        self.assertEqual(self.encoder.calls, [])
        self.index.upsert([prepared()], [[1, 0, 0]], self.owner)
        with patch.object(
            self.encoder, "encode_text", side_effect=Unavailable("simulated failure")
        ):
            with self.assertRaises(Unavailable):
                self.service.search("Question de test", self.reader)
        self.assertEqual(self.encoder.unloads, 1)

    def test_only_forbidden_points_no_model(self):
        self.index.upsert([prepared("secret", "compresseurs")], [[1, 0, 0]], self.other)
        self.assertEqual(self.service.search("Question de test", self.reader), [])
        self.assertEqual(self.encoder.calls, [])

    def test_named_vector_parameters_refused(self):
        for number, params in enumerate(
            (
                models.VectorParams(size=4, distance=models.Distance.COSINE),
                models.VectorParams(size=3, distance=models.Distance.DOT),
            )
        ):
            name = f"maintidoc_visual_incompatible_{number}"
            self.client.create_collection(name, vectors_config={SPACE.vector_name: params})
            with self.assertRaises(Unavailable):
                VisualIndex(self.client, SPACE, name).ensure()

    def test_index_verified_run_with_fake_encoder(self):
        # Ce contenu n'est pas une image : le faux encodeur ne décode pas les pixels.
        data = b"SIMULATED prepared bytes, not a real PNG"
        source = b"SIMULATED source bytes, no PDF decoding in this test"
        item = prepared().model_copy(update={"prepared_sha256": sha256(data).hexdigest()})
        item = item.model_copy(
            update={"asset": item.asset.model_copy(update={"sha256": item.prepared_sha256})}
        )
        item = item.model_copy(update={"source_pdf_sha256": sha256(source).hexdigest()})
        with tempfile.TemporaryDirectory() as temporary:
            root, run_id = Path(temporary), "f" * 64
            target = root / run_id / item.prepared_path
            target.parent.mkdir(parents=True)
            target.write_bytes(data)
            (root / run_id / "source.pdf").write_bytes(source)
            manifest = ExtractionManifest(
                run_id=run_id,
                document_id=item.asset.document_id,
                source_pdf_sha256=item.source_pdf_sha256,
                options=ExtractionOptions(),
                pages=1,
                assets=[item],
                warnings=[],
            )
            (root / run_id / "manifest.json").write_text(
                manifest.model_dump_json(), encoding="utf-8"
            )
            self.assertEqual(self.service.index_run(root, run_id, self.owner), 1)
            self.assertEqual(self.encoder.calls, [("image", 1)])
            self.assertEqual(self.client.count(self.index.collection).count, 1)
            with self.assertRaises(Forbidden):
                self.service.index_run(root, run_id, self.other)
            (root / run_id / "source.pdf").write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                self.service.index_run(root, run_id, self.owner)

    def test_payload_acl_recheck(self):
        self.index.upsert([prepared()], [[1, 0, 0]], self.owner)
        point_id = prepared().asset.asset_id
        altered = prepared(group="compresseurs").model_dump(mode="json")
        self.client.set_payload(
            self.index.collection, payload={"prepared": altered}, points=[point_id]
        )
        self.assertEqual(self.index.search([1, 0, 0], server_groups=["pompes"]), [])

    def test_rrf_exact_weights_duplicates_acl_and_ties(self):
        a, b, secret = evidence("a"), evidence("b"), evidence("secret", "compresseurs")
        result = reciprocal_rank_fusion({"text": [secret, a, a, b], "visual": [b, a]}, self.reader)
        self.assertEqual([r.evidence.key for r in result], ["a", "b"])
        self.assertAlmostEqual(result[0].rrf_score, 1 / 61 + 1 / 62)
        self.assertEqual(result[0].channel_ranks, {"text": 1, "visual": 2})
        weighted = reciprocal_rank_fusion(
            {"text": [a, b], "visual": [b, a]},
            self.reader,
            weights={"text": 0, "visual": 2},
        )
        self.assertEqual(weighted[0].evidence.key, "b")
        self.assertAlmostEqual(weighted[0].rrf_score, 2 / 61)
        with self.assertRaises(ValueError):
            reciprocal_rank_fusion({"a": [a]}, self.reader, weights={"a": -1})

    def test_conflicting_evidence_refused(self):
        a = evidence("a")
        with self.assertRaises(ValueError):
            reciprocal_rank_fusion(
                {"x": [a], "y": [a.model_copy(update={"version": "2"})]}, self.reader
            )

    def test_reranking_only_authorized_text_slots(self):
        results = reciprocal_rank_fusion(
            {"x": [evidence("a"), evidence("image", text=""), evidence("b")]}, self.reader
        )
        results.append(
            FusedResult(
                evidence=evidence("secret", "compresseurs", "DO_NOT_SEND"),
                rrf_score=0.1,
                channel_ranks={"private": 1},
            )
        )
        reranker = Mock()
        reranker.score.return_value = [0.1, 0.9]
        ranked = rerank_text_slots("question", results, self.reader, reranker)
        self.assertEqual([r.evidence.key for r in ranked], ["b", "image", "a"])
        reranker.score.assert_called_once_with("question", ["Passage de test", "Passage de test"])
        reranker.unload.assert_called_once()
        reranker.score.return_value = [math.nan, 0]
        with self.assertRaises(ValueError):
            rerank_text_slots("question", results, self.reader, reranker)

    def test_multimodal_pipeline_simulated(self):
        item = prepared()
        self.index.upsert([item], [[1, 0, 0]], self.owner)
        metadata = DocumentMetadata(**item.asset.metadata.model_dump())
        chunk = Chunk(
            passage_id="p1",
            document_id=item.asset.document_id,
            content_sha256="a" * 64,
            metadata=metadata,
            page=1,
            start=0,
            end=25,
            text="Passage documentaire de test",
            extraction="text",
        )
        callback = Mock(return_value=[SearchHit(chunk=chunk, score=0.8)])
        results = search_multimodal("Une question simulée", self.reader, callback, self.service)
        self.assertEqual({r.evidence.modality for r in results}, {"text", "image"})
        self.assertEqual(len(results), 2)
        self.assertEqual(text_evidence(SearchHit(chunk=chunk, score=0.8)).passage_id, "p1")
        self.assertEqual(
            visual_evidence(self.service.search("Une question simulée", self.reader)[0]).figure_id,
            item.figure_id,
        )


class OfflineEncoderTests(unittest.TestCase):
    def test_disabled_encoder_never_starts_worker(self):
        with patch("maintidoc.multimodal.clip_encoder.run_worker") as worker:
            encoder = LocalClipEncoder()
            with self.assertRaises(Unavailable):
                encoder.encode_text(["Une pompe industrielle"])
            with self.assertRaises(Unavailable):
                encoder.encode_images([Path("missing.png")])
            worker.assert_not_called()

    def test_enabled_but_missing_cache_no_worker(self):
        with tempfile.TemporaryDirectory() as temporary:
            encoder = LocalClipEncoder(ClipOptions(enabled=True, text_cache=Path(temporary)))
            with patch("maintidoc.multimodal.clip_encoder.run_worker") as worker:
                with self.assertRaises(Unavailable):
                    encoder.encode_text(["Une question"])
                worker.assert_not_called()

    def test_cache_hashes_and_inventory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            files = {"modules.json": b"[]", "model.safetensors": b"SIMULATED NOT WEIGHTS"}
            for name, data in files.items():
                (root / name).write_bytes(data)
            manifest = {
                "model_id": "SIMULATED",
                "revision": "a" * 40,
                "files": {name: sha256(data).hexdigest() for name, data in files.items()},
            }
            (root / "cache-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            verify_cache(root, "SIMULATED", "a" * 40)
            (root / "model.safetensors").write_bytes(b"tampered")
            with self.assertRaises(Unavailable):
                verify_cache(root, "SIMULATED", "a" * 40)


if __name__ == "__main__":
    unittest.main()
