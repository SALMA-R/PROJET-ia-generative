"""Préparation réelle Pillow, analyse SIMULÉE, références issues du PDF démo."""

import io
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import Mock, patch

import pymupdf
from helpers import QUOTE, FakeVLM, demo_hit, photo_bytes, source_id
from PIL import Image

from maintidoc.core.errors import MaintiDocError, NotFound, Unavailable
from maintidoc.multimodal.extraction import extract_visuals, read_prepared_asset
from maintidoc.multimodal.image_analysis import (
    ImageAnalysisService,
    RetrievedSources,
    build_context,
)
from maintidoc.multimodal.photos import PhotoOptions, prepare_photo, read_photo
from maintidoc.multimodal.search_models import VisualResult
from maintidoc.multimodal.vlm import LocalVisionLanguageModel, VLMOptions, verify_vlm_cache
from maintidoc.multimodal.vlm_models import VLMVerdict
from maintidoc.security.auth import Principal


class PhotoAndAnalysisTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.user = Principal(name="alice", groups=["pompes"])
        self.other = Principal(name="bob", groups=["pompes"])
        guard = patch("maintidoc.multimodal.photos.require_model_memory")
        guard.start()
        self.addCleanup(guard.stop)

    def upload(self, data=None, **kwargs):
        return prepare_photo(
            data or photo_bytes(), "test.png", "image/png", self.user, self.root, **kwargs
        )

    def analyze(self, model=None, retrieved=None, photo=None):
        self.model = model or FakeVLM()
        self.retrieve = Mock(return_value=retrieved or RetrievedSources(texts=[demo_hit()]))
        service = ImageAnalysisService(self.root, self.model, self.retrieve)
        return service.analyze(
            "Que documente le manuel de la pompe P100 ?",
            (photo or self.upload()).photo_id,
            self.user,
        )

    def test_photo_original_orientation_and_metadata(self):
        data = photo_bytes(jpeg=True, orientation=6)
        record = prepare_photo(data, "photo.jpeg", "image/jpeg", self.user, self.root)
        self.assertEqual((record.width, record.height), (80, 120))
        directory = self.root / sha256(self.user.name.encode()).hexdigest() / record.photo_id
        self.assertEqual((directory / "original.bin").read_bytes(), data)
        _, prepared = read_photo(self.root, record.photo_id, self.user)
        with Image.open(io.BytesIO(prepared)) as image:
            self.assertFalse(image.getexif())
            self.assertNotIn("exif", image.info)
            self.assertEqual(image.mode, "RGB")
        self.assertEqual(
            record, prepare_photo(data, "photo.jpeg", "image/jpeg", self.user, self.root)
        )

    def test_photo_access_is_owner_only_and_tamper_refused(self):
        record = self.upload()
        with self.assertRaises(NotFound):
            read_photo(self.root, record.photo_id, self.other)
        with self.assertRaises(NotFound):
            read_photo(self.root, "../secret", self.user)
        directory = self.root / sha256(self.user.name.encode()).hexdigest() / record.photo_id
        (directory / "prepared.png").write_bytes(b"tampered")
        with self.assertRaises(NotFound):
            read_photo(self.root, record.photo_id, self.user)

    def test_invalid_photos_and_limits(self):
        for data, name, mime in (
            (b"", "test.png", "image/png"),
            (b"not image", "test.png", "image/png"),
            (photo_bytes(), "../test.png", "image/png"),
            (photo_bytes(), "test.jpg", "image/jpeg"),
            (photo_bytes(), "test.png", "application/pdf"),
            (photo_bytes()[:30], "test.png", "image/png"),
        ):
            with self.assertRaises(MaintiDocError):
                prepare_photo(data, name, mime, self.user, self.root)
        for options in (PhotoOptions(max_bytes=10), PhotoOptions(max_native_pixels=100)):
            with self.assertRaises(MaintiDocError):
                self.upload(options=options)

    def test_success_is_explicitly_simulated_and_citation_is_exact(self):
        result = self.analyze()
        self.assertEqual(result.execution_mode, "simulated")
        self.assertEqual(result.analysis.status, "answered")
        citation = result.analysis.citations[0]
        self.assertEqual(
            (citation.document, citation.version, citation.page), ("DEMO_pompe_P100.pdf", "1.0", 1)
        )
        self.assertEqual(citation.quote, QUOTE)
        self.assertEqual(result.analysis.observations[0].asset_id, result.photo_id)
        self.assertEqual(self.model.unloads, 1)

    def test_acl_before_model_input(self):
        secret = demo_hit("compresseurs")
        secret.chunk.text = "PRIVATE TEXT NOT TO SEND"
        result = self.analyze(retrieved=RetrievedSources(texts=[secret, demo_hit()]))
        self.assertEqual(result.analysis.status, "answered")
        self.assertNotIn("PRIVATE TEXT", self.model.requests[0].model_dump_json())
        self.assertEqual(len(self.model.requests[0].contexts), 1)

    def test_no_source_no_generation(self):
        result = self.analyze(retrieved=RetrievedSources())
        self.assertEqual(result.analysis.status, "clarification")
        self.assertEqual(result.analysis.clarification.requested, "document")
        self.assertEqual(self.model.requests, [])

    def test_low_quality_no_model_call(self):
        photo = self.upload(photo_bytes(flat=True))
        model = FakeVLM()
        with patch.object(model, "ensure_available") as availability:
            result = self.analyze(model=model, photo=photo)
        self.assertEqual(result.analysis.status, "clarification")
        availability.assert_not_called()
        self.retrieve.assert_not_called()
        self.assertEqual(model.requests, [])

    def test_model_reports_unreadable(self):
        model = FakeVLM()
        model.proposal["image_readable"] = False
        result = self.analyze(model=model)
        self.assertEqual(result.analysis.status, "clarification")
        self.assertEqual(result.analysis.clarification.requested, "sharper_image")
        self.assertEqual(result.analysis.citations, [])
        self.assertEqual(model.verifications, [])

    def test_clarification_does_not_publish_model_diagnosis(self):
        model = FakeVLM()
        model.proposal["status"] = "clarification"
        model.proposal["clarification"] = {
            "question": "Diagnostic inventé : machine détruite à 999 bars ?",
            "requested": "equipment_reference",
        }
        result = self.analyze(model=model)
        self.assertEqual(result.analysis.status, "clarification")
        self.assertNotIn("999", result.model_dump_json())
        self.assertIn("référence", result.analysis.clarification.question)
        self.assertEqual(result.analysis.observations, [])

    def test_forged_reference_quote_page_and_unsupported_number(self):
        for change in (
            {"source_id": "invented", "quote": QUOTE},
            {
                "source_id": source_id(demo_hit()),
                "quote": "Une fausse citation suffisamment longue.",
            },
            {"source_id": source_id(demo_hit()), "quote": QUOTE, "page": 999},
        ):
            model = FakeVLM()
            model.proposal["evidence"] = [change]
            result = self.analyze(model=model)
            self.assertEqual(result.analysis.status, "unverified")
            self.assertEqual(result.analysis.citations, [])
        model = FakeVLM()
        model.proposal["answer"] = "La pression est de 999 bars."
        self.assertEqual(self.analyze(model=model).analysis.status, "unverified")

    def test_semantic_rejection_and_unknown_used_source(self):
        for verdict in (
            VLMVerdict(supported=False),
            VLMVerdict(supported=True, used_source_ids=["unknown"]),
        ):
            result = self.analyze(model=FakeVLM(verdict=verdict))
            self.assertEqual(result.analysis.status, "unverified")
            self.assertEqual(result.analysis.observations, [])

    def test_disabled_vlm_skips_retrieval_and_worker(self):
        model = LocalVisionLanguageModel(VLMOptions(_env_file=None, enabled=False))
        with patch("maintidoc.multimodal.vlm.run_worker") as worker:
            result = self.analyze(model=model)
        self.assertEqual(result.execution_mode, "disabled")
        self.assertEqual(result.analysis.status, "unverified")
        self.assertEqual(result.analysis.uncertainties[0].reason, "model_unavailable")
        self.retrieve.assert_not_called()
        worker.assert_not_called()

    def test_no_visual_citation_without_verified_pixels(self):
        with pymupdf.open() as pdf:
            pdf.new_page()
            pdf.new_page()
            page = pdf.new_page()
            page.insert_image(pymupdf.Rect(40, 40, 240, 180), stream=photo_bytes())
            raw = pdf.tobytes()
        metadata = demo_hit().chunk.metadata.model_copy(update={"name": "SIMULATED_figure.pdf"})
        owner = self.user.model_copy(update={"can_ingest": True})
        with patch("maintidoc.multimodal.extraction.require_model_memory"):
            manifest = extract_visuals(raw, metadata, owner, self.root / "extraction")
        item = manifest.assets[0]
        hit = VisualResult(prepared=item, score=0.8)
        image = read_prepared_asset(
            self.root / "extraction", manifest.run_id, item.asset.asset_id, owner
        )
        self.assertEqual(build_context(RetrievedSources(visuals=[hit]), self.user), ([], {}))
        model = FakeVLM()
        reference = f"image:{item.asset.document_id}:{item.asset.asset_id}"
        model.proposal["answer"] = "Un visuel documentaire est disponible."
        model.proposal["evidence"] = [{"source_id": reference}]
        model.verdict = VLMVerdict(supported=True, used_source_ids=[reference])
        sources = RetrievedSources(visuals=[hit], figure_pngs={item.asset.asset_id: image})
        answer = self.analyze(model=model, retrieved=sources).analysis
        self.assertEqual(answer.status, "answered")
        self.assertEqual(answer.citations[0].page, 3)
        self.assertEqual(answer.citations[0].figure_id, item.figure_id)
        self.assertIsNone(answer.citations[0].quote)
        with self.assertRaises(ValueError):
            build_context(
                RetrievedSources(visuals=[hit], figure_pngs={item.asset.asset_id: b"tampered"}),
                self.user,
            )

    def test_vlm_failure_unloads_and_returns_safe_error(self):
        model = FakeVLM()
        with patch.object(model, "propose", side_effect=Unavailable("PRIVATE PATH")):
            result = self.analyze(model=model)
        self.assertEqual(result.analysis.status, "unverified")
        self.assertNotIn("PRIVATE PATH", result.model_dump_json())
        self.assertEqual(model.unloads, 1)

    def test_cache_missing_and_changed_no_worker(self):
        import json

        root = self.root / "cache"
        root.mkdir()
        model = LocalVisionLanguageModel(VLMOptions(_env_file=None, enabled=True, profile="light"))
        model.cache = root
        with (
            patch("maintidoc.multimodal.vlm.require_model_memory"),
            patch("maintidoc.multimodal.vlm.run_worker") as worker,
        ):
            with self.assertRaises(Unavailable):
                model.ensure_available()
            worker.assert_not_called()
        files = {"config.json": b"{}", "model.safetensors": b"SIMULATED-NOT-WEIGHTS"}
        for name, data in files.items():
            (root / name).write_bytes(data)
        manifest = {
            "model_id": model.model_id,
            "revision": model.revision,
            "files": {name: sha256(data).hexdigest() for name, data in files.items()},
        }
        (root / "cache-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        verify_vlm_cache(root, model.model_id, model.revision)
        (root / "model.safetensors").write_bytes(b"changed")
        with self.assertRaises(Unavailable):
            verify_vlm_cache(root, model.model_id, model.revision)


if __name__ == "__main__":
    unittest.main()
