from hashlib import sha256

import pymupdf
import pytest

from maintidoc.core.errors import MaintiDocError
from maintidoc.core.settings import Settings
from maintidoc.ingestion.chunking import chunk_pages, document_id
from maintidoc.ingestion.models import DocumentMetadata, PageText
from maintidoc.ingestion.pdf import extract_pdf


def test_extract_pages(pdf_bytes):
    pages, warnings = extract_pdf(pdf_bytes, Settings(_env_file=None))
    assert [p.page for p in pages] == [1, 2]
    assert "4 bars" in pages[0].text
    assert pages[0].extraction == "text"
    assert warnings == []


@pytest.mark.parametrize("content", [b"", b"%PDF-damaged", b"not a PDF"])
def test_invalid_pdf(content):
    with pytest.raises(MaintiDocError):
        extract_pdf(content, Settings(_env_file=None))


def test_empty_pdf_and_ocr_failure(monkeypatch):
    with pymupdf.open() as pdf:
        pdf.new_page()
        raw = pdf.tobytes()
    with pytest.raises(MaintiDocError, match="OCR"):
        extract_pdf(raw, Settings(_env_file=None))

    def unavailable(*args, **kwargs):
        raise RuntimeError("tessdata missing")

    monkeypatch.setattr(pymupdf.Page, "get_textpage_ocr", unavailable)
    with pytest.raises(MaintiDocError, match="Tesseract"):
        extract_pdf(raw, Settings(_env_file=None, ocr_enabled=True))


def test_partial_empty_page_warning():
    with pymupdf.open() as pdf:
        pdf.new_page()
        pdf.new_page().insert_text((50, 50), "Page deux exploitable.")
        pages, warnings = extract_pdf(pdf.tobytes(), Settings(_env_file=None))
    assert [p.page for p in pages] == [2]
    assert "Page 1" in warnings[0]


def test_pdf_limits(pdf_bytes):
    with pytest.raises(MaintiDocError, match="pages"):
        extract_pdf(pdf_bytes, Settings(_env_file=None, max_pdf_pages=1))
    with pytest.raises(MaintiDocError, match="volumineux"):
        extract_pdf(pdf_bytes + b" " * 2048, Settings(_env_file=None, max_pdf_bytes=1024))


def test_chunk_overlap_and_metadata(metadata, services, pdf_bytes):
    text = " ".join(f"mot{i}" for i in range(80))
    pages = [PageText(page=3, text=text)]
    doc_id = document_id(pdf_bytes, metadata, 32, 8)
    chunks = chunk_pages(
        pages,
        metadata,
        doc_id,
        sha256(pdf_bytes).hexdigest(),
        services.embeddings.tokenizer,
        size=32,
        overlap=8,
    )
    assert len(chunks) == 3
    assert chunks[0].text.split()[-8:] == chunks[1].text.split()[:8]
    assert all(c.page == 3 and c.metadata == metadata and c.document_id == doc_id for c in chunks)
    assert all(text[c.start : c.end] == c.text for c in chunks)
    assert chunks == chunk_pages(
        pages,
        metadata,
        doc_id,
        sha256(pdf_bytes).hexdigest(),
        services.embeddings.tokenizer,
        size=32,
        overlap=8,
    )
    assert len({c.passage_id for c in chunks}) == 3


def test_document_identity_changes_for_version_or_acl(pdf_bytes, metadata):
    original = document_id(pdf_bytes, metadata, 384, 64)
    for key, value in [("version", "2"), ("allowed_groups", ["compresseurs"])]:
        modified = metadata.model_copy(update={key: value})
        assert document_id(pdf_bytes, modified, 384, 64) != original


def test_metadata_rejects_unsafe_filename_and_empty_groups(metadata):
    for updates in [{"name": "../secret.pdf"}, {"allowed_groups": []}, {"allowed_groups": [""]}]:
        with pytest.raises(ValueError):
            DocumentMetadata.model_validate({**metadata.model_dump(), **updates})


def test_env_example_and_immutable_configuration():
    assert Settings(_env_file=".env.example").require_ticket_approval is True
    with pytest.raises(ValueError):
        Settings(_env_file=None, require_ticket_approval="false")
    with pytest.raises(ValueError, match="chunk_overlap"):
        Settings(_env_file=None, chunk_tokens=32, chunk_overlap=64)
    with pytest.raises(ValueError, match="encodeur"):
        Settings(_env_file=None, embedding_max_tokens=64)
