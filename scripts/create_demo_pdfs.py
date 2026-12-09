"""Corpus fictif : aucune donnée technique destinée à un équipement réel."""

import json
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas


def main():
    directory = Path("data/raw/demo")
    directory.mkdir(parents=True, exist_ok=True)
    samples = [
        (
            "DEMO_pompe_P100.pdf",
            "pompes",
            [
                "DEMONSTRATION SYNTHETIQUE - NE PAS UTILISER SUR UN EQUIPEMENT REEL\n"
                "Pompe fictive P-100 - Manuel version 1.0\n"
                "La pression nominale de la pompe fictive P-100 est de 4 bars.\n"
                "La verification du filtre est prevue toutes les 200 heures dans cet exemple.",
                "DEMONSTRATION SYNTHETIQUE\nPompe fictive P-100 - page 2\n"
                "En cas de vibration inhabituelle, arreter la pompe fictive "
                "et prevenir le superviseur.",
            ],
        ),
        (
            "DEMO_compresseur_C200.pdf",
            "compresseurs",
            [
                "DEMONSTRATION SYNTHETIQUE - NE PAS UTILISER SUR UN EQUIPEMENT REEL\n"
                "Compresseur fictif C-200 - Manuel version 1.0\n"
                "Le code interne de demonstration du compresseur C-200 est COBALT-742.\n"
                "Sa pression nominale fictive est de 7 bars."
            ],
        ),
    ]
    manifest = []
    for name, group, pages in samples:
        target = directory / name
        if not target.exists():
            pdf = canvas.Canvas(str(target), pagesize=A4)
            pdf.setTitle(name)
            for number, text in enumerate(pages, 1):
                pdf.setFillColorRGB(0.05, 0.22, 0.35)
                pdf.setFont("Helvetica-Bold", 23)
                pdf.drawString(45, 790, "MaintiDoc | Corpus de demonstration")
                pdf.setFont("Helvetica", 10)
                pdf.drawString(45, 764, "DOCUMENT SYNTHETIQUE - AUCUNE VALIDITE INDUSTRIELLE")
                pdf.setFillColorRGB(0.1, 0.1, 0.1)
                pdf.setFont("Helvetica", 12)
                y = 710
                for paragraph in text.splitlines():
                    for line in simpleSplit(paragraph, "Helvetica", 12, 500):
                        pdf.drawString(45, y, line)
                        y -= 19
                    y -= 12
                pdf.setFont("Helvetica", 10)
                pdf.drawString(45, 38, f"{name} | v1.0 | Page {number}/{len(pages)}")
                pdf.showPage()
            pdf.save()
        manifest.append(
            {
                "file": str(target),
                "metadata": {
                    "name": name,
                    "version": "1.0",
                    "equipment_family": group,
                    "allowed_groups": [group],
                    "synthetic": True,
                },
            }
        )
    path = directory / "manifest.json"
    if not path.exists():
        path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("Deux PDF synthétiques disponibles dans data/raw/demo ; aucun original écrasé.")


if __name__ == "__main__":
    main()
