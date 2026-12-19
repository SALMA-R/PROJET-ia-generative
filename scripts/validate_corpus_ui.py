"""Bibliothèque réelle après indexation, trois identités ; aucun modèle lancé."""

import json
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from validate_global_ui import button, idle, sidebar
from validate_login_ui import assert_login, choose


def main():
    output = Path("artifacts/corpus")
    screenshots = Path("docs/screenshots/corpus")
    screenshots.mkdir(parents=True, exist_ok=True)
    report = {"accounts": [], "completed": False, "models_executed": False}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1366, "height": 900})
        page.goto("http://127.0.0.1:8503")
        for account in ["responsable_pompes", "technicien_pompes", "responsable_compresseurs"]:
            assert_login(page)
            choose(page, account)
            button(page, "Se connecter").click()
            idle(page)
            sidebar(page, True)
            button(page, "Bibliothèque documentaire").click()
            idle(page)
            names = page.get_by_text(re.compile(r"^(DEMO_|SYN_).*[.]pdf · version 1.0$"))
            expect(names).to_have_count(20)
            files = names.all_text_contents()
            own = "C200" if account.endswith("compresseurs") else "P100"
            foreign = "P100" if own == "C200" else "C200"
            assert all(foreign not in name for name in files), files
            can_ingest = account != "technicien_pompes"
            expect(page.get_by_role("heading", name="Ajouter un PDF autorisé")).to_have_count(
                1 if can_ingest else 0
            )
            page.screenshot(
                path=str(screenshots / (account + ".png")),
                full_page=True,
                mask=[page.get_by_label("Jeton personnel", exact=True)],
            )
            # Deux documents affichent chacun p001-v001 et p002-v002 : pas de clé UI dupliquée.
            for topic in ["panneau", "schema"]:
                title = (
                    f"SYN_{own}_{'12' if topic == 'panneau' else '11'}_{topic}.pdf · version 1.0"
                )
                expander = page.get_by_test_id("stExpander").filter(
                    has=page.get_by_text(title, exact=True)
                )
                page.get_by_text(title, exact=True).click()
                expander.get_by_role("button", name="Voir les métadonnées", exact=True).click()
                idle(page)
                expect(expander.get_by_text(re.compile(r"Pages : 2"))).to_be_visible()
            panel = page.get_by_test_id("stExpander").filter(
                has=page.get_by_text(f"SYN_{own}_12_panneau.pdf · version 1.0", exact=True)
            )
            panel.get_by_role("button", name="Consulter la source", exact=True).nth(1).click()
            idle(page)
            expect(panel.locator("img")).to_have_count(1)
            panel.get_by_role("button", name="Consulter la source", exact=True).last.click()
            idle(page)
            expect(
                panel.get_by_role("button", name="Télécharger le PDF", exact=True)
            ).to_be_visible()
            expect(panel.locator("img")).to_have_count(2)
            assert page.get_by_test_id("stException").count() == 0
            page.get_by_label("Rechercher un document", exact=True).fill("panneau")
            page.get_by_label("Rechercher un document", exact=True).press("Enter")
            idle(page)
            page.screenshot(
                path=str(screenshots / ("source-" + account + ".png")),
                full_page=True,
                mask=[page.get_by_label("Jeton personnel", exact=True)],
            )
            report["accounts"].append(
                {
                    "account": account,
                    "visible_documents": len(files),
                    "foreign_family_absent": True,
                    "upload_authorization_correct": True,
                    "two_details_without_widget_collision": True,
                    "figure_and_pdf_preview": True,
                }
            )
            (output / "browser-library.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2), "utf-8"
            )
            sidebar(page, True)
            button(page, "Se déconnecter").click()
            idle(page)
        report["completed"] = True
        browser.close()
    (output / "browser-library.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), "utf-8"
    )
    print("Bibliothèque réelle : 20 documents par identité, figures/PDF et droits vérifiés.")


if __name__ == "__main__":
    main()
