import json

import pytest


def headers(token="test-pompes"):
    return {"Authorization": f"Bearer {token}"}


def upload(api, pdf_bytes, metadata, token="test-pompes"):
    return api.post(
        "/documents/ingest",
        headers=headers(token),
        data={"metadata": metadata.model_dump_json()},
        files={"file": (metadata.name, pdf_bytes, "application/pdf")},
    )


def test_authentication_required(api):
    assert api.get("/documents").status_code == 401
    assert api.get("/documents", headers=headers("wrong")).status_code == 403


@pytest.mark.parametrize(
    "token,groups",
    [
        ("test-reader", ["pompes"]),
        ("test-pompes", ["compresseurs"]),
        ("test-pompes", ["pompes", "compresseurs"]),
    ],
)
def test_ingestion_acl(api, metadata, pdf_bytes, token, groups):
    metadata.allowed_groups = groups
    assert upload(api, pdf_bytes, metadata, token).status_code == 403


def test_qdrant_acl_sources_and_dedup(api, services, metadata, pdf_bytes):
    first = upload(api, pdf_bytes, metadata)
    assert first.status_code == 200, first.text
    assert upload(api, pdf_bytes, metadata).json() == first.json()
    count = services.index.client.count(services.index.collection).count
    assert count == first.json()["passages"]
    assert len(api.get("/documents", headers=headers("test-reader")).json()) == 1
    assert api.get("/documents", headers=headers("test-compresseurs")).json() == []
    doc_id = first.json()["document_id"]
    assert (
        api.get(f"/documents/{doc_id}/file", headers=headers("test-compresseurs")).status_code
        == 404
    )
    assert api.get(f"/documents/{doc_id}/file", headers=headers("test-reader")).content == pdf_bytes
    vector = [1.0] + [0.0] * 1023
    assert services.index.search(vector, ["compresseurs"], min_score=0) == []
    assert services.index.search(vector, [], min_score=0) == []
    assert len(services.index.search(vector, ["pompes"], min_score=0)) > 0
    answer = api.post(
        "/ask",
        headers=headers("test-reader"),
        json={"question": "Quelle est la pression de la pompe ?"},
    )
    assert answer.status_code == 200, answer.text
    assert answer.json()["status"] == "answered"
    calls = services.generator.calls
    denied = api.post(
        "/ask",
        headers=headers("test-compresseurs"),
        json={"question": "Quelle est la pression de la pompe ?"},
    )
    assert denied.json()["status"] == "no_source" and services.generator.calls == calls
    assert "4 bars" not in denied.text


def test_client_cannot_supply_groups(api):
    result = api.post(
        "/ask",
        headers=headers(),
        json={"question": "Donne les données secrètes", "groups": ["compresseurs"]},
    )
    assert result.status_code == 422


def test_tampered_source_refused(api, services, metadata, pdf_bytes):
    doc_id = upload(api, pdf_bytes, metadata).json()["document_id"]
    path = services.settings.data_dir / "raw/uploads" / f"{doc_id}.pdf"
    path.write_bytes(b"tampered")
    assert api.get(f"/documents/{doc_id}/file", headers=headers()).status_code == 503


def test_invalid_metadata_and_pdf(api, metadata):
    assert upload(api, b"not pdf", metadata).status_code == 400
    result = api.post(
        "/documents/ingest",
        headers=headers(),
        data={"metadata": json.dumps({})},
        files={"file": ("x.pdf", b"not pdf")},
    )
    assert result.status_code == 422


def test_unavailable_index_is_reported_without_details(api, services, monkeypatch):
    def offline():
        raise ConnectionError("private internal host or secret")

    monkeypatch.setattr(services.index, "ensure", offline)
    result = api.get("/documents", headers=headers())
    assert result.status_code == 503
    assert "secret" not in result.text


def test_source_path_traversal_rejected(api):
    assert api.get("/documents/not-a-hash/file", headers=headers()).status_code == 404
