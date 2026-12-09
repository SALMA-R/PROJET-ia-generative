"""Extraction PDF bornée, ACL V1 et conservation immuable des sources."""

import json
import math
from collections.abc import Sequence
from hashlib import sha256
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import pymupdf

from maintidoc.core.errors import MaintiDocError, NotFound
from maintidoc.core.resources import require_model_memory
from maintidoc.ingestion.models import Chunk, DocumentMetadata
from maintidoc.multimodal.association import associate_text, normalized_region
from maintidoc.multimodal.extraction_models import (
    ExtractionManifest,
    ExtractionOptions,
    PreparedVisual,
)
from maintidoc.multimodal.schemas import AssetMetadata, VisualAsset
from maintidoc.security.auth import Principal, require_ingestion

VERSION = "pdf-visual-1"


def immutable_write(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as handle:
            handle.write(content)
    except FileExistsError:
        if sha256(path.read_bytes()).digest() != sha256(content).digest():
            raise MaintiDocError(
                "Un artefact existant ne correspond plus à son empreinte."
            ) from None


def _render(page: pymupdf.Page, rect: pymupdf.Rect, options: ExtractionOptions):
    rotated = rect * page.rotation_matrix
    scale = (
        min(
            1.5,
            options.max_side / max(rotated.width, rotated.height),
            math.sqrt(options.max_render_pixels / (rotated.width * rotated.height)),
        )
        * 0.99
    )  # Marge pour l'arrondi des dimensions par MuPDF.
    pix = page.get_pixmap(
        matrix=pymupdf.Matrix(scale, scale),
        clip=rotated,
        colorspace=pymupdf.csRGB,
        alpha=False,
        annots=False,
    )
    if pix.width * pix.height > options.max_render_pixels:
        raise MaintiDocError("Le rendu dépasse la limite de pixels.")
    return pix.tobytes("png"), pix.width, pix.height


def extract_visuals(
    content: bytes,
    metadata: DocumentMetadata,
    principal: Principal,
    output_dir: Path,
    *,
    options: ExtractionOptions | None = None,
    chunks: Sequence[Chunk] = (),
) -> ExtractionManifest:
    """Point d'entrée de confiance : principal obtenu par authenticate, jamais par un client."""
    require_ingestion(principal, metadata.allowed_groups)
    options = options or ExtractionOptions()
    require_model_memory(options.minimum_free_gib)
    if len(content) > options.max_pdf_bytes or not content.startswith(b"%PDF-"):
        raise MaintiDocError("PDF invalide ou trop volumineux.")
    digest = sha256(content).hexdigest()
    if chunks and (
        any(c.content_sha256 != digest or c.metadata != metadata for c in chunks)
        or len({c.document_id for c in chunks}) != 1
    ):
        raise MaintiDocError("Passages incompatibles avec le document ou ses droits.")
    identity = json.dumps({"sha256": digest, "metadata": metadata.model_dump()}, sort_keys=True)
    doc_id = chunks[0].document_id if chunks else sha256(identity.encode()).hexdigest()
    run_id = sha256(
        f"{doc_id}:{VERSION}:{pymupdf.VersionBind}:{options.model_dump_json()}".encode()
    ).hexdigest()
    directory = output_dir / run_id
    warnings, assets = [], []
    try:
        with pymupdf.open(stream=content, filetype="pdf") as pdf:
            if pdf.needs_pass or not 0 < len(pdf) <= options.max_pages:
                raise MaintiDocError("PDF chiffré, vide ou nombre de pages excessif.")
            immutable_write(directory / "source.pdf", content)
            for page in pdf:
                require_model_memory(options.minimum_free_gib)
                page_rect = page.rect * page.derotation_matrix
                if not all(math.isfinite(v) for v in page_rect) or page_rect.is_empty:
                    raise MaintiDocError("Dimensions de page invalides.")
                # Précontrôle des images référencées avant le calcul des occurrences.
                if any(i[2] * i[3] > options.max_native_pixels for i in page.get_images()):
                    raise MaintiDocError("Image native trop grande pour le budget mémoire.")
                images = page.get_image_info(xrefs=True)
                if len(images) > options.max_assets:
                    raise MaintiDocError("Trop d'images sur une page.")
                candidates = []
                seen = set()
                for image in images:
                    if image["width"] * image["height"] > options.max_native_pixels:
                        raise MaintiDocError("Image native trop grande pour le budget mémoire.")
                    rect = pymupdf.Rect(image["bbox"]) & page_rect
                    if rect.is_empty or rect.width < 2 or rect.height < 2:
                        continue
                    xref = image.get("xref", 0)
                    key = (tuple(rect), xref)
                    if key not in seen:
                        seen.add(key)
                        candidates.append(
                            (rect, "embedded_image" if xref else "inline_render", xref)
                        )
                drawings = page.get_drawings()
                if len(drawings) > options.max_drawings_per_page:
                    raise MaintiDocError("Trop de tracés vectoriels sur une page.")
                for box in page.cluster_drawings(drawings=drawings):
                    rect = pymupdf.Rect(box) & page_rect
                    if rect.is_empty or rect.width < 8 or rect.height < 8:
                        continue
                    # Éviter un second rendu des bordures d'une image déjà candidate.
                    if any((rect & r).get_area() / rect.get_area() > 0.9 for r, _, _ in candidates):
                        continue
                    candidates.append((rect, "vector_render", 0))
                if not candidates:
                    warnings.append(f"Page {page.number + 1} : aucun objet visuel détecté.")
                if options.page_previews:
                    candidates.append((page_rect, "page_preview", 0))
                if len(assets) + len(candidates) > options.max_assets:
                    raise MaintiDocError("Nombre maximal d'artefacts visuels dépassé.")
                associations = associate_text(page, [r for r, _, _ in candidates], doc_id, chunks)
                for ordinal, ((rect, method, xref), (caption, nearby)) in enumerate(
                    zip(candidates, associations, strict=True), 1
                ):
                    require_model_memory(options.minimum_free_gib)
                    item_identity = f"{run_id}:{page.number + 1}:{tuple(rect)}:{method}:{ordinal}"
                    asset_id = str(uuid5(NAMESPACE_URL, item_identity))
                    base = f"assets/{asset_id}"
                    original_path, original_hash = None, None
                    if xref:
                        original = pdf.extract_image(xref)
                        if not original:
                            raise MaintiDocError("Impossible de conserver l'image source.")
                        original_path = f"{base}/original.{original['ext']}"
                        original_hash = sha256(original["image"]).hexdigest()
                        immutable_write(directory / original_path, original["image"])
                    prepared, width, height = _render(page, rect, options)
                    prepared_path = f"{base}/prepared.png"
                    prepared_hash = sha256(prepared).hexdigest()
                    immutable_write(directory / prepared_path, prepared)
                    preview = method == "page_preview"
                    assets.append(
                        PreparedVisual(
                            asset=VisualAsset(
                                asset_id=asset_id,
                                sha256=prepared_hash,
                                kind={
                                    "page_preview": "page_render",
                                    "vector_render": "vector_candidate",
                                    "embedded_image": "embedded_image",
                                    "inline_render": "embedded_image",
                                }[method],
                                metadata=AssetMetadata(**metadata.model_dump()),
                                document_id=doc_id,
                                page=page.number + 1,
                                region=normalized_region(rect * page.rotation_matrix, page.rect),
                                extraction_version=VERSION,
                            ),
                            figure_id=f"p{page.number + 1:03d}-v{ordinal:03d}",
                            method=method,
                            source_pdf_sha256=digest,
                            original_path=original_path,
                            original_sha256=original_hash,
                            prepared_path=prepared_path,
                            prepared_sha256=prepared_hash,
                            width=width,
                            height=height,
                            rotation=page.rotation,
                            caption=caption if not preview else None,
                            nearby_text=nearby if not preview else [],
                            semantic_status="page_preview" if preview else "unclassified_visual",
                        )
                    )
            manifest = ExtractionManifest(
                run_id=run_id,
                document_id=doc_id,
                source_pdf_sha256=digest,
                options=options,
                pages=len(pdf),
                assets=assets,
                warnings=warnings,
            )
            immutable_write(
                directory / "manifest.json", manifest.model_dump_json(indent=2).encode()
            )
            return manifest
    except MaintiDocError:
        raise
    except (RuntimeError, ValueError) as exc:
        raise MaintiDocError("PDF illisible ou extraction visuelle impossible.") from exc


def read_prepared_asset(
    output_dir: Path, run_id: str, asset_id: str, principal: Principal
) -> bytes:
    """Lecture contrôlée et empreinte vérifiée, sans chemin fourni par un client."""
    if len(run_id) != 64 or any(c not in "0123456789abcdef" for c in run_id):
        raise NotFound("Visuel introuvable.")
    directory = output_dir / run_id
    try:
        manifest = ExtractionManifest.model_validate_json(
            (directory / "manifest.json").read_text(encoding="utf-8")
        )
        if manifest.run_id != run_id:
            raise ValueError("Identité de manifeste différente du dossier.")
        for item in manifest.assets:
            if item.asset.asset_id != asset_id:
                continue
            if not set(item.asset.metadata.allowed_groups).intersection(principal.groups):
                break
            path = (directory / item.prepared_path).resolve()
            if not path.is_relative_to(directory.resolve()):
                break
            with path.open("rb") as handle:
                data = handle.read(8 * 1024 * 1024 + 1)
            if len(data) > 8 * 1024 * 1024:
                break
            if sha256(data).hexdigest() == item.prepared_sha256:
                return data
    except (OSError, ValueError):
        pass
    raise NotFound("Visuel introuvable.")
