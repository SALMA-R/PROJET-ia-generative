"""Tests réels PDF/Qdrant en mémoire ; aucun modèle ni réseau."""

import json
import runpy
import shutil
from hashlib import sha256
from pathlib import Path

import pymupdf
import pytest
from fastapi.testclient import TestClient

from maintidoc.api.full_app import create_app
from maintidoc.core.errors import Forbidden, Unavailable
from maintidoc.corpus.annotations import proposals
from maintidoc.corpus.build import build, immutable
from maintidoc.corpus.validation import extract_table_rows, read_manifest, table_markdown
from maintidoc.ingestion.chunking import chunk_pages
from maintidoc.ingestion.models import DocumentMetadata
from maintidoc.ingestion.pdf import extract_pdf
from maintidoc.ingestion.service import ingest
from maintidoc.multimodal.extraction import extract_visuals, read_prepared_asset
from maintidoc.security.auth import Principal
from maintidoc.storage.catalog import DocumentCatalog
from maintidoc.storage.maintenance import MaintenanceStore
from maintidoc.training.triplets import validate_rows


@pytest.fixture
def corpus_root(tmp_path, monkeypatch):
    config = Path("configs/corpus_synthetique.json").resolve()
    script = Path("scripts/create_demo_pdfs.py").resolve()
    (tmp_path / "configs").mkdir()
    shutil.copy2(config, tmp_path / "configs/corpus_synthetique.json")
    with monkeypatch.context() as local:
        local.chdir(tmp_path)
        runpy.run_path(str(script), run_name="__main__")
    build(tmp_path)
    return tmp_path


def test_corpus_balance_unique_provenance_and_expert_status(corpus_root):
    corpus = read_manifest(corpus_root)
    assert len(corpus["documents"]) == 40
    assert len({r["sha256"] for r in corpus["documents"]}) == 40
    assert sum(r["pages"] for r in corpus["documents"]) == 79
    assert all(
        not r["expert_reviewed"] and not r["reviewed_for_training"] for r in corpus["documents"]
    )
    assert all("professor" not in r["file"] for r in corpus["documents"])


def test_rebuild_preserves_original_bytes(corpus_root):
    first = {
        p: sha256(p.read_bytes()).hexdigest() for p in (corpus_root / "data/raw").rglob("*.pdf")
    }
    build(corpus_root)
    assert first == {p: sha256(p.read_bytes()).hexdigest() for p in first}
    with pytest.raises(ValueError, match="Refus"):
        immutable(next(iter(first)), b"other")
    assert sha256(next(iter(first)).read_bytes()).hexdigest() == next(iter(first.values()))


def test_manifest_refuses_official_or_external_source(corpus_root):
    path = corpus_root / "data/corpus/manifest.json"
    manifest = json.loads(path.read_text("utf-8"))
    manifest["documents"][0]["file"] = "data/professor/official.pdf"
    path.write_text(json.dumps(manifest), "utf-8")
    with pytest.raises(ValueError, match="hors corpus"):
        read_manifest(corpus_root)


def test_actual_text_tables_and_geometry(corpus_root):
    rows = read_manifest(corpus_root)["documents"][2:]
    for row in rows:
        with pymupdf.open(corpus_root / row["file"]) as pdf:
            assert len(pdf) == 2
            assert "SYNTHETIQUE" in pdf[0].get_text()
            assert len(pdf[0].find_tables().tables) == 1
            assert "Figure 1" in pdf[1].get_text()
            assert bool(pdf[1].get_images()) == ("panneau" in row["file"])
            assert "expert" in pdf[1].get_text().lower() or "expertise" in pdf[1].get_text().lower()


def test_extraction_links_caption_page_and_access(corpus_root, services, monkeypatch):
    # Tester le vrai garde avec une capacité déterministe, indépendante du PC hôte.
    monkeypatch.setattr("maintidoc.core.resources.available_memory_gib", lambda: 8.0)
    row = read_manifest(corpus_root)["documents"][13]  # panneau P100
    content = (corpus_root / row["file"]).read_bytes()
    metadata = DocumentMetadata.model_validate(row["metadata"])
    owner = Principal(name="owner", groups=["pompes"], can_ingest=True)
    root = corpus_root / "visuals"
    result = extract_visuals(content, metadata, owner, root)
    figure = next(a for a in result.assets if a.asset.page == 2)
    assert figure.method == "embedded_image"
    assert figure.original_path and figure.caption
    assert figure.asset.metadata.allowed_groups == ["pompes"]
    assert read_prepared_asset(root, result.run_id, figure.asset.asset_id, owner)
    other = Principal(name="other", groups=["compresseurs"], can_ingest=True)
    with pytest.raises(Forbidden):
        extract_visuals(content, metadata, other, root)
    from maintidoc.core.errors import NotFound

    with pytest.raises(NotFound):
        read_prepared_asset(root, result.run_id, figure.asset.asset_id, other)
    monkeypatch.setattr("maintidoc.core.resources.available_memory_gib", lambda: 0.25)
    with pytest.raises(Unavailable, match="RAM insuffisante"):
        extract_visuals(content, metadata, owner, root)


