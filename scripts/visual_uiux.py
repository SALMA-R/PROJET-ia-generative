"""Inspection réelle avec Edge local, captures masquées et géométrie responsive."""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright
from validate_global_ui import button, idle, sidebar
from validate_login_ui import choose

from maintidoc.ui.navigation import NAVIGATION
from maintidoc.ui.pages import PAGES

SIZES = [(1920, 1080), (1536, 864), (1366, 768), (1280, 720), (1024, 768), (768, 900), (390, 844)]


def open_sidebar(page):
    sidebar = page.locator('[data-testid="stSidebar"]')
    if (
        sidebar.get_attribute("aria-expanded") == "false"
        or sidebar.get_attribute("data-collapsed") == "true"
    ):
        page.locator('[data-testid="stExpandSidebarButton"]').click()
    try:
        page.wait_for_function(
            """() => {
        const el = document.querySelector('[data-testid="stSidebar"]');
        return el && el.dataset.collapsed === 'false' &&
            el.getBoundingClientRect().x >= -1;
        }""",
            timeout=5000,
        )
    except Exception:
        print(
            sidebar.evaluate(
                "el=>({html:el.outerHTML.slice(0,400),rect:el.getBoundingClientRect().toJSON()})"
            ),
            flush=True,
        )
        raise


