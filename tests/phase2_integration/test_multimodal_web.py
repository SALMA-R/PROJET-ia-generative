"""Intégration réelle des fichiers/HTTP, encodeur et VLM explicitement simulés."""

import tempfile
import unittest
import warnings
from pathlib import Path
from unittest.mock import patch

import pymupdf
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient

from maintidoc.api.image_routes import image_router
from maintidoc.core.errors import Forbidden, MaintiDocError, NotFound
from maintidoc.ingestion.models import DocumentMetadata
from maintidoc.multimodal.image_analysis import ImageAnalysisService, RetrievedSources
from maintidoc.multimodal.library import MultimodalContextRetriever, VisualLibrary
from maintidoc.multimodal.search_models import VisualSpace
from maintidoc.multimodal.visual_index import VisualIndex
from maintidoc.multimodal.visual_search import VisualSearchService
from maintidoc.multimodal.vlm_models import VLMProposal, VLMVerdict
from maintidoc.security.auth import Principal

SPACE = VisualSpace(
    text_model="SIMULATED",
    image_model="SIMULATED",
    text_revision="a" * 40,
    image_revision="b" * 40,
    dimension=3,
)


class Encoder:
    space, dimension = SPACE, 3
    text_model_id = image_model_id = "SIMULATED"

    def encode_text(self, texts):
        return [[1.0, 0.0, 0.0] for _ in texts]

    def encode_images(self, paths):
        return [[1.0, 0.0, 0.0] for _ in paths]

    def unload(self):
        pass


def png():
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 100, 80), False)
    pix.clear_with(0)
    pix.set_rect(pymupdf.IRect(0, 0, 50, 80), (255, 100, 0))
    return pix.tobytes("png")


def pdf_bytes():
    with pymupdf.open() as doc:
        p = doc.new_page()
        p.insert_image(pymupdf.Rect(40, 40, 240, 200), stream=png())
        p.insert_text((40, 220), "Figure 1 - SYNTHETIC test image")
        return doc.tobytes()


class VLM:
    execution_mode, model_id = "simulated", "SIMULATED-NO-WEIGHTS"

    def ensure_available(self):
        pass

    def propose(self, request):
        self.request = request
        return VLMProposal(
            status="answer",
            image_readable=True,
            answer="Un visuel documentaire est disponible.",
            evidence=[{"source_id": request.contexts[0].source_id}],
        )

    def verify(self, request, proposal):
        return VLMVerdict(supported=True, used_source_ids=[request.contexts[0].source_id])

    def unload(self):
        pass


class WebIntegrationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.client = QdrantClient(":memory:")
        self.addCleanup(self.client.close)
        self.owner = Principal(name="owner", groups=["pompes"], can_ingest=True)
        self.other = Principal(name="other", groups=["compresseurs"], can_ingest=True)
        self.reader = Principal(name="reader", groups=["pompes"])
        self.metadata = DocumentMetadata(
            name="SYNTHETIC.pdf",
            version="test",
            equipment_family="pompes",
            allowed_groups=["pompes"],
            synthetic=True,
        )
        self.library = VisualLibrary(
            self.root / "visuals",
            VisualSearchService(
                Encoder(), VisualIndex(self.client, SPACE, "maintidoc_visual_SIMULATED_integration")
            ),
            enabled=True,
        )
        self.vlm = VLM()
        self.retriever = MultimodalContextRetriever(lambda q, u: RetrievedSources(), self.library)
        self.service = ImageAnalysisService(self.root / "photos", self.vlm, self.retriever)
        self.guards = []
        for name in (
            "maintidoc.multimodal.extraction.require_model_memory",
            "maintidoc.multimodal.photos.require_model_memory",
        ):
            guard = patch(name)
            guard.start()
            self.addCleanup(guard.stop)
        warning = warnings.catch_warnings()
        warning.__enter__()
        self.addCleanup(warning.__exit__, None, None, None)
        warnings.filterwarnings("ignore", message="Payload indexes have no effect.*")

    def app(self):
        def user(authorization: str = Header(default="")):
            users = {
                "Bearer owner": self.owner,
                "Bearer reader": self.reader,
                "Bearer other": self.other,
            }
            if authorization not in users:
                raise HTTPException(401, "Test authorization required")
            return users[authorization]

        app = FastAPI()

        @app.exception_handler(MaintiDocError)
        async def handler(request, exc):
            return JSONResponse(status_code=exc.status_code, content={"detail": str(exc)})

        app.include_router(image_router(self.service, user, library=self.library))
        return TestClient(app)

    def test_pdf_to_search_to_vlm_citation_and_http_sources(self):
        with self.app() as api:
            headers = {"Authorization": "Bearer owner"}
            receipt = api.post(
                "/multimodal/documents",
                headers=headers,
                data={"metadata": self.metadata.model_dump_json(), "index_visual": "true"},
                files={"file": ("SYNTHETIC.pdf", pdf_bytes(), "application/pdf")},
            )
            self.assertEqual(receipt.status_code, 201)
            self.assertEqual(receipt.json()["indexed"], 1)
            photo = api.post(
                "/multimodal/photos",
                headers=headers,
                files={"file": ("test.png", png(), "image/png")},
            ).json()
            result = api.post(
                "/multimodal/analyze",
                headers=headers,
                json={"photo_id": photo["photo_id"], "question": "Question de test visuel ?"},
            )
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.json()["execution_mode"], "simulated")
            citation = result.json()["analysis"]["citations"][0]
            self.assertEqual(citation["page"], 1)
            self.assertEqual(citation["figure_id"], "p001-v001")
            self.assertEqual(api.get(citation["source_url"], headers=headers).status_code, 200)
            self.assertTrue(
                api.get(citation["pdf_url"], headers=headers).content.startswith(b"%PDF-")
            )
            self.assertEqual(
                api.get(
                    citation["source_url"], headers={"Authorization": "Bearer other"}
                ).status_code,
                404,
            )
            self.assertEqual(
                api.get(citation["pdf_url"], headers={"Authorization": "Bearer other"}).status_code,
                404,
            )

    def test_reader_cannot_ingest_and_no_wrong_group_results(self):
        with self.assertRaises(Forbidden):
            self.library.ingest(pdf_bytes(), self.metadata, self.reader, index=True)
        self.library.ingest(pdf_bytes(), self.metadata, self.owner, index=True)
        self.assertEqual(self.retriever("Question de test ?", self.other).visuals, [])

    def test_disabled_clip_is_explicitly_pending(self):
        self.library.enabled = False
        with patch.object(self.library.search, "index_run") as index:
            receipt = self.library.ingest(pdf_bytes(), self.metadata, self.owner, index=True)
        self.assertEqual(receipt["state"], "pending")
        self.assertEqual(receipt["indexed"], 0)
        self.assertTrue(receipt["warnings"])
        index.assert_not_called()

    def test_source_integrity_on_original_download(self):
        receipt = self.library.ingest(pdf_bytes(), self.metadata, self.owner)
        (self.library.root / receipt["run_id"] / "source.pdf").write_bytes(b"tampered")
        with self.assertRaises(NotFound):
            self.library.source_pdf(receipt["run_id"], self.owner)

    def test_ui_opens_authenticated_figure_after_rerun_and_clears_revoked_access(self):
        import httpx
        from streamlit.testing.v1 import AppTest

        capabilities = {
            "execution_mode": "simulated",
            "model_id": "SIMULATED",
            "groups": ["pompes"],
            "can_ingest": False,
        }
        called = []
        source = "/multimodal/figures/" + "a" * 64 + "/test-asset"

        def backend(client, method, path, **kwargs):
            called.append((path, kwargs.get("headers", {})))
            if path == source:
                return httpx.Response(200, content=png(), headers={"Content-Type": "image/png"})
            return httpx.Response(200, json=capabilities)

        with patch("httpx.Client.request", backend):
            app = AppTest.from_file(str(Path("src/maintidoc/ui/image_app.py").resolve())).run(
                timeout=20
            )
            next(w for w in app.text_input if w.label == "Jeton personnel").set_value(
                "SIMULATED-token"
            ).run()
            app.session_state["image_result"] = {
                "execution_mode": "simulated",
                "analysis": {
                    "answer": "Réponse simulée.",
                    "observations": [],
                    "uncertainties": [],
                    "citations": [
                        {
                            "number": 1,
                            "document": "SYNTHETIC.pdf",
                            "version": "test",
                            "page": 1,
                            "modality": "image",
                            "figure_id": "p001-v001",
                            "source_url": source,
                        }
                    ],
                },
            }
            app.run()
            next(w for w in app.button if w.label == "Ouvrir la source").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.get("image")), 1)
            self.assertTrue(
                any(
                    path == source and headers.get("Authorization") == "Bearer SIMULATED-token"
                    for path, headers in called
                )
            )
            capabilities["groups"] = ["compresseurs"]
            app.run()
            self.assertFalse(any(w.label == "Ouvrir la source" for w in app.button))


if __name__ == "__main__":
    unittest.main()
