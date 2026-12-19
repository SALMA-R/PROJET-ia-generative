"""Parcours navigateur réel sans IA : navigation, photo, droits et responsive."""

import json
import re
import traceback
from pathlib import Path

from PIL import Image
from playwright.sync_api import expect, sync_playwright
from validate_login_ui import assert_login, choose

SIZES = [(1920, 1080), (1536, 864), (1366, 768), (1280, 720), (1024, 768), (768, 900), (390, 844)]
PAGES = [
    ("Assistant IA", "Une question. Des preuves. Une décision maîtrisée."),
    ("Tableau de bord", "Votre espace de maintenance"),
    ("Bibliothèque documentaire", "Bibliothèque documentaire"),
    ("Maintenance et tickets", "Maintenance et tickets"),
    ("Évaluation et performances", "Évaluation et performances"),
    ("Paramètres", "Paramètres et état du système"),
]
TARGET = Path("artifacts/correction-globale-20261210")


def idle(page):
    page.wait_for_timeout(150)
    page.wait_for_function(
        "document.querySelector('.stApp')?.getAttribute('data-test-script-state') === 'notRunning'",
        timeout=45000,
    )


def button(page, title):
    return page.get_by_role("button", name=re.compile(re.escape(title) + r"$"))


def sidebar(page, opened):
    root = page.get_by_test_id("stSidebar")
    collapsed = root.get_attribute("data-collapsed") == "true"
    if opened and collapsed:
        page.get_by_test_id("stExpandSidebarButton").click()
    elif not opened and not collapsed:
        page.get_by_test_id("stSidebarCollapseButton").get_by_role("button").click()
    page.wait_for_timeout(200)


def main():
    target = TARGET
    public = Path("docs/screenshots/global")
    target.mkdir(parents=True, exist_ok=True)
    public.mkdir(parents=True, exist_ok=True)
    report = {
        "date": "2026-12-10",
        "browser": "Edge installé",
        "ai_inference": False,
        "pages": [],
        "accounts": [],
        "completed": False,
    }
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1366, "height": 768})
        page.goto("http://127.0.0.1:8503")
        assert_login(page)
        choose(page, "responsable_pompes")
        button(page, "Se connecter").click()
        idle(page)
        for index, (title, heading) in enumerate(PAGES):
            print("Page :", title, flush=True)
            page.set_viewport_size({"width": 1366, "height": 768})
            sidebar(page, True)
            button(page, title).click()
            idle(page)
            expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible()
            checks = []
            for width, height in SIZES:
                page.set_viewport_size({"width": width, "height": height})
                if width <= 1024:
                    sidebar(page, False)
                page.wait_for_timeout(180)
                dimensions = page.get_by_test_id("stMain").evaluate(
                    "e=>({width:e.clientWidth,scroll:e.scrollWidth})"
                )
                assert dimensions["scroll"] <= dimensions["width"] + 1, (title, width, dimensions)
                checks.append({"width": width, "height": height, "no_horizontal_overflow": True})
                if title == "Assistant IA" and width == 390:
                    page.screenshot(
                        path=str(public / "assistant-mobile.png"),
                        full_page=True,
                        mask=[page.get_by_label("Jeton personnel", exact=True)],
                    )
            page.set_viewport_size({"width": 1366, "height": 768})
            sidebar(page, True)
            # Les tableaux d’activité sont masqués pour ne pas publier de saisie privée.
            masks = [page.get_by_label("Jeton personnel", exact=True)]
            if title in {"Tableau de bord", "Maintenance et tickets"}:
                masks.append(page.get_by_test_id("stDataFrame"))
            filename = f"page-{index}.png"
            page.screenshot(path=str(public / filename), full_page=True, mask=masks)
            report["pages"].append({"title": title, "resolutions": checks, "screenshot": filename})
        # Contrôle MCP explicite sur le serveur réel, sans modèle.
        button(page, "Vérifier la connexion MCP").click()
        idle(page)
        expect(
            page.get_by_text(
                "Lecture réelle d’un historique autorisé réussie lors du dernier contrôle."
            )
        ).to_be_visible()
        report["mcp_read_verified"] = True
        print("MCP réel vérifié", flush=True)
        button(page, "Assistant IA").click()
        idle(page)
        photo = target / "photo-ui-synthetique.png"
        Image.new("RGB", (320, 200), "#2563eb").save(photo)
        page.locator('input[type="file"]').set_input_files(str(photo.resolve()))
        preview = page.get_by_test_id("stChatInput").locator("img")
        expect(preview).to_have_count(1)
        page.get_by_role("button", name="Remove photo-ui-synthetique.png", exact=True).click()
        expect(preview).to_have_count(0)
        report["photo_preview_and_removal_without_analysis"] = True
        # Les conversations doivent pousser le contenu, jamais masquer le profil en bas.
        for _ in range(8):
            button(page, "Nouvelle conversation").click()
            idle(page)
        sidebar_root = page.get_by_test_id("stSidebarContent")
        geometry = sidebar_root.evaluate(
            "e=>({height:e.clientHeight,scroll:e.scrollHeight,overflow:getComputedStyle(e).overflowY})"
        )
        assert geometry["scroll"] > geometry["height"]
        logout = button(page, "Se déconnecter")
        logout.scroll_into_view_if_needed()
        expect(logout).to_be_visible()
        report["sidebar_scroll_reaches_profile"] = True
        print("Défilement vérifié", flush=True)
        logout.click()
        idle(page)
        assert_login(page)
        for account in ["technicien_pompes", "responsable_compresseurs"]:
            print("Compte :", account, flush=True)
            choose(page, account)
            button(page, "Se connecter").click()
            idle(page)
            button(page, "Bibliothèque documentaire").click()
            expect(
                page.get_by_role("heading", name="Bibliothèque documentaire", exact=True)
            ).to_be_visible()
            idle(page)
            text = page.get_by_test_id("stMain").inner_text()
            if account == "technicien_pompes":
                assert "DEMO_compresseur" not in text
                assert page.get_by_role("button", name="Importer le PDF", exact=True).count() == 0
                assert "DEMO_pompe" in text
            else:
                assert "DEMO_pompe" not in text
                assert "DEMO_compresseur" in text
            report["accounts"].append({"name": account, "document_acl": True})
            button(page, "Se déconnecter").scroll_into_view_if_needed()
            button(page, "Se déconnecter").click()
            idle(page)
            assert_login(page)
        report["completed"] = True
        browser.close()
    (target / "browser-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), "utf-8"
    )
    Path("docs/checks/global-ui-20261210.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), "utf-8"
    )
    print(
        "Six pages et sept résolutions contrôlées ; photo, MCP, défilement "
        "et deux autres comptes vérifiés."
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        message = str(exc)
        credentials = Path("artifacts/demo-credentials.json")
        if credentials.exists():
            for value in json.loads(credentials.read_text("utf-8-sig")).values():
                if isinstance(value, str) and value:
                    message = message.replace(value, "[JETON MASQUÉ]")
        print(type(exc).__name__ + ": " + message[:4500])
        print("Étape :", traceback.extract_tb(exc.__traceback__)[-1])
        raise SystemExit(1) from None
