"""FastAPI → LangGraph → processus MCP STDIO → SQLite, sans IA simulée nécessaire."""

import json
from hashlib import sha256

from fastapi.testclient import TestClient

from maintidoc.api.full_app import create_app
from maintidoc.storage.maintenance import MaintenanceStore


def test_api_graph_mcp_approval_end_to_end(tmp_path, monkeypatch):
    url = "sqlite:///" + str(tmp_path / "e2e.db")
    users = tmp_path / "users.json"
    users.write_text(
        json.dumps(
            [
                {
                    "token_sha256": sha256(token.encode()).hexdigest(),
                    "principal": {"name": token, "groups": [group]},
                }
                for token, group in [("test-alice", "pompes"), ("test-bob", "compresseurs")]
            ]
        )
    )
    monkeypatch.setenv("MAINTIDOC_USERS_FILE", str(users))
    monkeypatch.setenv("MAINTIDOC_APP_DATABASE_URL", url)
    store = MaintenanceStore(url)
    store.seed()
    with TestClient(create_app(store=store, mount_documents=False)) as client:
        auth = {"Authorization": "Bearer test-alice"}
        payload = {
            "equipment_id": "DEMO-P100",
            "title": "Essai API réel",
            "description": "DEMO : test LangGraph et MCP sans IA.",
        }
        run = client.post("/agent/runs", headers=auth, json={"ticket": payload}).json()
        assert run["status"] == "awaiting_approval"
        assert client.get("/equipment/DEMO-P100/tickets", headers=auth).json() == []
        denied = client.get(
            "/agent/runs/" + run["workflow_id"], headers={"Authorization": "Bearer test-bob"}
        )
        assert denied.status_code == 404
        bad = client.post(
            f"/agent/runs/{run['workflow_id']}/decision",
            headers=auth,
            json={"approve": True, "digest": "0" * 64},
        )
        assert bad.status_code == 403
        decision = {"approve": True, "digest": run["draft"]["digest"]}
        created = client.post(
            f"/agent/runs/{run['workflow_id']}/decision", headers=auth, json=decision
        )
        assert created.status_code == 200, created.text
        assert created.json()["status"] == "created"
        assert "approval_token" not in created.text
        again = client.post(
            f"/agent/runs/{run['workflow_id']}/decision", headers=auth, json=decision
        )
        assert again.json()["ticket"] == created.json()["ticket"]
        assert len(client.get("/equipment/DEMO-P100/tickets", headers=auth).json()) == 1
        overview = client.get("/maintenance/overview", headers=auth).json()
        assert overview["tickets"] == 1
        assert overview["equipment"] == 1
        runs = client.get("/agent/runs", headers=auth).json()
        assert runs and runs[0]["has_ticket"] is True
    store.engine.dispose()
