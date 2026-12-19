"""Captures publiques du navigateur réel, sans inférence ni création de ticket."""

import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from playwright.sync_api import expect, sync_playwright
from validate_login_ui import assert_login, choose, wait_idle

PAGES = [
    ("Assistant IA", "Une question. Des preuves. Une décision maîtrisée.", "assistant-ia"),
    ("Tableau de bord", "Votre espace de maintenance", "tableau-de-bord"),
    ("Bibliothèque documentaire", "Bibliothèque documentaire", "bibliotheque-documentaire"),
    ("Maintenance et tickets", "Maintenance et tickets", "maintenance-et-tickets"),
    ("Évaluation et performances", "Évaluation et performances", "evaluation-et-performances"),
    ("Paramètres", "Paramètres et état du système", "parametres"),
]


def main():
    day = datetime.now(ZoneInfo("Africa/Casablanca")).date()
    target = Path("docs/screenshots/publication")
    target.mkdir(parents=True, exist_ok=True)
    report = {
        "date": day.isoformat(),
        "browser": "Microsoft Edge headless, 1440 x 1000",
        "authentication": "real_local_fastapi_demo_account",
        "ai_inference": False,
        "ticket_creation": False,
        "pages": [],
    }
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(30000)
        page.goto("http://127.0.0.1:8503")
        assert_login(page)
        wait_idle(page)
        token = page.get_by_label("Jeton personnel", exact=True)
        expect(token).to_have_value("")
        page.screenshot(path=str(target / "connexion.png"), full_page=True)
        report["pages"].append({"page": "Connexion", "capture": "connexion.png"})
        choose(page, "responsable_pompes")
        page.get_by_role("button", name="Se connecter", exact=True).click()
        wait_idle(page)
        for title, heading, filename in PAGES:
            sidebar = page.get_by_test_id("stSidebar")
            if sidebar.get_attribute("data-collapsed") == "true":
                page.get_by_test_id("stExpandSidebarButton").click()
            page.get_by_role("button", name=re.compile(re.escape(title) + r"$")).click()
            wait_idle(page)
            expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible()
            expect(page.get_by_test_id("stException")).to_have_count(0)
            masks = [token, page.locator('input[type="password"]')]
            if title in {"Tableau de bord", "Maintenance et tickets"}:
                masks.append(page.get_by_test_id("stDataFrame"))
            page.screenshot(
                path=str(target / f"{filename}.png"),
                full_page=True,
                mask=masks,
                mask_color="#e2e8f0",
            )
            report["pages"].append({"page": title, "capture": f"{filename}.png"})
            print(f"Capture réalisée : {title}", flush=True)
        page.get_by_role("button", name="Vérifier la connexion MCP", exact=True).click()
        wait_idle(page)
        expect(
            page.get_by_text(
                "Lecture réelle d’un historique autorisé réussie lors du dernier contrôle."
            )
        ).to_be_visible()
        report["mcp_history_read"] = True
        page.get_by_role("button", name="Se déconnecter", exact=True).click()
        assert_login(page)
        report["logout_verified"] = True
        browser.close()
    report["completed"] = True
    Path(f"docs/checks/publication-ui-{day:%Y%m%d}.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Les diagnostics Playwright peuvent inclure la valeur d'un champ de jeton.
        print(f"Capture interrompue : {type(exc).__name__}. Aucun détail privé exporté.")
        raise SystemExit(1) from None
