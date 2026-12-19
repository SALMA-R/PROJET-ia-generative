"""Connexion réelle dans Edge installé ; aucun modèle ni navigateur téléchargé.

FastAPI 8003 et Streamlit 8503 doivent fonctionner avec les comptes DEMO existants.
Les captures publiques sont réalisées avant toute saisie de jeton.
"""

import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from playwright.sync_api import expect, sync_playwright

URL = "http://127.0.0.1:8503"
RUN_DAY = datetime.now(ZoneInfo("Africa/Casablanca")).date()
TARGET = Path(f"artifacts/login-{RUN_DAY:%Y%m%d}")
SIZES = [
    (1920, 1080),
    (1536, 864),
    (1440, 900),
    (1366, 768),
    (1280, 720),
    (1024, 768),
    (768, 900),
    (390, 844),
]
ACCOUNTS = ["responsable_pompes", "technicien_pompes", "responsable_compresseurs"]


def wait_idle(page):
    # Laisser la requête de widget atteindre le serveur avant de vérifier le repos.
    page.wait_for_timeout(180)
    page.wait_for_function(
        "document.querySelector('.stApp')?.getAttribute('data-test-script-state') === 'notRunning'",
        timeout=45000,
    )


def choose(page, name):
    wait_idle(page)
    combo = page.get_by_role("combobox", name="Compte de démonstration")
    combo.scroll_into_view_if_needed()
    combo.click()
    if not page.get_by_role("option", name=name, exact=True).is_visible():
        combo.press("ArrowDown")
    try:
        page.get_by_role("option", name=name, exact=True).click()
    except Exception:
        print("Options visibles :", page.get_by_role("option").all_text_contents(), flush=True)
        page.screenshot(
            path=str(TARGET / "account-switch-debug.png"),
            full_page=True,
            mask=[page.get_by_label("Jeton personnel", exact=True)],
        )
        raise
    expect(page.get_by_label("Jeton personnel", exact=True)).to_have_value(re.compile(r".+"))
    expect(page.get_by_role("button", name="Se connecter", exact=True)).to_be_enabled()
    wait_idle(page)


def assert_login(page):
    expect(page.get_by_role("heading", name="Bienvenue !", exact=True)).to_be_visible()
    expect(page.get_by_role("radio")).to_have_count(0)
    assert not page.locator('[data-testid="stSidebar"]').is_visible()
    expect(page.get_by_label("Jeton personnel", exact=True)).to_have_attribute("type", "password")


