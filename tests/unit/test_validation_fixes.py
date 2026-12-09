import json

import pytest

from maintidoc.core.errors import Unavailable
from maintidoc.core.resources import require_model_memory
from maintidoc.generation.rag import grounded_answer
from maintidoc.ingestion.models import Chunk, DocumentMetadata, SearchHit
from maintidoc.retrieval.embeddings import BGEEmbeddings, LocalTokenizer


@pytest.fixture
def proof():
    return SearchHit(
        score=0.9,
        chunk=Chunk(
            passage_id="test-passage",
            document_id="a" * 64,
            content_sha256="b" * 64,
            metadata=DocumentMetadata(
                name="DEMO.pdf", version="1", equipment_family="pompes", allowed_groups=["pompes"]
            ),
            page=1,
            start=0,
            end=48,
            text="La pression nominale de la pompe P-100 est de 4 bars.",
            extraction="text",
        ),
    )


def response(proof, answer):
    return json.dumps(
        {
            "answer": answer,
            "evidence": [{"passage_id": proof.chunk.passage_id, "quote": proof.chunk.text}],
        }
    )


def test_generative_answer_has_verified_sources(proof):
    answer = grounded_answer(
        response(proof, "La pompe P-100 a une pression nominale de 4 bars."),
        [proof],
        verifier=lambda text, quotes: True,
    )
    assert answer.status == "answered" and answer.mode == "generative"
    assert answer.sources[0].page == 1
    assert answer.answer.endswith("[1]")


@pytest.mark.parametrize("answer", ["La pression est de 999 bars.", "Une réponse inventée [8]."])
def test_unproven_number_or_reference_is_rejected(proof, answer):
    assert (
        grounded_answer(response(proof, answer), [proof], verifier=lambda text, quotes: True).status
        == "unverified"
    )


def test_rejected_or_missing_verifier_cannot_publish(proof):
    raw = response(proof, "La pompe doit être démontée sans supervision.")
    assert grounded_answer(raw, [proof], verifier=lambda text, quotes: False).status == "unverified"
    assert grounded_answer(raw, [proof]).status == "unverified"


def test_legacy_extraction_is_labelled(proof):
    raw = json.dumps(
        {"evidence": [{"passage_id": proof.chunk.passage_id, "quote": proof.chunk.text}]}
    )
    assert grounded_answer(raw, [proof]).mode == "extractive"


def test_memory_guard_prevents_loading(monkeypatch):
    monkeypatch.setattr("maintidoc.core.resources.available_memory_gib", lambda: 1.0)
    with pytest.raises(Unavailable, match="RAM insuffisante"):
        require_model_memory(5)


def test_partial_cache_is_not_ready(services):
    cache = services.settings.data_dir / "cache"
    cache.mkdir(parents=True)
    (cache / "config.json").write_text("{}")
    services.settings.embedding_cache = cache
    embeddings = BGEEmbeddings(services.settings)
    assert embeddings.cache_status() == "weights_missing"
    with pytest.raises(Unavailable, match="incomplet"):
        embeddings.load()


def test_complete_cache_with_low_memory_never_imports_torch(services, monkeypatch):
    embeddings = BGEEmbeddings(services.settings)
    monkeypatch.setattr(embeddings, "cache_status", lambda: "cached")
    monkeypatch.setattr("maintidoc.core.resources.available_memory_gib", lambda: 1.0)
    with pytest.raises(Unavailable, match="RAM insuffisante"):
        embeddings.load()
    assert embeddings.model is None


def test_light_tokenizer_uses_correct_offsets_without_weights(tmp_path):
    from tokenizers import Tokenizer, models, pre_tokenizers

    backend = Tokenizer(
        models.WordLevel({"[UNK]": 0, "pompe": 1, "pression": 2}, unk_token="[UNK]")
    )
    backend.pre_tokenizer = pre_tokenizers.Whitespace()
    path = tmp_path / "tokenizer.json"
    backend.save(str(path))
    tokenizer = LocalTokenizer(path)
    assert tokenizer.encode("pompe pression", add_special_tokens=False) == [1, 2]
    assert tokenizer("pompe pression")["offset_mapping"] == [(0, 5), (6, 14)]


def test_only_necessary_verified_quotes_are_published(proof):
    other = proof.model_copy(deep=True)
    other.chunk.passage_id = "other"
    other.chunk.page = 2
    other.chunk.text = "En cas de vibration, prévenir le superviseur."
    raw = json.dumps(
        {
            "answer": "La pression nominale est de 4 bars.",
            "evidence": [
                {"passage_id": proof.chunk.passage_id, "quote": proof.chunk.text},
                {"passage_id": "other", "quote": other.chunk.text},
            ],
        }
    )
    result = grounded_answer(
        raw, [proof, other], verifier=lambda answer, quotes: {"supported": True, "used_quotes": [1]}
    )
    assert result.status == "answered" and len(result.sources) == 1
    assert result.sources[0].page == 1


@pytest.mark.parametrize("used", [[0], [2], [True], [], "1"])
def test_verifier_cannot_invent_quote_indices(proof, used):
    result = grounded_answer(
        response(proof, "La pression est de 4 bars."),
        [proof],
        verifier=lambda a, q: {"supported": True, "used_quotes": used},
    )
    assert result.status == "unverified"
