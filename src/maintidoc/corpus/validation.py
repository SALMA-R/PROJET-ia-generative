"""Validation et préparation déterministes du corpus, sans chargement de poids."""

import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

import pymupdf

from maintidoc.core.settings import Settings
from maintidoc.ingestion.chunking import chunk_pages, document_id
from maintidoc.ingestion.models import DocumentMetadata
from maintidoc.ingestion.pdf import extract_pdf
from maintidoc.multimodal.extraction import extract_visuals
from maintidoc.retrieval.embeddings import LocalTokenizer
from maintidoc.security.auth import Principal


def extract_table_rows(page, table):
    """Lire les cellules sans réordonner les glyphes bas, notamment le caractère _."""
    return [
        [" ".join(page.get_textbox(cell).split()) if cell is not None else "" for cell in row.cells]
        for row in table.rows
    ]


def table_markdown(rows):
    if not rows:
        return ""

    def line(row):
        return "| " + " | ".join(cell.replace("|", r"\|") for cell in row) + " |"

    return "\n".join([line(rows[0]), line(["---"] * len(rows[0])), *map(line, rows[1:])])


def read_manifest(root: Path):
    manifest = json.loads((root / "data/corpus/manifest.json").read_text("utf-8"))
    rows = manifest["documents"]
    hashes = set()
    for row in rows:
        path = (root / row["file"]).resolve()
        if not path.is_relative_to((root / "data/raw").resolve()):
            raise ValueError("Source hors corpus industriel.")
        if path.stat().st_size > 20 * 1024 * 1024:
            raise ValueError("PDF trop volumineux.")
        digest = sha256(path.read_bytes()).hexdigest()
        if digest != row["sha256"] or digest in hashes:
            raise ValueError("Empreinte invalide ou PDF dupliqué.")
        hashes.add(digest)
        metadata = DocumentMetadata.model_validate(row["metadata"])
        if metadata.name != path.name or metadata.allowed_groups != [metadata.equipment_family]:
            raise ValueError("Nom ou ACL incohérents.")
        if not metadata.synthetic or row["expert_reviewed"] or row["reviewed_for_training"]:
            raise ValueError("Ce corpus doit rester explicitement synthétique et non expertisé.")
        for key in ("provenance", "license", "equipment_id"):
            if not row.get(key):
                raise ValueError("Provenance ou licence incomplète.")
        for ref in row.get("references", []):
            reference = (root / ref["file"]).resolve()
            if (
                not reference.is_relative_to((root / "data/raw/demo").resolve())
                or not reference.is_file()
            ):
                raise ValueError("Référence interne absente ou hors périmètre.")
    if len(rows) != 40 or Counter(r["metadata"]["equipment_family"] for r in rows) != {
        "pompes": 20,
        "compresseurs": 20,
    }:
        raise ValueError("Corpus de 40 documents, 20 par famille attendu.")
    return manifest


def classify_asset(asset, authored):
    region = asset.asset.region
    if region is None:
        return "unclassified"
    # Seuls les nouveaux documents A4 portent des régions explicitement déclarées.
    rect = pymupdf.Rect(
        region.x0 * 595.2756, region.y0 * 841.8898, region.x1 * 595.2756, region.y1 * 841.8898
    )
    for element in authored:
        if element["page"] != asset.asset.page:
            continue
        area = rect.get_area()
        if area and (rect & pymupdf.Rect(element["bbox"])).get_area() / area > 0.85:
            return element["kind"]
    return "unclassified"


