"""Préparation et accès à un vrai PDF sans embeddings ni connexion à Qdrant."""

from fastapi.testclient import TestClient

from maintidoc.api.full_app import create_app
from maintidoc.security.auth import Principal
from maintidoc.storage.maintenance import MaintenanceStore


def test_prepare_pdf_offline_and_access_controls(tmp_path, monkeypatch, pdf_bytes):
    monkeypatch.setenv("MAINTIDOC_APP_OBJECT_ROOT", str(tmp_path / "objects"))
    store = MaintenanceStore("sqlite:///" + str(tmp_path / "db.sqlite"))
    actor = [Principal(name="alice", groups=["pompes"], can_ingest=True)]

    def identity():
        return actor[0], "test-only"

    app = create_app(store=store, auth_dependency=identity, mount_documents=False)
    with TestClient(app) as client:
        import json

        fields = {
            "metadata": json.dumps(
                {
                    "name": "DEMO.pdf",
                    "version": "1.0",
                    "equipment_family": "pompes",
                    "allowed_groups": ["pompes"],
                    "synthetic": True,
                }
            )
        }
        result = client.post(
            "/catalog/prepare",
            data=fields,
            files={"file": ("DEMO.pdf", pdf_bytes, "application/pdf")},
        )
        assert result.status_code == 201, result.text
        assert result.json()["index_status"] == "prepared"
        did = result.json()["document_id"]
        assert client.get("/catalog/documents").json()[0]["index_status"] == "prepared"
        assert client.get(f"/catalog/documents/{did}/file").content == pdf_bytes
        details = client.get(f"/catalog/documents/{did}/details")
        assert details.status_code == 200
        assert details.json()["pages"] == 2
        assert details.json()["figure_count"] == 0
        actor[0] = Principal(name="bob", groups=["compresseurs"], can_ingest=True)
        assert client.get("/catalog/documents").json() == []
        assert client.get(f"/catalog/documents/{did}/file").status_code == 404
        assert client.get(f"/catalog/documents/{did}/details").status_code == 404
        actor[0] = Principal(name="reader", groups=["pompes"])
        assert (
            client.post(
                "/catalog/prepare",
                data=fields,
                files={"file": ("DEMO.pdf", pdf_bytes, "application/pdf")},
            ).status_code
            == 403
        )
    store.engine.dispose()
