from pathlib import Path

import httpx
from streamlit.testing.v1 import AppTest


def test_ui_reports_api_unavailable(monkeypatch):
    def offline(*args, **kwargs):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(httpx.Client, "request", offline)
    app = AppTest.from_file(str(Path("src/maintidoc/ui/app.py").resolve())).run(timeout=20)
    assert not app.exception
    assert "API indisponible" in app.error[0].value


def test_ui_requires_token(monkeypatch):
    def health(*args, **kwargs):
        return httpx.Response(200, json={"status": "ok", "services": {}})

    monkeypatch.setattr(httpx.Client, "request", health)
    app = AppTest.from_file(str(Path("src/maintidoc/ui/app.py").resolve())).run(timeout=20)
    assert not app.exception
    assert "votre jeton" in app.info[0].value


def authenticated_ui(monkeypatch, ask_status=200):
    def backend(self, method, path, **kwargs):
        data = {"status": "ok", "services": {}}
        code = 200
        if path == "/me":
            data = {"name": "test", "groups": ["pompes"], "can_ingest": True}
        elif path == "/ask":
            code = ask_status
            data = {
                "status": "answered",
                "mode": "generative",
                "answer": "La pression nominale est de 4 bars. [1]",
                "sources": [
                    {
                        "number": 1,
                        "document": "DEMO.pdf",
                        "version": "1",
                        "page": 1,
                        "passage_id": "test",
                        "quote": "Pression : 4 bars.",
                        "url": "/documents/test/file#page=1",
                    }
                ],
            }
            if code != 200:
                data = {"detail": "RAM insuffisante pour la génération."}
        elif path.endswith("/file"):
            return httpx.Response(200, content=b"%PDF-demo")
        return httpx.Response(code, json=data)

    monkeypatch.setattr(httpx.Client, "request", backend)
    app = AppTest.from_file(str(Path("src/maintidoc/ui/app.py").resolve())).run(timeout=20)
    next(w for w in app.text_input if "Jeton" in w.label).set_value("test-token").run()
    return app


def test_ui_question_sources_and_upload_widget(monkeypatch):
    app = authenticated_ui(monkeypatch)
    assert len(app.get("file_uploader")) == 1
    app.text_area[0].set_value("Quelle est la pression de la pompe ?")
    next(w for w in app.button if w.label == "Rechercher une réponse").click().run()
    assert not app.exception
    assert "4 bars" in app.text[0].value
    assert "page 1" in app.expander[0].label
    assert any("Ollama local" in c.value for c in app.caption)
    next(w for w in app.button if w.label == "Obtenir le PDF").click().run()
    assert not app.exception
    assert len(app.get("download_button")) == 1


def test_ui_question_service_error(monkeypatch):
    app = authenticated_ui(monkeypatch, ask_status=503)
    app.text_area[0].set_value("Quelle est la pression de la pompe ?")
    next(w for w in app.button if w.label == "Rechercher une réponse").click().run()
    assert not app.exception
    assert "RAM insuffisante" in app.error[0].value


def test_ui_clears_previous_answer_on_identity_change(monkeypatch):
    app = authenticated_ui(monkeypatch)
    app.text_area[0].set_value("Quelle est la pression de la pompe ?")
    next(w for w in app.button if w.label == "Rechercher une réponse").click().run()
    assert len(app.expander) == 1
    next(w for w in app.text_input if "Jeton" in w.label).set_value("other-test-token").run()
    assert len(app.expander) == 0