def main():
    target = TARGET
    public = Path("docs/screenshots/login")
    target.mkdir(parents=True, exist_ok=True)
    public.mkdir(parents=True, exist_ok=True)
    report = {
        "date": RUN_DAY.isoformat(),
        "browser": "Microsoft Edge headless",
        "ai_inference": False,
        "http_authentication": "real_local_fastapi",
        "viewports": [],
        "accounts": [],
        "completed": False,
    }
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.set_default_timeout(12000)
        page.goto(URL)
        assert_login(page)
        for width, height in SIZES:
            page.set_viewport_size({"width": width, "height": height})
            page.wait_for_timeout(350)
            dimensions = page.evaluate("""() => {
                const root = document.querySelector('[data-testid="stMain"]');
                const form = document.querySelector('.st-key-login-card');
                return {width: root.clientWidth, scrollWidth: root.scrollWidth,
                    height: root.clientHeight, scrollHeight: root.scrollHeight,
                    form: form.getBoundingClientRect().toJSON()};
            }""")
            assert dimensions["scrollWidth"] <= dimensions["width"] + 1
            assert dimensions["scrollHeight"] <= dimensions["height"] + 1
            assert dimensions["form"]["width"] <= 421
            for element in [
                page.get_by_label("Jeton personnel", exact=True),
                page.get_by_role("button", name="Se connecter", exact=True),
            ]:
                box = element.bounding_box()
                assert box and box["x"] >= 0 and box["x"] + box["width"] <= width + 1
                assert box["y"] >= 0 and box["y"] + box["height"] <= height + 1
            assert page.locator(".md-login-brand").is_visible() == (width > 860)
            report["viewports"].append(
                {
                    "width": width,
                    "height": height,
                    "no_overflow": True,
                    "form_width": dimensions["form"]["width"],
                }
            )
            if width == 1440:
                page.screenshot(path=str(public / "connexion-desktop.png"), full_page=True)
            if width == 390:
                page.screenshot(path=str(public / "connexion-mobile.png"), full_page=True)
        page.set_viewport_size({"width": 1440, "height": 900})
        # Vérification de l'icône native de visibilité, avec un jeton de test invalide.
        field = page.get_by_label("Jeton personnel", exact=True)
        field.fill("invalid-browser-fixture")
        toggle = (
            page.locator('[data-testid="stTextInput"]')
            .filter(has=field)
            .locator("button[aria-pressed]")
        )
        toggle.click()
        expect(field).to_have_attribute("type", "text")
        toggle.click()
        expect(field).to_have_attribute("type", "password")
        page.get_by_role("button", name="Se connecter", exact=True).click()
        expect(
            page.get_by_text("Jeton d’accès invalide ou non autorisé.", exact=False)
        ).to_be_visible()
        assert_login(page)
        report["invalid_token_rejected"] = True
        report["password_toggle"] = True
        for name in ACCOUNTS:
            print("Connexion réelle :", name, flush=True)
            choose(page, name)
            # Le sélecteur seul ne donne aucun accès.
            assert_login(page)
            page.get_by_role("button", name="Se connecter", exact=True).click()
            logout = page.get_by_role("button", name="Se déconnecter", exact=True)
            expect(logout).to_be_visible(timeout=30000)
            expect(
                page.get_by_role(
                    "heading", name="Une question. Des preuves. Une décision maîtrisée.", exact=True
                )
            ).to_be_visible()
            expect(page.get_by_role("button", name="Assistant IA", exact=True)).to_be_visible()
            expect(
                page.locator('[data-testid="stSidebar"]').get_by_text(name, exact=True)
            ).to_be_visible()
            report["accounts"].append({"name": name, "login": True, "assistant_redirect": True})
            print("Déconnexion :", name, flush=True)
            logout.click()
            assert_login(page)
            expect(page.get_by_label("Jeton personnel", exact=True)).to_have_value("")
        print("Changement de groupe réel", flush=True)
        # Changement réel de groupe avec effacement d'une saisie non envoyée.
        choose(page, ACCOUNTS[0])
        page.get_by_role("button", name="Se connecter", exact=True).click()
        wait_idle(page)
        page.get_by_test_id("stChatInputTextArea").fill("Contexte privé de test non envoyé")
        page.get_by_text("Changer de compte", exact=True).click()
        page.wait_for_timeout(400)
        choose(page, ACCOUNTS[2])
        assert_login(page)
        page.get_by_role("button", name="Se connecter", exact=True).click()
        expect(page.get_by_test_id("stChatInputTextArea")).to_have_value("")
        expect(
            page.locator('[data-testid="stSidebar"]').get_by_text(ACCOUNTS[2], exact=True)
        ).to_be_visible()
        page.get_by_role("button", name="Se déconnecter", exact=True).click()
        assert_login(page)
        report["logout_clears_token"] = True
        report["account_switch_clears_question"] = True
        report["completed"] = True
        browser.close()
    (target / "browser-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), "utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Les instantanés ARIA d'erreur peuvent contenir la valeur d'un champ masqué.
        # Ne jamais les exporter dans les journaux ou les preuves publiables.
        message = str(exc)
        credentials = Path("artifacts/demo-credentials.json")
        if credentials.exists():
            for value in json.loads(credentials.read_text("utf-8-sig")).values():
                if isinstance(value, str) and value:
                    message = message.replace(value, "[JETON MASQUÉ]")
        print(f"Validation interrompue : {type(exc).__name__}.")
        print(message[:4500])
        raise SystemExit(1) from None
