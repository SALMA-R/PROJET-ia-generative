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


def test_wrapped_pdf_quote_restored_to_exact_original(hit):
    hit.chunk.text = "La pression nominale de la pompe\nest de 4 bars."
    raw = json.dumps(
        {
            "answer": "La pression est de 4 bars.",
            "evidence": [
                {
                    "passage_id": hit.chunk.passage_id,
                    "quote": "La pression nominale de la pompe est de 4 bars.",
                }
            ],
        }
    )
    result = grounded_answer(
        raw, [hit], lambda answer, quotes: {"supported": True, "used_quotes": [1]}
    )
    assert result.status == "answered"
    assert result.sources[0].quote == hit.chunk.text
    assert "\n" in result.sources[0].quote


@pytest.mark.parametrize(
    "quote",
    [
        "La pression nominale de la pompe est de 40 bars.",
        "La pression nominale de la pompe est de 4 pascals.",
        "La pression nominale de la pompe est de 4 bars!",
        "La pression NOMINALE de la pompe est de 4 bars.",
    ],
)
def test_quote_restoration_never_accepts_semantic_or_punctuation_changes(hit, quote):
    raw = json.dumps({"evidence": [{"passage_id": hit.chunk.passage_id, "quote": quote}]})
    result = grounded_answer(raw, [hit])
    assert result.status == "unverified" and not result.sources


@pytest.mark.parametrize(
    "claim",
    [
        "La température maximale de la pompe P-100 est de 100°C.",
        "La température maximale de la pompe P-100 est de 100 degrés Celsius.",
        "La pression de la pompe P-100 est de 4 pascals.",
    ],
)
def test_equipment_number_or_wrong_unit_cannot_support_quantity(hit, claim):
    hit.chunk.text = "La pompe P-100 est identifiée dans le dossier. Sa pression est de 4 bars."
    raw = json.dumps(
        {
            "answer": claim,
            "evidence": [{"passage_id": hit.chunk.passage_id, "quote": hit.chunk.text}],
        }
    )
    result = grounded_answer(raw, [hit], lambda *_: True)
    assert result.status == "unverified" and not result.sources


def test_equipment_name_alone_does_not_support_unknown_topic(services, metadata):
    from maintidoc.generation.rag import topic_supported

    assert not topic_supported(
        "Quelle est la température maximale admissible de la pompe P-100 ?",
        "Le formulaire de consignation de la pompe P-100 est CONS-P100.",
    )
    assert topic_supported(
        "Quelle est la pression nominale de la pompe P-100 ?", "La pression nominale est de 4 bars."
    )
    chunk = chunk_pages(
        [PageText(page=1, text="Le formulaire de consignation P-100 est CONS-P100.")],
        metadata,
        "a" * 64,
        "b" * 64,
        services.embeddings.tokenizer,
    )[0]
    result = services.rag.answer(
        {
            "question": "Quelle température maximale admissible ?",
            "hits": [SearchHit(chunk=chunk, score=0.9)],
        }
    )
    assert result.status == "no_source" and not result.sources
    assert services.generator.calls == 0
