"""Parcours UI réels AppTest, HTTP simulé explicitement. Aucune validation de modèle."""

from pathlib import Path

import httpx
import pytest
from streamlit.testing.v1 import AppTest

from maintidoc.ui.client import APIClient, APIError
from maintidoc.ui.pages import PAGES


@pytest.fixture
def web(monkeypatch):
    monkeypatch.setenv("MAINTIDOC_UI_DEMO_LOGIN", "false")
    calls = []
    draft = {
        "draft_id": "d" * 32,
        "equipment_id": "DEMO-P100",
        "title": "Inspection",
        "description": "Contrôle fictif",
        "digest": "a" * 64,
        "status": "pending",
    }
    run = {
        "workflow_id": "b" * 32,
        "status": "awaiting_approval",
        "draft": draft,
        "trace": ["identity", "draft"],
        "answer": {},
    }

    def request(self, method, path, **kwargs):
        calls.append((method, path, kwargs))
        if method == "POST" and path.endswith("/decision"):
            return httpx.Response(
                200, json={**run, "status": "created", "ticket": {"ticket_id": "DEMO-test-only"}}
            )
        if method == "POST" and path == "/agent/runs":
            if kwargs.get("json", {}).get("ticket"):
                return httpx.Response(201, json=run)
            return httpx.Response(503, json={"detail": "Qdrant indisponible."})
        values = {
            "/me": {"name": "demo", "groups": ["pompes"], "can_ingest": True},
            "/health": {"status": "degraded", "services": {"e5_small": "cached"}},
            "/maintenance/overview": {
                "equipment": 1,
                "tickets": 0,
                "tickets_open": 0,
                "tickets_created": 0,
            },
            "/infrastructure/health": {"database": "ok", "qdrant": "unavailable"},
            "/telegram/status": {"configured": False, "running": False},
            "/documents": [],
            "/catalog/documents": [],
            "/agent/runs": [],
            "/equipment": [{"equipment_id": "DEMO-P100"}],
            "/equipment/DEMO-P100/history": {
                "history": [{"date": "2026-01-15", "description": "DEMO test"}]
            },
            "/equipment/DEMO-P100/tickets": [],
            "/system/resources": {"profile": "light", "memory_available_gib": 3.5},
            "/multimodal/capabilities": {"execution_mode": "disabled", "model_id": "target"},
        }
        return httpx.Response(200, json=values.get(path, {}))

    monkeypatch.setattr(httpx.Client, "request", request)
    app = AppTest.from_file(
        str(Path("src/maintidoc/ui/full_app.py").resolve()), default_timeout=20
    ).run()
    next(w for w in app.text_input if w.label == "Jeton personnel").set_value("test-only")
    next(b for b in app.button if b.label == "Se connecter").click().run()
    return app, calls


def navigate(app, page):
    if page == "Analyse multimodale":
        next(b for b in app.button if b.key == "nav-Paramètres").click().run()
        next(b for b in app.button if b.label == "Ouvrir l’analyse détaillée").click().run()
    else:
        next(b for b in app.button if b.key == "nav-" + page).click().run()
    assert not app.exception


@pytest.mark.parametrize("page", PAGES)
def test_six_pages_and_single_page_execution(web, page):
    app, calls = web
    calls.clear()
    navigate(app, page)
    assert not app.error
    if page == "Assistant IA":
        assert not any(path == "/infrastructure/health" for _, path, _ in calls)
    if page == "Analyse multimodale":
        assert next(b for b in app.button if b.label == "Analyser la photographie").disabled


def test_ticket_requires_explicit_confirmation(web):
    app, calls = web
    navigate(app, "Maintenance et tickets")
    next(w for w in app.text_input if w.label == "Titre du ticket").set_value("Inspection")
    next(w for w in app.text_area if w.label.startswith("Description exacte")).set_value(
        "Contrôle fictif"
    )
    next(b for b in app.button if b.label == "Préparer le brouillon").click().run()
    assert not app.exception
    approve = next(b for b in app.button if b.label == "Approuver et créer le ticket")
    assert approve.disabled
    assert not any(path.endswith("/decision") for _, path, _ in calls)
    next(w for w in app.checkbox if w.label.startswith("J'approuve")).check().run()
    next(b for b in app.button if b.label == "Approuver et créer le ticket").click().run()
    assert not app.exception
    assert any("Ticket créé" in s.value for s in app.success)
    decisions = [kw["json"] for _, path, kw in calls if path.endswith("/decision")]
    assert decisions == [{"approve": True, "digest": "a" * 64}]


def test_question_service_failure_never_adds_fake_answer(web):
    app, _ = web
    navigate(app, "Assistant IA")
    app.chat_input[0].set_value("Quelle pression ?").run()
    assert not app.exception
    assert app.error
    assert app.session_state["md_private_chat"] == []


def test_identity_switch_clears_conversation(web):
    app, _ = web
    navigate(app, "Assistant IA")
    app.session_state["md_private_chat"] = [{"question": "privée", "answer": {"answer": "privée"}}]
    next(w for w in app.text_input if w.label == "Jeton personnel").set_value(
        "another-test-only"
    ).run()
    assert app.session_state["md_private_chat"] == []


def test_identity_switch_clears_unsubmitted_ticket_fields(web):
    app, _ = web
    navigate(app, "Maintenance et tickets")
    next(w for w in app.text_input if w.label == "Titre du ticket").set_value("Titre privé").run()
    next(w for w in app.text_area if w.label.startswith("Description exacte")).set_value(
        "Description privée"
    ).run()
    next(w for w in app.text_input if w.label == "Jeton personnel").set_value(
        "another-test-only"
    ).run()
    next(b for b in app.button if b.label == "Se connecter").click().run()
    navigate(app, "Maintenance et tickets")
    assert next(w for w in app.text_input if w.label == "Titre du ticket").value == ""
    assert next(w for w in app.text_area if w.label.startswith("Description exacte")).value == ""


@pytest.mark.parametrize(
    "url",
    [
        "https://external.example",
        "http://token@127.0.0.1:8003",
        "file:///private",
        "http://127.0.0.1:8003?token=secret",
    ],
)
def test_client_refuses_token_exfiltration(url):
    with pytest.raises(APIError):
        APIClient(url, "test-only")


@pytest.mark.parametrize("method", ["get", "post"])
def test_non_json_service_response_becomes_clear_error(monkeypatch, method):
    monkeypatch.setattr(
        httpx.Client,
        "request",
        lambda *args, **kwargs: httpx.Response(200, text="<html>Service différent</html>"),
    )
    with pytest.raises(APIError, match="Réponse inattendue"):
        getattr(APIClient("http://127.0.0.1:8003", "test-only"), method)("/me")