def main():
    target = Path("artifacts/uiux-visual")
    target.mkdir(parents=True, exist_ok=True)
    report = {
        "browser": "Microsoft Edge headless",
        "completed": False,
        "checks": [],
        "page_checks": [],
        "screenshots": [],
    }
    (target / "report.json").write_text(json.dumps(report), encoding="utf-8")
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1366, "height": 768})
        page.goto("http://127.0.0.1:8503", wait_until="domcontentloaded")
        page.get_by_role("heading", name="Bienvenue !", exact=True).wait_for(timeout=45000)
        page.screenshot(path=str(target / "connexion.png"), full_page=True)
        choose(page, "responsable_pompes")
        page.get_by_role("button", name="Se connecter", exact=True).click()
        button(page, "Tableau de bord").wait_for(timeout=45000)
        for index, name in enumerate(PAGES):
            if name == "Analyse multimodale":
                button(page, "Paramètres").click()
                idle(page)
                button(page, "Ouvrir l’analyse détaillée").click()
            else:
                destination = dict((key, title) for key, title, _ in NAVIGATION)[name]
                button(page, destination).click()
            idle(page)
            title = {
                "Tableau de bord": "Votre espace de maintenance",
                "Paramètres": "Paramètres et état du système",
                "Assistant IA": "Une question. Des preuves. Une décision maîtrisée.",
                "Gestion documentaire": "Bibliothèque documentaire",
            }.get(name, name)
            page.get_by_role("heading", name=title, exact=True).wait_for(timeout=30000)
            if index == 0:
                page.get_by_role("button", name="Ouvrir", exact=True).first.wait_for(timeout=30000)
                page.get_by_text("Comprendre l'architecture", exact=True).wait_for(timeout=30000)
            elif index == 1:
                page.get_by_test_id("stChatInputTextArea").wait_for()
            elif index == 2:
                page.get_by_role("button", name="Analyser la photographie", exact=True).wait_for()
                page.get_by_text("8MB per file", exact=False).wait_for()
            elif index == 3:
                page.get_by_role("button", name="Importer le PDF", exact=True).wait_for()
            elif index == 4:
                page.get_by_role("button", name="Préparer le brouillon", exact=True).wait_for()
            elif index == 5:
                page.get_by_role("heading", name="Telegram", exact=True).wait_for(timeout=30000)
            page.get_by_text("Stop", exact=True).wait_for(state="hidden", timeout=60000)
            page.wait_for_timeout(300)
            filename = f"page-{index}.png"
            page.screenshot(
                path=str(target / filename),
                full_page=True,
                mask=[page.get_by_label("Jeton personnel")],
            )
            report["screenshots"].append(filename)
            if index == 0:
                boxes = page.get_by_role("button", name="Ouvrir", exact=True).all()
                positions = [button.bounding_box()["y"] for button in boxes]
                report["quick_buttons_y"] = positions
                if max(positions) - min(positions) > 2:
                    raise RuntimeError("Boutons des accès rapides non alignés.")
            page.locator('[data-testid="stSidebar"]').hover()
            sidebar(page, False)
            for width, height in SIZES:
                page.set_viewport_size({"width": width, "height": height})
                page.wait_for_timeout(600)
                overflow = page.evaluate("""() => {
                    const main=document.querySelector('[data-testid="stMain"]');
                    return document.documentElement.scrollWidth > innerWidth + 2 ||
                        (main && main.scrollWidth > main.clientWidth + 2);
                }""")
                report["page_checks"].append(
                    {
                        "page": name,
                        "width": width,
                        "height": height,
                        "horizontal_overflow": bool(overflow),
                    }
                )
                if overflow:
                    raise RuntimeError(f"Débordement horizontal : {name}, {width} pixels.")
                if width == 390:
                    page.screenshot(
                        path=str(target / f"mobile-{index}.png"),
                        mask=[page.get_by_label("Jeton personnel")],
                    )
            page.set_viewport_size({"width": 1366, "height": 768})
            page.wait_for_timeout(600)
            open_sidebar(page)
        for width, height in SIZES:
            for zoom in [1, 1.25, 1.5]:
                page.set_viewport_size(
                    {"width": round(width / zoom), "height": round(height / zoom)}
                )
                # Streamlit diffère le repli mobile après l'événement resize.
                page.wait_for_timeout(600)
                open_sidebar(page)
                for opened in [False, True]:
                    open_sidebar(page)
                    summary = page.locator("summary").filter(has_text="Changer de compte")
                    is_open = summary.evaluate("el => el.parentElement.open")
                    if bool(is_open) != opened:
                        try:
                            summary.click(timeout=5000)
                        except Exception:
                            print(
                                summary.evaluate("""el => {
                                const result=[];
                                for(let e=el;e;e=e.parentElement) result.push({
                                    tag:e.tagName,id:e.dataset.testid,
                                    collapsed:e.dataset.collapsed,
                                    h:e.clientHeight,sh:e.scrollHeight,top:e.scrollTop,
                                    ov:getComputedStyle(e).overflowY,
                                    rect:e.getBoundingClientRect().toJSON()});
                                return result;
                            }"""),
                                flush=True,
                            )
                            raise
                    for _, title, _ in NAVIGATION:
                        control = button(page, title)
                        control.scroll_into_view_if_needed()
                        if not control.is_visible():
                            raise RuntimeError("Navigation inaccessible.")
                    report["checks"].append(
                        {
                            "width": width,
                            "height": height,
                            "css_zoom": zoom,
                            "connection_open": opened,
                            "navigation_reachable": True,
                            "horizontal_overflow": page.evaluate(
                                "document.documentElement.scrollWidth > innerWidth + 2"
                            ),
                        }
                    )
                    if report["checks"][-1]["horizontal_overflow"]:
                        raise RuntimeError("Débordement horizontal de la navigation.")
                    (target / "report.json").write_text(
                        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
                    )
                    if opened and zoom == 1 and width in (390, 1366):
                        page.screenshot(
                            path=str(target / f"sidebar-{width}.png"),
                            mask=[page.get_by_label("Jeton personnel")],
                        )
        page.evaluate("document.body.style.zoom = '1'")
        page.set_viewport_size({"width": 1366, "height": 768})
        page.wait_for_timeout(600)
        open_sidebar(page)
        report["accounts"] = []
        for account in ["technicien_pompes", "responsable_compresseurs"]:
            summary = page.locator("summary").filter(has_text="Changer de compte")
            if not summary.evaluate("el => el.parentElement.open"):
                summary.click()
            choose(page, account)
            button(page, "Se connecter").click()
            idle(page)
            page.get_by_text(account, exact=True).first.wait_for()
            page.get_by_text("Stop", exact=True).wait_for(state="hidden", timeout=60000)
            report["accounts"].append(account)
        page.get_by_role("button", name="Se déconnecter", exact=True).click()
        page.get_by_role("heading", name="Bienvenue !", exact=True).wait_for()
        report["logout"] = True
        browser.close()
    report["completed"] = True
    report["zoom_scope"] = (
        "Zoom simulé par viewport CSS effectif ; commande de zoom native non testée"
    )
    (target / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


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
        print(type(exc).__name__ + ": " + message[:3500])
        raise SystemExit(1) from None
