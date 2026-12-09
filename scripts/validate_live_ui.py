"""AppTest avec HTTP réel vers l'API locale : six pages, PDF et changement de groupe."""

import argparse
import json
import os
from pathlib import Path

from streamlit.testing.v1 import AppTest

from maintidoc.ui.pages import PAGES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ask-real",
        action="store_true",
        help="Exécuter aussi une question RAG réelle, modèles locaux requis.",
    )
    args = parser.parse_args()
    os.environ["MAINTIDOC_UI_DEMO_LOGIN"] = "true"
    os.environ["MAINTIDOC_APP_API_URL"] = "http://127.0.0.1:8003"
    app = AppTest.from_file(
        str(Path("src/maintidoc/ui/full_app.py").resolve()), default_timeout=45
    ).run()
    next(w for w in app.selectbox if w.label == "Compte de démonstration").set_value(
        "responsable_pompes"
    ).run()
    results = []
    for page in PAGES:
        next(w for w in app.radio if w.label == "Navigation").set_value(page).run()
        if app.exception or app.error:
            raise SystemExit(f"Échec du rendu de la page {page} ; inspecter les services.")
        results.append({"page": page, "rendered": True, "http": "real_local_api"})
    nav = next(w for w in app.radio if w.label == "Navigation")
    nav.set_value("Gestion documentaire").run()
    next(b for b in app.button if b.label == "Consulter la source").click().run()
    cached = app.session_state["md_sources"]
    if not cached or not all(value[0].startswith(b"%PDF-") for value in cached.values()):
        raise SystemExit("La source PDF autorisée n'a pas pu être consultée.")
    next(w for w in app.selectbox if w.label == "Compte de démonstration").set_value(
        "responsable_compresseurs"
    ).run()
    labels = [w.label for w in app.expander]
    if any("DEMO_pompe" in text for text in labels) or not any(
        "DEMO_compresseur" in text for text in labels
    ):
        raise SystemExit("La liste documentaire ne reflète pas le nouveau groupe.")
    if "md_sources" in app.session_state and app.session_state["md_sources"]:
        raise SystemExit("Les sources privées n'ont pas été effacées au changement d'identité.")
    if args.ask_real:
        from maintidoc.core.resources import require_model_memory

        require_model_memory(2.2)
        next(w for w in app.selectbox if w.label == "Compte de démonstration").set_value(
            "responsable_pompes"
        ).run()
        next(w for w in app.radio if w.label == "Navigation").set_value("Assistant IA").run()
        next(w for w in app.text_area if w.label == "Votre question").set_value(
            "Quelle est la pression nominale de la pompe P-100 ?"
        )
        next(b for b in app.button if b.label == "Envoyer la question").click().run(timeout=300)
        if app.exception or app.error or not app.session_state["md_private_chat"]:
            raise SystemExit("La question RAG n'a pas été validée dans l'interface.")
        answer = app.session_state["md_private_chat"][-1]["answer"]
        if (
            answer.get("mode") != "generative"
            or answer.get("status") != "answered"
            or not answer.get("sources")
            or answer["sources"][0]["page"] != 1
        ):
            raise SystemExit("La réponse et sa citation n'ont pas passé les contrôles UI.")
    proof = {
        "date": "2026-12-02",
        "framework": "Streamlit AppTest",
        "browser_visual_inspection": False,
        "pages": results,
        "source_pdf": "passed",
        "identity_isolation": "passed",
        "new_ai_inference": args.ask_real,
    }
    Path("docs/checks/live-ui-20261202.json").write_text(
        json.dumps(proof, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(proof, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
