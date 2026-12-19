"""Génération de documents fictifs distincts, sans écrasement des originaux."""

import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

import pymupdf
from PIL import Image, ImageDraw
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Table, TableStyle

from maintidoc.ingestion.models import DocumentMetadata

DISCLAIMER = "SYNTHETIQUE - NON VALIDE PAR UN EXPERT - AUCUN USAGE INDUSTRIEL"
STYLE = ParagraphStyle("body", fontName="Helvetica", fontSize=11, leading=16)
NAVY = colors.HexColor("#0F172A")
BLUE = colors.HexColor("#2563EB")
LIGHT = colors.HexColor("#F1F5F9")


def immutable(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != data:
            if path.suffix == ".json" and json.loads(path.read_bytes()) == json.loads(data):
                return
            raise ValueError(f"Refus d'écraser un fichier différent : {path.name}")
    else:
        path.write_bytes(data)


def paragraph(pdf, text, y, *, size=11, width=490):
    style = ParagraphStyle("current", parent=STYLE, fontSize=size, leading=size * 1.45)
    obj = Paragraph(escape(text), style)
    _, height = obj.wrap(width, 700)
    if y - height < 90:
        raise ValueError("Contenu trop long : risque de débordement.")
    obj.drawOn(pdf, 52, y - height)
    return y - height - 16


def header(pdf, item, page):
    pdf.setFillColor(NAVY)
    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawString(52, 794, "MaintiDoc | Corpus pédagogique")
    pdf.setFillColor(BLUE)
    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawString(52, 770, DISCLAIMER)
    pdf.setFillColor(NAVY)
    y = paragraph(pdf, item["title"], 735, size=18)
    y = paragraph(pdf, f"{item['id']} | v1.0 | {item['equipment']}", y, size=10)
    pdf.setFont("Helvetica", 8)
    pdf.setFillColor(colors.HexColor("#475569"))
    pdf.drawString(52, 45, f"{item['id']} | Document fictif | Page {page}/2")
    return y - 5


def panel_png(short):
    image = Image.new("RGB", (720, 300), "#e2e8f0")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((20, 20, 700, 280), 12, fill="#f8fafc", outline="#0f172a", width=3)
    draw.text((50, 45), "PANNEAU SYNTHETIQUE - " + short, fill="#0f172a", font_size=23)
    draw.ellipse((70, 108, 140, 178), fill="#f59e0b", outline="#92400e", width=3)
    draw.text((180, 130), "VO-" + short, fill="#0f172a", font_size=28)
    draw.text(
        (50, 225),
        "Illustration creee localement, pas une photographie",
        fill="#334155",
        font_size=18,
    )
    out = BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


def diagram(pdf, item):
    """Flux documentaire, jamais présenté comme un plan industriel certifié."""
    labels = (
        ["Réservoir", "Filtre", "Pompe", "Refoulement"]
        if item["family"] == "pompes"
        else ["Admission", "Compresseur", "Réservoir", "Réseau"]
    )
    if item["topic"] != "schema":
        labels = ["Observation", item["id"], "Source / revue", "Clarification"]
    x, y, width, height = 54, 423, 110, 72
    pdf.setFont("Helvetica", 10)
    for i, text in enumerate(labels):
        left = x + i * 126
        pdf.setFillColor(LIGHT)
        pdf.setStrokeColor(BLUE)
        pdf.roundRect(left, y, width, height, 5, fill=1)
        pdf.setFillColor(NAVY)
        pdf.drawCentredString(left + width / 2, y + 31, text)
        if i < 3:
            pdf.line(left + width, y + height / 2, left + 126, y + height / 2)
            pdf.line(left + 122, y + height / 2 + 4, left + 126, y + height / 2)
            pdf.line(left + 122, y + height / 2 - 4, left + 126, y + height / 2)


def render_document(item):
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4, invariant=1, pageCompression=1)
    pdf.setTitle(item["title"] + " - SYNTHETIQUE")
    pdf.setAuthor("MaintiDoc - création pédagogique assistée par code")
    y = header(pdf, item, 1)
    y = paragraph(pdf, item["fact"], y)
    y = paragraph(pdf, item["limitation"], y)
    cells = [[Paragraph(escape(cell), STYLE) for cell in row] for row in item["table"]]
    table = Table(cells, colWidths=[215, 275])
    table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.7, colors.HexColor("#94A3B8")),
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ]
        )
    )
    _, h = table.wrap(490, 600)
    if y - h < 105:
        raise ValueError("Tableau hors zone utile.")
    table.drawOn(pdf, 52, y - h)
    table_region = [52, A4[1] - y, 542, A4[1] - y + h]
    pdf.showPage()
    y = header(pdf, item, 2)
    paragraph(pdf, "Illustration pédagogique du document. Aucune échelle, aucune mesure réelle.", y)
    is_panel = item["topic"] == "panneau"
    if is_panel:
        pdf.drawImage(ImageReader(BytesIO(panel_png(item["short"]))), 52, 390, 490, 204)
        region = [52, A4[1] - 594, 542, A4[1] - 390]
    else:
        diagram(pdf, item)
        region = [54, A4[1] - 495, 542, A4[1] - 423]
    y = paragraph(
        pdf,
        f"Figure 1 - {item['id']} : "
        + (
            "panneau fictif, ne représente aucun matériel réel."
            if is_panel
            else "schéma de principe fictif."
        ),
        373 if is_panel else 406,
        size=10,
    )
    y = paragraph(
        pdf,
        "Provenance : texte, tableau et illustration créés localement "
        "par scripts/build_corpus.py à partir de configs/corpus_synthetique.json.",
        y,
        size=10,
    )
    y = paragraph(
        pdf,
        "Licence du contenu créé : CC BY 4.0 ; crédit MaintiDoc, corpus "
        "pédagogique synthétique. https://creativecommons.org/licenses/by/4.0/",
        y,
        size=10,
    )
    y = paragraph(
        pdf,
        f"Référence interne : {item['reference']}, version 1.0. "
        "Cette référence est fictive ; aucune validation constructeur ni expertise "
        "industrielle n'est revendiquée.",
        y,
        size=10,
    )
    paragraph(
        pdf,
        "Avant une annotation de fine-tuning : contrôler la question, la page, "
        "le positif et le négatif, puis obtenir deux revues humaines distinctes.",
        y,
        size=10,
    )
    pdf.showPage()
    pdf.save()
    return buffer.getvalue(), [
        {"page": 1, "kind": "table", "bbox": table_region},
        {"page": 2, "kind": "figure", "bbox": region, "caption": "Figure 1 - " + item["id"]},
    ]


