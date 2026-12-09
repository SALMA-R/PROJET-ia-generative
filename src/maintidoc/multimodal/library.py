"""Bibliothèque visuelle privée et raccordement recherche/RRF vers le VLM."""

import re
from collections.abc import Callable
from hashlib import sha256
from pathlib import Path

from maintidoc.core.errors import NotFound, Unavailable
from maintidoc.ingestion.models import DocumentMetadata
from maintidoc.multimodal.extraction import extract_visuals, read_prepared_asset
from maintidoc.multimodal.extraction_models import ExtractionManifest
from maintidoc.multimodal.fusion import (
    reciprocal_rank_fusion,
    rerank_text_slots,
    text_evidence,
    visual_evidence,
)
from maintidoc.multimodal.image_analysis import RetrievedSources
from maintidoc.multimodal.visual_search import VisualSearchService
from maintidoc.security.auth import Principal, require_ingestion


class VisualLibrary:
    def __init__(self, root: Path, search: VisualSearchService, *, enabled=False):
        self.root, self.search, self.enabled = root, search, enabled

    def manifest(self, run_id: str, user: Principal) -> ExtractionManifest:
        if not re.fullmatch(r"[a-f0-9]{64}", run_id):
            raise NotFound("Document visuel introuvable.")
        try:
            record = ExtractionManifest.model_validate_json(
                (self.root / run_id / "manifest.json").read_text("utf-8")
            )
            if record.run_id != run_id or not record.assets:
                raise ValueError("Pas de visuel autorisé.")
            if not set(record.assets[0].asset.metadata.allowed_groups).intersection(user.groups):
                raise ValueError("Groupes non autorisés.")
            return record
        except (OSError, ValueError) as exc:
            raise NotFound("Document visuel introuvable.") from exc

    def ingest(self, content: bytes, metadata: DocumentMetadata, user: Principal, *, index=False):
        require_ingestion(user, metadata.allowed_groups)
        record = extract_visuals(content, metadata, user, self.root)
        count = sum(item.method != "page_preview" for item in record.assets)
        indexed = 0
        state = "no_visuals" if count == 0 else "pending"
        warnings = list(record.warnings)
        if index and count:
            if not self.enabled:
                warnings.append("CLIP désactivé : PDF préparé, aucun vecteur indexé.")
            else:
                indexed = self.search.index_run(self.root, record.run_id, user)
                state = "indexed"
        return {
            "run_id": record.run_id,
            "document_id": record.document_id,
            "pages": record.pages,
            "visuals": count,
            "indexed": indexed,
            "state": state,
            "warnings": warnings,
        }

    def figure(self, run_id: str, asset_id: str, user: Principal) -> bytes:
        self.manifest(run_id, user)
        return read_prepared_asset(self.root, run_id, asset_id, user)

    def source_pdf(self, run_id: str, user: Principal) -> bytes:
        record = self.manifest(run_id, user)
        path = self.root / run_id / record.source_pdf_path
        try:
            with path.open("rb") as handle:
                content = handle.read(record.options.max_pdf_bytes + 1)
            if (
                len(content) > record.options.max_pdf_bytes
                or sha256(content).hexdigest() != record.source_pdf_sha256
            ):
                raise ValueError("Source altérée.")
            return content
        except (OSError, ValueError) as exc:
            raise NotFound("Original visuel introuvable ou altéré.") from exc


class MultimodalContextRetriever:
    def __init__(self, text_retrieve: Callable, library: VisualLibrary, reranker=None):
        self.text_retrieve, self.library, self.reranker = text_retrieve, library, reranker

    def __call__(self, question: str, user: Principal) -> RetrievedSources:
        source = self.text_retrieve(question, user)
        texts = [
            hit
            for hit in source.texts
            if set(hit.chunk.metadata.allowed_groups).intersection(user.groups)
        ]
        images = self.library.search.search(question, user) if self.library.enabled else []
        # Chaque canal termine son worker avant le suivant ; pas de chargement simultané.
        fused = reciprocal_rank_fusion(
            {
                "text": [text_evidence(h) for h in texts],
                "visual": [visual_evidence(h) for h in images],
            },
            user,
        )
        fused = rerank_text_slots(question, fused, user, self.reranker)
        text_by_id = {h.chunk.passage_id: h for h in texts}
        image_by_id = {h.prepared.asset.asset_id: h for h in images}
        selected_texts, selected_images, pixels = [], [], {}
        for result in fused:
            evidence = result.evidence
            if evidence.modality == "text" and len(selected_texts) < 3:
                selected_texts.append(text_by_id[evidence.passage_id])
            elif evidence.modality == "image" and not selected_images:
                hit = image_by_id[evidence.asset_id]
                if hit.run_id:
                    try:
                        pixels[evidence.asset_id] = self.library.figure(
                            hit.run_id, evidence.asset_id, user
                        )
                    except NotFound as exc:
                        raise Unavailable(
                            "Figure source indisponible ; réindexer le document."
                        ) from exc
                    selected_images.append(hit)
        return RetrievedSources(texts=selected_texts, visuals=selected_images, figure_pngs=pixels)
