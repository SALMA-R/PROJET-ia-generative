"""HTTP et interface testés avec VLM simulé et backend UI simulé, sans serveur réel."""

import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from typing import Annotated
from unittest.mock import Mock, patch

import httpx
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.testclient import TestClient
from helpers import FakeVLM, demo_hit, photo_bytes

from maintidoc.api.image_routes import image_router
from maintidoc.core.errors import MaintiDocError
from maintidoc.multimodal.image_analysis import ImageAnalysisService, RetrievedSources
from maintidoc.security.auth import authenticate


class ImageApiTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        users = self.root / "users.json"
        users.write_text(
            json.dumps(
                [
                    {
                        "token_sha256": sha256(token.encode()).hexdigest(),
                        "principal": {
                            "name": name,
                            "groups": ["pompes"],
                            "can_ingest": False,
                        },
                    }
                    for name, token in (("alice", "SIMULATED-alice"), ("bob", "SIMULATED-bob"))
                ]
            ),
            encoding="utf-8",
        )
        bearer = HTTPBearer(auto_error=False)

        def current_user(
            credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
        ):
            if credentials is None:
                raise HTTPException(401, "Jeton requis.")
            return authenticate(credentials.credentials, users)

        app = FastAPI()

        @app.exception_handler(MaintiDocError)
        async def error(request, exc):
            return JSONResponse(status_code=exc.status_code, content={"detail": str(exc)})

        self.model = FakeVLM()
        service = ImageAnalysisService(
            self.root / "photos",
            self.model,
            Mock(return_value=RetrievedSources(texts=[demo_hit()])),
        )
        app.include_router(image_router(service, current_user))
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.headers = {"Authorization": "Bearer SIMULATED-alice"}
        guard = patch("maintidoc.multimodal.photos.require_model_memory")
        guard.start()
        self.addCleanup(guard.stop)

    def upload(self):
        response = self.client.post(
            "/multimodal/photos",
            headers=self.headers,
            files={"file": ("test.png", photo_bytes(), "image/png")},
        )
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("owner", response.json())
        return response.json()["photo_id"]

    def test_http_auth_and_input_validation(self):
        self.assertEqual(self.client.get("/multimodal/capabilities").status_code, 401)
        self.assertEqual(
            self.client.get(
                "/multimodal/capabilities", headers={"Authorization": "Bearer invalid"}
            ).status_code,
            403,
        )
        response = self.client.post(
            "/multimodal/photos",
            headers=self.headers,
            files={"file": ("bad.png", b"invalid", "image/png")},
        )
        self.assertEqual(response.status_code, 400)
        response = self.client.post(
            "/multimodal/analyze",
            headers=self.headers,
            json={
                "photo_id": "a" * 36,
                "question": "Question de test",
                "groups": ["compresseurs"],
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_http_upload_owner_access_and_simulated_analysis(self):
        photo_id = self.upload()
        photo = self.client.get(f"/multimodal/photos/{photo_id}", headers=self.headers)
        self.assertEqual(photo.status_code, 200)
        self.assertEqual(photo.headers["content-type"], "image/png")
        self.assertEqual(photo.headers["cache-control"], "no-store")
        denied = self.client.get(
            f"/multimodal/photos/{photo_id}", headers={"Authorization": "Bearer SIMULATED-bob"}
        )
        self.assertEqual(denied.status_code, 404)
        response = self.client.post(
            "/multimodal/analyze",
            headers=self.headers,
            json={
                "photo_id": photo_id,
                "question": "Que documente le manuel de la pompe P100 ?",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["execution_mode"], "simulated")
        self.assertEqual(response.json()["analysis"]["citations"][0]["page"], 1)
        denied = self.client.post(
            "/multimodal/analyze",
            headers={"Authorization": "Bearer SIMULATED-bob"},
            json={
                "photo_id": photo_id,
                "question": "Que documente le manuel ?",
            },
        )
        self.assertEqual(denied.status_code, 404)

    def test_blank_photo_clarifies_without_vlm(self):
        receipt = self.client.post(
            "/multimodal/photos",
            headers=self.headers,
            files={"file": ("blank.png", photo_bytes(flat=True), "image/png")},
        ).json()
        response = self.client.post(
            "/multimodal/analyze",
            headers=self.headers,
            json={
                "photo_id": receipt["photo_id"],
                "question": "Question de test",
            },
        )
        self.assertEqual(response.json()["analysis"]["status"], "clarification")
        self.assertEqual(self.model.requests, [])

    def test_original_v1_routes_not_modified_by_optional_app(self):
        from maintidoc.api.app import app as v1

        previous = [route.path for route in v1.routes]
        from maintidoc.api.image_app import create_app

        optional = create_app()
        self.assertEqual(previous, [route.path for route in v1.routes])
        self.assertFalse(any(path.startswith("/multimodal") for path in previous))
        self.assertIn("/multimodal/analyze", optional.openapi()["paths"])

    def test_text_context_is_checked_against_original_pdf(self):
        from types import SimpleNamespace

        from maintidoc.api.image_app import retrieved_text

        hit = demo_hit()
        raw = Path("data/raw/demo/DEMO_pompe_P100.pdf").read_bytes()
        target = self.root / "raw/uploads" / f"{hit.chunk.document_id}.pdf"
        target.parent.mkdir(parents=True)
        target.write_bytes(raw)
        services = SimpleNamespace(
            rag=Mock(),
            settings=SimpleNamespace(data_dir=self.root, max_pdf_bytes=20 * 1024 * 1024),
        )
        services.rag.retrieve.return_value = {"hits": [hit]}
        user = authenticate("SIMULATED-alice", self.root / "users.json")
        with patch("maintidoc.api.image_app.get_services", return_value=services):
            self.assertEqual(len(retrieved_text("Question", user).texts), 1)
            hit.chunk.page = 999
            self.assertEqual(len(retrieved_text("Question", user).texts), 0)
            hit.chunk.page = 1
            target.write_bytes(b"tampered")
            self.assertEqual(len(retrieved_text("Question", user).texts), 0)


class OptionalImageUiTests(unittest.TestCase):
    def test_requires_token_without_network(self):
        from streamlit.testing.v1 import AppTest

        with patch("httpx.Client.request") as request:
            app = AppTest.from_file(str(Path("src/maintidoc/ui/image_app.py").resolve())).run(
                timeout=20
            )
        self.assertFalse(app.exception)
        self.assertIn("jeton", app.info[0].value)
        request.assert_not_called()

    def test_disabled_mode_is_visible(self):
        from streamlit.testing.v1 import AppTest

        with patch(
            "httpx.Client.request",
            return_value=httpx.Response(
                200,
                json={
                    "execution_mode": "disabled",
                    "model_id": "SIMULATED-CAPABILITY-ONLY",
                },
            ),
        ):
            app = AppTest.from_file(str(Path("src/maintidoc/ui/image_app.py").resolve())).run(
                timeout=20
            )
            next(item for item in app.text_input if item.label == "Jeton personnel").set_value(
                "SIMULATED-token"
            ).run()
        self.assertFalse(app.exception)
        self.assertIn("désactivé", app.warning[0].value)
        self.assertEqual(len(app.get("file_uploader")), 1)


if __name__ == "__main__":
    unittest.main()
