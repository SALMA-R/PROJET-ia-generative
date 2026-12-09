import pytest
from qdrant_client import QdrantClient

from maintidoc.core.errors import Unavailable
from maintidoc.core.settings import Settings
from maintidoc.ingestion.chunking import document_id
from maintidoc.retrieval.e5 import E5Embeddings, create_embeddings
from maintidoc.retrieval.embeddings import BGEEmbeddings
from maintidoc.retrieval.qdrant import TextIndex


def test_light_profile_keeps_separate_dimensions_cache_and_guard():
    settings = Settings(_env_file=None, profile="light")
    assert settings.embedding_dimension == 384
    assert settings.llm_model == "qwen2.5:1.5b"
    assert settings.qdrant_collection == "maintidoc_text_dev_e5_small_v1"
    assert settings.model_min_free_gib == 2.2
    assert settings.llm_context_tokens == 2048
    assert isinstance(create_embeddings(settings), E5Embeddings)
    academic = Settings(_env_file=None, profile="academic")
    assert academic.embedding_dimension == 1024 and academic.model_min_free_gib == 5
    assert isinstance(create_embeddings(academic), BGEEmbeddings)


@pytest.mark.parametrize(
    "overrides",
    [
        {"embedding_dimension": 1024},
        {"qdrant_collection": "maintidoc_text_v1"},
        {"embedding_cache": "models/bge-m3"},
        {"llm_model": "qwen2.5:3b"},
        {"embedding_batch_size": 4},
    ],
)
def test_light_cannot_overwrite_academic_namespace(overrides):
    with pytest.raises(ValueError):
        Settings(_env_file=None, profile="light", **overrides)


def test_e5_prefixes(monkeypatch):
    embeddings = create_embeddings(Settings(_env_file=None, profile="light"))
    seen = []

    def encode(texts):
        seen.extend(texts)
        return [[0.0] * 384 for _ in texts]

    monkeypatch.setattr(embeddings, "_encode", encode)
    embeddings.encode_documents(["pression pompe"])
    embeddings.encode_query("quelle pression ?")
    assert seen == ["passage: pression pompe", "query: quelle pression ?"]


def test_qdrant_384_and_wrong_collection_rejected():
    client = QdrantClient(":memory:")
    try:
        index = TextIndex(client, "light", 384)
        index.ensure()
        with pytest.raises(Unavailable):
            TextIndex(client, "light", 1024).ensure()
    finally:
        client.close()


def test_identity_includes_real_model(metadata):
    one = document_id(b"data", metadata, 192, 32, embedding_identity={"model": "one"})
    two = document_id(b"data", metadata, 192, 32, embedding_identity={"model": "two"})
    assert one != two


def test_profile_memory_guard_cannot_weaken_academic():
    with pytest.raises(ValueError, match="académique"):
        Settings(_env_file=None, profile="academic", model_min_free_gib=2.2)


def test_worker_stops_its_process_on_memory_floor(monkeypatch, tmp_path):
    from maintidoc.core import worker

    class Process:
        def __init__(self, *args, **kwargs):
            self.stopped = False

        def poll(self):
            return 0 if self.stopped else None

    process = Process()
    monkeypatch.chdir(tmp_path)
    samples = iter([3.0, 0.5])
    monkeypatch.setattr(worker, "require_model_memory", lambda minimum: None)
    monkeypatch.setattr(worker, "available_memory_gib", lambda: next(samples))
    monkeypatch.setattr(worker.subprocess, "Popen", lambda *args, **kwargs: process)
    monkeypatch.setattr(worker, "stop_worker", lambda process: setattr(process, "stopped", True))
    with pytest.raises(Unavailable, match="mémoire"):
        worker.run_worker("unused", {}, Settings(_env_file=None, profile="light"), "test", 10)
    assert process.stopped
