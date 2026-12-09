"""Tests CPU légers ; aucune API, Qdrant, inférence ou téléchargement."""

import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import pymupdf
from fixtures import visual_pdf

from maintidoc.core.errors import Forbidden, MaintiDocError, NotFound, Unavailable
from maintidoc.ingestion.models import Chunk, DocumentMetadata
from maintidoc.multimodal.extraction import extract_visuals, read_prepared_asset
from maintidoc.multimodal.extraction_models import ExtractionOptions
from maintidoc.security.auth import Principal


class ExtractionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.output = Path(self.temp.name)
        self.owner = Principal(name="owner", groups=["pompes"], can_ingest=True)
        self.metadata = DocumentMetadata(
            name="fixture.pdf",
            version="1.0",
            equipment_family="pompes",
            allowed_groups=["pompes"],
            synthetic=True,
        )
        # Mémoire déterministe pour les tests ; le vrai garde est testé séparément.
        self.guard = patch("maintidoc.multimodal.extraction.require_model_memory")
        self.guard.start()
        self.addCleanup(self.guard.stop)

    def run_extract(self, content, **kwargs):
        return extract_visuals(content, self.metadata, self.owner, self.output, **kwargs)

    def test_demo_pdfs_contain_no_figures(self):
        corpus = json.loads(Path("data/raw/demo/manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(corpus), 2)
        for item in corpus:
            metadata = DocumentMetadata.model_validate(item["metadata"])
            principal = Principal(
                name="fixture_owner", groups=metadata.allowed_groups, can_ingest=True
            )
            raw = Path(item["file"]).read_bytes()
            result = extract_visuals(raw, metadata, principal, self.output)
            self.assertEqual(result.assets, [])
            self.assertEqual(len(result.warnings), result.pages)
            self.assertEqual((self.output / result.run_id / "source.pdf").read_bytes(), raw)

    def test_embedded_vector_and_originals(self):
        raw, original = visual_pdf()
        result = self.run_extract(raw)
        self.assertEqual([a.method for a in result.assets], ["embedded_image", "vector_render"])
        image, vector = result.assets
        self.assertEqual(image.caption.text, "Figure 1 - Mire de test bicolore")
        self.assertEqual(vector.caption.text, "Schema 2 - Trace vectoriel de test")
        self.assertEqual(image.asset.page, 1)
        self.assertEqual(image.asset.metadata.model_dump(), self.metadata.model_dump())
        self.assertEqual((self.output / result.run_id / image.original_path).read_bytes(), original)
        self.assertIsNone(vector.original_path)  # Original vectoriel conservé dans source.pdf.
        self.assertEqual(image.qdrant_payload()["allowed_groups"], ["pompes"])
        self.assertEqual(image.qdrant_payload()["embedding_status"], "pending")
        self.assertNotIn("vector", image.qdrant_payload())
        for item in result.assets:
            data = read_prepared_asset(self.output, result.run_id, item.asset.asset_id, self.owner)
            pix = pymupdf.Pixmap(data)
            self.assertEqual((pix.width, pix.height), (item.width, item.height))
            self.assertLessEqual(pix.width * pix.height, 1_000_000)

    def test_rotation_keeps_actual_pixels(self):
        result = self.run_extract(visual_pdf(rotation=90)[0])
        image = result.assets[0]
        self.assertGreater(image.height, image.width)
        data = read_prepared_asset(self.output, result.run_id, image.asset.asset_id, self.owner)
        pix = pymupdf.Pixmap(data)
        self.assertNotEqual(pix.pixel(pix.width // 2, pix.height // 4), (255, 255, 255))
        self.assertGreater(image.asset.region.x0, 0.5)

    def test_idempotence_and_tamper(self):
        raw = visual_pdf()[0]
        first = self.run_extract(raw)
        self.assertEqual(first, self.run_extract(raw))
        target = self.output / first.run_id / first.assets[0].prepared_path
        target.write_bytes(b"tampered")
        with self.assertRaises(NotFound):
            read_prepared_asset(
                self.output, first.run_id, first.assets[0].asset.asset_id, self.owner
            )
        with self.assertRaises(MaintiDocError):
            self.run_extract(raw)

    def test_access_and_no_write_before_authorization(self):
        raw = visual_pdf()[0]
        for principal in (
            Principal(name="reader", groups=["pompes"]),
            Principal(name="other", groups=["compresseurs"], can_ingest=True),
        ):
            with self.assertRaises(Forbidden):
                extract_visuals(raw, self.metadata, principal, self.output)
        self.assertEqual(list(self.output.iterdir()), [])
        result = self.run_extract(raw)
        other = Principal(name="other", groups=["compresseurs"])
        with self.assertRaises(NotFound):
            read_prepared_asset(self.output, result.run_id, result.assets[0].asset.asset_id, other)
        with self.assertRaises(NotFound):
            read_prepared_asset(self.output, "../source", "anything", self.owner)

    def test_ambiguous_caption_abstains(self):
        result = self.run_extract(visual_pdf(ambiguous_caption=True)[0])
        self.assertIsNone(result.assets[0].caption)

    def test_chunk_links_only_from_same_source_and_groups(self):
        raw = visual_pdf()[0]
        chunk = Chunk(
            passage_id="known-passage",
            document_id="existing-v1-document",
            content_sha256=sha256(raw).hexdigest(),
            metadata=self.metadata,
            page=1,
            start=0,
            end=100,
            text="Figure 1 - Mire de test bicolore",
            extraction="text",
        )
        result = self.run_extract(raw, chunks=[chunk])
        self.assertEqual(result.document_id, "existing-v1-document")
        self.assertEqual(result.assets[0].caption.passage_ids, ["known-passage"])
        bad = chunk.model_copy(update={"content_sha256": "0" * 64})
        with self.assertRaises(MaintiDocError):
            self.run_extract(raw, chunks=[bad])

    def test_empty_page_and_previews(self):
        with pymupdf.open() as doc:
            doc.new_page()
            raw = doc.tobytes()
        self.assertEqual(self.run_extract(raw).assets, [])
        result = self.run_extract(raw, options=ExtractionOptions(page_previews=True))
        self.assertEqual(len(result.assets), 1)
        self.assertEqual(result.assets[0].semantic_status, "page_preview")
        self.assertIsNone(result.assets[0].caption)

    def test_limits_invalid_encrypted_and_memory(self):
        raw = visual_pdf()[0]
        for invalid in (b"", b"%PDF-broken", b"not pdf"):
            with self.assertRaises(MaintiDocError):
                self.run_extract(invalid)
        for options in (
            ExtractionOptions(max_pdf_bytes=20),
            ExtractionOptions(max_assets=1),
            ExtractionOptions(max_native_pixels=100),
            ExtractionOptions(max_drawings_per_page=1),
        ):
            with self.assertRaises(MaintiDocError):
                self.run_extract(raw, options=options)
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            encrypted = doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="private")
        with self.assertRaises(MaintiDocError):
            self.run_extract(encrypted)
        with patch(
            "maintidoc.multimodal.extraction.require_model_memory", side_effect=Unavailable("RAM")
        ):
            with self.assertRaises(Unavailable):
                self.run_extract(raw)


if __name__ == "__main__":
    unittest.main()
