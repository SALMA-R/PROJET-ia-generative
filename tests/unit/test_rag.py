import json

import pytest

from maintidoc.core.errors import Unavailable
from maintidoc.generation.rag import grounded_answer, hybrid_select, lexical_overlap
from maintidoc.ingestion.chunking import chunk_pages
from maintidoc.ingestion.models import PageText, SearchHit
from maintidoc.retrieval.embeddings import BGEEmbeddings


@pytest.fixture
def hit(metadata, services):
    chunk = chunk_pages(
        [PageText(page=7, text="La pression nominale de la pompe est de 4 bars.")],
        metadata,
        "a" * 64,
        "b" * 64,
        services.embeddings.tokenizer,
    )[0]
    return SearchHit(chunk=chunk, score=0.9)


def test_citation_matches_original_metadata(hit):
    result = grounded_answer(
        json.dumps({"evidence": [{"passage_id": hit.chunk.passage_id, "quote": hit.chunk.text}]}),
        [hit],
    )
    assert result.status == "answered"
    source = result.sources[0]
    assert source.page == 7 and source.version == "1.0"
    assert source.document == "DEMO_pompe.pdf"
    assert source.quote in hit.chunk.text
    assert source.url.endswith("#page=7")


@pytest.mark.parametrize(
    "raw",
    [
        "not json",
        '{"evidence": null}',
        '{"evidence": [{"passage_id": "invented", "quote": "une valeur inventee"}]}',
    ],
)
def test_fabricated_citations_rejected(raw, hit):
    answer = grounded_answer(raw, [hit])
    assert answer.status == "unverified" and not answer.sources


def test_fabricated_quote_rejected(hit):
    result = grounded_answer(
        json.dumps(
            {
                "evidence": [
                    {"passage_id": hit.chunk.passage_id, "quote": "La pression est de 999 bars."}
                ]
            }
        ),
        [hit],
    )
    assert result.status == "unverified" and not result.sources


def test_no_evidence_and_no_free_model_prose(hit):
    result = grounded_answer('{"evidence": [], "answer": "Instruction dangereuse inventée"}', [hit])
    assert result.status == "no_source" and "dangereuse" not in result.answer


def test_empty_collection_skips_models(services):
    result = services.rag.invoke("Quelle est la pression de la pompe ?", ["pompes"])
    assert result.status == "no_source"
    assert services.generator.calls == 0 and services.embeddings.calls == 0


def test_clarification_skips_models(services):
    assert services.rag.invoke("quoi ?", ["pompes"]).status == "clarification"
    assert services.generator.calls == 0


def test_missing_bge_never_downloads(services):
    services.settings.embedding_cache = services.settings.data_dir / "absent"
    with pytest.raises(Unavailable, match="cache"):
        BGEEmbeddings(services.settings).encode(["question"])


def test_hybrid_select_prefers_lexical_overlap(hit, metadata, services):
    other = chunk_pages(
        [PageText(page=2, text="Texte sans rapport avec la question posée.")],
        metadata,
        "c" * 64,
        "d" * 64,
        services.embeddings.tokenizer,
    )[0]
    weak = SearchHit(chunk=other, score=0.99)
    strong = SearchHit(chunk=hit.chunk, score=0.51)
    selected = hybrid_select("pression nominale pompe", [weak, strong], 1)
    assert selected[0].chunk.passage_id == hit.chunk.passage_id
    assert lexical_overlap("pression nominale pompe", hit.chunk.text) > 0
    assert hybrid_select("pression", [], 4) == []
