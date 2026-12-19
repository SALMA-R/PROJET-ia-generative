"""UI réelle AppTest ; réponses HTTP simulées, pas de modèle ni de serveur MCP."""

from io import BytesIO
from pathlib import Path

import httpx
import pytest
from PIL import Image
from streamlit.testing.v1 import AppTest

from maintidoc.ui.conversation import preview_photo


@pytest.fixture
def conversation(monkeypatch):
    monkeypatch.setenv("MAINTIDOC_UI_DEMO_LOGIN", "false")
    calls = []
    draft = {
        "draft_id": "d" * 32,
        "equipment_id": "DEMO-P100",
        "title": "Inspection",
        "description": "Description fictive à approuver",
        "digest": "a" * 64,
    }
    pending = {
        "workflow_id": "b" * 32,
        "status": "awaiting_approval",
        "draft": draft,
        "trace": ["identity", "draft"],
        "answer": {},
    }

    def request(self, method, path, **kwargs):
        calls.append((method, path, kwargs))
        if method == "POST" and path.endswith("/decision"):
            approved = kwargs["json"]["approve"]
            return httpx.Response(
                200,
                json={
                    **pending,
                    "status": "created" if approved else "cancelled",
                    "ticket": {"ticket_id": "DEMO-UI-ONLY"} if approved else None,
                },
            )
        if method == "POST" and path == "/agent/runs":
            body = kwargs.get("json", {})
            if body.get("ticket") or "Prépare un ticket" in body.get("question", ""):
                return httpx.Response(
                    201, json={**pending, "draft": {**draft, **body.get("ticket", {})}}
                )
            if "historique" in body.get("question", "").lower():
                return httpx.Response(
                    201,
                    json={
                        "workflow_id": "c" * 32,
                        "status": "completed",
                        "answer": {},
                        "history": {
                            "equipment_id": "DEMO-P100",
                            "history": [
                                {"date": "2026-01-15", "description": "Historique HTTP simulé"}
                            ],
                        },
                        "trace": ["identity", "history"],
                    },
                )
            return httpx.Response(
                201,
                json={
                    "workflow_id": "e" * 32,
                    "status": "completed",
                    "answer": {
                        "status": "answered",
                        "mode": "extractive",
                        "answer": "Réponse HTTP de fixture, pas une inférence réelle.",
                        "sources": [
                            {
                                "number": 1,
                                "document": "FIXTURE.pdf",
                                "page": 2,
                                "version": "1",
                                "quote": "Passage de fixture pour l'affichage.",
                                "url": "/documents/fixture/file#page=2",
                            }
                        ],
                    },
                    "trace": ["identity", "retrieve", "verify_sources"],
                },
            )
        values = {
            "/me": {"name": "fixture", "groups": ["pompes"], "can_ingest": True},
            "/equipment": [{"equipment_id": "DEMO-P100"}],
            "/agent/runs": [],
            "/multimodal/capabilities": {"execution_mode": "disabled"},
        }
        return httpx.Response(200, json=values.get(path, {}))

    monkeypatch.setattr(httpx.Client, "request", request)
    app = AppTest.from_file(
        str(Path("src/maintidoc/ui/full_app.py").resolve()), default_timeout=20
    ).run()
    next(w for w in app.text_input if w.label == "Jeton personnel").set_value("fixture-token")
    next(b for b in app.button if b.label == "Se connecter").click().run()
    assert not app.exception
    return app, calls


def button(app, name):
    return next(b for b in app.button if b.label == name)


def test_assistant_is_default_and_has_scoped_equipment(conversation):
    app, _ = conversation
    assert app.session_state["md_page"] == "Assistant IA"
    assert len([b for b in app.button if str(b.key).startswith("nav-")]) == 6
    assert next(w for w in app.selectbox if w.label == "Équipement actif").options == [
        "Aucun",
        "DEMO-P100",
    ]
    assert any("Preuves et contexte" in item.value for item in app.subheader)


def test_question_shows_real_http_payload_sources_and_trace(conversation):
    app, calls = conversation
    app.chat_input[0].set_value("Question de fixture").run()
    assert not app.exception
    assert len(app.session_state["md_private_chat"]) == 1
    assert any("FIXTURE.pdf" in w.label and "p. 2" in w.label for w in app.expander)
    assert any("Vérification des références" in item.value for item in app.markdown)
    body = next(
        kw["json"] for method, path, kw in calls if method == "POST" and path == "/agent/runs"
    )
    assert body["question"] == "Question de fixture"
    assert "approval_token" not in body


def test_mcp_history_can_be_requested_without_any_model(conversation):
    app, calls = conversation
    next(w for w in app.selectbox if w.label == "Équipement actif").set_value("DEMO-P100").run()
    app.chat_input[0].set_value("Consulte l'historique de DEMO-P100").run()
    assert not app.exception
    run = app.session_state["md_private_chat"][-1]["run"]
    assert run["history"]["equipment_id"] == "DEMO-P100"
    body = next(
        kw["json"] for method, path, kw in calls if method == "POST" and path == "/agent/runs"
    )
    assert body == {"equipment_id": "DEMO-P100", "question": "Consulte l'historique de DEMO-P100"}


@pytest.mark.parametrize("approve", [True, False])
def test_inline_ticket_has_explicit_approval_and_cancel(conversation, approve):
    app, calls = conversation
    next(w for w in app.selectbox if w.label == "Équipement actif").set_value("DEMO-P100").run()
    app.chat_input[0].set_value("Prépare un ticket de contrôle pour DEMO-P100").run()
    assert not app.exception
    assert button(app, "Approuver et créer le ticket").disabled
    assert not any(path.endswith("/decision") for _, path, _ in calls)
    if approve:
        next(w for w in app.checkbox if w.label.startswith("J'approuve")).check().run()
    button(app, "Approuver et créer le ticket" if approve else "Annuler le brouillon").click().run()
    assert not app.exception
    decisions = [kw["json"] for _, path, kw in calls if path.endswith("/decision")]
    assert decisions == [{"approve": approve, "digest": "a" * 64}]
    assert app.session_state["md_private_chat"][-1]["run"]["status"] == (
        "created" if approve else "cancelled"
    )


def test_new_conversation_preserves_old_session_conversation(conversation):
    app, _ = conversation
    app.chat_input[0].set_value("Question conservée").run()
    before = app.session_state["md_private_conversation_id"]
    button(app, "Nouvelle conversation").click().run()
    assert not app.exception
    assert app.session_state["md_private_chat"] == []
    assert app.session_state["md_private_conversations"][before]["messages"][0]["question"] == (
        "Question conservée"
    )


def test_identity_switch_removes_all_conversation_context(conversation):
    app, _ = conversation
    app.session_state["md_private_conversations"] = {"private": {"messages": ["secret"]}}
    next(w for w in app.text_input if w.label == "Jeton personnel").set_value("other-fixture").run()
    assert not app.exception
    assert "md_private_conversations" not in app.session_state
    assert app.session_state["md_private_chat"] == []


@pytest.mark.parametrize("content", [b"", b"fake JPEG bytes", b"%PDF not an image"])
def test_invalid_photo_preview_refused(content):
    with pytest.raises((ValueError, OSError)):
        preview_photo(content)


def test_preview_preserves_ratio_and_limits_dimensions():
    output = BytesIO()
    Image.new("RGB", (800, 400), "navy").save(output, format="PNG")
    image = preview_photo(output.getvalue())
    assert image.size == (512, 256)