def prepare(root: Path):
    corpus = read_manifest(root)
    settings = Settings(profile="light")
    tokenizer = LocalTokenizer(settings.embedding_cache / "tokenizer.json")
    output = root / "data/processed/corpus-v1"
    output.mkdir(parents=True, exist_ok=True)
    principal = Principal(
        name="local-corpus-preparation", groups=["pompes", "compresseurs"], can_ingest=True
    )
    documents, chunks_out, tables_out, visuals_out = [], [], [], []
    layout_issues = []
    for row in corpus["documents"]:
        content = (root / row["file"]).read_bytes()
        metadata = DocumentMetadata.model_validate(row["metadata"])
        pages, warnings = extract_pdf(content, settings)
        did = document_id(
            content,
            metadata,
            settings.chunk_tokens,
            settings.chunk_overlap,
            pages,
            {
                "model": settings.embedding_model,
                "revision": settings.embedding_revision,
                "profile": settings.profile,
            },
        )
        chunks = chunk_pages(
            pages,
            metadata,
            did,
            row["sha256"],
            tokenizer,
            settings.chunk_tokens,
            settings.chunk_overlap,
        )
        for chunk in chunks:
            chunk.embedding_model = settings.embedding_model
            chunk.embedding_revision = settings.embedding_revision
            chunk.profile = settings.profile
            chunks_out.append(chunk.model_dump(mode="json"))
        record = extract_visuals(
            content, metadata, principal, root / "data/processed/phase2", chunks=chunks
        )
        counts = Counter()
        for item in record.assets:
            role = classify_asset(item, row.get("elements", []))
            counts[role] += 1
            payload = item.qdrant_payload()
            payload.update(
                run_id=record.run_id,
                prepared_path=item.prepared_path,
                corpus_element_kind=role,
                corpus_provenance={
                    key: row[key]
                    for key in (
                        "file",
                        "sha256",
                        "provenance",
                        "license",
                        "equipment_id",
                        "expert_reviewed",
                    )
                },
            )
            visuals_out.append(payload)
        tables = []
        with pymupdf.open(stream=content, filetype="pdf") as pdf:
            for number, page in enumerate(pdf, 1):
                for tindex, table in enumerate(page.find_tables().tables, 1):
                    table_id = f"{did}:p{number}:table{tindex}"
                    tables.append(table_id)
                    rows = extract_table_rows(page, table)
                    tables_out.append(
                        {
                            "table_id": table_id,
                            "document_id": did,
                            "page": number,
                            "metadata": metadata.model_dump(),
                            "bbox": table.bbox,
                            "rows": rows,
                            "markdown": table_markdown(rows),
                            "source_sha256": row["sha256"],
                        }
                    )
                for block in page.get_text("dict")["blocks"]:
                    if block["type"] != 0:
                        continue
                    for line in block["lines"]:
                        for span in line["spans"]:
                            rect = pymupdf.Rect(span["bbox"])
                            if not page.rect.contains(rect):
                                layout_issues.append(
                                    {"file": row["file"], "page": number, "text": span["text"]}
                                )
        documents.append(
            {
                "file": row["file"],
                "document_id": did,
                "family": metadata.equipment_family,
                "sha256": row["sha256"],
                "pages": row["pages"],
                "text_pages": len(pages),
                "passages": len(chunks),
                "tables": len(tables),
                "visuals": len(record.assets),
                "visual_roles": dict(counts),
                "captions_associated": sum(a.caption is not None for a in record.assets),
                "run_id": record.run_id,
                "warnings": warnings + record.warnings,
            }
        )
        print(
            f"{metadata.name}: {len(chunks)} passages, {len(tables)} tableaux, "
            f"{len(record.assets)} objets visuels",
            flush=True,
        )
    for name, rows in (
        ("passages", chunks_out),
        ("tables", tables_out),
        ("visual-index-pending", visuals_out),
    ):
        (output / f"{name}.jsonl").write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), "utf-8"
        )
    report = {
        "corpus_version": corpus["version"],
        "documents": documents,
        "unique_documents": len(documents),
        "families": dict(Counter(row["family"] for row in documents)),
        "pages": sum(row["pages"] for row in documents),
        "passages_prepared": len(chunks_out),
        "tables_extracted": len(tables_out),
        "visual_candidates": len(visuals_out),
        "visual_roles": dict(Counter(row["corpus_element_kind"] for row in visuals_out)),
        "captions_associated": sum(row["captions_associated"] for row in documents),
        "photographs_acquired": 0,
        "visual_vectors_indexed": 0,
        "clip_status": "not_loaded_no_vectors_generated",
        "layout_issues": layout_issues,
        "expert_reviewed_documents": 0,
        "verified_training_examples": 0,
        "embedding_model": settings.embedding_model,
        "profile": settings.profile,
    }
    (output / "extraction-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", "utf-8"
    )
    return report
