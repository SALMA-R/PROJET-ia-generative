"""SDK et transport STDIO réellement exécutés ; aucune IA, équipements fictifs."""

import json
from hashlib import sha256

import pytest

from maintidoc.core.errors import Forbidden
from maintidoc.mcp_server.client import MaintenanceMCP
from maintidoc.security.auth import Principal
from maintidoc.storage.maintenance import MaintenanceStore


def test_real_stdio_mcp(tmp_path):
    url = "sqlite:///" + str(tmp_path / "mcp.db")
    users = tmp_path / "users.json"
    users.write_text(
        json.dumps(
            [
                {
                    "token_sha256": sha256(token.encode()).hexdigest(),
                    "principal": {"name": name, "groups": [group]},
                }
                for token, name, group in [
                    ("test-only", "alice", "pompes"),
                    ("test-other", "bob", "compresseurs"),
                ]
            ]
        )
    )
    store = MaintenanceStore(url)
    store.seed()
    client = MaintenanceMCP("test-only", url, users)
    history = client.call("get_equipment_history", {"equipment_id": "DEMO-P100"})
    assert history["synthetic"] is True
    assert client.call("get_open_tickets", {"equipment_id": "DEMO-P100"}) == []
    payload = {
        "equipment_id": "DEMO-P100",
        "title": "Essai MCP",
        "description": "Ticket fictif du test réel du transport.",
    }
    with pytest.raises(Forbidden):
        client.call("create_ticket", {**payload, "approval_token": "not-approved"})
    user = Principal(name="alice", groups=["pompes"])
    draft = store.draft(payload, user)
    token = store.approve(draft["draft_id"], draft["digest"], user)
    first = client.call("create_ticket", {**payload, "approval_token": token})
    assert first["synthetic"] is True
    assert client.call("create_ticket", {**payload, "approval_token": token}) == first
    with pytest.raises(Forbidden):
        MaintenanceMCP("test-other", url, users).call(
            "get_equipment_history",
            {"equipment_id": "DEMO-P100"},
        )
    store.engine.dispose()
