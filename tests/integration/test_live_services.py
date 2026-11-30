"""Essais explicitement activés ; jamais de récupération implicite de poids."""

import os
from uuid import uuid4

import pytest
from qdrant_client import QdrantClient

from maintidoc.core.settings import Settings
from maintidoc.generation.ollama import OllamaEvidence
from maintidoc.ingestion.models import Chunk, DocumentMetadata
from maintidoc.retrieval.embeddings import BGEEmbeddings
from maintidoc.retrieval.qdrant import TextIndex


@pytest.mark.skipif(not os.getenv("MAINTIDOC_TEST_QDRANT_URL"), reason="Serveur Qdrant non activé")
def test_remote_qdrant():
    client = QdrantClient(url=os.environ["MAINTIDOC_TEST_QDRANT_URL"], timeout=10)
    name = f"maintidoc_test_{uuid4().hex}"
    try:
        index = TextIndex(client, name)
        index.ensure()
        assert index.documents(["pompes"]) == []
        chunk = Chunk(
            passage_id=str(uuid4()),
            document_id="a" * 64,
            content_sha256="b" * 64,
            metadata=DocumentMetadata(
                name="DEMO_test.pdf",
                version="1",
                equipment_family="pompes",
                allowed_groups=["pompes"],
                synthetic=True,
            ),
            page=1,
            start=0,
            end=40,
            text="Pression fictive de test : quatre bars.",
            extraction="text",
        )
        vector = [1.0] + [0.0] * 1023  # Vecteur de test, pas un embedding BGE.
        index.upsert([chunk], [vector])
        index.upsert([chunk], [vector])
        assert client.count(name).count == 1
        assert len(index.search(vector, ["pompes"])) == 1
        assert index.search(vector, ["compresseurs"]) == []
        assert index.document(chunk.document_id, ["compresseurs"]) is None
        assert index.documents(["compresseurs"]) == []
    finally:
        if client.collection_exists(name):
            client.delete_collection(name)
        client.close()


@pytest.mark.skipif(os.getenv("MAINTIDOC_TEST_MODELS") != "1", reason="Poids BGE-M3 non activés")
def test_real_bge_cpu():
    embeddings = BGEEmbeddings(Settings(_env_file=None, profile="academic"))
    try:
        vector = embeddings.encode(["Pression de la pompe industrielle"])[0]
        assert len(vector) == 1024
        assert sum(x * x for x in vector) == pytest.approx(1, abs=0.01)
    finally:
        embeddings.unload()


@pytest.mark.skipif(
    os.getenv("MAINTIDOC_TEST_OLLAMA") != "1", reason="Inférence Ollama non activée"
)
def test_real_ollama():
    generator = OllamaEvidence(Settings())
    raw = generator.invoke(
        "Quelle pression est indiquée ?",
        '[{"passage_id":"demo","text":"La pression nominale est de 4 bars."}]',
    )
    import json

    assert isinstance(json.loads(raw)["evidence"], list)
    assert isinstance(json.loads(raw)["answer"], str)
