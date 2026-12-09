"""Extraction bornée et OCR local facultatif, sans service externe."""

import pymupdf

from maintidoc.core.errors import MaintiDocError
from maintidoc.core.settings import Settings
from maintidoc.ingestion.models import PageText


def extract_pdf(content: bytes, settings: Settings) -> tuple[list[PageText], list[str]]:
    if len(content) > settings.max_pdf_bytes:
        raise MaintiDocError("PDF trop volumineux (limite configurée).")
    if not content.startswith(b"%PDF-"):
        raise MaintiDocError("Le fichier n'est pas un PDF valide.")
    pages, warnings = [], []
    try:
        with pymupdf.open(stream=content, filetype="pdf") as pdf:
            if pdf.needs_pass:
                raise MaintiDocError("Les PDF chiffrés ne sont pas acceptés.")
            if not 0 < len(pdf) <= settings.max_pdf_pages:
                raise MaintiDocError("Nombre de pages nul ou supérieur à la limite.")
            for number, page in enumerate(pdf, 1):
                text = page.get_text("text", sort=True).strip()
                try:
                    discovered = page.find_tables()
                    tables = list(getattr(discovered, "tables", []) or [])
                    rendered = []
                    for table in tables:
                        markdown = (table.to_markdown() or "").strip()
                        if markdown:
                            rendered.append(markdown)
                    if rendered:
                        text = "\n\n".join([part for part in [text, *rendered] if part]).strip()
                except (AttributeError, RuntimeError, ValueError):
                    pass
                extraction = "text"
                if not text and settings.ocr_enabled:
                    try:
                        textpage = page.get_textpage_ocr(
                            language=settings.ocr_language,
                            dpi=150,
                            full=True,
                            tessdata=settings.tessdata,
                        )
                        text = page.get_text("text", textpage=textpage).strip()
                        extraction = "ocr"
                    except (RuntimeError, ValueError) as exc:
                        raise MaintiDocError(
                            f"OCR indisponible page {number}. Vérifier Tesseract et tessdata."
                        ) from exc
                if text:
                    pages.append(PageText(page=number, text=text, extraction=extraction))
                else:
                    warnings.append(
                        f"Page {number} sans texte ; OCR local requis si elle est scannée."
                    )
    except MaintiDocError:
        raise
    except Exception as exc:
        raise MaintiDocError("PDF illisible ou endommagé.") from exc
    if not pages:
        raise MaintiDocError("PDF vide ou scanné sans texte exploitable. Activer/configurer l'OCR.")
    return pages, warnings