def test_authorized_index_export_and_foreign_denial(
    tmp_path, monkeypatch, services, metadata, pdf_bytes
):
    actor = [Principal(name="owner", groups=["pompes"], can_ingest=True)]
    result = ingest(
        pdf_bytes, metadata, actor[0], services.settings, services.embeddings, services.index
    )
    store = MaintenanceStore("sqlite:///" + str(tmp_path / "corpus.db"))
    DocumentCatalog(store).put(result.document_id, metadata.model_dump(), "test-key")
    monkeypatch.setattr("maintidoc.api.full_app.get_services", lambda: services)
    app = create_app(
        store=store, auth_dependency=lambda: (actor[0], "test-only"), mount_documents=False
    )
    with TestClient(app) as client:
        path = f"/catalog/documents/{result.document_id}/passages"
        answer = client.get(path)
        assert answer.status_code == 200
        assert answer.json()["count"] == result.passages
        assert all(c["document_id"] == result.document_id for c in answer.json()["passages"])
        actor[0] = Principal(name="other", groups=["compresseurs"])
        assert client.get(path).status_code == 404
        assert services.index.passages(result.document_id, actor[0].groups) == []
        with pytest.raises(Unavailable, match="volumineux"):
            services.index.passages(result.document_id, ["pompes"], maximum=0)
    store.engine.dispose()


def test_training_proposals_are_grounded_but_rejected_until_review(corpus_root, services):
    rows = read_manifest(corpus_root)["documents"][2:4]
    indexed = {}
    for i, row in enumerate(rows):
        row["document_id"] = f"document-{i}"
        metadata = DocumentMetadata.model_validate(row["metadata"])
        pages, _ = extract_pdf((corpus_root / row["file"]).read_bytes(), services.settings)
        chunks = chunk_pages(
            pages, metadata, row["document_id"], row["sha256"], services.embeddings.tokenizer
        )
        indexed[row["document_id"]] = [c.model_dump(mode="json") for c in chunks]
    pending = proposals(rows, indexed)
    assert len(pending) == 2
    assert all(r.synthetic and not r.verified for r in pending)
    assert all(r.positive.document_group == "DEMO-P100" for r in pending)
    with pytest.raises(ValueError, match="non vérifiées"):
        validate_rows(pending, allow_synthetic=True)


def test_fact_text_is_present_and_internal_references_exist(corpus_root):
    specification = json.loads((corpus_root / "configs/corpus_synthetique.json").read_text("utf-8"))
    rows = read_manifest(corpus_root)["documents"]
    for item in specification["documents"]:
        row = next(
            r
            for r in rows
            if r.get("title") == item["title"]
            and r["metadata"]["equipment_family"] == item["family"]
        )
        with pymupdf.open(corpus_root / row["file"]) as pdf:
            text = " ".join(pdf[0].get_text().split())
            assert " ".join(item["fact"].split()) in text
            cells = extract_table_rows(pdf[0], pdf[0].find_tables().tables[0])
            assert cells == item["table"]
            for source_row in item["table"]:
                assert "| " + " | ".join(source_row) + " |" in table_markdown(cells)
        assert all((corpus_root / ref["file"]).exists() for ref in row["references"])


def test_library_figure_numbers_are_scoped_per_document():
    from streamlit.testing.v1 import AppTest

    source = """
import streamlit as st
from maintidoc.ui.pages import documents
class Client:
    def get(self, path):
        if path == '/documents':
            return []
        return [{'document_id': did, 'metadata': {
            'name': did+'.pdf', 'version': '1.0', 'equipment_family': 'pompes',
            'allowed_groups': ['pompes'], 'synthetic': True}, 'index_status': 'indexed'}
            for did in ['one', 'two']]
for did in ['one', 'two']:
    st.session_state['md_private_document_details_'+did] = {
        'pages': 2, 'visual_index': 'disabled', 'figures': [{
            'figure_id': 'p002-v001', 'page': 2,
            'source_url': '/multimodal/figures/'+did+'/asset'}]}
documents(Client(), {'can_ingest': False, 'groups': ['pompes']})
"""
    app = AppTest.from_string(source).run()
    assert not app.exception
    buttons = [b for b in app.button if b.label == "Consulter la source"]
    assert len(buttons) == 4
    assert len({b.key for b in buttons}) == 4
