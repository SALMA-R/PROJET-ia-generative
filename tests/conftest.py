import json
import re
from hashlib import sha256
from threading import RLock
from types import SimpleNamespace

import pymupdf
import pytest
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient

from maintidoc.api.app import app, get_services
from maintidoc.core.settings import Settings
from maintidoc.generation.rag import RAGChain
from maintidoc.ingestion.models import DocumentMetadata
from maintidoc.retrieval.qdrant import TextIndex


class Tokenizer:
    """Tokenizer déterministe pour tester le découpage, sans prétendre être BGE-M3."""

    def __call__(self, text, **kwargs):
        return {"offset_mapping": [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]}

    def encode(self, text, add_special_tokens=True):
        return list(range(len(text.split()) + (2 if add_special_tokens else 0)))


class Embeddings:
    tokenizer = Tokenizer()

    def __init__(self):
        self.calls = 0
        self.unloaded = False

    def encode(self, texts):
        self.calls += 1
        self.unloaded = False
        return [[1.0] + [0.0] * 1023 for _ in texts]

    def unload(self):
        self.unloaded = True

    def cache_status(self):
        return "cached"


class Generator:
    def __init__(self, embeddings):
        self.calls = 0
        self.embeddings = embeddings

    def invoke(self, question, passages):
        assert self.embeddings.unloaded
        self.calls += 1
        first = json.loads(passages)[0]
        return json.dumps(
            {"evidence": [{"passage_id": first["passage_id"], "quote": first["text"]}]}
        )


@pytest.fixture
def pdf_bytes():
    with pymupdf.open() as pdf:
        pdf.new_page().insert_text(
            (50, 50), "DEMO SYNTHETIQUE. Pression de la pompe P100 : 4 bars."
        )
        pdf.new_page().insert_text(
            (50, 50), "DEMO SYNTHETIQUE. Controler le filtre toutes les 200 heures."
        )
        return pdf.tobytes()


@pytest.fixture
def metadata():
    return DocumentMetadata(
        name="DEMO_pompe.pdf",
        version="1.0",
        equipment_family="pompes",
        allowed_groups=["pompes"],
        synthetic=True,
    )


@pytest.fixture
def services(tmp_path):
    settings = Settings(
        _env_file=None, data_dir=tmp_path / "data", users_file=tmp_path / "users.json"
    )
    users = []
    for token, groups, ingest in [
        ("test-pompes", ["pompes"], True),
        ("test-compresseurs", ["compresseurs"], True),
        ("test-reader", ["pompes"], False),
    ]:
        users.append(
            {
                "token_sha256": sha256(token.encode()).hexdigest(),
                "principal": {"name": token, "groups": groups, "can_ingest": ingest},
            }
        )
    settings.users_file.write_text(json.dumps(users), encoding="utf-8")
    client = QdrantClient(":memory:")
    index = TextIndex(client, "test_text")
    embeddings = Embeddings()
    generator = Generator(embeddings)
    service = SimpleNamespace(
        settings=settings, index=index, embeddings=embeddings, generator=generator, lock=RLock()
    )
    service.rag = RAGChain(index, embeddings, generator, settings)
    yield service
    client.close()


@pytest.fixture
def api(services):
    app.dependency_overrides[get_services] = lambda: services
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client
    app.dependency_overrides.clear()
