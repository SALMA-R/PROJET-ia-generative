"""Indexation des PNG vérifiés et recherche texte-image sans changement de l'API V1."""

import re
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from maintidoc.core.errors import NotFound
from maintidoc.multimodal.contracts import CrossModalEncoder
from maintidoc.multimodal.extraction import read_prepared_asset
from maintidoc.multimodal.extraction_models import ExtractionManifest
from maintidoc.multimodal.search_models import VisualResult
from maintidoc.multimodal.visual_index import VisualIndex
from maintidoc.security.auth import Principal, require_ingestion


class VisualSearchService:
    def __init__(self, encoder: CrossModalEncoder, index: VisualIndex):
        if encoder.space != index.space or encoder.dimension != index.space.dimension:
            raise ValueError("L'encodeur et l'index doivent partager le même espace.")
        self.encoder, self.index = encoder, index

    def index_run(self, output_dir: Path, run_id: str, principal: Principal) -> int:
        if not re.fullmatch(r"[a-f0-9]{64}", run_id):
            raise NotFound("Extraction introuvable.")
        manifest = ExtractionManifest.model_validate_json(
            (output_dir / run_id / "manifest.json").read_text(encoding="utf-8")
        )
        if manifest.run_id != run_id:
            raise ValueError("Identité du manifeste incohérente.")
        for item in manifest.assets:
            require_ingestion(principal, item.asset.metadata.allowed_groups)
        source = output_dir / run_id / manifest.source_pdf_path
        if source.stat().st_size > manifest.options.max_pdf_bytes:
            raise ValueError("PDF source supérieur à la limite du manifeste.")
        digest = sha256()
        with source.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
        if digest.hexdigest() != manifest.source_pdf_sha256:
            raise ValueError("L'intégrité du PDF source n'est plus vérifiée.")
        eligible = [a for a in manifest.assets if a.method != "page_preview"]
        count = 0
        try:
            for item in eligible:
                data = read_prepared_asset(output_dir, run_id, item.asset.asset_id, principal)
                # Copie vérifiée, sans chemin client ni modification entre contrôle et encodage.
                with TemporaryDirectory(prefix="maintidoc-visual-") as temporary:
                    path = Path(temporary) / "prepared.png"
                    path.write_bytes(data)
                    vectors = self.encoder.encode_images([path])
                self.index.upsert([item], vectors, principal, run_id=run_id)
                count += 1
            return count
        finally:
            self.encoder.unload()

    def search(self, question: str, principal: Principal, limit: int = 10) -> list[VisualResult]:
        if not 3 <= len(question.strip()) <= 2000:
            raise ValueError("Question entre 3 et 2000 caractères.")
        if not 1 <= limit <= 50:
            raise ValueError("Limite de recherche entre 1 et 50.")
        if not self.index.has_authorized_points(principal.groups):
            return []  # Pas de modèle si aucun index à interroger.
        try:
            vectors = self.encoder.encode_text([question])
            return self.index.search(vectors[0], server_groups=principal.groups, limit=limit)
        finally:
            self.encoder.unload()