def build(root: Path):
    specification = json.loads((root / "configs/corpus_synthetique.json").read_text("utf-8"))
    rows = specification["documents"]
    if len(rows) != 38 or len({row["id"] for row in rows}) != 38:
        raise ValueError("38 sujets distincts requis.")
    existing = json.loads((root / "data/raw/demo/manifest.json").read_text("utf-8"))
    documents = []
    for item in existing:
        path = root / Path(item["file"])
        family = item["metadata"]["equipment_family"]
        metadata = DocumentMetadata.model_validate(item["metadata"]).model_dump()
        documents.append(
            {
                "file": path.relative_to(root).as_posix(),
                "metadata": metadata,
                "equipment_id": "DEMO-P100" if family == "pompes" else "DEMO-C200",
                "kind": "manuel_synthetique",
                "provenance": "scripts/create_demo_pdfs.py",
                "license": "Usage pédagogique du projet ; redistribution externe à confirmer",
                "publish_pdf": False,
                "expert_reviewed": False,
                "reviewed_for_training": False,
                "elements": [],
                "references": [],
            }
        )
    for item in rows:
        name = item["id"].replace("-", "_") + "_" + item["topic"] + ".pdf"
        path = root / "data/raw/academic_synthetic" / item["family"] / name
        content, elements = render_document(item)
        immutable(path, content)
        if item["topic"] == "panneau":
            immutable(
                root / "data/corpus/illustrations" / f"{item['short']}.png",
                panel_png(item["short"]),
            )
        documents.append(
            {
                "file": path.relative_to(root).as_posix(),
                "metadata": DocumentMetadata(
                    name=name,
                    version="1.0",
                    equipment_family=item["family"],
                    allowed_groups=[item["family"]],
                    synthetic=True,
                ).model_dump(),
                "equipment_id": item["equipment"],
                "kind": item["topic"],
                "title": item["title"],
                "provenance": "Création locale assistée par code ; "
                "configs/corpus_synthetique.json, scripts/build_corpus.py",
                "license": "CC-BY-4.0",
                "license_url": "https://creativecommons.org/licenses/by/4.0/",
                "publish_pdf": True,
                "expert_reviewed": False,
                "reviewed_for_training": False,
                "elements": elements,
                **({"photography_present": False} if item["topic"] == "photo" else {}),
                "references": [
                    {
                        "file": "data/raw/demo/" + item["reference"],
                        "version": "1.0",
                        "synthetic": True,
                    }
                ],
            }
        )
    for row in documents:
        content = (root / row["file"]).read_bytes()
        row["sha256"] = sha256(content).hexdigest()
        with pymupdf.open(stream=content, filetype="pdf") as pdf:
            row["pages"] = len(pdf)
    if len({row["sha256"] for row in documents}) != 40:
        raise ValueError("Doublon de contenu détecté.")
    result = {
        "schema_version": "1.1",
        "version": "synthetic-40-v1",
        "synthetic": True,
        "expert_reviewed": False,
        "note": "40 documents pédagogiques ; aucun manuel industriel authentique ajouté. "
        "Photographies externes non acquises (HTTP 403) ; illustrations synthétiques seulement.",
        "official_references_excluded": True,
        "documents": documents,
    }
    immutable(
        root / "data/corpus/manifest.json",
        (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
    )
    return result
