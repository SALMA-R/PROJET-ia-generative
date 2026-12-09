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
    app.text_input[1].set_value("test-only").run()
    assert not app.exception
    navigation = next(w for w in app.radio if w.label == "Navigation")
    assert len(navigation.options) == 6
    navigation.set_value("Maintenance et tickets").run()
    assert not app.exception
    assert any("Préparer le brouillon" in button.label for button in app.button)
