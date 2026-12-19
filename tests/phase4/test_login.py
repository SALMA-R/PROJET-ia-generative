"""Connexion AppTest avec HTTP simulé ; aucune inférence ni compte réel."""

import json
from pathlib import Path

import httpx
import pytest
from streamlit.testing.v1 import AppTest

APP = Path("src/maintidoc/ui/full_app.py").resolve()
ACCOUNTS = {
    "responsable_pompes": "fixture-pump-manager",
    "technicien_pompes": "fixture-pump-technician",
    "responsable_compresseurs": "fixture-compressor-manager",
}


def button(app, label):
    return next(b for b in app.button if b.label == label)


def token(app):
    return next(w for w in app.text_input if w.label == "Jeton personnel")


@pytest.fixture
def login(monkeypatch, tmp_path):
    monkeypatch.setenv("MAINTIDOC_UI_DEMO_LOGIN", "true")
    (tmp_path / "artifacts").mkdir()
    (tmp_path / "artifacts/demo-credentials.json").write_text(json.dumps(ACCOUNTS), "utf-8")
    monkeypatch.chdir(tmp_path)
    calls = []
    state = {"reject": False, "unavailable": False, "malformed": False}

    def request(self, method, path, **kwargs):
        calls.append((method, path, kwargs))
        if path == "/me":
            if state["unavailable"]:
                raise httpx.ConnectError("offline")
            value = kwargs["headers"]["Authorization"].removeprefix("Bearer ")
            name = next((k for k, v in ACCOUNTS.items() if v == value), None)
            if state["reject"] or name is None:
                return httpx.Response(403, json={"detail": "forbidden"})
            if state["malformed"]:
                return httpx.Response(200, json={"name": name, "groups": "pompes"})
            group = "compresseurs" if "compresseurs" in name else "pompes"
            return httpx.Response(
                200,
                json={
                    "name": name,
                    "groups": [group],
                    "can_ingest": "responsable" in name,
                },
            )
        values = {
            "/equipment": [],
            "/agent/runs": [],
            "/documents": [],
            "/multimodal/capabilities": {"execution_mode": "disabled"},
        }
        return httpx.Response(200, json=values.get(path, {}))

    monkeypatch.setattr(httpx.Client, "request", request)
    app = AppTest.from_file(str(APP), default_timeout=20).run()
    return app, calls, state


def sign_in(app, name="responsable_pompes"):
    next(w for w in app.selectbox if w.label == "Compte de démonstration").set_value(name).run()
    button(app, "Se connecter").click().run()
    assert not app.exception


def test_initial_login_has_no_sidebar_or_private_api_call(login):
    app, calls, _ = login
    assert not app.exception
    assert not app.sidebar.children
    assert not any(b.key == "nav-Assistant IA" for b in app.button)
    assert not calls
    assert token(app).proto.type == token(app).proto.PASSWORD
    assert button(app, "Se connecter")


def test_unvalidated_token_does_not_grant_access(login):
    app, calls, _ = login
    token(app).set_value(ACCOUNTS["responsable_pompes"]).run()
    assert not any(b.key == "nav-Assistant IA" for b in app.button)
    assert not calls
    assert "md_authenticated_identity" not in app.session_state


@pytest.mark.parametrize("name", ACCOUNTS)
def test_demo_requires_explicit_login_and_redirects_to_assistant(login, name):
    app, calls, _ = login
    next(w for w in app.selectbox if w.label == "Compte de démonstration").set_value(name).run()
    assert not any(b.key == "nav-Assistant IA" for b in app.button)
    assert not calls
    button(app, "Se connecter").click().run()
    assert not app.exception
    assert app.session_state["md_page"] == "Assistant IA"
    assert app.chat_input
    assert any(path == "/me" for _, path, _ in calls)
    assert app.session_state["md_permissions"][0] == name


def test_invalid_login_is_blocked_without_echoing_token(login):
    app, _, _ = login
    token(app).set_value("invalid-fixture-secret")
    button(app, "Se connecter").click().run()
    assert not app.exception
    assert not any(b.key == "nav-Assistant IA" for b in app.button)
    assert "invalide" in app.error[0].value
    assert "invalid-fixture-secret" not in app.error[0].value
    assert "md_authenticated_identity" not in app.session_state


def test_empty_login_is_blocked(login):
    app, calls, _ = login
    button(app, "Se connecter").click().run()
    assert not app.exception
    assert "Saisissez" in app.error[0].value
    assert not calls


@pytest.mark.parametrize("problem", ["unavailable", "malformed"])
def test_identity_service_problem_does_not_authenticate(login, problem):
    app, _, state = login
    state[problem] = True
    sign_in(app)
    assert app.error
    assert not any(b.key == "nav-Assistant IA" for b in app.button)
    assert "md_authenticated_identity" not in app.session_state


def test_logout_clears_private_data_and_token(login):
    app, _, _ = login
    sign_in(app)
    app.session_state["md_private_sources"] = ["sensitive"]
    button(app, "Se déconnecter").click().run()
    assert not app.exception
    assert not any(b.key == "nav-Assistant IA" for b in app.button)
    assert not token(app).value
    assert "md_private_sources" not in app.session_state
    assert "md_authenticated_identity" not in app.session_state


def test_account_change_requires_reauthentication_and_removes_context(login):
    app, _, _ = login
    sign_in(app)
    app.session_state["md_private_sources"] = ["pump-only"]
    next(w for w in app.selectbox if w.label == "Compte de démonstration").set_value(
        "responsable_compresseurs"
    ).run()
    assert not app.exception
    assert not any(b.key == "nav-Assistant IA" for b in app.button)
    assert "md_private_sources" not in app.session_state
    button(app, "Se connecter").click().run()
    assert not app.exception
    assert app.session_state["md_permissions"][1] == ("compresseurs",)
    assert "pump-only" not in str(app.session_state["md_private_chat"])


def test_revoked_session_returns_to_login(login):
    app, _, state = login
    sign_in(app)
    app.session_state["md_private_sources"] = ["sensitive"]
    state["reject"] = True
    app.run()
    assert not app.exception
    assert not any(b.key == "nav-Assistant IA" for b in app.button)
    assert "plus autorisée" in app.error[0].value
    assert "md_private_sources" not in app.session_state


@pytest.mark.parametrize("address", ["http://127.0.0.1:bad", "http://[invalid"])
def test_invalid_advanced_api_address_is_presented_without_crash(login, address):
    app, calls, _ = login
    next(w for w in app.text_input if w.label == "Adresse de l'API").set_value(address)
    token(app).set_value(ACCOUNTS["responsable_pompes"])
    button(app, "Se connecter").click().run()
    assert not app.exception
    assert not any(b.key == "nav-Assistant IA" for b in app.button)
    assert "Adresse de l’API invalide" in app.error[0].value
    assert not calls
