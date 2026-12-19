"""Rendu Streamlit réel avec HTTP simulé, pas une validation navigateur/réseau."""

from pathlib import Path

import httpx
from streamlit.testing.v1 import AppTest


def test_dashboard_render_and_ticket_form(monkeypatch):
    def request(self, method, path, **kwargs):
        values = {
            "/me": {"name": "demo", "groups": ["pompes"], "can_ingest": True},
            "/health": {"status": "degraded"},
            "/maintenance/health": {"status": "ok"},
            "/maintenance/overview": {
                "documents": 0,
                "questions": 0,
                "tickets": 0,
                "equipment": 1,
            },
            "/infrastructure/health": {"database": "ok", "qdrant": "unavailable"},
            "/telegram/status": {"configured": False, "running": False},
            "/documents": [],
            "/catalog/documents": [],
            "/agent/runs": [],
            "/equipment": [{"equipment_id": "DEMO-P100"}],
            "/multimodal/capabilities": {"execution_mode": "disabled"},
        }
        return httpx.Response(200, json=values.get(path, {}))

    monkeypatch.setattr(httpx.Client, "request", request)
    app = AppTest.from_file(
        Path("src/maintidoc/ui/full_app.py").resolve(),
        default_timeout=20,
    ).run()
    assert not app.exception
    next(w for w in app.text_input if w.label == "Jeton personnel").set_value("test-only")
    next(b for b in app.button if b.label == "Se connecter").click().run()
    assert not app.exception
    navigation = [b for b in app.button if str(b.key).startswith("nav-")]
    assert len(navigation) == 6
    next(b for b in navigation if b.key == "nav-Maintenance et tickets").click().run()
    assert not app.exception
    assert any("Préparer le brouillon" in button.label for button in app.button)
