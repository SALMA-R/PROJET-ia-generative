"""API réelle en mémoire, stockage réel local ; HTTP Telegram simulé uniquement."""

import json

import pytest
from fastapi.testclient import TestClient

from maintidoc.agents.workflow import AgentRequest, ApprovalRequest
from maintidoc.api.full_app import create_app
from maintidoc.bots.telegram import BotDispatcher, telegram_status
from maintidoc.core.application import ApplicationOptions
from maintidoc.core.errors import NotFound, Unavailable
from maintidoc.security.auth import Principal
from maintidoc.storage.catalog import DocumentCatalog
from maintidoc.storage.maintenance import MaintenanceStore
from maintidoc.storage.objects import ObjectStore


def test_catalog_acl_and_object_integrity(tmp_path):
    store = MaintenanceStore("sqlite:///" + str(tmp_path / "db.sqlite"))
    catalog = DocumentCatalog(store)
    objects = ObjectStore(ApplicationOptions(_env_file=None, object_root=tmp_path / "objects"))
    content = b"%PDF synthetic test of storage only"
    key = objects.put(content)
    catalog.put("a" * 64, {"allowed_groups": ["pompes"]}, key)
    assert catalog.get("a" * 64, Principal(name="alice", groups=["pompes"]))["object_key"] == key
    with pytest.raises(NotFound):
        catalog.get("a" * 64, Principal(name="bob", groups=["compresseurs"]))
    assert objects.get(key) == content
    (tmp_path / "objects" / key).write_bytes(b"changed")
    with pytest.raises(Unavailable):
        objects.get(key)
    store.engine.dispose()


@pytest.mark.parametrize("value", ["true", "yes", 1, None])
def test_approval_requires_boolean(value):
    with pytest.raises(ValueError):
        ApprovalRequest(approve=value, digest="a" * 64)


def test_agent_request_does_not_accept_authority():
    with pytest.raises(ValueError):
        AgentRequest(question="bonjour", approval_token="self-approved")


def test_api_unauthenticated_and_health(tmp_path):
    store = MaintenanceStore("sqlite:///" + str(tmp_path / "db.sqlite"))
    with TestClient(create_app(store=store, mount_documents=False)) as client:
        assert client.get("/maintenance/health").status_code == 200
        status = client.get("/telegram/status").json()
        assert status["configured"] is False
        assert status["running"] is False
        assert client.get("/equipment").status_code == 401
        assert client.get("/maintenance/overview").status_code == 401
        assert client.post("/agent/runs", json={}).status_code == 401
    store.engine.dispose()


def test_bot_identity_approval_and_commands():
    calls = []

    def request(method, path, token, **kwargs):
        calls.append((method, path, token, kwargs))
        return {"status": "created"}

    bot = BotDispatcher({"42": {"api_token": "private-test-only"}}, request)
    msg = {
        "from": {"id": 42},
        "chat": {"type": "private"},
        "text": "/approve " + "a" * 32 + " " + "b" * 64,
    }
    assert json.loads(bot.handle(msg))["status"] == "created"
    assert calls[-1][3]["json"]["approve"] is True
    assert calls[-1][2] == "private-test-only"
    msg["text"] = "/cancel " + "a" * 32 + " " + "b" * 64
    bot.handle(msg)
    assert calls[-1][3]["json"]["approve"] is False
    before = len(calls)
    msg["from"]["id"] = 43
    assert "refusé" in bot.handle(msg)
    assert len(calls) == before
    msg["from"]["id"] = 42
    msg["chat"]["type"] = "group"
    assert "refusé" in bot.handle(msg)


@pytest.mark.parametrize(
    "command",
    [
        "/start",
        "/ask Quelle pression ?",
        "/history DEMO-P100",
        "/tickets DEMO-P100",
        "/analyze photo ?",
        "/unknown",
    ],
)
def test_bot_read_commands(command):
    calls = []
    bot = BotDispatcher(
        {"1": {"api_token": "test"}},
        lambda *args, **kwargs: calls.append(args) or {"answer": "test HTTP simulé"},
    )
    result = bot.handle({"from": {"id": 1}, "chat": {"type": "private"}, "text": command})
    assert isinstance(result, str) and result


def test_telegram_status_without_token():
    status = telegram_status(ApplicationOptions(_env_file=None, telegram_token=""))
    assert status["configured"] is False
    assert status["running"] is False
